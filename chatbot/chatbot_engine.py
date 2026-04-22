import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus, urljoin, urlparse
from .models import ChatRule, FallbackResponse, ScrapedKnowledge, KnowledgeDocument
from .document_processor import answer_from_document, summarise_text, extract_key_points

HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/124.0.0.0 Safari/537.36'
    )
}

TTSET_KEYWORDS = {
    'services', 'training', 'location', 'contact',
    'about', 'price', 'hello', 'hi', 'help', 'website',
    'located', 'where', 'reach', 'hey', 'cost', 'ttset'
}

TASK_PATTERNS = {
    'summarise': re.compile(r'\b(summar[iy]s[e]?|summarize|overview|brief|tldr|tl;dr)\b', re.I),
    'keypoints': re.compile(r'\b(key\s*points?|main\s*points?|highlights?|takeaways?|important\s*points?)\b', re.I),
}

# Tags whose content we skip when extracting page text
_SKIP_TAGS = {'script', 'style', 'nav', 'footer', 'header', 'aside', 'form', 'noscript'}


def get_bot_response(user_message):
    """
    6-tier response engine:
    1. Rule match      — admin ChatRules (whole-word keyword)
    2. Document KB     — uploaded PDF/DOCX/TXT knowledge base
    3. Scraped cache   — previously fetched & stored answers
    4. Wikipedia API   — fast structured summary
    5. Web research    — DuckDuckGo search → scrape top pages
    6. Fallback        — default message
    Returns (response_text, source_label)
    """
    message = user_message.lower().strip()

    # ── TIER 1: Rule-based match ──
    for rule in ChatRule.objects.filter(is_active=True):
        pattern = r'\b' + re.escape(rule.keyword.lower()) + r'\b'
        if re.search(pattern, message):
            return rule.response, 'rule'

    # ── TIER 2: Document Knowledge Base ──
    doc_response = _query_documents(user_message, message)
    if doc_response:
        return doc_response, 'document'

    # ── TIER 3: Scraped knowledge cache ──
    for sk in ScrapedKnowledge.objects.all():
        if sk.query.lower() in message or message in sk.query.lower():
            sk.hit_count += 1
            sk.save(update_fields=['hit_count'])
            return sk.answer, 'scraped_db'

    # Skip live web search for pure TTSET greeting/nav queries
    words = message.split()
    is_ttset_only = (
        len(words) <= 3 and
        any(re.search(r'\b' + re.escape(kw) + r'\b', message) for kw in TTSET_KEYWORDS)
    )
    if is_ttset_only:
        fallback = FallbackResponse.objects.first()
        return (fallback.message if fallback else _default_fallback()), 'fallback'

    # ── TIER 4: Wikipedia ──
    wiki_answer, wiki_url = _scrape_wikipedia(user_message)
    if wiki_answer:
        ScrapedKnowledge.objects.update_or_create(
            query=user_message[:300],
            defaults={'answer': wiki_answer, 'source_url': wiki_url}
        )
        return wiki_answer, 'web'

    # ── TIER 5: DuckDuckGo + full page scrape ──
    web_answer, web_url = _web_research(user_message)
    if web_answer:
        ScrapedKnowledge.objects.update_or_create(
            query=user_message[:300],
            defaults={'answer': web_answer, 'source_url': web_url}
        )
        return web_answer, 'web'

    # ── TIER 6: Fallback ──
    fallback = FallbackResponse.objects.first()
    return (fallback.message if fallback else _default_fallback()), 'fallback'


def _query_documents(user_message, message_lower):
    """Search active knowledge documents for relevant answers or perform tasks."""
    docs = KnowledgeDocument.objects.filter(is_active=True).exclude(extracted_text='')
    if not docs.exists():
        return None

    task = None
    for task_name, pattern in TASK_PATTERNS.items():
        if pattern.search(message_lower):
            task = task_name
            break

    if task:
        doc = docs.first()
        if task == 'summarise':
            return summarise_text(doc.extracted_text)
        elif task == 'keypoints':
            return extract_key_points(doc.extracted_text)

    best_answer = None
    best_score = 0
    question_words = set(re.findall(r'\b\w{3,}\b', message_lower))

    for doc in docs:
        doc_words = set(re.findall(r'\b\w{3,}\b', doc.extracted_text.lower()))
        overlap = len(question_words & doc_words)
        if overlap > best_score:
            answer = answer_from_document(doc.extracted_text, user_message)
            if answer:
                best_score = overlap
                best_answer = f"{answer}\n\n*(From: {doc.title})*"

    return best_answer if best_score >= 2 else None


def _scrape_wikipedia(query):
    """Wikipedia REST API — fast structured summary."""
    try:
        search_resp = requests.get(
            'https://en.wikipedia.org/w/api.php',
            params={'action': 'query', 'list': 'search', 'srsearch': query,
                    'format': 'json', 'srlimit': 1},
            headers=HEADERS, timeout=7
        )
        results = search_resp.json().get('query', {}).get('search', [])
        if not results:
            return None, ''

        title = results[0]['title']
        summary_resp = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote_plus(title)}",
            headers=HEADERS, timeout=7
        )
        if summary_resp.status_code != 200:
            return None, ''

        data = summary_resp.json()
        extract = data.get('extract', '').strip()
        page_url = data.get('content_urls', {}).get('desktop', {}).get('page', '')

        if len(extract) < 60:
            return None, ''
        if len(extract) > 700:
            extract = extract[:700].rsplit(' ', 1)[0] + '...'

        return f"{extract}\n\n(Source: Wikipedia — {title})", page_url
    except Exception:
        return None, ''


def _web_research(query):
    """
    DuckDuckGo HTML search → fetch top result pages → extract relevant text.
    Stores result in ScrapedKnowledge for future cache hits.
    """
    urls = _ddg_search(query, max_results=4)
    if not urls:
        return None, ''

    question_words = set(re.findall(r'\b\w{4,}\b', query.lower()))

    for url in urls:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
            if resp.status_code != 200:
                continue
            text, title = _extract_page_text(resp.text, url)
            if not text or len(text) < 100:
                continue

            # Score sentences by relevance to query
            sentences = re.split(r'(?<=[.!?])\s+', text)
            scored = []
            for s in sentences:
                s = s.strip()
                if len(s) < 30:
                    continue
                words = set(re.findall(r'\b\w{4,}\b', s.lower()))
                score = len(question_words & words)
                if score > 0:
                    scored.append((score, s))

            if not scored:
                continue

            scored.sort(key=lambda x: x[0], reverse=True)
            top_sentences = [s for _, s in scored[:6]]
            answer = ' '.join(top_sentences)
            if len(answer) > 800:
                answer = answer[:800].rsplit(' ', 1)[0] + '...'

            domain = urlparse(url).netloc.replace('www.', '')
            return f"{answer}\n\n(Source: {title or domain} — {url})", url

        except Exception:
            continue

    return None, ''


def _ddg_search(query, max_results=4):
    """Scrape DuckDuckGo HTML results page for result URLs."""
    try:
        resp = requests.get(
            'https://html.duckduckgo.com/html/',
            params={'q': query},
            headers=HEADERS,
            timeout=8
        )
        soup = BeautifulSoup(resp.text, 'html.parser')
        urls = []
        for a in soup.select('a.result__a'):
            href = a.get('href', '')
            # DDG wraps URLs — extract the real one
            if 'uddg=' in href:
                from urllib.parse import parse_qs, urlparse as _up
                qs = parse_qs(_up(href).query)
                real = qs.get('uddg', [''])[0]
                if real:
                    href = real
            if href.startswith('http') and _is_scrapable(href):
                urls.append(href)
            if len(urls) >= max_results:
                break
        return urls
    except Exception:
        return []


def _extract_page_text(html, base_url):
    """Extract clean readable text and page title from raw HTML."""
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.title.string.strip() if soup.title and soup.title.string else ''

    for tag in soup(_SKIP_TAGS):
        tag.decompose()

    # Prefer article/main content blocks
    container = (
        soup.find('article') or
        soup.find('main') or
        soup.find(id=re.compile(r'content|main|article', re.I)) or
        soup.find(class_=re.compile(r'content|article|post|entry', re.I)) or
        soup.body
    )
    if not container:
        return '', title

    raw = container.get_text(separator=' ', strip=True)
    # Collapse whitespace
    clean = re.sub(r'\s{2,}', ' ', raw).strip()
    return clean[:5000], title  # cap at 5000 chars for processing


def _is_scrapable(url):
    """Filter out URLs that are unlikely to yield useful text."""
    blocked = (
        'youtube.com', 'youtu.be', 'twitter.com', 'x.com',
        'facebook.com', 'instagram.com', 'tiktok.com',
        'reddit.com', 'amazon.com', 'ebay.com',
        '.pdf', '.jpg', '.png', '.zip',
    )
    url_lower = url.lower()
    return not any(b in url_lower for b in blocked)


def _default_fallback():
    return (
        "Sorry, I do not understand your question. "
        "Please contact TTSET GLOBAL LTD directly."
    )

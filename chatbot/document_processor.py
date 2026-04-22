import re
import io


def extract_text_from_file(file_obj, file_type):
    """Extract raw text from an uploaded file object."""
    file_type = file_type.lower()

    if file_type == 'pdf':
        return _extract_pdf(file_obj)
    elif file_type == 'docx':
        return _extract_docx(file_obj)
    elif file_type == 'txt':
        return _extract_txt(file_obj)
    return ''


def _extract_pdf(file_obj):
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(io.BytesIO(file_obj.read()))
        pages = [page.extract_text() or '' for page in reader.pages]
        return '\n'.join(pages).strip()
    except Exception as e:
        return f'[PDF extraction error: {e}]'


def _extract_docx(file_obj):
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_obj.read()))
        return '\n'.join(p.text for p in doc.paragraphs if p.text.strip()).strip()
    except Exception as e:
        return f'[DOCX extraction error: {e}]'


def _extract_txt(file_obj):
    try:
        raw = file_obj.read()
        return raw.decode('utf-8', errors='replace').strip()
    except Exception as e:
        return f'[TXT extraction error: {e}]'


# ── TASK HANDLERS ──

def summarise_text(text, max_sentences=6):
    """Return a bullet-point summary of the most informative sentences."""
    sentences = _split_sentences(text)
    if not sentences:
        return "No content found to summarise."

    scored = _score_sentences(sentences, text)
    top = sorted(scored, key=lambda x: x[1], reverse=True)[:max_sentences]
    top_sorted = sorted(top, key=lambda x: x[2])  # restore original order

    bullets = '\n'.join(f"• {s[0].strip()}" for s in top_sorted)
    return f"📄 **Summary ({len(sentences)} sentences → top {len(top_sorted)}):**\n\n{bullets}"


def extract_key_points(text, max_points=8):
    """Extract key points — sentences with high information density."""
    sentences = _split_sentences(text)
    if not sentences:
        return "No content found."

    scored = _score_sentences(sentences, text)
    top = sorted(scored, key=lambda x: x[1], reverse=True)[:max_points]
    top_sorted = sorted(top, key=lambda x: x[2])

    points = '\n'.join(f"  {i+1}. {s[0].strip()}" for i, s in enumerate(top_sorted))
    return f"🔑 **Key Points:**\n\n{points}"


def answer_from_document(text, question):
    """Find the most relevant passage in the document for the given question."""
    question_words = set(re.findall(r'\b\w{3,}\b', question.lower()))
    sentences = _split_sentences(text)
    if not sentences:
        return None

    best_sentence, best_score, best_idx = '', 0, 0
    for idx, sentence in enumerate(sentences):
        words = set(re.findall(r'\b\w{3,}\b', sentence.lower()))
        score = len(question_words & words)
        if score > best_score:
            best_score = score
            best_sentence = sentence
            best_idx = idx

    if best_score == 0:
        return None

    # Return the matching sentence + surrounding context (±1 sentence)
    start = max(0, best_idx - 1)
    end = min(len(sentences), best_idx + 2)
    context = ' '.join(sentences[start:end]).strip()
    return f"📖 **From document:**\n\n{context}"


# ── HELPERS ──

def _split_sentences(text):
    text = re.sub(r'\s+', ' ', text)
    raw = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in raw if len(s.strip()) > 20]


def _score_sentences(sentences, full_text):
    """Score sentences by word frequency (TF-style)."""
    words = re.findall(r'\b\w{4,}\b', full_text.lower())
    freq = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1

    scored = []
    for idx, sentence in enumerate(sentences):
        s_words = re.findall(r'\b\w{4,}\b', sentence.lower())
        score = sum(freq.get(w, 0) for w in s_words) / max(len(s_words), 1)
        scored.append((sentence, score, idx))
    return scored

/* ============================================================
   TTSET GLOBAL LTD — Chatbot JS
   TTS + STT Voice Agent · Web Research · Knowledge Base
   ============================================================ */

// ── STATE ──
const state = {
  history:     JSON.parse(localStorage.getItem('ttset_history') || '[]'),
  isTyping:    false,
  ttsEnabled:  true,
  sttActive:   false,
  recognition: null,
  currentUtterance: null,
};

// ── DOM REFS ──
const chatBox     = document.getElementById('chat-box');
const userInput   = document.getElementById('user-input');
const sendBtn     = document.getElementById('send-btn');
const historyList = document.getElementById('history-list');
const micBtn      = document.getElementById('mic-btn');
const micIcon     = document.getElementById('mic-icon');
const ttsToggle   = document.getElementById('tts-toggle');

// ── INIT ──
document.addEventListener('DOMContentLoaded', () => {
  initParticles();
  renderHistory();
  autoResizeTextarea();
  initSTT();
  initKbPanel();
  updateKbStatus();

  sendBtn.addEventListener('click', handleSend);
  userInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  });
  userInput.addEventListener('input', autoResizeTextarea);

  if (window.innerWidth <= 768) {
    document.getElementById('sidebar').classList.remove('mobile-open');
  }
});

// ════════════════════════════════════════════
//  TTS — Text-to-Speech
// ════════════════════════════════════════════
function initTTSToggle() {
  updateTTSButton();
}

function toggleTTS() {
  state.ttsEnabled = !state.ttsEnabled;
  if (!state.ttsEnabled) stopSpeaking();
  updateTTSButton();
}

function updateTTSButton() {
  if (!ttsToggle) return;
  const icon = ttsToggle.querySelector('i');
  if (state.ttsEnabled) {
    ttsToggle.classList.add('tts-on');
    ttsToggle.title = 'Voice ON — click to mute';
    if (icon) { icon.className = 'fa-solid fa-volume-high'; }
  } else {
    ttsToggle.classList.remove('tts-on');
    ttsToggle.title = 'Voice OFF — click to enable';
    if (icon) { icon.className = 'fa-solid fa-volume-xmark'; }
  }
}

function speak(text) {
  if (!state.ttsEnabled || !window.speechSynthesis) return;
  stopSpeaking();

  // Strip markdown-style symbols before speaking
  const clean = text
    .replace(/\*\*(.*?)\*\*/g, '$1')
    .replace(/\*(.*?)\*/g, '$1')
    .replace(/📖|📄|🔑|•|✅|❌|🌐|📋|🗄️|💬/g, '')
    .replace(/\(Source:.*?\)/g, '')
    .replace(/\*(From:.*?)\*/g, '')
    .trim();

  const utter = new SpeechSynthesisUtterance(clean);
  utter.rate  = 1.0;
  utter.pitch = 1.05;
  utter.volume = 1.0;

  // Pick a natural-sounding voice if available
  const voices = window.speechSynthesis.getVoices();
  const preferred = voices.find(v =>
    /en[-_](US|GB|AU)/i.test(v.lang) && /google|natural|premium|enhanced/i.test(v.name)
  ) || voices.find(v => /en[-_](US|GB)/i.test(v.lang)) || voices[0];
  if (preferred) utter.voice = preferred;

  utter.onstart = () => setBotSpeaking(true);
  utter.onend   = () => setBotSpeaking(false);
  utter.onerror = () => setBotSpeaking(false);

  state.currentUtterance = utter;
  window.speechSynthesis.speak(utter);
}

function stopSpeaking() {
  if (window.speechSynthesis) window.speechSynthesis.cancel();
  setBotSpeaking(false);
}

function setBotSpeaking(active) {
  const avatar = document.querySelector('.bot-avatar-sm');
  if (avatar) avatar.classList.toggle('speaking', active);
  const statusEl = document.querySelector('.bot-status');
  if (statusEl) {
    statusEl.innerHTML = active
      ? '<span class="live-dot"></span> Speaking…'
      : '<span class="live-dot"></span> Always here for you';
  }
}

// Voices load async in some browsers
if (window.speechSynthesis) {
  window.speechSynthesis.onvoiceschanged = () => {};
}

// ════════════════════════════════════════════
//  STT — Speech-to-Text (Web Speech API)
// ════════════════════════════════════════════
function initSTT() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    if (micBtn) {
      micBtn.title = 'Voice input not supported in this browser';
      micBtn.style.opacity = '0.4';
      micBtn.disabled = true;
    }
    return;
  }

  const rec = new SpeechRecognition();
  rec.continuous      = false;
  rec.interimResults  = true;
  rec.lang            = 'en-US';
  rec.maxAlternatives = 1;

  rec.onstart = () => {
    state.sttActive = true;
    setMicListening(true);
    userInput.placeholder = '🎙️ Listening… speak now';
    stopSpeaking(); // stop TTS while user speaks
  };

  rec.onresult = (e) => {
    let interim = '', final = '';
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const t = e.results[i][0].transcript;
      if (e.results[i].isFinal) final += t;
      else interim += t;
    }
    userInput.value = final || interim;
    autoResizeTextarea();
  };

  rec.onend = () => {
    state.sttActive = false;
    setMicListening(false);
    userInput.placeholder = 'Ask me anything…';
    if (userInput.value.trim()) handleSend();
  };

  rec.onerror = (e) => {
    state.sttActive = false;
    setMicListening(false);
    userInput.placeholder = 'Ask me anything…';
    if (e.error !== 'no-speech' && e.error !== 'aborted') {
      showToast('Microphone error: ' + e.error);
    }
  };

  state.recognition = rec;

  if (micBtn) {
    micBtn.addEventListener('click', toggleMic);
  }
}

function toggleMic() {
  if (!state.recognition) return;
  if (state.sttActive) {
    state.recognition.stop();
  } else {
    try { state.recognition.start(); }
    catch (e) { /* already started */ }
  }
}

function setMicListening(active) {
  if (!micBtn || !micIcon) return;
  micBtn.classList.toggle('listening', active);
  micIcon.className = active ? 'fa-solid fa-circle-stop' : 'fa-solid fa-microphone';
}

// ════════════════════════════════════════════
//  SEND HANDLER
// ════════════════════════════════════════════
async function handleSend() {
  const message = userInput.value.trim();
  if (!message || state.isTyping) return;

  stopSpeaking();
  hideWelcomeCard();
  appendMessage('user', message);
  userInput.value = '';
  autoResizeTextarea();
  setSendDisabled(true);
  showTyping();

  try {
    const res = await fetch('/api/chat/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken'),
      },
      body: JSON.stringify({ message }),
    });
    const data = await res.json();
    hideTyping();
    const botText = data.response || 'Sorry, something went wrong.';
    const source  = data.source  || 'rule';
    appendMessage('bot', botText, source);
    saveHistory(message, botText);
    speak(botText);
  } catch {
    hideTyping();
    const errMsg = 'Connection error. Please check your network and try again.';
    appendMessage('bot', errMsg);
    speak(errMsg);
  } finally {
    setSendDisabled(false);
    userInput.focus();
  }
}

// ════════════════════════════════════════════
//  MESSAGES
// ════════════════════════════════════════════
function appendMessage(role, text, source) {
  const row = document.createElement('div');
  row.className = `message-row ${role}`;

  const avatar = document.createElement('div');
  avatar.className = `avatar ${role}`;
  avatar.innerHTML = role === 'bot'
    ? '<i class="fa-solid fa-robot"></i>'
    : '<i class="fa-solid fa-user"></i>';

  const bubble = document.createElement('div');
  bubble.className = `bubble ${role}`;

  if (role === 'bot' && source) {
    const badge = document.createElement('span');
    badge.className = `source-badge source-${source}`;
    const labels = {
      rule:       '📋 Rule',
      document:   '📄 Document',
      scraped_db: '🗄️ Cached',
      web:        '🌐 Web Research',
      fallback:   '💬 Default',
    };
    badge.textContent = labels[source] || source;
    bubble.appendChild(badge);
  }

  const textNode = document.createElement('span');
  textNode.className = 'bubble-text';

  const timeNode = document.createElement('span');
  timeNode.className = 'bubble-time';
  timeNode.textContent = getTime();

  // Speak button for bot messages
  if (role === 'bot') {
    const speakBtn = document.createElement('button');
    speakBtn.className = 'bubble-speak-btn';
    speakBtn.title = 'Read aloud';
    speakBtn.innerHTML = '<i class="fa-solid fa-play"></i>';
    speakBtn.onclick = () => speak(text);
    bubble.appendChild(speakBtn);
  }

  bubble.appendChild(textNode);
  bubble.appendChild(timeNode);
  row.appendChild(avatar);
  row.appendChild(bubble);
  chatBox.appendChild(row);
  scrollToBottom();

  if (role === 'bot') {
    typeWriter(textNode, text);
  } else {
    textNode.textContent = text;
  }
}

function typeWriter(el, text, speed = 16) {
  let i = 0;
  state.isTyping = true;
  const interval = setInterval(() => {
    el.textContent += text[i];
    i++;
    scrollToBottom();
    if (i >= text.length) {
      clearInterval(interval);
      state.isTyping = false;
    }
  }, speed);
}

// ── TYPING INDICATOR ──
function showTyping() {
  const row = document.createElement('div');
  row.className = 'typing-row';
  row.id = 'typing-indicator';

  const avatar = document.createElement('div');
  avatar.className = 'avatar bot';
  avatar.innerHTML = '<i class="fa-solid fa-robot"></i>';

  const bubble = document.createElement('div');
  bubble.className = 'typing-bubble';
  bubble.innerHTML = '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>';

  row.appendChild(avatar);
  row.appendChild(bubble);
  chatBox.appendChild(row);
  scrollToBottom();
}

function hideTyping() {
  const el = document.getElementById('typing-indicator');
  if (el) el.remove();
}

// ── INJECT PROMPT ──
function injectPrompt(text) {
  userInput.value = text;
  autoResizeTextarea();
  userInput.focus();
  handleSend();
}

// ── CLEAR CHAT ──
function clearChat() {
  stopSpeaking();
  chatBox.innerHTML = '';
  chatBox.appendChild(buildWelcomeCard());
}

function hideWelcomeCard() {
  const card = document.getElementById('welcome-card');
  if (card) {
    card.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
    card.style.opacity = '0';
    card.style.transform = 'scale(0.95)';
    setTimeout(() => card.remove(), 300);
  }
}

function buildWelcomeCard() {
  const div = document.createElement('div');
  div.id = 'welcome-card';
  div.className = 'welcome-card';
  div.innerHTML = `
    <div class="welcome-icon"><i class="fa-solid fa-robot"></i></div>
    <h2>Hello, I'm your TTSET Assistant</h2>
    <p>Ask me anything — I can speak, listen, search the web, and learn from your documents.</p>
    <div class="welcome-chips">
      <button class="chip" onclick="injectPrompt('What services do you offer?')">Services</button>
      <button class="chip" onclick="injectPrompt('Tell me about training')">Training</button>
      <button class="chip" onclick="injectPrompt('Where are you located?')">Location</button>
      <button class="chip" onclick="injectPrompt('How do I contact you?')">Contact</button>
    </div>`;
  return div;
}

// ════════════════════════════════════════════
//  HISTORY
// ════════════════════════════════════════════
function saveHistory(userMsg, botMsg) {
  state.history.unshift({ user: userMsg, bot: botMsg, time: getTime() });
  if (state.history.length > 30) state.history.pop();
  localStorage.setItem('ttset_history', JSON.stringify(state.history));
  renderHistory();
}

function renderHistory() {
  if (!state.history.length) {
    historyList.innerHTML = '<p class="empty-history">No history yet. Start chatting!</p>';
    return;
  }
  historyList.innerHTML = state.history.map((item, i) => `
    <div class="history-item" onclick="replayHistory(${i})">
      <div class="hi-user">${escapeHtml(item.user)}</div>
      <div class="hi-bot">${escapeHtml(item.bot)}</div>
      <div class="hi-time">${item.time}</div>
    </div>`).join('');
}

function replayHistory(index) {
  const item = state.history[index];
  if (!item) return;
  toggleHistory();
  hideWelcomeCard();
  appendMessage('user', item.user);
  setTimeout(() => {
    appendMessage('bot', item.bot, 'scraped_db');
    speak(item.bot);
  }, 400);
}

function toggleHistory() {
  document.getElementById('history-panel').classList.toggle('open');
  document.getElementById('history-overlay').classList.toggle('open');
}

// ════════════════════════════════════════════
//  SIDEBAR / TOPICS
// ════════════════════════════════════════════
function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  if (window.innerWidth <= 768) {
    sidebar.classList.toggle('mobile-open');
  } else {
    sidebar.classList.toggle('collapsed');
  }
}

function toggleTopics() {
  document.getElementById('topics-drawer').classList.toggle('open');
}

// ════════════════════════════════════════════
//  KNOWLEDGE BASE PANEL
// ════════════════════════════════════════════
function toggleKnowledgePanel() {
  document.getElementById('kb-panel').classList.toggle('open');
  document.getElementById('kb-overlay').classList.toggle('open');
}

let selectedFile = null;

function initKbPanel() {
  const fileInput = document.getElementById('doc-file-input');
  if (fileInput) {
    fileInput.addEventListener('change', (e) => {
      selectedFile = e.target.files[0];
      if (!selectedFile) return;
      document.getElementById('selected-file-info').textContent =
        `📎 ${selectedFile.name} (${(selectedFile.size / 1024).toFixed(1)} KB)`;
      document.getElementById('doc-title-input').value = selectedFile.name.replace(/\.[^.]+$/, '');
      document.getElementById('upload-zone').style.display = 'none';
      document.getElementById('upload-form').style.display = 'block';
    });
  }

  const zone = document.getElementById('upload-zone');
  if (zone) {
    zone.addEventListener('dragover', (e) => { e.preventDefault(); zone.style.borderColor = 'var(--brand)'; });
    zone.addEventListener('dragleave', () => { zone.style.borderColor = ''; });
    zone.addEventListener('drop', (e) => {
      e.preventDefault();
      zone.style.borderColor = '';
      const file = e.dataTransfer.files[0];
      if (file) {
        document.getElementById('doc-file-input').files = e.dataTransfer.files;
        document.getElementById('doc-file-input').dispatchEvent(new Event('change'));
      }
    });
  }
}

function cancelUpload() {
  selectedFile = null;
  document.getElementById('doc-file-input').value = '';
  document.getElementById('upload-form').style.display = 'none';
  document.getElementById('upload-zone').style.display = 'block';
}

async function confirmUpload() {
  if (!selectedFile) return;
  const title = document.getElementById('doc-title-input').value.trim() || selectedFile.name;
  const btn = document.getElementById('btn-upload-confirm');
  btn.disabled = true;

  document.getElementById('upload-form').style.display = 'none';
  const progress = document.getElementById('upload-progress');
  progress.style.display = 'block';
  animateProgress();

  const formData = new FormData();
  formData.append('document', selectedFile);
  formData.append('title', title);

  try {
    const res = await fetch('/api/documents/upload/', {
      method: 'POST',
      headers: { 'X-CSRFToken': getCookie('csrftoken') },
      body: formData,
    });
    const data = await res.json();
    progress.style.display = 'none';
    document.getElementById('upload-zone').style.display = 'block';
    selectedFile = null;
    document.getElementById('doc-file-input').value = '';

    if (data.success) {
      addDocCard(data.id, data.title, data.file_type);
      updateKbStatus();
    } else {
      showToast('Upload failed: ' + (data.error || 'Unknown error'));
    }
  } catch (err) {
    progress.style.display = 'none';
    document.getElementById('upload-zone').style.display = 'block';
    showToast('Upload error: ' + err.message);
  } finally {
    btn.disabled = false;
  }
}

function animateProgress() {
  const fill  = document.getElementById('progress-fill');
  const label = document.getElementById('progress-label');
  let w = 0;
  const iv = setInterval(() => {
    w = Math.min(w + Math.random() * 12, 90);
    fill.style.width = w + '%';
    if (w >= 90) { clearInterval(iv); label.textContent = 'Finalising…'; }
  }, 200);
}

function addDocCard(id, title, fileType) {
  const grid  = document.getElementById('kb-docs-grid');
  const empty = document.getElementById('kb-empty-msg');
  if (empty) empty.remove();

  const iconMap = { pdf: 'fa-file-pdf pdf', docx: 'fa-file-word docx', txt: 'fa-file-lines txt' };
  const [icon, cls] = (iconMap[fileType] || 'fa-file txt').split(' ');
  const shortTitle = title.length > 30 ? title.slice(0, 30) + '…' : title;

  const card = document.createElement('div');
  card.className = 'kb-doc-card';
  card.id = `doc-card-${id}`;
  card.innerHTML = `
    <div class="doc-icon ${cls}"><i class="fa-solid ${icon}"></i></div>
    <div class="doc-info">
      <p class="doc-title">${escapeHtml(shortTitle)}</p>
      <p class="doc-meta">${fileType.toUpperCase()} · Just now</p>
    </div>
    <button class="doc-del-btn" onclick="deleteDocument(${id}, this)" title="Delete">
      <i class="fa-solid fa-trash-can"></i>
    </button>`;
  grid.appendChild(card);

  const miniList  = document.getElementById('kb-doc-list');
  const miniEmpty = miniList.querySelector('.kb-empty');
  if (miniEmpty) miniEmpty.remove();
  const miniItem = document.createElement('div');
  miniItem.className = 'kb-doc-item';
  miniItem.dataset.id = id;
  miniItem.innerHTML = `
    <i class="fa-solid ${icon}"></i>
    <span>${escapeHtml(title.length > 22 ? title.slice(0, 22) + '…' : title)}</span>
    <button class="kb-doc-del" onclick="deleteDocument(${id}, this)" title="Remove">
      <i class="fa-solid fa-xmark"></i>
    </button>`;
  miniList.appendChild(miniItem);

  const countEl = document.getElementById('kb-count');
  if (countEl) countEl.textContent = parseInt(countEl.textContent || '0') + 1;
}

async function deleteDocument(id) {
  if (!confirm('Remove this document from the knowledge base?')) return;
  try {
    const res = await fetch(`/api/documents/${id}/delete/`, {
      method: 'DELETE',
      headers: { 'X-CSRFToken': getCookie('csrftoken') },
    });
    const data = await res.json();
    if (data.success) {
      document.getElementById(`doc-card-${id}`)?.remove();
      document.querySelector(`.kb-doc-item[data-id="${id}"]`)?.remove();
      const countEl = document.getElementById('kb-count');
      if (countEl) countEl.textContent = Math.max(0, parseInt(countEl.textContent) - 1);
      updateKbStatus();
    }
  } catch (err) {
    showToast('Delete failed: ' + err.message);
  }
}

function updateKbStatus() {
  const count = parseInt(document.getElementById('kb-count')?.textContent || '0');
  const el = document.getElementById('kb-status');
  if (el) el.textContent = count > 0 ? `${count} document${count > 1 ? 's' : ''} loaded` : 'No documents loaded';
}

// ════════════════════════════════════════════
//  HELPERS
// ════════════════════════════════════════════
function scrollToBottom() { chatBox.scrollTop = chatBox.scrollHeight; }
function setSendDisabled(val) { sendBtn.disabled = val; }

function autoResizeTextarea() {
  userInput.style.height = 'auto';
  userInput.style.height = Math.min(userInput.scrollHeight, 120) + 'px';
}

function getTime() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function getCookie(name) {
  const match = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
  return match ? decodeURIComponent(match[1]) : null;
}

function showToast(msg) {
  let toast = document.getElementById('ttset-toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.id = 'ttset-toast';
    document.body.appendChild(toast);
  }
  toast.textContent = msg;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 3500);
}

// ════════════════════════════════════════════
//  PARTICLE CANVAS
// ════════════════════════════════════════════
function initParticles() {
  const canvas = document.getElementById('particle-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  let W = canvas.width  = window.innerWidth;
  let H = canvas.height = window.innerHeight;

  window.addEventListener('resize', () => {
    W = canvas.width  = window.innerWidth;
    H = canvas.height = window.innerHeight;
  });

  const COLORS = ['#00C896', '#7C6FFF', '#00BFFF', '#ffffff'];
  const particles = Array.from({ length: 55 }, () => ({
    x: Math.random() * W,
    y: Math.random() * H,
    r: Math.random() * 1.5 + 0.4,
    dx: (Math.random() - 0.5) * 0.35,
    dy: (Math.random() - 0.5) * 0.35,
    color: COLORS[Math.floor(Math.random() * COLORS.length)],
    alpha: Math.random() * 0.5 + 0.1,
  }));

  function draw() {
    ctx.clearRect(0, 0, W, H);
    particles.forEach(p => {
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.color;
      ctx.globalAlpha = p.alpha;
      ctx.fill();
      p.x += p.dx;
      p.y += p.dy;
      if (p.x < 0 || p.x > W) p.dx *= -1;
      if (p.y < 0 || p.y > H) p.dy *= -1;
    });

    ctx.globalAlpha = 1;
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const dx   = particles[i].x - particles[j].x;
        const dy   = particles[i].y - particles[j].y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 100) {
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.strokeStyle = '#00C896';
          ctx.globalAlpha = (1 - dist / 100) * 0.08;
          ctx.lineWidth = 0.5;
          ctx.stroke();
        }
      }
    }
    ctx.globalAlpha = 1;
    requestAnimationFrame(draw);
  }
  draw();
}

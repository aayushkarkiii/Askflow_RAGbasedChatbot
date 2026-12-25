// AskFlow Multi-Turn Conversational Client

let conversationHistory = [];
let attachedFile = null;
let isSubmitting = false;

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function formatBytes(bytes, decimals = 1) {
  if (!+bytes) return '0 B';
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`;
}

function safeCreateIcons() {
  try {
    if (window.lucide && typeof window.lucide.createIcons === 'function') {
      window.lucide.createIcons();
    }
  } catch (err) {
    console.warn('Lucide icon render warning:', err);
  }
}

async function callChat(question, history = []) {
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded',
    },
    body: new URLSearchParams({
      question: question,
      history: JSON.stringify(history),
    }),
  });

  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`Chat request failed (${res.status}): ${text}`);
  }

  return res.json();
}

async function callDocAsk(file, question, history = []) {
  const form = new FormData();
  form.append('doc', file);
  form.append('question', question);
  form.append('history', JSON.stringify(history));

  const res = await fetch('/api/doc/ask', {
    method: 'POST',
    body: form,
  });

  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`Document query failed (${res.status}): ${text}`);
  }

  return res.json();
}

function isImage(file) {
  return file && /\.(png|jpe?g|webp)$/i.test(file.name);
}

async function callAgent(file, question) {
  const form = new FormData();
  form.append('question', question);
  if (file) form.append(isImage(file) ? 'image' : 'doc', file);
  const res = await fetch('/api/agent', {method: 'POST', body: form});
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Agent request failed.');
  }
  const data = await res.json();
  return {...data, sources: (data.citations || []).map(c => c.text)};
}

function showError(msg) {
  const banner = document.getElementById('errorBanner');
  if (!banner) return;
  if (msg) {
    banner.textContent = msg;
    banner.classList.remove('hidden');
  } else {
    banner.classList.add('hidden');
  }
}

function setTyping(isLoading, text = 'Thinking...') {
  const indicator = document.getElementById('typingIndicator');
  const typingText = document.getElementById('typingText');
  if (!indicator) return;

  indicator.classList.toggle('hidden', !isLoading);
  if (typingText) typingText.textContent = text;

  if (isLoading) {
    indicator.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }
}

function appendUserMessage(text) {
  const stream = document.getElementById('chatStream');
  if (!stream) return;

  const msgDiv = document.createElement('div');
  msgDiv.className = 'flex justify-end w-full';
  msgDiv.innerHTML = `
    <div class="max-w-[85%] md:max-w-[75%] bg-black text-white px-4 py-3 rounded-2xl rounded-tr-xs text-sm md:text-base leading-relaxed shadow-xs">
      ${escapeHtml(text)}
    </div>
  `;
  stream.appendChild(msgDiv);
  msgDiv.scrollIntoView({ behavior: 'smooth', block: 'end' });
}

function appendAssistantMessage(answer, sources = [], docName = null) {
  const stream = document.getElementById('chatStream');
  if (!stream) return;

  const msgId = 'msg-' + Date.now();
  const hasSources = sources && sources.length > 0;

  const msgDiv = document.createElement('div');
  msgDiv.className = 'flex justify-start w-full';
  msgDiv.innerHTML = `
    <div class="w-full max-w-[95%] md:max-w-[85%] bg-white border border-gray-200 rounded-2xl rounded-tl-xs p-5 search-shadow">
      <div class="flex items-center justify-between mb-3 pb-2 border-b border-gray-100">
        <div class="flex items-center gap-2">
          <div class="w-6 h-6 rounded-lg bg-black text-white flex items-center justify-center text-xs">
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
          </div>
          <span class="text-xs font-semibold text-gray-900">AskFlow</span>
          ${
            docName
              ? `<span class="text-[10px] bg-blue-50 text-blue-700 border border-blue-200 px-2 py-0.5 rounded-full font-medium truncate max-w-[150px]">${escapeHtml(docName)}</span>`
              : ''
          }
        </div>
        <button class="copy-btn text-xs text-gray-400 hover:text-black flex items-center gap-1 transition-colors cursor-pointer" data-target="${msgId}">
          <span>Copy</span>
        </button>
      </div>
      
      <div id="${msgId}" class="text-gray-800 text-sm md:text-base leading-relaxed whitespace-pre-wrap">${escapeHtml(answer)}</div>

      ${
        hasSources
          ? `
        <div class="mt-4 pt-3 border-t border-gray-100">
          <button class="toggle-sources-btn flex items-center justify-between w-full text-left text-xs font-semibold text-gray-600 hover:text-black transition-colors uppercase tracking-wider cursor-pointer">
            <span class="flex items-center gap-1.5">
              <span>Retrieved Document Passages (${sources.length})</span>
            </span>
            <svg class="chevron-icon w-3.5 h-3.5 text-gray-400 transition-transform" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"></path></svg>
          </button>
          <div class="sources-drawer hidden mt-2.5 space-y-2">
            ${sources
              .map(
                (src, idx) => `
              <div class="p-2.5 bg-gray-50 border border-gray-200 rounded-xl text-xs text-gray-700">
                <div class="font-semibold text-gray-900 text-[11px] mb-0.5">Passage #${idx + 1}</div>
                <p class="font-mono text-[11px] text-gray-600 leading-relaxed">${escapeHtml(src)}</p>
              </div>
            `
              )
              .join('')}
          </div>
        </div>
      `
          : ''
      }
    </div>
  `;

  stream.appendChild(msgDiv);
  msgDiv.scrollIntoView({ behavior: 'smooth', block: 'end' });

  // Hook up copy button
  const copyBtn = msgDiv.querySelector('.copy-btn');
  if (copyBtn) {
    copyBtn.addEventListener('click', () => {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(answer).then(() => {
          copyBtn.innerHTML = `<span>Copied!</span>`;
          setTimeout(() => {
            copyBtn.innerHTML = `<span>Copy</span>`;
          }, 1500);
        }).catch(() => {});
      }
    });
  }

  // Hook up sources accordion
  const toggleBtn = msgDiv.querySelector('.toggle-sources-btn');
  const drawer = msgDiv.querySelector('.sources-drawer');
  const chevron = msgDiv.querySelector('.chevron-icon');
  if (toggleBtn && drawer) {
    toggleBtn.addEventListener('click', () => {
      drawer.classList.toggle('hidden');
      if (chevron) chevron.classList.toggle('rotate-180');
    });
  }

  safeCreateIcons();
}

async function handleSendMessage(queryText) {
  if (isSubmitting) return;

  const input = document.getElementById('searchInput');
  const q = (queryText !== undefined && queryText !== null ? queryText : (input ? input.value : '')).trim();
  if (!q) return;

  isSubmitting = true;

  const searchBtn = document.getElementById('searchBtn');
  if (searchBtn) {
    searchBtn.disabled = true;
    searchBtn.classList.add('opacity-50', 'cursor-not-allowed');
  }

  if (input) {
    input.value = '';
    const clearBtn = document.getElementById('clearBtn');
    if (clearBtn) clearBtn.classList.add('hidden');
  }

  showError('');

  // Switch from welcome hero to active chat thread
  const welcomeHero = document.getElementById('welcomeHero');
  const chatStream = document.getElementById('chatStream');
  if (welcomeHero) welcomeHero.classList.add('hidden');
  if (chatStream) chatStream.classList.remove('hidden');

  // 1. Render User Message Bubble
  appendUserMessage(q);

  // 2. Set Typing Indicator
  const typingMsg = attachedFile
    ? `Reading ${attachedFile.name} & reasoning with topic memory...`
    : 'Thinking with topic memory...';
  setTyping(true, typingMsg);

  try {
    let data;
    if (document.getElementById("agentMode")?.checked || isImage(attachedFile)) {
      data = await callAgent(attachedFile, q);
    } else if (attachedFile) {
      data = await callDocAsk(attachedFile, q, conversationHistory);
    } else {
      data = await callChat(q, conversationHistory);
    }

    setTyping(false);

    // 3. Update Conversation History (preserving multi-turn topic state)
    conversationHistory.push({ role: 'user', content: q });
    conversationHistory.push({ role: 'assistant', content: data.answer });

    // 4. Render Assistant Response Bubble
    appendAssistantMessage(data.answer, data.sources || [], attachedFile ? attachedFile.name : null);
  } catch (e) {
    setTyping(false);
    showError(e.message);
  } finally {
    isSubmitting = false;
    if (searchBtn) {
      searchBtn.disabled = false;
      searchBtn.classList.remove('opacity-50', 'cursor-not-allowed');
    }
    if (input) {
      input.focus();
    }
  }
}

function resetConversation() {
  conversationHistory = [];

  const welcomeHero = document.getElementById('welcomeHero');
  const chatStream = document.getElementById('chatStream');
  const input = document.getElementById('searchInput');

  if (chatStream) {
    chatStream.innerHTML = '';
    chatStream.classList.add('hidden');
  }
  if (welcomeHero) {
    welcomeHero.classList.remove('hidden');
  }
  if (input) {
    input.value = '';
    input.placeholder = attachedFile
      ? `Ask a question about ${attachedFile.name}...`
      : 'Ask anything or ask a follow-up question...';
    input.focus();
  }

  showError('');
}

function handleFileSelection(file) {
  if (!file) return;

  const validExtensions = ['.pdf', '.txt', '.text', '.md', '.markdown', '.png', '.jpg', '.jpeg', '.webp'];
  const ext = '.' + file.name.split('.').pop().toLowerCase();

  if (!validExtensions.includes(ext)) {
    showError(`Unsupported format '${ext}'. Please choose a document or PNG, JPEG, or WebP image.`);
    return;
  }

  attachedFile = file;
  showError('');

  const pill = document.getElementById('attachedFilePill');
  const nameEl = document.getElementById('attachedFileName');
  const sizeEl = document.getElementById('attachedFileSize');
  const input = document.getElementById('searchInput');

  if (nameEl) nameEl.textContent = file.name;
  if (sizeEl) sizeEl.textContent = `(${formatBytes(file.size)})`;
  if (pill) pill.classList.remove('hidden');

  if (input) {
    input.placeholder = `Ask a question about ${file.name}...`;
    input.focus();
  }

  safeCreateIcons();
}

function initAskFlow() {
  const chatForm = document.getElementById('chatForm');
  const input = document.getElementById('searchInput');
  const searchBtn = document.getElementById('searchBtn');
  const clearBtn = document.getElementById('clearBtn');
  const attachBtn = document.getElementById('attachBtn');
  const fileInput = document.getElementById('fileInput');
  const removeFileBtn = document.getElementById('removeFileBtn');
  const newChatBtn = document.getElementById('newChatBtn');

  // Form submission (catches virtual keyboard, Enter, etc.)
  if (chatForm) {
    chatForm.addEventListener('submit', (e) => {
      e.preventDefault();
      e.stopPropagation();
      handleSendMessage();
    });
  }

  // Button click
  if (searchBtn) {
    searchBtn.addEventListener('click', (e) => {
      e.preventDefault();
      handleSendMessage();
    });
  }

  // New topic button
  if (newChatBtn) {
    newChatBtn.addEventListener('click', resetConversation);
  }

  // Keyboard Enter and input clear toggle
  if (input) {
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSendMessage();
      }
    });

    input.addEventListener('input', () => {
      if (clearBtn) {
        clearBtn.classList.toggle('hidden', input.value.trim().length === 0);
      }
    });
  }

  // Clear button
  if (clearBtn && input) {
    clearBtn.addEventListener('click', () => {
      input.value = '';
      clearBtn.classList.add('hidden');
      input.focus();
    });
  }

  // --- Plus (+) Button File Attachment ---
  if (attachBtn && fileInput) {
    attachBtn.addEventListener('click', () => {
      fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
      if (e.target.files && e.target.files[0]) {
        handleFileSelection(e.target.files[0]);
      }
    });
  }

  // --- Remove Attached File ---
  if (removeFileBtn) {
    removeFileBtn.addEventListener('click', () => {
      attachedFile = null;
      if (fileInput) fileInput.value = '';
      const pill = document.getElementById('attachedFilePill');
      if (pill) pill.classList.add('hidden');
      if (input) {
        input.placeholder = 'Ask anything or ask a follow-up question...';
      }
    });
  }

  // --- Starter Chip Clicks ---
  document.querySelectorAll('.starter-chip').forEach((chip) => {
    chip.addEventListener('click', () => {
      if (chip.textContent.includes('Attach a PDF') && fileInput) {
        fileInput.click();
        return;
      }
      const text = chip.textContent.trim();
      handleSendMessage(text);
    });
  });

  safeCreateIcons();
}

// Ensure initAskFlow runs whether document is already parsed or loading
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initAskFlow);
} else {
  initAskFlow();
}


/**
 * APEX Innovation — Floating Context-Aware AI Chatbox Widget (SIH 2026)
 * Automatically attaches across every page on the platform.
 * Features:
 *  - Report-aware Q&A when a report is open in report_analyzer.html
 *  - Page-aware quick prompt chips
 *  - Voice input (Web Speech API) & optional Text-to-Speech toggle
 *  - Session history persistence across page navigation
 *  - Safe HTML escaping & strict educational non-diagnostic disclaimer
 */
(function () {
    if (window.__APEX_CHATBOX_LOADED__) return;
    window.__APEX_CHATBOX_LOADED__ = true;

    const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:5000' : '';
    const STORAGE_KEY = 'apex_ai_chat_history_v1';

    function detectPageContext() {
        const p = (window.location.pathname || '').toLowerCase();
        if (p.includes('dashboard')) return 'dashboard';
        if (p.includes('doctor_finder')) return 'doctor_finder';
        if (p.includes('ambulance')) return 'ambulance';
        if (p.includes('hospital_map')) return 'hospital_map';
        if (p.includes('patient_expenses')) return 'patient_expenses';
        if (p.includes('insurance_cards')) return 'insurance_cards';
        if (p.includes('report_analyzer')) return 'report_analyzer';
        if (p.includes('pathology')) return 'pathology';
        if (p.includes('doctor_login')) return 'doctor_login';
        if (p.includes('patient_login')) return 'patient_login';
        if (p.includes('medical_stor')) return 'medical_stor';
        if (p.includes('long_term_health')) return 'long_term_health';
        if (p.includes('organ')) return 'organ';
        if (p.includes('feedback')) return 'feedback';
        if (p.includes('system')) return 'system';
        return 'home';
    }

    function getLang() {
        return localStorage.getItem('apex_lang') === 'hi' ? 'hi' : 'en';
    }

    function getQuickPrompts(ctx, hasReport) {
        const hi = getLang() === 'hi';
        if (ctx === 'report_analyzer' && hasReport) {
            return hi
                ? ['रिपोर्ट का सारांश दें', 'फ्लैग किए गए टेस्ट', 'डॉक्टर से क्या पूछें', 'HbA1c क्या है?']
                : ['Summarize my report', 'Explain flagged tests', 'Questions for my doctor', 'What is HbA1c?'];
        }
        if (ctx === 'report_analyzer') {
            return hi
                ? ['Hemoglobin क्या है?', 'TSH क्या है?', 'क्या आप निदान कर सकते हैं?', 'डेमो लॉगिन']
                : ['What is hemoglobin?', 'What is TSH?', 'Can you diagnose me?', 'Demo login'];
        }
        if (ctx === 'pathology') {
            return hi
                ? ['लैब रिपोर्ट विश्लेषित करें', 'CBC क्या है?', 'डॉक्टर से परामर्श लें', 'दीर्घकालिक स्वास्थ्य']
                : ['Analyze a lab report', 'What is CBC?', 'Consult a doctor', 'Long-term health'];
        }
        if (ctx === 'doctor_login') {
            return hi
                ? ['डेमो लॉगिन', 'AI रिपोर्ट विश्लेषक', 'इमरजेंसी SOS', 'दीर्घकालिक स्वास्थ्य']
                : ['Demo login', 'Open AI Report Analyzer', 'Emergency SOS', 'Long-term health'];
        }
        if (ctx === 'long_term_health') {
            return hi
                ? ['लैब रिपोर्ट विश्लेषित करें', 'ब्लड टेस्ट बुक करें', 'डॉक्टर से परामर्श लें', 'Vitamin D क्या है?']
                : ['Analyze a lab report', 'Book a blood test', 'Consult a doctor', 'What is vitamin D?'];
        }
        return hi
            ? ['लैब रिपोर्ट विश्लेषित करें', 'ब्लड टेस्ट बुक करें', 'डॉक्टर से परामर्श लें', 'इमरजेंसी SOS']
            : ['Analyze a lab report', 'Book a blood test', 'Consult a doctor', 'Emergency SOS'];
    }

    // Inject self-contained styles (works on both dark and light pages)
    const style = document.createElement('style');
    style.textContent = `
        #apex-ai-launcher {
            position: fixed;
            bottom: 22px;
            right: 22px;
            z-index: 9998;
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 12px 18px;
            border: 1px solid rgba(56, 189, 248, 0.5);
            border-radius: 999px;
            background: linear-gradient(135deg, #0284c7, #0d9488);
            color: #ffffff;
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
            box-shadow: 0 12px 32px rgba(2, 132, 199, 0.45), 0 0 0 0 rgba(56, 189, 248, 0.5);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        #apex-ai-launcher:hover {
            transform: translateY(-2px) scale(1.03);
            box-shadow: 0 16px 38px rgba(2, 132, 199, 0.6);
        }
        #apex-ai-launcher .apex-dot {
            width: 9px;
            height: 9px;
            border-radius: 50%;
            background: #6ee7b7;
            box-shadow: 0 0 0 3px rgba(110, 231, 183, 0.3);
            animation: apexPulse 2s infinite;
        }
        @keyframes apexPulse {
            0%, 100% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.25); opacity: 0.75; }
        }

        #apex-ai-panel {
            position: fixed;
            bottom: 82px;
            right: 22px;
            z-index: 9999;
            width: min(390px, calc(100vw - 28px));
            height: min(560px, calc(100vh - 110px));
            display: none;
            flex-direction: column;
            border-radius: 22px;
            background: #0f172a;
            border: 1px solid rgba(56, 189, 248, 0.32);
            box-shadow: 0 28px 64px rgba(0, 0, 0, 0.65);
            overflow: hidden;
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
            color: #f1f5f9;
        }
        #apex-ai-panel.open {
            display: flex;
            animation: apexSlideUp 0.2s ease-out;
        }
        @keyframes apexSlideUp {
            from { opacity: 0; transform: translateY(14px) scale(0.98); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }

        .apex-cb-header {
            padding: 13px 16px;
            background: linear-gradient(135deg, #0b162c, #0f2942);
            border-bottom: 1px solid rgba(148, 163, 184, 0.16);
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
        }
        .apex-cb-title { display: flex; align-items: center; gap: 10px; }
        .apex-cb-avatar {
            width: 34px; height: 34px; border-radius: 12px;
            background: linear-gradient(135deg, #38bdf8, #14b8a6);
            color: #0b0f19; font-weight: 800; font-size: 12px;
            display: flex; align-items: center; justify-content: center;
            flex-shrink: 0;
        }
        .apex-cb-hname { font-size: 13.5px; font-weight: 800; color: #ffffff; line-height: 1.2; }
        .apex-cb-hsub { font-size: 10.5px; color: #7dd3fc; display: flex; align-items: center; gap: 5px; margin-top: 1px; }
        .apex-cb-actions { display: flex; align-items: center; gap: 4px; }
        .apex-cb-iconbtn {
            width: 30px; height: 30px; border-radius: 9px;
            background: rgba(30, 41, 59, 0.85); color: #cbd5e1;
            border: 1px solid rgba(148, 163, 184, 0.2);
            cursor: pointer; font-size: 12px;
            display: flex; align-items: center; justify-content: center;
            transition: background 0.15s, color 0.15s;
        }
        .apex-cb-iconbtn:hover { background: #1e293b; color: #ffffff; }
        .apex-cb-iconbtn.active { background: #0284c7; color: #ffffff; border-color: #38bdf8; }

        .apex-cb-context {
            display: none;
            padding: 6px 14px;
            background: rgba(20, 184, 166, 0.14);
            border-bottom: 1px solid rgba(45, 212, 191, 0.25);
            font-size: 10.5px;
            color: #99f6e4;
            font-weight: 600;
        }
        .apex-cb-context.show { display: block; }

        .apex-cb-messages {
            flex: 1;
            overflow-y: auto;
            padding: 14px;
            display: flex;
            flex-direction: column;
            gap: 10px;
            background: #0b1220;
        }
        .apex-msg {
            max-width: 86%;
            padding: 10px 13px;
            border-radius: 14px;
            font-size: 12.5px;
            line-height: 1.5;
            word-wrap: break-word;
        }
        .apex-msg-user {
            align-self: flex-end;
            background: linear-gradient(135deg, #0ea5e9, #0284c7);
            color: #ffffff;
            border-bottom-right-radius: 4px;
            font-weight: 500;
        }
        .apex-msg-bot {
            align-self: flex-start;
            background: #172033;
            color: #e2e8f0;
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-bottom-left-radius: 4px;
        }
        .apex-msg-bot code {
            background: rgba(56, 189, 248, 0.14);
            color: #7dd3fc;
            padding: 1px 5px;
            border-radius: 5px;
            font-size: 11px;
        }
        .apex-msg-link {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            margin-top: 8px;
            padding: 5px 10px;
            border-radius: 8px;
            background: rgba(14, 165, 233, 0.2);
            border: 1px solid rgba(56, 189, 248, 0.4);
            color: #7dd3fc !important;
            text-decoration: none;
            font-size: 11px;
            font-weight: 700;
        }
        .apex-msg-link:hover { background: rgba(14, 165, 233, 0.32); }

        .apex-cb-chips {
            padding: 8px 12px 6px;
            background: #0f172a;
            border-top: 1px solid rgba(148, 163, 184, 0.12);
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
        }
        .apex-chip {
            padding: 5px 10px;
            border-radius: 999px;
            background: rgba(30, 41, 59, 0.9);
            border: 1px solid rgba(56, 189, 248, 0.28);
            color: #bae6fd;
            font-size: 10.5px;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.15s;
        }
        .apex-chip:hover { background: rgba(14, 165, 233, 0.25); }

        .apex-cb-inputrow {
            padding: 10px 12px;
            background: #0f172a;
            display: flex;
            align-items: center;
            gap: 7px;
        }
        .apex-cb-input {
            flex: 1;
            border-radius: 12px;
            border: 1px solid rgba(148, 163, 184, 0.28);
            background: #020617;
            color: #f8fafc;
            padding: 9px 12px;
            font-size: 12.5px;
            outline: none;
            font-family: inherit;
        }
        .apex-cb-input:focus { border-color: #38bdf8; }
        .apex-cb-send {
            padding: 9px 14px;
            border-radius: 12px;
            border: none;
            background: linear-gradient(135deg, #38bdf8, #14b8a6);
            color: #0b0f19;
            font-weight: 800;
            font-size: 12px;
            cursor: pointer;
            flex-shrink: 0;
        }
        .apex-cb-send:hover { opacity: 0.92; }
        .apex-cb-mic.listening {
            background: #e11d48 !important;
            color: #fff !important;
            border-color: #fb7185 !important;
            animation: apexPulse 1s infinite;
        }
        .apex-cb-footer {
            padding: 5px 12px 7px;
            text-align: center;
            font-size: 9.5px;
            color: #94a3b8;
            background: #0b1220;
            border-top: 1px solid rgba(148, 163, 184, 0.08);
        }
        @media (max-width: 480px) {
            #apex-ai-launcher { bottom: 14px; right: 14px; padding: 11px 15px; }
            #apex-ai-panel { bottom: 72px; right: 10px; width: calc(100vw - 20px); height: min(500px, calc(100vh - 90px)); }
        }
    `;
    document.head.appendChild(style);

    // Build DOM
    const launcher = document.createElement('button');
    launcher.id = 'apex-ai-launcher';
    launcher.type = 'button';
    launcher.setAttribute('aria-label', 'Open APEX AI Chatbox');
    launcher.innerHTML = `<span class="apex-dot"></span><span>Ask APEX AI</span>`;

    const panel = document.createElement('div');
    panel.id = 'apex-ai-panel';
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', 'APEX AI Healthcare Chatbox');
    panel.innerHTML = `
        <div class="apex-cb-header">
            <div class="apex-cb-title">
                <div class="apex-cb-avatar">AI</div>
                <div>
                    <div class="apex-cb-hname">APEX AI Assistant</div>
                    <div class="apex-cb-hsub"><span style="width:6px;height:6px;border-radius:50%;background:#34d399;display:inline-block;"></span> Online &bull; 6 Modules Connected</div>
                </div>
            </div>
            <div class="apex-cb-actions">
                <button type="button" class="apex-cb-iconbtn" id="apex-cb-tts" title="Toggle Voice Reply (Off)">🔇</button>
                <button type="button" class="apex-cb-iconbtn" id="apex-cb-clear" title="Clear chat">🗑</button>
                <button type="button" class="apex-cb-iconbtn" id="apex-cb-close" title="Close">✕</button>
            </div>
        </div>
        <div class="apex-cb-context" id="apex-cb-context"></div>
        <div class="apex-cb-messages" id="apex-cb-messages"></div>
        <div class="apex-cb-chips" id="apex-cb-chips"></div>
        <div class="apex-cb-inputrow">
            <button type="button" class="apex-cb-iconbtn apex-cb-mic" id="apex-cb-mic" title="Voice input">🎤</button>
            <input type="text" class="apex-cb-input" id="apex-cb-input" placeholder="Ask about a report, test, or doctor..." autocomplete="off">
            <button type="button" class="apex-cb-send" id="apex-cb-send">Send</button>
        </div>
        <div class="apex-cb-footer">Educational support only &bull; Not a medical diagnosis or prescription</div>
    `;

    document.body.appendChild(launcher);
    document.body.appendChild(panel);

    const msgBox = panel.querySelector('#apex-cb-messages');
    const chipsBox = panel.querySelector('#apex-cb-chips');
    const input = panel.querySelector('#apex-cb-input');
    const sendBtn = panel.querySelector('#apex-cb-send');
    const ctxBanner = panel.querySelector('#apex-cb-context');
    const micBtn = panel.querySelector('#apex-cb-mic');
    const ttsBtn = panel.querySelector('#apex-cb-tts');

    let ttsEnabled = false;
    let history = loadHistory();
    let recognition = null;
    let listening = false;

    function esc(s) {
        return String(s ?? '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' }[m]));
    }

    function formatReply(raw) {
        let safe = esc(raw);
        safe = safe.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
        safe = safe.replace(/`([^`]+)`/g, '<code>$1</code>');
        safe = safe.replace(/\*(.+?)\*/g, '<em>$1</em>');
        safe = safe.replace(/\n/g, '<br>');
        return safe;
    }

    function loadHistory() {
        try {
            const raw = sessionStorage.getItem(STORAGE_KEY);
            const parsed = raw ? JSON.parse(raw) : [];
            return Array.isArray(parsed) ? parsed : [];
        } catch {
            return [];
        }
    }

    function saveHistory() {
        try {
            sessionStorage.setItem(STORAGE_KEY, JSON.stringify(history.slice(-30)));
        } catch { /* ignore storage errors */ }
    }

    function getActiveReport() {
        try {
            if (typeof window.currentReport !== 'undefined' && window.currentReport) return window.currentReport;
        } catch { /* ignore */ }
        // Access top-level let currentReport on report_analyzer.html if exposed via getter
        if (window.__APEX_ACTIVE_REPORT__) return window.__APEX_ACTIVE_REPORT__;
        return null;
    }

    function refreshContextUI() {
        const ctx = detectPageContext();
        const rep = getActiveReport();
        if (rep && rep.report_code) {
            ctxBanner.textContent = `📄 Active report context: ${rep.report_code} (${rep.original_filename || 'Lab Report'})`;
            ctxBanner.classList.add('show');
        } else {
            ctxBanner.classList.remove('show');
        }
        const prompts = getQuickPrompts(ctx, Boolean(rep && rep.id));
        chipsBox.innerHTML = prompts.map(q => `<button type="button" class="apex-chip">${esc(q)}</button>`).join('');
        chipsBox.querySelectorAll('.apex-chip').forEach(btn => {
            btn.addEventListener('click', () => {
                input.value = btn.textContent;
                sendMessage();
            });
        });
    }

    function resolveAppLink(link) {
        if (!link) return '#';
        if (link.startsWith('http://') || link.startsWith('https://')) return link;
        const inPages = (window.location.pathname || '').replace(/\\/g, '/').toLowerCase().includes('/pages/');
        if (link === '/') return inPages ? '../index.html' : 'index.html';
        if (link.startsWith('/pages/')) {
            return inPages ? link.slice('/pages/'.length) : link.slice(1);
        }
        return link;
    }

    function appendMessage(role, text, layer) {
        const div = document.createElement('div');
        div.className = `apex-msg ${role === 'user' ? 'apex-msg-user' : 'apex-msg-bot'}`;
        if (role === 'user') {
            div.textContent = text;
        } else {
            let html = formatReply(text);
            if (layer && layer.link) {
                html += `<div><a class="apex-msg-link" href="${esc(resolveAppLink(layer.link))}">${esc(layer.action || 'Open')} &rarr;</a></div>`;
            }
            div.innerHTML = html;
        }
        msgBox.appendChild(div);
        msgBox.scrollTop = msgBox.scrollHeight;
        return div;
    }

    function renderAllHistory() {
        msgBox.innerHTML = '';
        if (!history.length) {
            appendMessage(
                'bot',
                "Hi! I'm **APEX AI**.\nAsk me to summarize your lab report, explain terms like *HbA1c* or *TSH*, book a doctor/lab test, or navigate any of the 6 modules.",
                null
            );
            return;
        }
        history.forEach(item => appendMessage(item.role, item.text, item.layer));
    }

    function speakText(text) {
        if (!ttsEnabled || !('speechSynthesis' in window)) return;
        window.speechSynthesis.cancel();
        const plain = String(text || '').replace(/\*\*|\*|`/g, '');
        const u = new SpeechSynthesisUtterance(plain);
        u.rate = 1.0;
        window.speechSynthesis.speak(u);
    }

    async function sendMessage() {
        const text = input.value.trim();
        if (!text) return;
        input.value = '';
        sendBtn.disabled = true;

        appendMessage('user', text);
        history.push({ role: 'user', text });
        saveHistory();

        const typing = appendMessage('bot', 'Thinking…');
        const rep = getActiveReport();

        try {
            const res = await fetch(`${API_BASE}/api/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: text,
                    page_context: detectPageContext(),
                    report_id: rep?.id || null,
                    lang: getLang(),
                    history: history.slice(-8).map(h => ({ role: h.role, text: h.text })),
                }),
            });
            const data = await res.json();
            typing.remove();
            if (!res.ok) throw new Error(data.reply || 'Unable to reply right now.');
            appendMessage('bot', data.reply, data.layer || null);
            history.push({ role: 'bot', text: data.reply, layer: data.layer || null });
            saveHistory();
            speakText(data.reply);
        } catch (err) {
            typing.remove();
            const fallback = "I'm having trouble connecting to the APEX backend (`http://127.0.0.1:5000`). Make sure `python app.py` is running.";
            appendMessage('bot', fallback, null);
        } finally {
            sendBtn.disabled = false;
            input.focus();
        }
    }

    // Event bindings
    launcher.addEventListener('click', () => {
        const isOpen = panel.classList.toggle('open');
        if (isOpen) {
            refreshContextUI();
            renderAllHistory();
            input.focus();
        }
    });
    panel.querySelector('#apex-cb-close').addEventListener('click', () => panel.classList.remove('open'));
    panel.querySelector('#apex-cb-clear').addEventListener('click', () => {
        history = [];
        saveHistory();
        renderAllHistory();
    });
    ttsBtn.addEventListener('click', () => {
        ttsEnabled = !ttsEnabled;
        ttsBtn.textContent = ttsEnabled ? '🔊' : '🔇';
        ttsBtn.title = ttsEnabled ? 'Toggle Voice Reply (On)' : 'Toggle Voice Reply (Off)';
        ttsBtn.classList.toggle('active', ttsEnabled);
        if (!ttsEnabled && 'speechSynthesis' in window) window.speechSynthesis.cancel();
    });
    sendBtn.addEventListener('click', sendMessage);
    input.addEventListener('keydown', e => {
        if (e.key === 'Enter') {
            e.preventDefault();
            sendMessage();
        }
    });

    // Voice input
    micBtn.addEventListener('click', () => {
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) {
            alert('Voice input is supported in Chrome and Edge browsers.');
            return;
        }
        if (!recognition) {
            recognition = new SR();
            recognition.lang = 'en-US';
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.onstart = () => { listening = true; micBtn.classList.add('listening'); };
            recognition.onend = () => { listening = false; micBtn.classList.remove('listening'); };
            recognition.onerror = () => { listening = false; micBtn.classList.remove('listening'); };
            recognition.onresult = ev => {
                input.value = ev.results[0][0].transcript;
                sendMessage();
            };
        }
        if (listening) recognition.stop();
        else {
            try { recognition.start(); } catch { /* ignore */ }
        }
    });

    // Allow report_analyzer.html & language toggle to refresh chatbox context
    window.addEventListener('apex:report-loaded', () => {
        if (panel.classList.contains('open')) refreshContextUI();
    });
    window.addEventListener('apex:lang-change', () => {
        const hi = getLang() === 'hi';
        panel.querySelector('.apex-cb-footer').textContent = hi
            ? 'केवल शैक्षिक सहायता • यह चिकित्सा निदान या पर्ची नहीं है'
            : 'Educational support only • Not a medical diagnosis or prescription';
        input.placeholder = hi ? 'रिपोर्ट, टेस्ट या डॉक्टर के बारे में पूछें...' : 'Ask about a report, test, or doctor...';
        if (panel.classList.contains('open')) {
            refreshContextUI();
            if (!history.length) renderAllHistory();
        }
    });
})();

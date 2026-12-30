/**
 * APEX Innovation — Unified Top Module Bar & Language Toggle (SIH 2026)
 * Provides consistent navigation across all 6 modules + EN/HI toggle + patient badge.
 * Works on both http://127.0.0.1:5000/ and file:/// URLs.
 */
(function () {
    if (window.__APEX_NAV_LOADED__) return;
    window.__APEX_NAV_LOADED__ = true;

    const LANG_KEY = 'apex_lang';
    const PATIENT_KEY = 'apex_patient_cred';

    const path = (window.location.pathname || '').replace(/\\/g, '/').toLowerCase();
    const inPages = path.includes('/pages/');
    const prefix = inPages ? '' : 'pages/';
    const homeHref = inPages ? '../index.html' : 'index.html';

    const LINKS = [
        { label: 'Home', hi: 'होम', href: homeHref, match: ['index.html', '/'] },
        { label: 'Dashboard', hi: 'डैशबोर्ड', href: prefix + 'dashboard.html', match: ['dashboard.html'] },
        { label: 'Find Doctor', hi: 'डॉक्टर खोजें', href: prefix + 'doctor_finder.html', match: ['doctor_finder'] },
        { label: 'Ambulance', hi: 'एम्बुलेंस', href: prefix + 'ambulance.html', match: ['ambulance.html'] },
        { label: 'India Map', hi: 'भारत मैप', href: prefix + 'hospital_map.html', match: ['hospital_map'] },
        { label: 'Expenses', hi: 'कुल खर्च', href: prefix + 'patient_expenses.html', match: ['patient_expenses'] },
        { label: 'E-Card', hi: 'बीमा कार्ड', href: prefix + 'insurance_cards.html', match: ['insurance_cards'] },
        { label: 'Patient', hi: 'रोगी', href: prefix + 'patient_login.html', match: ['patient_login'] },
        { label: 'Doctor', hi: 'डॉक्टर', href: prefix + 'doctor_login.html', match: ['doctor_login'] },
        { label: 'AI Analyzer', hi: 'AI विश्लेषक', href: prefix + 'report_analyzer.html', match: ['report_analyzer'] },
        { label: 'Medical Store', hi: 'मेडिकल स्टोर', href: prefix + 'medical_stor.html', match: ['medical_stor'] },
        { label: 'Diagnostics', hi: 'डायग्नोस्टिक्स', href: prefix + 'pathology.html', match: ['pathology'] },
        { label: 'Long-Term', hi: 'दीर्घकालिक', href: prefix + 'long_term_health.html', match: ['long_term_health'] },
        { label: 'Life-Link', hi: 'लाइफ-लिंक', href: prefix + 'organ.html', match: ['organ'] },
        { label: 'Feedback', hi: 'फ़ीडबैक', href: prefix + 'feedback_portal.html', match: ['feedback_portal'] },
        { label: 'System', hi: 'सिस्टम', href: prefix + 'system.html', match: ['system.html'] },
    ];

    function getLang() {
        return localStorage.getItem(LANG_KEY) === 'hi' ? 'hi' : 'en';
    }

    function setLang(lang) {
        const clean = lang === 'hi' ? 'hi' : 'en';
        localStorage.setItem(LANG_KEY, clean);
        renderBar();
        window.dispatchEvent(new CustomEvent('apex:lang-change', { detail: { lang: clean } }));
    }

    function isActive(item) {
        if (item.label === 'Home') {
            return !inPages && (path.endsWith('/') || path.endsWith('/index.html') || path === '');
        }
        return item.match.some(m => path.includes(m));
    }

    const style = document.createElement('style');
    style.textContent = `
        #apex-unified-bar {
            position: relative;
            z-index: 60;
            background: #020617;
            border-bottom: 1px solid rgba(56, 189, 248, 0.22);
            color: #e2e8f0;
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
            font-size: 11.5px;
            width: 100%;
            box-sizing: border-box;
        }
        #apex-unified-bar * { box-sizing: border-box; }
        .apex-ub-inner {
            max-width: 1360px;
            margin: 0 auto;
            padding: 6px 14px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            flex-wrap: nowrap;
        }
        .apex-ub-brand {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-weight: 800;
            color: #38bdf8;
            text-decoration: none;
            white-space: nowrap;
            letter-spacing: 0.4px;
            flex-shrink: 0;
        }
        .apex-ub-brand span.pill {
            font-size: 9.5px;
            padding: 1px 6px;
            border-radius: 999px;
            background: rgba(56, 189, 248, 0.16);
            border: 1px solid rgba(56, 189, 248, 0.35);
            color: #bae6fd;
        }
        .apex-ub-links {
            display: flex;
            align-items: center;
            gap: 4px;
            overflow-x: auto;
            scrollbar-width: none;
            padding-bottom: 1px;
        }
        .apex-ub-links::-webkit-scrollbar { display: none; }
        .apex-ub-link {
            color: #cbd5e1;
            text-decoration: none;
            padding: 4px 8px;
            border-radius: 7px;
            font-weight: 600;
            white-space: nowrap;
            transition: background 0.15s, color 0.15s;
        }
        .apex-ub-link:hover {
            background: rgba(30, 41, 59, 0.9);
            color: #38bdf8;
        }
        .apex-ub-link.active {
            background: rgba(14, 165, 233, 0.22);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.4);
        }
        .apex-ub-right {
            display: flex;
            align-items: center;
            gap: 6px;
            flex-shrink: 0;
        }
        .apex-ub-user {
            display: none;
            padding: 3px 8px;
            border-radius: 999px;
            background: rgba(20, 184, 166, 0.16);
            border: 1px solid rgba(45, 212, 191, 0.35);
            color: #99f6e4;
            font-size: 10.5px;
            font-weight: 700;
            max-width: 150px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        .apex-lang-btn {
            padding: 3px 9px;
            border-radius: 999px;
            border: 1px solid rgba(148, 163, 184, 0.3);
            background: #0f172a;
            color: #f8fafc;
            font-size: 10.5px;
            font-weight: 700;
            cursor: pointer;
            white-space: nowrap;
        }
        .apex-lang-btn:hover { border-color: #38bdf8; color: #7dd3fc; }
    `;
    document.head.appendChild(style);

    const bar = document.createElement('div');
    bar.id = 'apex-unified-bar';

    function renderBar() {
        const lang = getLang();
        const patientCred = localStorage.getItem(PATIENT_KEY) || '';
        const linksHtml = LINKS.map(item =>
            `<a href="${item.href}" class="apex-ub-link${isActive(item) ? ' active' : ''}">${lang === 'hi' ? item.hi : item.label}</a>`
        ).join('');
        bar.innerHTML = `
            <div class="apex-ub-inner">
                <a href="${homeHref}" class="apex-ub-brand">
                    <span>⚕ APEX</span>
                    <span class="pill">SIH26047</span>
                </a>
                <nav class="apex-ub-links" aria-label="APEX modules">${linksHtml}</nav>
                <div class="apex-ub-right">
                    <span class="apex-ub-user" style="${patientCred && patientCred !== 'guest_patient' ? 'display:inline-block;' : ''}" title="${patientCred}">👤 ${patientCred}</span>
                    <button type="button" class="apex-lang-btn" id="apex-lang-toggle" title="Switch language (English / Hindi)">
                        ${lang === 'hi' ? 'EN / हिंदी' : 'EN / हिंदी'} ${lang === 'hi' ? '• HI' : '• EN'}
                    </button>
                </div>
            </div>
        `;
        bar.querySelector('#apex-lang-toggle').addEventListener('click', () => {
            setLang(getLang() === 'hi' ? 'en' : 'hi');
        });
    }

    function mount() {
        if (!document.getElementById('apex-unified-bar')) {
            document.body.insertBefore(bar, document.body.firstChild);
        }
        renderBar();
    }

    window.APEX_GET_LANG = getLang;
    window.APEX_SET_LANG = setLang;
    window.addEventListener('apex:patient-changed', renderBar);

    if (document.body) mount();
    else document.addEventListener('DOMContentLoaded', mount);
})();

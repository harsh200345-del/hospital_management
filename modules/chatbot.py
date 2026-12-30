"""
modules/chatbot.py
Context-aware AI Healthcare Chatbox assistant for APEX Innovation (SIH 2026).
Strict safety rules:
- Educational support & platform navigation ONLY.
- Never diagnoses a disease, prescribes medicines, or recommends dosages/treatment.
- When a report record is active, answers strictly grounded in that report's extracted
  values and report-stated reference ranges.
- Optionally uses Gemini LLM API when GEMINI_API_KEY is configured in .env.
"""

import os
import json
import urllib.request
from .ai_explanation import TEST_GLOSSARY, _lookup_plain_explanation

SAFETY_DIAGNOSIS_TRIGGERS = (
    'diagnose me', 'what disease do i have', 'do i have cancer', 'do i have diabetes',
    'which medicine should i take', 'what tablet should i take', 'prescribe me',
    'what dose', 'dosage for', 'suggest medicine', 'recommend medicine', 'cure my',
    'what treatment should', 'should i stop taking', 'replace my medication',
)


def _try_gemini_chat(user_text, report_context, page_context, history):
    """Optional Gemini LLM chat strictly constrained to educational, non-diagnostic replies."""
    api_key = os.getenv('GEMINI_API_KEY', '').strip()
    if not api_key:
        return None
    try:
        sys_rules = (
            "You are APEX AI, an integrated healthcare platform assistant for APEX Innovation (SIH 2026). "
            "RULES: Be concise (2-5 sentences), friendly, and plain-language. "
            "Do NOT diagnose diseases, prescribe medicines, suggest dosages, or recommend treatments. "
            "Always note that lab flags alone are not diagnoses and encourage reviewing with a qualified doctor."
        )
        context_block = f"Current page: {page_context or 'home'}."
        if report_context:
            compact_rows = [
                {
                    'test': x.get('test_name'),
                    'value': f"{x.get('value', '')} {x.get('unit', '')}".strip(),
                    'report_ref_range': x.get('ref_range_raw', ''),
                    'status': x.get('status', ''),
                }
                for x in (report_context.get('extracted') or [])[:25]
            ]
            context_block += (
                f"\nActive lab report: {report_context.get('report_code')} "
                f"({report_context.get('original_filename')}). "
                f"Summary: {json.dumps(report_context.get('summary') or {})}. "
                f"Extracted tests: {json.dumps(compact_rows)}."
            )

        convo = []
        for h in (history or [])[-6:]:
            role = 'user' if h.get('role') == 'user' else 'model'
            txt = str(h.get('text') or '').strip()
            if txt:
                convo.append({'role': role, 'parts': [{'text': txt}]})
        convo.append({'role': 'user', 'parts': [{'text': f"{context_block}\n\nUser question: {user_text}"}]})

        url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}'
        payload = {
            'systemInstruction': {'parts': [{'text': sys_rules}]},
            'contents': convo,
            'generationConfig': {'temperature': 0.3, 'maxOutputTokens': 300},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data['candidates'][0]['content']['parts'][0]['text'].strip()
    except Exception:
        return None


def _answer_with_report_context(text, report):
    """Grounded, deterministic answers directly from the active report_analyses record."""
    rows = report.get('extracted') or []
    summary = report.get('summary') or {}
    questions = report.get('questions') or []
    code = report.get('report_code', 'Report')

    # 1. Check if user mentions a specific test in this report
    for r in rows:
        tname = (r.get('test_name') or '').strip()
        if not tname:
            continue
        tlow = tname.lower()
        tokens = [tok for tok in tlow.replace('(', ' ').replace(')', ' ').split() if len(tok) >= 3]
        if tlow in text or any(tok in text for tok in tokens):
            label, what = _lookup_plain_explanation(tname)
            val = f"{r.get('value', '')} {r.get('unit', '')}".strip()
            ref = r.get('ref_range_raw') or 'not stated on report'
            status = r.get('status', 'Unable to determine')
            note = (
                "Remember: a flagged value alone is **not** a diagnosis — please discuss this result with your doctor."
                if status in ('Above range', 'Below range')
                else "Always review your full report with a qualified healthcare professional."
            )
            return (
                f"In **{code}**, your **{tname}** is **{val}** (report reference range: `{ref}`) — Status: **{status}**.\n\n"
                f"**What {label} generally measures:** {what}\n\n{note}",
                {
                    'layer': 'Module 01: Doctor Consultation',
                    'link': '/pages/patient_login.html',
                    'action': 'Book Doctor Review',
                },
            )

    # 2. Questions to ask doctor
    if any(k in text for k in ('question', 'ask doctor', 'ask my doctor', 'discuss', 'prepare')):
        if questions:
            bullets = '\n'.join(f'• {q}' for q in questions[:5])
            return (
                f"Here are practical questions for your doctor based on **{code}**:\n\n{bullets}",
                {
                    'layer': 'Module 01: Patient Portal',
                    'link': '/pages/patient_login.html',
                    'action': 'Consult a Doctor',
                },
            )

    # 3. Flagged / abnormal / high / low tests
    if any(k in text for k in ('flagged', 'abnormal', 'out of range', 'high', 'low', 'above', 'below', 'issue', 'problem', 'warn')):
        flagged = [x for x in rows if x.get('status') in ('Above range', 'Below range')]
        unknown = [x for x in rows if x.get('status') == 'Unable to determine']
        if not flagged and not unknown:
            return (
                f"In **{code}**, none of the {summary.get('total_tests', 0)} extracted tests were flagged above or below their report-stated reference ranges. "
                "It is still a good idea to review the original report with your doctor.",
                None,
            )
        lines = []
        if flagged:
            lines.append("**Out-of-range compared to this report's stated ranges:**")
            for x in flagged[:8]:
                val = f"{x.get('value', '')} {x.get('unit', '')}".strip()
                lines.append(f"• **{x['test_name']}**: {val} (ref: `{x.get('ref_range_raw', '')}`) — *{x['status']}*")
        if unknown:
            lines.append("\n**Could not compare automatically (verify original report):**")
            for x in unknown[:4]:
                lines.append(f"• **{x['test_name']}**: {x.get('value', '')} {x.get('unit', '')}".strip())
        lines.append("\nAn out-of-range flag is **not** by itself a medical diagnosis. Share this report with your doctor for clinical interpretation.")
        return (
            '\n'.join(lines),
            {
                'layer': 'Module 01: Doctor Portal',
                'link': '/pages/doctor_login.html',
                'action': 'View Doctor Review Queue',
            },
        )

    # 4. Summarize active report
    if any(k in text for k in ('summarize', 'summary', 'explain my report', 'overview', 'this report', 'my report', 'result')):
        return (
            f"**Summary of {code}** ({report.get('original_filename')}):\n"
            f"• Total tests extracted: **{summary.get('total_tests', 0)}**\n"
            f"• Within range: **{summary.get('within_range', 0)}**\n"
            f"• Above range: **{summary.get('above_range', 0)}**\n"
            f"• Below range: **{summary.get('below_range', 0)}**\n"
            f"• Unable to determine: **{summary.get('unable_to_determine', 0)}**\n\n"
            "You can ask me about any specific test (e.g., *\"Explain my HbA1c\"*), ask for *\"flagged tests\"*, or ask for *\"questions for my doctor\"*. "
            "*(Educational summary only — not a medical diagnosis.)*",
            None,
        )

    return None, None


def _lookup_glossary_question(text):
    """Answer general 'what is <test>' questions using the curated medical glossary."""
    if any(k in text for k in ('what is', 'what does', 'explain', 'meaning of', 'measure', 'about ')):
        for key in sorted(TEST_GLOSSARY.keys(), key=len, reverse=True):
            if len(key) >= 3 and key in text:
                label, desc = TEST_GLOSSARY[key]
                return (
                    f"**{label}:** {desc}\n\n"
                    "If you have a lab report containing this value, upload it to the **AI Medical Report Analyzer** "
                    "so I can compare it against your report's own reference range.",
                    {
                        'layer': 'Module 02: AI Medical Report Analyzer',
                        'link': '/pages/report_analyzer.html',
                        'action': 'Open AI Report Analyzer',
                    },
                )
    return None, None


def generate_chat_reply(user_text, page_context='', report_context=None, history=None, lang='en'):
    """
    Main chatbox router. Returns dict:
        {'reply': str, 'layer': dict | None, 'source': str}
    Supports English ('en') and Hindi ('hi') UI responses.
    """
    text = user_text.lower().strip()
    is_hi = (lang == 'hi')

    # 1. Safety guardrail for diagnosis/prescription requests
    if any(trigger in text for trigger in SAFETY_DIAGNOSIS_TRIGGERS):
        return {
            'reply': (
                "मैं केवल शैक्षिक स्वास्थ्य सहायक हूँ — **रोग का निदान (diagnosis), दवा लिखना, या खुराक/उपचार की सलाह नहीं दे सकता**।\n\n"
                "कृपया अपने लक्षणों और मूल रिपोर्ट के साथ **रोगी + डॉक्टर पोर्टल** से योग्य डॉक्टर से परामर्श लें।"
                if is_hi else
                "I'm an educational healthcare assistant and **cannot diagnose conditions, prescribe medicines, or recommend dosages/treatments**.\n\n"
                "Please consult a qualified doctor through our **Patient + Doctor Portal** so they can review your symptoms, history, and original lab reports safely."
            ),
            'layer': {
                'layer': 'Module 01: Patient + Doctor Portal',
                'link': '/pages/patient_login.html',
                'action': 'डॉक्टर से परामर्श लें' if is_hi else 'Consult a Doctor',
            },
            'source': 'safety_guardrail',
        }

    # 2. If user is viewing a specific report, answer grounded in THAT report first
    if report_context:
        r_reply, r_layer = _answer_with_report_context(text, report_context)
        if r_reply:
            if is_hi:
                r_reply = "📋 **सक्रिय रिपोर्ट से जानकारी (शैक्षिक सारांश):**\n\n" + r_reply
            return {'reply': r_reply, 'layer': r_layer, 'source': 'report_context'}

    # 3. Optional Gemini LLM enhancement (strictly grounded)
    llm_reply = _try_gemini_chat(user_text, report_context, page_context, history)
    if llm_reply:
        return {'reply': llm_reply, 'layer': None, 'source': 'gemini_llm'}

    # 4. General lab test terminology Q&A
    g_reply, g_layer = _lookup_glossary_question(text)
    if g_reply:
        return {'reply': g_reply, 'layer': g_layer, 'source': 'medical_glossary'}

    # 5. Demo login / help
    if any(k in text for k in ('login', 'password', 'demo', 'credential', 'passcode', 'otp')):
        return {
            'reply': (
                "Here are the **APEX Demo Credentials** for testing:\n"
                "• **Patient OTP Login:** Demo OTP is `1234`\n"
                "• **Doctor Portal:** ID `doc123` / Password `password123`\n"
                "• **System Management:** Passcode `sih2026`"
            ),
            'layer': {
                'layer': 'Module 01: Patient Portal',
                'link': '/pages/patient_login.html',
                'action': 'Open Patient Login',
            },
            'source': 'platform_help',
        }

    # 6. Intent routing across all Integrated Modules (SIH 2026)
    if any(k in text for k in ('insurance', 'e-card', 'ecard', 'cghs', 'ayushman', 'pmjay', 'pm-jay', 'abha', 'echs', 'esic', 'cashless', 'tpa', 'health card', 'bima')):
        return {
            'reply': (
                "आपका **स्वास्थ्य बीमा कार्ड / डिजिटल E-Card पोर्टल** खोल रहे हैं — सरकारी नौकरी (CGHS, ECHS, ESIC, राज्य कर्मचारी, Ayushman PM-JAY) और प्राइवेट हेल्थ इंश्योरेंस दोनों समर्थित हैं।"
                if is_hi else
                "Opening the **Health Insurance Card (Digital E-Card) Portal**. Manage **Government Job** cards (`CGHS`, `ECHS`, `ESIC`, `State Govt`, `Ayushman PM-JAY`) and **Private Insurance** E-Cards, download printable PDFs, and check cashless eligibility at 195+ Indian hospitals."
            ),
            'layer': {
                'layer': 'Health Insurance E-Card Portal',
                'link': '/pages/insurance_cards.html',
                'action': 'बीमा E-Card खोलें' if is_hi else 'Open Health E-Cards',
            },
            'source': 'router',
        }

    if any(k in text for k in ('expense', 'bill', 'billing', 'cost', 'spending', 'invoice', 'payment history', 'total cost', 'kharcha')):
        return {
            'reply': (
                "आपका **रोगी कुल खर्च और बिलिंग पोर्टल** खोल रहे हैं — डॉक्टर परामर्श, दवाइयाँ, लैब टेस्ट, एम्बुलेंस और अस्पताल बिल सब एक जगह।"
                if is_hi else
                "Opening the **Patient Total Expenses & Billing Portal**. It automatically combines Doctor Consultations, Pharmacy Orders, Lab Tests, Ambulance/Transport, and Hospital Bills with a downloadable PDF statement."
            ),
            'layer': {
                'layer': 'Patient Total Expenses Portal',
                'link': '/pages/patient_expenses.html',
                'action': 'कुल खर्च देखें' if is_hi else 'Open Patient Expenses',
            },
            'source': 'router',
        }

    if any(k in text for k in ('ambulance', '108', '102', 'private vehicle', 'ride', 'transport', 'emergency vehicle')):
        return {
            'reply': (
                "अस्पताल एम्बुलेंस उपलब्धता जाँचने के लिए **Ambulance & Private Vehicles** पोर्टल खोल रहे हैं — यदि एम्बुलेंस उपलब्ध नहीं है तो निजी आपातकालीन वाहन तुरंत दिखाए जाते हैं।"
                if is_hi else
                "Opening the **Ambulance & Private Vehicle Fallback** portal. Check live ambulance availability across 20 UP cities — and if none are available, verified private emergency vehicles are shown automatically."
            ),
            'layer': {
                'layer': 'Emergency Transport & Fallback',
                'link': '/pages/ambulance.html',
                'action': 'एम्बुलेंस देखें' if is_hi else 'Check Ambulance Availability',
            },
            'source': 'router',
        }

    if any(k in text for k in ('map', 'up hospital', 'uttar pradesh', 'nearby hospital', '100 hospital', 'location', 'hospital list')):
        return {
            'reply': (
                "उत्तर प्रदेश के **120+ अस्पतालों का इंटरैक्टिव मानचित्र** खोल रहे हैं (लखनऊ, कानपुर, वाराणसी, प्रयागराज, नोएडा, आगरा आदि)।"
                if is_hi else
                "Opening the **Interactive UP 100+ Hospital Map** showing **120+ hospitals across 20 Uttar Pradesh cities** with emergency beds, ICU counts, ambulance links, and directions."
            ),
            'layer': {
                'layer': 'UP Hospital Network Map',
                'link': '/pages/hospital_map.html',
                'action': 'UP मैप खोलें' if is_hi else 'Open UP Hospital Map',
            },
            'source': 'router',
        }

    if any(k in text for k in ('which hospital', 'find doctor', 'doctor for', 'specialist for', 'heart attack', 'dengue', 'asthma', 'kidney stone', 'fracture', 'migraine', 'cataract', 'disease')):
        return {
            'reply': (
                "रोग के अनुसार **सही डॉक्टर और अस्पताल खोजें** — 120+ UP अस्पतालों में OPD समय, शुल्क और उपलब्धता के साथ।"
                if is_hi else
                "Opening **Disease → Doctor → Hospital Finder**. Search any disease or symptom to see which specialist is available and in which **UP hospital**, with OPD room, timing, fee, and beds."
            ),
            'layer': {
                'layer': 'Disease → Doctor → Hospital Finder',
                'link': '/pages/doctor_finder.html',
                'action': 'डॉक्टर खोजें' if is_hi else 'Find Doctor & Hospital',
            },
            'source': 'router',
        }

    if any(k in text for k in ('report analyzer', 'analyze report', 'medical report', 'lab report', 'ocr', 'reference range', 'pdf report', 'explain report', 'upload report', 'analyzer')):
        return {
            'reply': (
                "Opening **Module 02: AI Medical Report Analyzer**. Upload a PDF, JPG, or PNG lab report "
                "to extract values, compare them against the report's own reference ranges, read plain-language explanations, "
                "prepare doctor questions, and share with your doctor.\n\n*(Educational support only — not medical diagnosis.)*"
            ),
            'layer': {
                'layer': 'Module 02: AI Medical Report Analyzer',
                'link': '/pages/report_analyzer.html',
                'action': 'Open AI Report Analyzer',
            },
            'source': 'router',
        }

    if any(k in text for k in ('blood test', 'lab', 'pathology', 'cbc', 'lipid', 'thyroid', 'sample', 'collection', 'diagnostic')):
        return {
            'reply': (
                "Accessing **Module 04: Diagnostics & Path Lab**. Choose lab tests like CBC, Lipid Profile, Thyroid, or Diabetes Panels, "
                "schedule home sample collection, receive digital lab PDFs, and with your consent send them straight to the AI Report Analyzer."
            ),
            'layer': {
                'layer': 'Module 04: Diagnostics & Path Lab',
                'link': '/pages/pathology.html',
                'action': 'Book Lab Test',
            },
            'source': 'router',
        }

    if any(k in text for k in ('doctor', 'appointment', 'consult', 'fever', 'cough', 'specialist', 'physician', 'cardiologist', 'review')):
        return {
            'reply': (
                "Checking **Module 01: Patient + Doctor Portal**. Verified specialists including **Dr. Robert Smith** (Cardiology) "
                "and **Dr. Verma** (General Medicine) are available for appointment requests, report review, and digital prescriptions."
            ),
            'layer': {
                'layer': 'Module 01: Patient + Doctor Portal',
                'link': '/pages/patient_login.html',
                'action': 'Consult Doctor',
            },
            'source': 'router',
        }

    if any(k in text for k in ('medicine', 'tablet', 'pill', 'pharmacy', 'store', 'refill', 'prescription', 'syrup')):
        return {
            'reply': (
                "Connected to **Module 03: Medical Store**. Browse OTC items and prescription medicines "
                "(subject to applicable prescription/pharmacy checks) with online or cash payment options."
            ),
            'layer': {
                'layer': 'Module 03: Medical Store',
                'link': '/pages/medical_stor.html',
                'action': 'Order Medicines',
            },
            'source': 'router',
        }

    if any(k in text for k in ('emergency', 'sos', 'blood donor', 'organ', 'urgent', 'trauma', 'accident')):
        return {
            'reply': (
                "Activating **Module 06: Life-Link Direct**. Coordinate urgent blood requirements, find verified donors, "
                "register organ pledges, or broadcast emergency SOS alerts through authorized hospital networks."
            ),
            'layer': {
                'layer': 'Module 06: Life-Link Direct',
                'link': '/pages/organ.html',
                'action': 'Open Life-Link Direct',
            },
            'source': 'router',
        }

    if any(k in text for k in ('chronic', 'mental', 'counseling', 'diet', 'diabetes care', 'prevention', 'long term', 'reminder', 'wellness', 'history', 'sleep', 'mood')):
        return {
            'reply': (
                "Opening **Module 05: Long-Term Health Management**. Manage follow-up & medication reminders, "
                "log daily sleep/hydration/mood check-ins, and review your consent-approved lab report history."
            ),
            'layer': {
                'layer': 'Module 05: Long-Term Health Management',
                'link': '/pages/long_term_health.html',
                'action': 'Open Long-Term Health',
            },
            'source': 'router',
        }

    if any(k in text for k in ('feedback', 'rating', 'review portal')):
        return {
            'reply': "You can rate any APEX module and share suggestions in the **MediFeedback Hub**.",
            'layer': {
                'layer': 'MediFeedback Hub',
                'link': '/pages/feedback_portal.html',
                'action': 'Open Feedback Hub',
            },
            'source': 'router',
        }

    if any(k in text for k in ('hello', 'hi', 'hey', 'greetings', 'namaste', 'help', 'नमस्ते')):
        return {
            'reply': (
                "नमस्ते! मैं **APEX AI** हूँ — सभी 6 एकीकृत स्वास्थ्य मॉड्यूल में आपकी मदद के लिए।\n\n"
                "आप मुझसे पूछ सकते हैं:\n"
                "• लैब रिपोर्ट का सारांश या *HbA1c* / *TSH* का सरल अर्थ\n"
                "• PDF/इमेज रिपोर्ट का विश्लेषण\n"
                "• डॉक्टर अपॉइंटमेंट या ब्लड टेस्ट बुकिंग\n"
                "• दवाइयाँ, रिमाइंडर या इमरजेंसी SOS"
                if is_hi else
                "Hello! I'm **APEX AI**, your assistant across all 6 integrated healthcare modules.\n\n"
                "Ask me to:\n"
                "• Explain a lab test (*\"What is HbA1c?\"*) or summarize an open report\n"
                "• Analyze a PDF/image report\n"
                "• Book a doctor or lab test\n"
                "• Find medicines, reminders, or emergency SOS\n"
                "• Share demo login credentials"
            ),
            'layer': None,
            'source': 'greeting',
        }

    return {
        'reply': (
            f"मैंने आपका संदेश नोट किया: \"{user_text}\"। आप मुझसे **लैब रिपोर्ट विश्लेषण**, सामान्य टेस्ट का अर्थ (*hemoglobin*, *TSH*, *LDL*), "
            "**डॉक्टर अपॉइंटमेंट**, **ब्लड टेस्ट**, **रिमाइंडर**, या **Life-Link SOS** के बारे में पूछ सकते हैं।"
            if is_hi else
            f"I noted: \"{user_text}\". I can help you **analyze a lab report**, explain medical terms (like *hemoglobin*, *TSH*, *LDL*), "
            "**book a doctor or blood test**, manage **follow-up reminders**, order **medicines**, or open **Life-Link Direct SOS**."
        ),
        'layer': None,
        'source': 'fallback',
    }

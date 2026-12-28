"""
modules/ai_explanation.py
Educational, plain-language explanation engine for laboratory test parameters.
Strict safety guardrails (SIH 2026 concept document):
- Explains what a test generally measures in plain, neutral language.
- Explicitly states that an out-of-range flag is NOT by itself a diagnosis.
- Generates practical questions the patient can discuss with their doctor.
- Never diagnoses a disease, prescribes medicines, or recommends treatment.
- Optionally uses an external LLM API (if OPENAI_API_KEY or GEMINI_API_KEY is set)
  with strict grounding; otherwise uses the curated medical glossary cleanly.
"""

import os
import json
import urllib.request

# Curated educational glossary (plain-language descriptions only — zero diagnoses/treatments)
TEST_GLOSSARY = {
    'hemoglobin': (
        'Hemoglobin (Hb)',
        'Measures the iron-containing protein in red blood cells that carries oxygen from your lungs to the rest of your body.'
    ),
    'hb': (
        'Hemoglobin (Hb)',
        'Measures the iron-containing protein in red blood cells that carries oxygen throughout your body.'
    ),
    'rbc': (
        'Red Blood Cell Count (RBC)',
        'Counts the number of red blood cells in a sample of blood. These cells transport oxygen using hemoglobin.'
    ),
    'wbc': (
        'White Blood Cell Count (WBC / TLC)',
        'Measures immune cells in your blood that help your body respond to infections and inflammation.'
    ),
    'tlc': (
        'Total Leukocyte Count (TLC / WBC)',
        'Counts total white blood cells, which are part of your body’s immune defense system.'
    ),
    'platelet': (
        'Platelet Count',
        'Measures tiny blood cells that help blood clot properly to stop bleeding after an injury.'
    ),
    'hematocrit': (
        'Hematocrit (PCV)',
        'Shows the percentage of your total blood volume made up of red blood cells.'
    ),
    'pcv': (
        'Packed Cell Volume (Hematocrit)',
        'Shows the proportion of blood volume occupied by red blood cells.'
    ),
    'mcv': (
        'Mean Corpuscular Volume (MCV)',
        'Measures the average size of your red blood cells.'
    ),
    'mch': (
        'Mean Corpuscular Hemoglobin (MCH)',
        'Reflects the average amount of hemoglobin inside a single red blood cell.'
    ),
    'mchc': (
        'Mean Corpuscular Hemoglobin Concentration (MCHC)',
        'Indicates the average concentration of hemoglobin within a given volume of red blood cells.'
    ),
    'esr': (
        'Erythrocyte Sedimentation Rate (ESR)',
        'Measures how quickly red blood cells settle in a tube, which is a general marker clinicians use when checking for inflammation.'
    ),
    'fasting blood sugar': (
        'Fasting Blood Glucose',
        'Measures blood sugar (glucose) after an overnight fast, reflecting how your body regulates baseline glucose levels.'
    ),
    'fasting glucose': (
        'Fasting Blood Glucose',
        'Measures blood sugar levels after fasting, typically for 8 to 12 hours.'
    ),
    'glucose': (
        'Blood Glucose',
        'Measures the amount of sugar (glucose) present in your blood sample at the time of collection.'
    ),
    'post prandial': (
        'Post-Prandial Blood Glucose (PPBS)',
        'Measures blood sugar level roughly 2 hours after a meal to show how your body handles glucose intake.'
    ),
    'hba1c': (
        'HbA1c (Glycated Hemoglobin)',
        'Reflects your average blood sugar level over approximately the previous 2 to 3 months.'
    ),
    'total cholesterol': (
        'Total Cholesterol',
        'Measures the combined amount of LDL, HDL, and a portion of triglycerides circulating in your blood.'
    ),
    'hdl': (
        'HDL Cholesterol',
        'Measures high-density lipoprotein, often called "good" cholesterol because it helps move excess cholesterol back to the liver.'
    ),
    'ldl': (
        'LDL Cholesterol',
        'Measures low-density lipoprotein, a particle that transports cholesterol in the bloodstream.'
    ),
    'triglyceride': (
        'Triglycerides',
        'Measures a type of fat (lipid) in your blood that your body uses for energy storage. Levels are sensitive to recent meals.'
    ),
    'vldl': (
        'VLDL Cholesterol',
        'Measures very-low-density lipoprotein, which primarily carries triglycerides through the bloodstream.'
    ),
    'tsh': (
        'Thyroid-Stimulating Hormone (TSH)',
        'Measures a hormone produced by the pituitary gland that signals the thyroid gland how much thyroid hormone to release.'
    ),
    't3': (
        'Triiodothyronine (T3)',
        'Measures one of the active hormones produced by the thyroid gland that helps regulate metabolism.'
    ),
    't4': (
        'Thyroxine (T4)',
        'Measures the primary hormone released by the thyroid gland, involved in metabolism and energy balance.'
    ),
    'creatinine': (
        'Serum Creatinine',
        'Measures a natural waste product from muscle activity that healthy kidneys filter out of the blood.'
    ),
    'urea': (
        'Blood Urea / BUN',
        'Measures urea nitrogen, a waste product formed when your body breaks down protein and cleared by the kidneys.'
    ),
    'bun': (
        'Blood Urea Nitrogen (BUN)',
        'Measures nitrogen in your blood coming from urea, commonly reviewed alongside creatinine to evaluate kidney filtration.'
    ),
    'uric acid': (
        'Uric Acid',
        'Measures a waste product formed when your body breaks down purines found in certain foods and body tissues.'
    ),
    'egfr': (
        'Estimated Glomerular Filtration Rate (eGFR)',
        'An estimate of how efficiently your kidneys are filtering waste from the blood.'
    ),
    'bilirubin': (
        'Bilirubin',
        'Measures a yellowish substance formed during the normal breakdown of red blood cells and processed by the liver.'
    ),
    'sgot': (
        'AST (SGOT)',
        'Measures an enzyme found in the liver, heart, and muscles. Clinicians review it alongside other liver panel markers.'
    ),
    'ast': (
        'AST (SGOT)',
        'Measures an enzyme found in the liver and other tissues; often interpreted with ALT and bilirubin.'
    ),
    'sgpt': (
        'ALT (SGPT)',
        'Measures an enzyme found mainly in liver cells, commonly included in liver function panels.'
    ),
    'alt': (
        'ALT (SGPT)',
        'Measures an enzyme primarily present in the liver to help clinicians check liver cell health.'
    ),
    'alkaline phosphatase': (
        'Alkaline Phosphatase (ALP)',
        'Measures an enzyme found in the liver, bile ducts, and bones.'
    ),
    'alp': (
        'Alkaline Phosphatase (ALP)',
        'Measures an enzyme associated with liver, bile ducts, and bone tissue.'
    ),
    'albumin': (
        'Serum Albumin',
        'Measures a major protein made by the liver that helps keep fluid in your bloodstream and carries hormones and nutrients.'
    ),
    'total protein': (
        'Total Protein',
        'Measures the combined amount of albumin and globulin proteins in your blood.'
    ),
    'sodium': (
        'Sodium (Na+)',
        'Measures an essential electrolyte that helps maintain fluid balance, nerve signaling, and muscle function.'
    ),
    'potassium': (
        'Potassium (K+)',
        'Measures an electrolyte important for normal heart rhythm, nerve signals, and muscle contractions.'
    ),
    'calcium': (
        'Calcium',
        'Measures calcium circulating in your blood, which supports bones, nerves, and muscle activity.'
    ),
    'vitamin d': (
        'Vitamin D (25-OH)',
        'Measures the main storage form of vitamin D, which helps your body absorb calcium and maintain bone health.'
    ),
    'vitamin b12': (
        'Vitamin B12',
        'Measures a vitamin important for red blood cell formation and healthy nerve function.'
    ),
    'ferritin': (
        'Serum Ferritin',
        'Measures the protein that stores iron inside your body’s cells.'
    ),
    'iron': (
        'Serum Iron',
        'Measures the amount of iron currently circulating in your bloodstream.'
    ),
    'urine protein': (
        'Urine Protein',
        'Checks whether measurable protein is present in a urine sample.'
    ),
    'urine sugar': (
        'Urine Glucose (Sugar)',
        'Checks whether glucose is present in the urine sample.'
    ),
    'crp': (
        'C-Reactive Protein (CRP)',
        'Measures a protein produced by the liver that can rise in response to general inflammation.'
    ),
    'neutrophil': (
        'Neutrophils',
        'A type of white blood cell that responds early to many types of bacterial challenges and tissue stress.'
    ),
    'lymphocyte': (
        'Lymphocytes',
        'A type of white blood cell involved in adaptive immunity, including antibody production.'
    ),
}

DISCLAIMER_TEXT = (
    'Educational Support Only: This AI-assisted summary translates report terminology into plain language '
    'and compares values strictly against the reference ranges printed on the uploaded report. '
    'An out-of-range flag is NOT by itself a medical diagnosis. Always review the original report '
    'and your full medical history with a qualified healthcare professional.'
)


def _lookup_plain_explanation(test_name):
    low = (test_name or '').lower().strip()
    # Match longest key first for specificity (e.g. "fasting blood sugar" before "sugar")
    for key in sorted(TEST_GLOSSARY.keys(), key=len, reverse=True):
        if key in low:
            return TEST_GLOSSARY[key]
    return (
        test_name,
        f'This laboratory parameter ({test_name}) is part of your report. '
        'Because specific clinical context matters, ask your doctor what this test measures for you.'
    )


def _build_grounded_note(item):
    status = item.get('status', 'Unable to determine')
    ref = item.get('ref_range_raw') or 'not stated on report'
    val = f"{item.get('value', '')} {item.get('unit', '')}".strip()

    if status == 'Within range':
        return f'Your extracted result ({val}) is within the report’s stated reference range ({ref}).'
    if status == 'Above range':
        return (
            f'Your extracted result ({val}) is above the report’s stated reference range ({ref}). '
            'An above-range flag by itself is not a diagnosis — many temporary factors (such as hydration, fasting, or timing) '
            'can influence lab numbers, so please review this with your doctor.'
        )
    if status == 'Below range':
        return (
            f'Your extracted result ({val}) is below the report’s stated reference range ({ref}). '
            'A below-range flag by itself is not a diagnosis — your doctor can interpret this in the context of your symptoms and history.'
        )
    return (
        f'Your extracted result ({val}) could not be automatically compared against a reference range ({ref}). '
        'Please double-check the original report or verify the range with your clinician.'
    )


def _generate_questions_for_doctor(analyzed_items):
    questions = []
    out_of_range = [i for i in analyzed_items if i.get('status') in ('Above range', 'Below range')]
    uncertain = [i for i in analyzed_items if i.get('status') == 'Unable to determine' or i.get('needs_review')]

    if out_of_range:
        names = ', '.join(i['test_name'] for i in out_of_range[:4])
        questions.append(
            f'Could you help me understand what my out-of-range result(s) for {names} mean in the context of my overall health?'
        )
        questions.append(
            'Could factors such as fasting, hydration, recent illness, or current medications have affected these readings?'
        )
        questions.append(
            'Should any of these tests be repeated after some time, or would you recommend additional follow-up testing?'
        )

    if uncertain:
        names = ', '.join(i['test_name'] for i in uncertain[:3])
        questions.append(
            f'The analyzer could not automatically verify or compare {names}. Can you review those values directly on the original report?'
        )

    if not out_of_range and analyzed_items:
        questions.append(
            'Most extracted values fall within the report-stated reference ranges. Are there any trends compared with my past reports I should keep an eye on?'
        )

    questions.append(
        'Based on my symptoms and this report, when should I schedule my next routine check-up?'
    )
    return questions[:6]


def _try_gemini_enhancement(analyzed_items):
    """Optional Gemini LLM enhancement strictly grounded in extracted values."""
    api_key = os.getenv('GEMINI_API_KEY', '').strip()
    if not api_key or not analyzed_items:
        return None
    try:
        compact = [
            {
                'test': i['test_name'],
                'value': f"{i.get('value', '')} {i.get('unit', '')}".strip(),
                'report_reference_range': i.get('ref_range_raw', ''),
                'status': i.get('status', ''),
            }
            for i in analyzed_items[:25]
        ]
        prompt = (
            "You are a neutral medical report educational assistant. "
            "Given ONLY these extracted lab values and their report-stated reference ranges, write a brief "
            "3-sentence plain-language overview and 3 neutral questions the patient can ask their doctor. "
            "CRITICAL RULES: Do NOT diagnose any disease, do NOT prescribe medicines, do NOT recommend treatment. "
            "Clearly note that flags are not diagnoses. Return JSON: {\"overview\": \"...\", \"questions\": [\"...\"]}.\n"
            f"Data: {json.dumps(compact)}"
        )
        url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}'
        body = json.dumps({
            'contents': [{'parts': [{'text': prompt}]}],
            'generationConfig': {'temperature': 0.2, 'maxOutputTokens': 450},
        }).encode('utf-8')
        req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
            text = payload['candidates'][0]['content']['parts'][0]['text']
            # Extract JSON block if wrapped in markdown fences
            text = text.strip()
            if '```' in text:
                text = text.split('```')[1]
                if text.lower().startswith('json'):
                    text = text[4:]
            parsed = json.loads(text.strip())
            if isinstance(parsed, dict) and parsed.get('overview'):
                return parsed
    except Exception:
        return None
    return None


def generate_explanations(analyzed_items):
    """
    Generate educational explanations and doctor discussion questions for analyzed items.
    Returns dict:
        {
            'disclaimer': str,
            'overview': str,
            'items': [{'row_id', 'test_name', 'label', 'what_it_measures', 'result_context', 'status'}],
            'questions': [str],
            'source': 'gemini_llm' | 'apex_medical_glossary'
        }
    """
    explanations = []
    for item in analyzed_items:
        label, measures = _lookup_plain_explanation(item.get('test_name', ''))
        explanations.append({
            'row_id': item.get('row_id'),
            'test_name': item.get('test_name', ''),
            'label': label,
            'what_it_measures': measures,
            'result_context': _build_grounded_note(item),
            'status': item.get('status', 'Unable to determine'),
        })

    questions = _generate_questions_for_doctor(analyzed_items)
    total = len(analyzed_items)
    within = sum(1 for x in analyzed_items if x.get('status') == 'Within range')
    flagged = sum(1 for x in analyzed_items if x.get('status') in ('Above range', 'Below range'))
    unknown = sum(1 for x in analyzed_items if x.get('status') == 'Unable to determine')

    if total == 0:
        overview = (
            'No structured lab test rows were automatically detected from this document. '
            'You can review the raw extracted text or add/verify test entries manually to compare them against the reference ranges printed on your report.'
        )
    else:
        overview = (
            f'Extracted {total} test parameter(s) from the report: {within} within the stated reference range, '
            f'{flagged} flagged above or below the stated range, and {unknown} unable to determine automatically. '
            'This summary is educational support only and is meant to help you prepare for a conversation with your doctor.'
        )

    source = 'apex_medical_glossary'
    llm_result = _try_gemini_enhancement(analyzed_items)
    if llm_result:
        overview = llm_result.get('overview', overview)
        llm_questions = llm_result.get('questions')
        if isinstance(llm_questions, list) and llm_questions:
            questions = [str(q) for q in llm_questions[:6]]
        source = 'gemini_llm'

    return {
        'disclaimer': DISCLAIMER_TEXT,
        'overview': overview,
        'items': explanations,
        'questions': questions,
        'source': source,
    }

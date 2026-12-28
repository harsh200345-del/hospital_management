"""
modules/pdf_summary.py
Generates a downloadable PDF analysis summary clearly marked as
AI-generated educational information (not a medical diagnosis).
Uses PyMuPDF (pre-installed) or ReportLab if available.
"""

import io
import textwrap

try:
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    pymupdf = None
    HAS_PYMUPDF = False


STATUS_COLORS = {
    'Within range': (0.06, 0.52, 0.35),
    'Above range': (0.80, 0.18, 0.18),
    'Below range': (0.80, 0.45, 0.05),
    'Unable to determine': (0.38, 0.42, 0.50),
}


def generate_summary_pdf_bytes(record):
    """
    Build a polished, multi-page-capable PDF summary from a report_analyses DB record dict.
    Returns bytes of the generated PDF.
    """
    if not HAS_PYMUPDF:
        raise RuntimeError('PyMuPDF is required to generate PDF summaries.')

    doc = pymupdf.open()
    page_w, page_h = 595, 842  # A4
    margin = 40
    y = 40

    def new_page():
        p = doc.new_page(width=page_w, height=page_h)
        # Subtle footer watermark on every page
        p.draw_line((margin, page_h - 38), (page_w - margin, page_h - 38), color=(0.82, 0.86, 0.90), width=0.6)
        p.insert_text(
            (margin, page_h - 24),
            'AI-Generated Educational Summary • Not a Medical Diagnosis • APEX Innovation (SIH 2026)',
            fontsize=7.5,
            color=(0.45, 0.50, 0.58),
        )
        p.insert_text(
            (page_w - margin - 38, page_h - 24),
            f'Page {len(doc)}',
            fontsize=7.5,
            color=(0.45, 0.50, 0.58),
        )
        return p

    page = new_page()

    # Header banner
    page.draw_rect(pymupdf.Rect(0, 0, page_w, 86), fill=(0.06, 0.14, 0.28), color=None)
    page.insert_text((margin, 32), 'APEX INNOVATION  |  AI MEDICAL REPORT ANALYZER', fontsize=9, color=(0.35, 0.78, 0.98))
    page.insert_text((margin, 55), 'AI-Generated Educational Report Summary', fontsize=17, color=(1, 1, 1))
    page.insert_text((margin, 72), f'Report Code: {record.get("report_code", "N/A")}   •   Generated: {record.get("created_at", "")}', fontsize=8.5, color=(0.82, 0.88, 0.95))

    y = 104

    # Prominent educational disclaimer box
    page.draw_rect(pymupdf.Rect(margin, y, page_w - margin, y + 48), fill=(1.0, 0.96, 0.88), color=(0.90, 0.65, 0.20), width=1)
    page.insert_text((margin + 10, y + 15), 'IMPORTANT: EDUCATIONAL SUPPORT ONLY — NOT A MEDICAL DIAGNOSIS', fontsize=8.5, color=(0.60, 0.34, 0.02))
    disclaimer_lines = textwrap.wrap(
        'Values are compared strictly against the reference ranges printed on the original report. '
        'An out-of-range flag is NOT by itself a diagnosis. Always discuss the original report with a qualified doctor.',
        width=96,
    )
    for idx, dl in enumerate(disclaimer_lines[:2]):
        page.insert_text((margin + 10, y + 29 + idx * 11), dl, fontsize=7.5, color=(0.38, 0.26, 0.08))

    y += 64

    # Patient & file metadata
    meta_rows = [
        ('Patient Name', record.get('patient_name') or 'Patient'),
        ('Source File', record.get('original_filename') or 'Uploaded Report'),
        ('Source Module', (record.get('source_module') or 'upload').title()),
        ('Extraction Method', record.get('extraction_method') or 'PyMuPDF'),
        ('Shared with Doctor', f"Yes — {record.get('doctor_name')}" if record.get('shared_with_doctor') else 'Not shared yet'),
    ]
    page.draw_rect(pymupdf.Rect(margin, y, page_w - margin, y + 66), fill=(0.95, 0.97, 0.99), color=(0.82, 0.87, 0.92), width=0.6)
    col_x = [margin + 10, margin + 275]
    for i, (k, v) in enumerate(meta_rows):
        cx = col_x[i % 2]
        cy = y + 16 + (i // 2) * 19
        page.insert_text((cx, cy), f'{k}: ', fontsize=8, color=(0.35, 0.42, 0.52))
        page.insert_text((cx + 88, cy), str(v)[:34], fontsize=8, color=(0.08, 0.14, 0.22))
    y += 80

    # Summary KPI strip
    summary = record.get('summary') or {}
    kpis = [
        ('Total Tests', summary.get('total_tests', 0), (0.06, 0.35, 0.65)),
        ('Within Range', summary.get('within_range', 0), (0.06, 0.52, 0.35)),
        ('Above Range', summary.get('above_range', 0), (0.80, 0.18, 0.18)),
        ('Below Range', summary.get('below_range', 0), (0.80, 0.45, 0.05)),
        ('Unable to Det.', summary.get('unable_to_determine', 0), (0.38, 0.42, 0.50)),
    ]
    box_w = (page_w - 2 * margin - 32) / 5
    for idx, (label, val, col) in enumerate(kpis):
        bx = margin + idx * (box_w + 8)
        page.draw_rect(pymupdf.Rect(bx, y, bx + box_w, y + 40), fill=(0.98, 0.99, 1.0), color=col, width=0.9)
        page.insert_text((bx + 10, y + 19), str(val), fontsize=14, color=col)
        page.insert_text((bx + 10, y + 33), label, fontsize=7, color=(0.32, 0.38, 0.46))
    y += 56

    # Overview paragraph
    explanations = record.get('explanations') or {}
    overview = explanations.get('overview') or ''
    if overview:
        page.insert_text((margin, y), 'Overview', fontsize=11, color=(0.06, 0.14, 0.28))
        y += 14
        for line in textwrap.wrap(overview, width=96):
            if y > page_h - 80:
                page = new_page()
                y = 50
            page.insert_text((margin, y), line, fontsize=8.5, color=(0.20, 0.26, 0.34))
            y += 12
        y += 10

    # Structured Results Table
    page.insert_text((margin, y), 'Extracted Test Results vs. Report Reference Ranges', fontsize=11, color=(0.06, 0.14, 0.28))
    y += 14

    def draw_table_header(p, ty):
        p.draw_rect(pymupdf.Rect(margin, ty, page_w - margin, ty + 20), fill=(0.08, 0.18, 0.34), color=None)
        p.insert_text((margin + 6, ty + 13), 'Test Name', fontsize=8, color=(1, 1, 1))
        p.insert_text((margin + 185, ty + 13), 'Result', fontsize=8, color=(1, 1, 1))
        p.insert_text((margin + 275, ty + 13), 'Report Ref. Range', fontsize=8, color=(1, 1, 1))
        p.insert_text((margin + 395, ty + 13), 'Status', fontsize=8, color=(1, 1, 1))
        p.insert_text((margin + 485, ty + 13), 'Pg', fontsize=8, color=(1, 1, 1))
        return ty + 20

    y = draw_table_header(page, y)

    extracted = record.get('extracted') or []
    exp_map = {e.get('row_id'): e for e in (explanations.get('items') or [])}

    for idx, item in enumerate(extracted):
        exp = exp_map.get(item.get('row_id'), {})
        expl_text = exp.get('what_it_measures', '')
        wrapped_expl = textwrap.wrap(expl_text, width=92)[:2]
        row_h = 20 + (len(wrapped_expl) * 10 + 4 if wrapped_expl else 0)

        if y + row_h > page_h - 60:
            page = new_page()
            y = 50
            y = draw_table_header(page, y)

        bg = (0.97, 0.98, 1.0) if idx % 2 == 0 else (1, 1, 1)
        page.draw_rect(pymupdf.Rect(margin, y, page_w - margin, y + row_h), fill=bg, color=(0.86, 0.90, 0.94), width=0.4)

        status = item.get('status', 'Unable to determine')
        scol = STATUS_COLORS.get(status, (0.35, 0.40, 0.48))

        val_str = f"{item.get('value', '')} {item.get('unit', '')}".strip()
        ref_str = item.get('ref_range_raw') or 'Not stated'

        page.insert_text((margin + 6, y + 13), str(item.get('test_name', ''))[:32], fontsize=8, color=(0.08, 0.14, 0.22))
        page.insert_text((margin + 185, y + 13), val_str[:16], fontsize=8, color=(0.08, 0.14, 0.22))
        page.insert_text((margin + 275, y + 13), ref_str[:22], fontsize=8, color=(0.25, 0.32, 0.40))
        page.insert_text((margin + 395, y + 13), status, fontsize=7.6, color=scol)
        page.insert_text((margin + 485, y + 13), str(item.get('page', 1)), fontsize=7.6, color=(0.35, 0.42, 0.50))

        for ei, eline in enumerate(wrapped_expl):
            page.insert_text((margin + 10, y + 25 + ei * 10), eline, fontsize=6.9, color=(0.38, 0.45, 0.54))

        y += row_h

    if not extracted:
        page.insert_text((margin + 10, y + 16), 'No structured test rows detected. Please refer to the original uploaded report.', fontsize=8, color=(0.45, 0.50, 0.58))
        y += 28

    y += 16

    # Questions for Doctor
    questions = record.get('questions') or explanations.get('questions') or []
    if questions:
        if y > page_h - 120:
            page = new_page()
            y = 50
        page.insert_text((margin, y), 'Questions You Can Discuss With Your Doctor', fontsize=11, color=(0.06, 0.14, 0.28))
        y += 16
        for qi, q in enumerate(questions, start=1):
            for li, line in enumerate(textwrap.wrap(f'{qi}. {q}', width=94)):
                if y > page_h - 60:
                    page = new_page()
                    y = 50
                page.insert_text((margin + (0 if li == 0 else 12), y), line, fontsize=8.5, color=(0.18, 0.25, 0.34))
                y += 12
            y += 3

    # Doctor review notes if present
    doctor_notes = (record.get('doctor_notes') or '').strip()
    if doctor_notes:
        if y > page_h - 100:
            page = new_page()
            y = 50
        y += 10
        page.draw_rect(pymupdf.Rect(margin, y, page_w - margin, y + 54), fill=(0.93, 0.99, 0.96), color=(0.10, 0.60, 0.40), width=0.8)
        page.insert_text((margin + 10, y + 15), f'Clinician Review Notes ({record.get("doctor_name") or "Doctor"})', fontsize=8.5, color=(0.05, 0.40, 0.26))
        for idx, line in enumerate(textwrap.wrap(doctor_notes, width=94)[:3]):
            page.insert_text((margin + 10, y + 29 + idx * 11), line, fontsize=8, color=(0.10, 0.25, 0.20))

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes

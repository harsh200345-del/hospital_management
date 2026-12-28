"""
modules/sample_reports.py
Generates real, readable sample pathology lab report PDFs using PyMuPDF
so users and SIH judges can test the full extraction -> structuring ->
reference-range comparison -> plain-language explanation -> doctor review workflow.
All sample data is clearly labeled FICTIONAL / DEMO DATA.
"""

import os
import datetime
import pymupdf

SAMPLE_PROFILES = {
    'cbc_metabolic': {
        'title': 'Complete Blood Count (CBC) & Glucose Panel',
        'subtitle': 'Sample Lab Report — Fictional Demo Data',
        'patient_name': 'Aarav Sharma (Demo)',
        'age_sex': '34 Y / Male',
        'rows': [
            ('Hemoglobin', '13.5', 'g/dL', '12.0 - 16.0', ''),
            ('RBC Count', '4.2', 'million/cumm', '4.5 - 5.5', 'LOW'),
            ('WBC Count', '7800', 'cells/cumm', '4000 - 11000', ''),
            ('Platelet Count', '2.4', 'lakhs/cumm', '1.5 - 4.5', ''),
            ('Hematocrit (PCV)', '41.2', '%', '38.0 - 50.0', ''),
            ('Fasting Blood Sugar', '150', 'mg/dL', '70 - 100', 'HIGH'),
            ('HbA1c', '6.8', '%', '< 5.7', 'HIGH'),
            ('Urine Protein', 'Negative', '', 'Negative', ''),
        ],
    },
    'lipid_thyroid': {
        'title': 'Lipid Profile & Thyroid Function Panel',
        'subtitle': 'Sample Lab Report — Fictional Demo Data',
        'patient_name': 'Pooja Patel (Demo)',
        'age_sex': '29 Y / Female',
        'rows': [
            ('Total Cholesterol', '228', 'mg/dL', '< 200', 'HIGH'),
            ('HDL Cholesterol', '46', 'mg/dL', '> 40', ''),
            ('LDL Cholesterol', '148', 'mg/dL', '< 100', 'HIGH'),
            ('Triglycerides', '172', 'mg/dL', '< 150', 'HIGH'),
            ('TSH', '5.8', 'mIU/L', '0.4 - 4.5', 'HIGH'),
            ('T3 Total', '1.2', 'ng/mL', '0.8 - 2.0', ''),
            ('T4 Total', '7.9', 'ug/dL', '5.1 - 14.1', ''),
            ('Vitamin D', '19.5', 'ng/mL', '30.0 - 100.0', 'LOW'),
        ],
    },
    'liver_kidney': {
        'title': 'Liver Function (LFT) & Kidney Function (KFT)',
        'subtitle': 'Sample Lab Report — Fictional Demo Data',
        'patient_name': 'Rohan Joshi (Demo)',
        'age_sex': '46 Y / Male',
        'rows': [
            ('Serum Creatinine', '1.1', 'mg/dL', '0.7 - 1.3', ''),
            ('Blood Urea Nitrogen (BUN)', '16', 'mg/dL', '7 - 20', ''),
            ('Uric Acid', '7.8', 'mg/dL', '3.5 - 7.2', 'HIGH'),
            ('Bilirubin Total', '0.8', 'mg/dL', '0.2 - 1.2', ''),
            ('SGPT (ALT)', '54', 'U/L', '7 - 40', 'HIGH'),
            ('SGOT (AST)', '32', 'U/L', '10 - 40', ''),
            ('Serum Albumin', '4.2', 'g/dL', '3.5 - 5.0', ''),
            ('Sodium', '139', 'mEq/L', '135 - 145', ''),
            ('Potassium', '3.3', 'mEq/L', '3.5 - 5.1', 'LOW'),
            ('Special Marker X', '14.2', '', '', ''),  # Intentionally missing ref range to demonstrate "Unable to determine"
        ],
    },
}


def generate_lab_report_pdf(profile_key='cbc_metabolic', patient_name=None, booking_code=None, custom_tests=None, output_path=None):
    """
    Generate a clean digital pathology report PDF.
    If output_path is given, saves to disk and returns output_path.
    Otherwise returns raw PDF bytes.
    """
    profile = SAMPLE_PROFILES.get(profile_key, SAMPLE_PROFILES['cbc_metabolic'])
    p_name = patient_name or profile['patient_name']
    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')

    rows = profile['rows']
    if custom_tests:
        # Build tailored rows from booked test names
        selected = []
        joined = ' '.join(custom_tests).lower()
        if 'cbc' in joined or 'blood count' in joined or 'diabetes' in joined or 'sugar' in joined:
            selected.extend(SAMPLE_PROFILES['cbc_metabolic']['rows'])
        if 'lipid' in joined or 'thyroid' in joined:
            selected.extend(SAMPLE_PROFILES['lipid_thyroid']['rows'])
        if 'liver' in joined or 'lft' in joined or 'kidney' in joined or 'kft' in joined:
            selected.extend(SAMPLE_PROFILES['liver_kidney']['rows'][:7])
        if selected:
            rows = selected[:12]

    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    margin = 42

    # Header
    page.draw_rect(pymupdf.Rect(0, 0, 595, 84), fill=(0.04, 0.22, 0.36), color=None)
    page.insert_text((margin, 32), 'APEX DIAGNOSTICS & PATHOLOGY LAB', fontsize=15, color=(1, 1, 1))
    page.insert_text((margin, 52), profile['title'], fontsize=10, color=(0.55, 0.85, 0.98))
    page.insert_text((margin, 69), f'{profile["subtitle"]}  •  Ref ID: {booking_code or "DEMO-LAB-2026"}', fontsize=8, color=(0.82, 0.90, 0.96))

    # Patient info box
    y = 104
    page.draw_rect(pymupdf.Rect(margin, y, 595 - margin, y + 48), fill=(0.95, 0.97, 0.99), color=(0.78, 0.84, 0.90), width=0.6)
    page.insert_text((margin + 12, y + 18), f'Patient Name: {p_name}', fontsize=9, color=(0.08, 0.14, 0.22))
    page.insert_text((320, y + 18), f'Age / Sex: {profile["age_sex"]}', fontsize=9, color=(0.08, 0.14, 0.22))
    page.insert_text((margin + 12, y + 36), f'Reported On: {now_str}', fontsize=8.5, color=(0.30, 0.36, 0.44))
    page.insert_text((320, y + 36), 'Sample Type: Venous Blood / Urine', fontsize=8.5, color=(0.30, 0.36, 0.44))

    y += 70

    # Table header
    page.draw_rect(pymupdf.Rect(margin, y, 595 - margin, y + 24), fill=(0.08, 0.20, 0.36), color=None)
    page.insert_text((margin + 8, y + 15), 'Test Name', fontsize=9, color=(1, 1, 1))
    page.insert_text((235, y + 15), 'Result', fontsize=9, color=(1, 1, 1))
    page.insert_text((310, y + 15), 'Unit', fontsize=9, color=(1, 1, 1))
    page.insert_text((405, y + 15), 'Reference Range', fontsize=9, color=(1, 1, 1))
    page.insert_text((512, y + 15), 'Flag', fontsize=9, color=(1, 1, 1))
    y += 24

    for idx, (t_name, val, unit, ref, flag) in enumerate(rows):
        bg = (0.97, 0.98, 1.0) if idx % 2 == 0 else (1, 1, 1)
        page.draw_rect(pymupdf.Rect(margin, y, 595 - margin, y + 26), fill=bg, color=(0.86, 0.89, 0.93), width=0.4)
        # Render aligned single-line friendly text positions for clean PyMuPDF extraction
        line_text = f"{t_name:<28} {val:<10} {unit:<14} {ref:<16} {flag}".rstrip()
        page.insert_text((margin + 8, y + 17), t_name, fontsize=9, color=(0.10, 0.14, 0.22))
        page.insert_text((235, y + 17), val, fontsize=9, color=(0.08, 0.12, 0.20))
        if unit:
            page.insert_text((310, y + 17), unit, fontsize=8.5, color=(0.28, 0.34, 0.42))
        if ref:
            page.insert_text((405, y + 17), ref, fontsize=8.5, color=(0.28, 0.34, 0.42))
        if flag:
            fcol = (0.78, 0.15, 0.15) if flag == 'HIGH' else (0.78, 0.42, 0.05)
            page.insert_text((512, y + 17), flag, fontsize=8.5, color=fcol)
        y += 26

    # Footer note
    y += 30
    page.insert_text(
        (margin, y),
        'Note: Values above are fictional sample data generated for SIH 2026 demonstration purposes only.',
        fontsize=8,
        color=(0.45, 0.50, 0.58),
    )
    page.insert_text(
        (margin, y + 14),
        'Actual interpretation depends on the patient’s clinical context and the laboratory’s own reference range.',
        fontsize=8,
        color=(0.45, 0.50, 0.58),
    )

    page.draw_line((margin, 795), (595 - margin, 795), color=(0.82, 0.86, 0.90), width=0.6)
    page.insert_text((margin, 810), 'Apex Diagnostics & Pathology Lab • Digital Lab Report • SIH26047', fontsize=7.5, color=(0.48, 0.52, 0.58))

    pdf_bytes = doc.tobytes()
    doc.close()

    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'wb') as f:
            f.write(pdf_bytes)
        return output_path
    return pdf_bytes

"""
modules/insurance.py
Health Insurance Card / Digital E-Card Portal for ASTHA (SIH 2026 — SIH26047).
Supports BOTH Government / Govt Job schemes AND Private Health Insurance:
- Government: CGHS (Central Govt), Ayushman Bharat PM-JAY / ABHA, ECHS (Defence),
  ESIC (Employee State Insurance), State Govt Job Cashless Card (e.g. UP Rajya Karmchari / Pandit Deen Dayal Upadhyay)
- Private: Star Health, HDFC ERGO, ICICI Lombard, Care Health, Niva Bupa,
  New India Assurance, Oriental Insurance, Bajaj Allianz, Tata AIG, Other TPA

Includes:
- SQLite `insurance_cards` table with idempotent demo seed
- Cashless hospital eligibility check across the All-India 195+ hospital network
- Downloadable printable Hospital-Desk E-Card PDF (via PyMuPDF)
"""

import datetime

try:
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    pymupdf = None
    HAS_PYMUPDF = False

CARD_TEMPLATES = {
    'CGHS': {
        'category': 'Government Job',
        'scheme_name': 'CGHS (Central Govt Health Scheme)',
        'insurer_or_dept': 'Ministry of Health & Family Welfare, Govt. of India',
        'tpa_name': 'NHA / CGHS Wellness Centre',
        'ward_entitlement': 'Semi-Private / Private',
        'coverage_amount': 1000000.0,
        'helpline': '1800-208-8900',
        'color_rgb': (0.06, 0.22, 0.45),
    },
    'PMJAY': {
        'category': 'Government Scheme',
        'scheme_name': 'Ayushman Bharat (PM-JAY / ABHA)',
        'insurer_or_dept': 'National Health Authority (NHA)',
        'tpa_name': 'State Health Agency (SHA)',
        'ward_entitlement': 'General / HDU (Cashless)',
        'coverage_amount': 500000.0,
        'helpline': '14555 / 1800-111-565',
        'color_rgb': (0.05, 0.38, 0.28),
    },
    'STATE_GOVT': {
        'category': 'Government Job',
        'scheme_name': 'State Govt Employee Cashless Card (UP Rajya Karmchari)',
        'insurer_or_dept': 'UP Govt Medical & Health Dept.',
        'tpa_name': 'SACHIS / Treasury DDO',
        'ward_entitlement': 'Semi-Private / Private',
        'coverage_amount': 1000000.0,
        'helpline': '1800-1800-4444',
        'color_rgb': (0.28, 0.16, 0.45),
    },
    'ECHS': {
        'category': 'Government Job',
        'scheme_name': 'ECHS (Ex-Servicemen / Defence Health Scheme)',
        'insurer_or_dept': 'Ministry of Defence, Govt. of India',
        'tpa_name': 'ECHS Polyclinic Network',
        'ward_entitlement': 'Private / Semi-Private',
        'coverage_amount': 1500000.0,
        'helpline': '1800-114-115',
        'color_rgb': (0.48, 0.10, 0.18),
    },
    'ESIC': {
        'category': 'Government Job',
        'scheme_name': 'ESIC (Employees State Insurance Corporation)',
        'insurer_or_dept': 'Ministry of Labour & Employment',
        'tpa_name': 'ESIC Hospital & Dispensary',
        'ward_entitlement': 'General / Insured Ward',
        'coverage_amount': 500000.0,
        'helpline': '1800-112-526',
        'color_rgb': (0.06, 0.32, 0.38),
    },
    'PRIVATE': {
        'category': 'Private Insurance',
        'scheme_name': 'Private Health Insurance E-Card',
        'insurer_or_dept': 'Star Health / HDFC ERGO / ICICI Lombard / Care / Niva Bupa',
        'tpa_name': 'Medi Assist / Paramount / FHPL',
        'ward_entitlement': 'Single Private AC Room',
        'coverage_amount': 1000000.0,
        'helpline': '1800-425-2255',
        'color_rgb': (0.08, 0.25, 0.50),
    },
}


def init_insurance_schema_and_seed(conn):
    """Create `insurance_cards` table and seed 2 realistic demo cards (1 Govt Job CGHS, 1 Private)."""
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS insurance_cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_code TEXT UNIQUE NOT NULL,
            patient_credential TEXT DEFAULT 'guest_patient',
            holder_name TEXT NOT NULL,
            category TEXT NOT NULL,
            scheme_code TEXT NOT NULL,
            scheme_name TEXT NOT NULL,
            policy_or_card_no TEXT NOT NULL,
            insurer_or_dept TEXT NOT NULL,
            tpa_name TEXT,
            abha_id TEXT,
            employee_id TEXT,
            ward_entitlement TEXT,
            coverage_amount REAL DEFAULT 500000.0,
            blood_group TEXT,
            valid_from TEXT,
            valid_till TEXT,
            helpline TEXT,
            family_members TEXT,
            cashless_status TEXT DEFAULT 'Verified Cashless',
            is_primary INTEGER DEFAULT 0,
            attachment_url TEXT,
            created_at TEXT NOT NULL
        )
    ''')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_ins_cred ON insurance_cards (patient_credential)')

    cur.execute('SELECT COUNT(*) AS cnt FROM insurance_cards')
    if cur.fetchone()['cnt'] == 0:
        now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        demo_cards = [
            (
                'ECARD-CGHS-101', 'guest_patient', 'Aarav Sharma',
                'Government Job', 'CGHS', 'CGHS (Central Govt Health Scheme)',
                'CGHS-DL-2024-884920', 'Ministry of Health & Family Welfare',
                'CGHS Wellness Centre, Lucknow', '91-4422-8811-2204', 'GOV-EMP-48219',
                'Semi-Private / Private', 1000000.0, 'O+', '2024-04-01', '2029-03-31',
                '1800-208-8900', 'Self, Spouse, 2 Dependents', 'Verified Cashless', 1, '', now_str,
            ),
            (
                'ECARD-PVT-202', 'guest_patient', 'Pooja Patel',
                'Private Insurance', 'PRIVATE', 'Star Health Family Optima E-Card',
                'P/161114/01/2026/009421', 'Star Health & Allied Insurance Co.',
                'Medi Assist TPA', '91-5521-3344-7712', '',
                'Single Private AC Room', 1500000.0, 'A+', '2026-01-01', '2027-12-31',
                '1800-425-2255', 'Self, Spouse, 1 Child', 'Verified Cashless', 0, '', now_str,
            ),
        ]
        cur.executemany('''
            INSERT INTO insurance_cards (
                card_code, patient_credential, holder_name, category, scheme_code,
                scheme_name, policy_or_card_no, insurer_or_dept, tpa_name, abha_id,
                employee_id, ward_entitlement, coverage_amount, blood_group,
                valid_from, valid_till, helpline, family_members, cashless_status,
                is_primary, attachment_url, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', demo_cards)
    conn.commit()


def check_cashless_eligibility(card_category, scheme_code, hospital_type):
    """
    Determine indicative cashless hospital eligibility by card category & hospital type.
    """
    ht = (hospital_type or '').lower()
    sc = (scheme_code or '').upper()
    if ht in ('government', 'medical college', 'trauma center'):
        return {
            'eligible': True,
            'label': 'Cashless Eligible (Empanelled)',
            'reason': f'{sc or card_category} beneficiaries receive cashless/reimbursable care at Govt, Medical College & Trauma centres (subject to valid card & referral rules).',
        }
    if sc in ('CGHS', 'ECHS', 'PMJAY', 'STATE_GOVT'):
        return {
            'eligible': True,
            'label': 'Cashless at Empanelled Private Hospitals',
            'reason': f'Accepted at {sc}-empanelled private hospitals upon presenting this E-Card, Govt ID, and referral (or direct in emergencies).',
        }
    if sc == 'ESIC':
        return {
            'eligible': True,
            'label': 'Referral / Emergency Cashless',
            'reason': 'ESIC covers tie-up private hospitals with a dispensary referral, or direct stabilization in life-threatening emergencies.',
        }
    return {
        'eligible': True,
        'label': 'TPA Cashless Desk Available',
        'reason': 'Present this Private Insurance E-Card and Aadhaar/ID at the hospital TPA desk for pre-authorization cashless approval.',
    }


def generate_ecard_pdf_bytes(card):
    """Generate a crisp, hospital-desk-ready printable Digital Health Insurance E-Card PDF."""
    if not HAS_PYMUPDF:
        raise RuntimeError('PyMuPDF is required to generate E-Card PDF.')

    doc = pymupdf.open()
    page = doc.new_page(width=595, height=420)  # Landscape card sheet

    sc = (card.get('scheme_code') or 'PRIVATE').upper()
    tpl = CARD_TEMPLATES.get(sc, CARD_TEMPLATES['PRIVATE'])
    primary = tpl['color_rgb']

    # Outer card box
    rect = pymupdf.Rect(38, 36, 557, 360)
    page.draw_rect(rect, fill=(0.97, 0.98, 1.0), color=primary, width=2.2)

    # Top colored header band
    page.draw_rect(pymupdf.Rect(38, 36, 557, 108), fill=primary, color=None)
    page.insert_text((56, 62), 'ASTHA / APEX DIGITAL HEALTH INSURANCE E-CARD', fontsize=9, color=(0.75, 0.90, 1.0))
    page.insert_text((56, 84), str(card.get('scheme_name') or tpl['scheme_name'])[:50], fontsize=14, color=(1, 1, 1))
    page.insert_text((56, 99), f"{card.get('category', '')}  •  {card.get('insurer_or_dept', '')}"[:82], fontsize=7.8, color=(0.88, 0.93, 0.98))

    # Verified badge
    page.draw_rect(pymupdf.Rect(428, 52, 540, 74), fill=(0.08, 0.65, 0.42), color=None)
    page.insert_text((440, 66), 'CASHLESS VERIFIED', fontsize=7.8, color=(1, 1, 1))

    # Main fields
    fields = [
        ('CARD HOLDER NAME', card.get('holder_name') or 'N/A'),
        ('POLICY / CARD NUMBER', card.get('policy_or_card_no') or 'N/A'),
        ('ABHA / PM-JAY ID', card.get('abha_id') or 'Not Linked'),
        ('EMPLOYEE / SERVICE ID', card.get('employee_id') or 'N/A (Private Policy)'),
        ('TPA / WELLNESS CENTRE', card.get('tpa_name') or 'Direct Desk'),
        ('WARD ENTITLEMENT', card.get('ward_entitlement') or 'Standard'),
        ('SUM INSURED / COVER', f"Rs. {float(card.get('coverage_amount') or 0):,.0f}"),
        ('BLOOD GROUP', card.get('blood_group') or 'N/A'),
        ('VALIDITY PERIOD', f"{card.get('valid_from') or '—'}  to  {card.get('valid_till') or '—'}"),
        ('COVERED MEMBERS', card.get('family_members') or 'Self'),
    ]

    for idx, (lbl, val) in enumerate(fields):
        col = idx % 2
        row = idx // 2
        x = 58 + col * 245
        y = 138 + row * 38
        page.insert_text((x, y), lbl, fontsize=7.0, color=(0.40, 0.46, 0.56))
        page.insert_text((x, y + 14), str(val)[:36], fontsize=10.5, color=(0.06, 0.12, 0.22))

    # Footer bar
    page.draw_rect(pymupdf.Rect(38, 326, 557, 360), fill=(0.91, 0.94, 0.97), color=None)
    page.insert_text((56, 347), f"E-Card ID: {card.get('card_code', '')}    •    24×7 Cashless Helpline: {card.get('helpline', '1800-111-565')}", fontsize=8.2, color=(0.15, 0.22, 0.34))
    page.insert_text((56, 384), 'Note: Present this E-Card with a valid government photo ID (Aadhaar/PAN/Service ID) at the hospital TPA / Cashless desk.', fontsize=7.5, color=(0.45, 0.50, 0.58))

    out = doc.tobytes()
    doc.close()
    return out

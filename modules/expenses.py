"""
modules/expenses.py
Patient Total Expenses & Unified Billing Portal for APEX / ASTHA (SIH 2026).

Automatically aggregates expenses from ALL healthcare modules:
- Doctor Consultations (`appointments`)
- Medical Store / Pharmacy (`pharmacy_orders`)
- Diagnostics / Pathology Lab (`pathology_bookings`)
- Ambulance & Private Emergency Transport (`dispatch_requests`)
- Hospital Stay, ICU, Surgery & Custom Bills (`patient_expenses`)

Also generates a clean downloadable PDF Billing Statement via PyMuPDF.
"""

import re
import json
import textwrap
import datetime

try:
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    pymupdf = None
    HAS_PYMUPDF = False

EXPENSE_CATEGORIES = [
    'Consultation',
    'Pharmacy / Medicines',
    'Diagnostics / Lab',
    'Ambulance / Transport',
    'Hospital Stay / Bed',
    'Surgery / Procedure',
    'Nursing / Therapy',
    'Other',
]


def parse_inr(val):
    """Parse values like '₹600', '₹0 (Govt OPD)', '1,250.50' into float INR."""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace(',', '')
    m = re.search(r'(\d+(?:\.\d+)?)', s)
    return float(m.group(1)) if m else 0.0


def init_expenses_schema_and_seed(conn):
    """Create `patient_expenses` table and seed 2 realistic demo hospital bills if empty."""
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS patient_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_code TEXT UNIQUE NOT NULL,
            patient_name TEXT NOT NULL,
            patient_credential TEXT DEFAULT 'guest_patient',
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            hospital_or_provider TEXT,
            amount REAL NOT NULL,
            payment_mode TEXT DEFAULT 'UPI / Online',
            payment_status TEXT DEFAULT 'Paid',
            expense_date TEXT NOT NULL,
            notes TEXT,
            created_at TEXT NOT NULL
        )
    ''')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_exp_cred ON patient_expenses (patient_credential)')

    cur.execute('SELECT COUNT(*) AS cnt FROM patient_expenses')
    if cur.fetchone()['cnt'] == 0:
        today = datetime.date.today()
        now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        demo_rows = [
            (
                'EXP-1001', 'Aarav Sharma', 'aarav@gmail.com',
                'Hospital Stay / Bed', 'Semi-Private Ward Room Charge (2 Days)',
                'Apex Cardiac Centre, Lucknow', 4500.0, 'Insurance / Cashless', 'Paid',
                (today - datetime.timedelta(days=2)).strftime('%Y-%m-%d'),
                'Includes standard meals and nursing rounds.', now_str,
            ),
            (
                'EXP-1002', 'Pooja Patel', 'pooja@gmail.com',
                'Surgery / Procedure', 'ECG, Nebulization & Emergency Observation',
                'Apex City Clinic, Lucknow', 1450.0, 'UPI / Online', 'Pending',
                today.strftime('%Y-%m-%d'),
                'Awaiting final discharge settlement.', now_str,
            ),
        ]
        cur.executemany('''
            INSERT INTO patient_expenses (
                expense_code, patient_name, patient_credential, category,
                description, hospital_or_provider, amount, payment_mode,
                payment_status, expense_date, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', demo_rows)

    conn.commit()


def collect_unified_expenses(conn, patient_filter='', category_filter='', status_filter=''):
    """
    Aggregates real expenses across appointments, pharmacy_orders, pathology_bookings,
    dispatch_requests, and manual patient_expenses.
    """
    cur = conn.cursor()
    items = []

    # 1. Doctor Consultations
    cur.execute('SELECT * FROM appointments ORDER BY id DESC')
    for r in cur.fetchall():
        d = dict(r)
        amt = parse_inr(d.get('fee'))
        p_status = 'Paid' if str(d.get('payment_status', '')).lower() in ('completed', 'paid') else 'Pending'
        items.append({
            'uid': f"appt-{d['id']}",
            'source': 'appointments',
            'source_id': d['id'],
            'editable': False,
            'code': f"APT-{d['id']:04d}",
            'patient_name': d.get('patient_name') or 'Patient',
            'patient_credential': d.get('patient_credential') or '',
            'category': 'Consultation',
            'description': f"Consultation with {d.get('doctor_name')} ({d.get('specialty')})",
            'provider': d.get('hospital') or 'APEX Hospital',
            'amount': amt,
            'payment_mode': d.get('payment_mode') or 'Online Payment',
            'payment_status': p_status,
            'date': str(d.get('created_at') or '')[:10],
            'notes': d.get('symptoms') or '',
        })

    # 2. Medical Store / Pharmacy Orders
    cur.execute('SELECT * FROM pharmacy_orders ORDER BY id DESC')
    for r in cur.fetchall():
        d = dict(r)
        try:
            med_list = json.loads(d.get('items_json') or '[]')
            med_names = ', '.join(m.get('name', str(m)) if isinstance(m, dict) else str(m) for m in med_list[:3])
        except Exception:
            med_names = 'Medicines'
        pmode = d.get('payment_mode') or 'Online Payment'
        p_status = 'Pending' if 'cash' in pmode.lower() or 'pending' in str(d.get('order_status', '')).lower() else 'Paid'
        items.append({
            'uid': f"pharm-{d['id']}",
            'source': 'pharmacy_orders',
            'source_id': d['id'],
            'editable': False,
            'code': d.get('order_code') or f"MED-{d['id']}",
            'patient_name': d.get('patient_name') or 'Customer',
            'patient_credential': d.get('phone') or '',
            'category': 'Pharmacy / Medicines',
            'description': f"Pharmacy Order: {med_names}",
            'provider': 'APEX MediStore',
            'amount': float(d.get('total_amount') or 0),
            'payment_mode': pmode,
            'payment_status': p_status,
            'date': str(d.get('created_at') or '')[:10],
            'notes': d.get('order_status') or '',
        })

    # 3. Pathology / Diagnostics Lab Bookings
    cur.execute('SELECT * FROM pathology_bookings ORDER BY id DESC')
    for r in cur.fetchall():
        d = dict(r)
        try:
            tests = json.loads(d.get('tests_json') or '[]')
            test_names = ', '.join(t.get('name', str(t)) if isinstance(t, dict) else str(t) for t in tests[:4])
        except Exception:
            test_names = 'Lab Tests'
        items.append({
            'uid': f"path-{d['id']}",
            'source': 'pathology_bookings',
            'source_id': d['id'],
            'editable': False,
            'code': d.get('booking_code') or f"PATH-{d['id']}",
            'patient_name': d.get('full_name') or 'Patient',
            'patient_credential': d.get('email') or d.get('phone') or '',
            'category': 'Diagnostics / Lab',
            'description': f"Lab Tests: {test_names} ({d.get('collection_type')})",
            'provider': 'APEX Diagnostics & Path Lab',
            'amount': float(d.get('total_amount') or 0),
            'payment_mode': 'Online / Lab Counter',
            'payment_status': 'Paid' if 'ready' in str(d.get('status', '')).lower() else 'Pending',
            'date': str(d.get('booking_date') or d.get('created_at') or '')[:10],
            'notes': f"Status: {d.get('status')}",
        })

    # 4. Ambulance & Private Emergency Transport
    cur.execute('SELECT * FROM dispatch_requests ORDER BY id DESC')
    for r in cur.fetchall():
        d = dict(r)
        if d.get('mode') == 'ambulance':
            # Look up whether Govt 108 (Free) or private hospital ambulance
            cur.execute('SELECT cost_label, is_govt_108 FROM ambulances WHERE ambulance_code = ?', (d.get('unit_code'),))
            amb = cur.fetchone()
            if amb and amb['is_govt_108']:
                amt = 0.0
                pmode = 'Free (Govt 108)'
                p_status = 'Paid'
            elif amb:
                amt = parse_inr(amb['cost_label']) or 1200.0
                pmode = 'Pay on Transfer'
                p_status = 'Pending'
            else:
                amt = 1200.0
                pmode = 'Pay on Transfer'
                p_status = 'Pending'
        else:
            # Private fallback vehicle base estimate (~25 km avg trip)
            cur.execute('SELECT rate_per_km FROM private_vehicles WHERE vehicle_code = ?', (d.get('unit_code'),))
            pv = cur.fetchone()
            rate = float(pv['rate_per_km']) if pv else 15.0
            amt = round(rate * 25.0, 2)
            pmode = 'Direct to Driver (UPI/Cash)'
            p_status = 'Pending'

        items.append({
            'uid': f"disp-{d['id']}",
            'source': 'dispatch_requests',
            'source_id': d['id'],
            'editable': False,
            'code': d.get('request_code') or f"TRN-{d['id']}",
            'patient_name': d.get('patient_name') or 'Patient',
            'patient_credential': d.get('patient_phone') or '',
            'category': 'Ambulance / Transport',
            'description': f"{d.get('unit_label')} ({d.get('city')})",
            'provider': d.get('destination_hospital') or 'Emergency Transport',
            'amount': amt,
            'payment_mode': pmode,
            'payment_status': p_status,
            'date': str(d.get('created_at') or '')[:10],
            'notes': d.get('emergency_note') or '',
        })

    # 5. Custom / Hospital Stay / Manual Expenses
    cur.execute('SELECT * FROM patient_expenses ORDER BY id DESC')
    for r in cur.fetchall():
        d = dict(r)
        items.append({
            'uid': f"exp-{d['id']}",
            'source': 'patient_expenses',
            'source_id': d['id'],
            'editable': True,
            'code': d.get('expense_code'),
            'patient_name': d.get('patient_name') or 'Patient',
            'patient_credential': d.get('patient_credential') or '',
            'category': d.get('category') or 'Other',
            'description': d.get('description') or '',
            'provider': d.get('hospital_or_provider') or 'Hospital',
            'amount': float(d.get('amount') or 0),
            'payment_mode': d.get('payment_mode') or 'UPI / Online',
            'payment_status': d.get('payment_status') or 'Pending',
            'date': str(d.get('expense_date') or '')[:10],
            'notes': d.get('notes') or '',
        })

    # Unique patient names across all records (before filtering) for dropdown
    all_patients = sorted({i['patient_name'] for i in items if i['patient_name']})

    # Apply filters
    pf = (patient_filter or '').strip().lower()
    cf = (category_filter or '').strip().lower()
    sf = (status_filter or '').strip().lower()

    filtered = []
    for i in items:
        if pf and pf != 'all' and pf not in i['patient_name'].lower() and pf not in i['patient_credential'].lower():
            continue
        if cf and cf != 'all' and i['category'].lower() != cf:
            continue
        if sf and sf != 'all' and i['payment_status'].lower() != sf:
            continue
        filtered.append(i)

    # Sort newest first
    filtered.sort(key=lambda x: (x['date'], x['code']), reverse=True)

    # Compute summary
    total_amount = round(sum(x['amount'] for x in filtered), 2)
    paid_amount = round(sum(x['amount'] for x in filtered if x['payment_status'] == 'Paid'), 2)
    pending_amount = round(total_amount - paid_amount, 2)

    by_category = {}
    for x in filtered:
        by_category[x['category']] = round(by_category.get(x['category'], 0.0) + x['amount'], 2)

    return {
        'items': filtered,
        'summary': {
            'total_amount': total_amount,
            'paid_amount': paid_amount,
            'pending_amount': pending_amount,
            'record_count': len(filtered),
            'by_category': by_category,
        },
        'patients': all_patients,
        'categories': EXPENSE_CATEGORIES,
    }


def generate_expenses_pdf_bytes(data, patient_label='All Patients'):
    """Generate a clean downloadable PDF billing statement using PyMuPDF."""
    if not HAS_PYMUPDF:
        raise RuntimeError('PyMuPDF is required to generate PDF statements.')

    doc = pymupdf.open()
    page_w, page_h = 595, 842
    margin = 38

    def new_page():
        p = doc.new_page(width=page_w, height=page_h)
        p.draw_line((margin, page_h - 36), (page_w - margin, page_h - 36), color=(0.82, 0.86, 0.90), width=0.6)
        p.insert_text(
            (margin, page_h - 22),
            'ASTHA / APEX Innovation — Patient Total Expenses Statement (SIH 2026)',
            fontsize=7.5, color=(0.45, 0.50, 0.58),
        )
        p.insert_text((page_w - margin - 38, page_h - 22), f'Page {len(doc)}', fontsize=7.5, color=(0.45, 0.50, 0.58))
        return p

    page = new_page()
    page.draw_rect(pymupdf.Rect(0, 0, page_w, 82), fill=(0.05, 0.14, 0.28), color=None)
    page.insert_text((margin, 30), 'ASTHA  |  APEX INNOVATION HEALTHCARE NETWORK', fontsize=9, color=(0.35, 0.78, 0.98))
    page.insert_text((margin, 53), 'Patient Total Expenses & Billing Statement', fontsize=17, color=(1, 1, 1))
    page.insert_text((margin, 70), f'Patient: {patient_label}   •   Generated: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}', fontsize=8.5, color=(0.82, 0.88, 0.96))

    y = 102
    s = data.get('summary') or {}
    kpis = [
        ('Total Expenses', f"Rs. {s.get('total_amount', 0):,.2f}", (0.06, 0.35, 0.65)),
        ('Paid Amount', f"Rs. {s.get('paid_amount', 0):,.2f}", (0.06, 0.52, 0.35)),
        ('Pending Balance', f"Rs. {s.get('pending_amount', 0):,.2f}", (0.80, 0.22, 0.22)),
        ('Line Items', str(s.get('record_count', 0)), (0.35, 0.40, 0.50)),
    ]
    bw = (page_w - 2 * margin - 24) / 4
    for idx, (lbl, val, col) in enumerate(kpis):
        bx = margin + idx * (bw + 8)
        page.draw_rect(pymupdf.Rect(bx, y, bx + bw, y + 44), fill=(0.97, 0.98, 1.0), color=col, width=0.9)
        page.insert_text((bx + 10, y + 20), val, fontsize=11.5, color=col)
        page.insert_text((bx + 10, y + 34), lbl, fontsize=7.5, color=(0.32, 0.38, 0.46))
    y += 62

    def draw_header(p, ty):
        p.draw_rect(pymupdf.Rect(margin, ty, page_w - margin, ty + 20), fill=(0.08, 0.18, 0.34), color=None)
        p.insert_text((margin + 6, ty + 13), 'Date', fontsize=7.8, color=(1, 1, 1))
        p.insert_text((margin + 66, ty + 13), 'Category', fontsize=7.8, color=(1, 1, 1))
        p.insert_text((margin + 162, ty + 13), 'Description', fontsize=7.8, color=(1, 1, 1))
        p.insert_text((margin + 365, ty + 13), 'Status', fontsize=7.8, color=(1, 1, 1))
        p.insert_text((margin + 430, ty + 13), 'Amount (INR)', fontsize=7.8, color=(1, 1, 1))
        return ty + 20

    y = draw_header(page, y)
    for idx, item in enumerate(data.get('items') or []):
        if y > page_h - 62:
            page = new_page()
            y = draw_header(page, 48)
        bg = (0.97, 0.98, 1.0) if idx % 2 == 0 else (1, 1, 1)
        page.draw_rect(pymupdf.Rect(margin, y, page_w - margin, y + 22), fill=bg, color=(0.86, 0.90, 0.94), width=0.4)
        scol = (0.06, 0.52, 0.35) if item['payment_status'] == 'Paid' else (0.80, 0.22, 0.22)
        page.insert_text((margin + 6, y + 14), str(item['date'])[:10], fontsize=7.4, color=(0.20, 0.26, 0.34))
        page.insert_text((margin + 66, y + 14), str(item['category'])[:18], fontsize=7.4, color=(0.15, 0.22, 0.32))
        page.insert_text((margin + 162, y + 14), str(item['description'])[:42], fontsize=7.4, color=(0.08, 0.14, 0.22))
        page.insert_text((margin + 365, y + 14), str(item['payment_status']), fontsize=7.4, color=scol)
        page.insert_text((margin + 435, y + 14), f"Rs. {item['amount']:,.2f}", fontsize=7.6, color=(0.08, 0.14, 0.22))
        y += 22

    if not data.get('items'):
        page.insert_text((margin + 10, y + 16), 'No expense records found for the selected filter.', fontsize=8.5, color=(0.45, 0.50, 0.58))

    out = doc.tobytes()
    doc.close()
    return out

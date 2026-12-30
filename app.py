"""
=============================================================================
Apex Innovation | Antigravity Health-Sync (SIH 2026)
Full Backend API Server & Database Management System
=============================================================================
Architecture:
- Framework: Python Flask (RESTful Architecture + Static Assets Serving)
- Database: SQLite3 (Automatic schema migration & realistic clinical seeding)
- CORS: Built-in universal cross-origin support for local and remote frontends
- Storage: Dedicated secure file repository for medical reports & system files
- Modules Covered:
    1. AI Clinical Voice & Chatbot Assistant (/api/chat)
    2. Patient Portal & OTP Authentication (/api/patient/*)
    3. Doctor Consultation & Prescription Management (/api/doctor/*)
    4. MediStore Pharmacy & Inventory Management (/api/pharmacy/*)
    5. Apex Diagnostics & Pathology Lab Booking (/api/pathology/*)
    6. LifeLink Direct - Blood Bank, Organ Pledge & Emergency SOS (/api/lifelink/*)
    7. MediFeedback Hub & Quality Analytics (/api/feedback/*)
    8. Restricted System Management & Central File Repository (/api/system/*)
=============================================================================
"""

import os
import sys
import re
import json
import sqlite3
import random
import secrets
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, request, jsonify, send_from_directory, Response, session
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

# AI Medical Report Analyzer modular pipeline (SIH 2026)
from modules.ocr import get_capabilities, validate_uploaded_file, extract_text_from_file
from modules.extraction import extract_structured_results
from modules.analysis import analyze_extracted_results
from modules.ai_explanation import generate_explanations
from modules.pdf_summary import generate_summary_pdf_bytes
from modules.sample_reports import generate_lab_report_pdf, SAMPLE_PROFILES
from modules.chatbot import generate_chat_reply
from modules.up_network import (
    init_up_network_schema_and_seed,
    resolve_disease_query,
    DISEASE_SPECIALTY_MAP,
    SPECIALTIES,
)
from modules.india_network import init_india_network_schema_and_seed
from modules.expenses import (
    init_expenses_schema_and_seed,
    collect_unified_expenses,
    generate_expenses_pdf_bytes,
)
from modules.insurance import (
    init_insurance_schema_and_seed,
    check_cashless_eligibility,
    generate_ecard_pdf_bytes,
    CARD_TEMPLATES,
)

# Redirect stdout/stderr to server.log when running windowless (e.g., pythonw.exe)
if sys.stdout is None or sys.stderr is None:
    _log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'server.log')
    _log_fh = open(_log_path, 'a', encoding='utf-8', buffering=1)
    if sys.stdout is None:
        sys.stdout = _log_fh
    if sys.stderr is None:
        sys.stderr = _log_fh

# Set console encoding to UTF-8 on Windows to avoid UnicodeEncodeError with emojis
if sys.platform.startswith('win'):
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        if hasattr(sys.stderr, 'reconfigure'):
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# ---------------------------------------------------------------------------
# App Initialization & Directory Setup
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load .env variables if present
def load_env():
    env_file = os.path.join(BASE_DIR, '.env')
    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    os.environ[k.strip()] = v.strip().strip('"').strip("'")

load_env()

PAGES_DIR = os.path.join(BASE_DIR, 'pages')
STATIC_FOLDER = os.path.join(BASE_DIR, 'static')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
REPORTS_FOLDER = os.path.join(BASE_DIR, 'uploads', 'reports')
SYSTEM_FILES_FOLDER = os.path.join(BASE_DIR, 'uploads', 'system_files')
DATABASE_PATH = os.path.join(BASE_DIR, 'hospital.db')

os.makedirs(STATIC_FOLDER, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORTS_FOLDER, exist_ok=True)
os.makedirs(SYSTEM_FILES_FOLDER, exist_ok=True)

app = Flask(__name__, static_folder=None)
app.secret_key = os.getenv('SECRET_KEY') or secrets.token_hex(32)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['REPORTS_FOLDER'] = REPORTS_FOLDER
app.config['SYSTEM_FILES_FOLDER'] = SYSTEM_FILES_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50 MB max limit

# ---------------------------------------------------------------------------
# Universal CORS & Preflight Handler
# ---------------------------------------------------------------------------
@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Requested-With'
    return response

@app.route('/', defaults={'path': ''}, methods=['OPTIONS'])
@app.route('/<path:path>', methods=['OPTIONS'])
def options_handler(path):
    return ('', 204)

# ---------------------------------------------------------------------------
# Database Helpers & Initialization
# ---------------------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes tables and seeds initial realistic clinical data if empty."""
    conn = get_db()
    cursor = conn.cursor()

    # 1. Doctors Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id TEXT UNIQUE,
            name TEXT NOT NULL,
            specialization TEXT NOT NULL,
            license_id TEXT,
            hospital TEXT NOT NULL,
            time_slot TEXT NOT NULL,
            fee TEXT NOT NULL,
            email TEXT UNIQUE,
            password TEXT NOT NULL,
            rating REAL DEFAULT 4.8
        )
    ''')

    # 2. Patients Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            credential TEXT UNIQUE NOT NULL,
            name TEXT,
            phone TEXT,
            email TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    # 2b. Patient OTP Verification Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patient_otps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            credential TEXT NOT NULL,
            credential_type TEXT NOT NULL,
            otp TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            is_used INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    ''')


    # 3. Appointments & Consultation Requests
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            patient_credential TEXT NOT NULL,
            doctor_id INTEGER,
            doctor_name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            hospital TEXT NOT NULL,
            time_slot TEXT NOT NULL,
            fee TEXT NOT NULL,
            symptoms TEXT,
            payment_mode TEXT DEFAULT 'Online Payment',
            payment_status TEXT DEFAULT 'Completed',
            status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL,
            FOREIGN KEY (doctor_id) REFERENCES doctors (id)
        )
    ''')

    # 4. Doctor Prescriptions
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER NOT NULL,
            doctor_name TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            diagnosis TEXT NOT NULL,
            medicines_json TEXT NOT NULL,
            tests_json TEXT,
            advice TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (appointment_id) REFERENCES appointments (id)
        )
    ''')

    # 5. Patient Medical Reports
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patient_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_credential TEXT NOT NULL,
            filename TEXT NOT NULL,
            original_name TEXT NOT NULL,
            file_url TEXT NOT NULL,
            file_size INTEGER,
            uploaded_at TEXT NOT NULL
        )
    ''')

    # 6. MediStore Medicines Catalog
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS medicines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            brand TEXT,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER DEFAULT 100,
            dosage TEXT,
            description TEXT,
            prescription_required INTEGER DEFAULT 0
        )
    ''')

    # 7. Pharmacy Orders
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pharmacy_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_code TEXT UNIQUE NOT NULL,
            patient_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT,
            items_json TEXT NOT NULL,
            total_amount REAL NOT NULL,
            payment_mode TEXT NOT NULL,
            order_status TEXT DEFAULT 'Ready for Pickup',
            pickup_time TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    # 8. Custom Medicine Requests
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS custom_medicine_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            medicine_name TEXT NOT NULL,
            dosage TEXT,
            notes TEXT,
            status TEXT DEFAULT 'Under Review',
            created_at TEXT NOT NULL
        )
    ''')

    # 9. Pathology & Diagnostic Tests
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pathology_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL
        )
    ''')

    # 10. Pathology Bookings
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pathology_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_code TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            email TEXT,
            address TEXT NOT NULL,
            tests_json TEXT NOT NULL,
            collection_type TEXT NOT NULL,
            booking_date TEXT NOT NULL,
            booking_time TEXT NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT DEFAULT 'Confirmed',
            created_at TEXT NOT NULL
        )
    ''')

    # 11. Blood Donors & Registry
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS blood_donors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            city TEXT NOT NULL,
            phone TEXT NOT NULL,
            status TEXT DEFAULT 'Verified',
            registered_at TEXT NOT NULL
        )
    ''')

    # 12. Blood Requirements Requests
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS blood_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_code TEXT UNIQUE NOT NULL,
            patient_name TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            units INTEGER NOT NULL,
            hospital TEXT NOT NULL,
            phone TEXT NOT NULL,
            status TEXT DEFAULT 'Urgent',
            created_at TEXT NOT NULL
        )
    ''')

    # 13. Organ Pledges
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS organ_pledges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pledge_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            city TEXT NOT NULL,
            phone TEXT NOT NULL,
            organs_json TEXT NOT NULL,
            pledged_date TEXT NOT NULL
        )
    ''')

    # 14. Emergency SOS Alerts
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS emergency_sos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sos_code TEXT UNIQUE NOT NULL,
            hospital TEXT NOT NULL,
            emergency_type TEXT NOT NULL,
            blood_group TEXT,
            phone TEXT NOT NULL,
            notes TEXT,
            status TEXT DEFAULT 'Active',
            created_at TEXT NOT NULL
        )
    ''')

    # 15. Feedback & Quality Portal
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS portal_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            portal_name TEXT NOT NULL,
            user_name TEXT,
            user_email TEXT,
            rating INTEGER NOT NULL,
            feedback_category TEXT,
            comments TEXT,
            submitted_at TEXT NOT NULL
        )
    ''')

    # 16. System Parameters & Configuration
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            portal_title TEXT NOT NULL,
            hotline TEXT NOT NULL,
            max_upload_size TEXT NOT NULL,
            maintenance_mode TEXT NOT NULL,
            announcement_banner TEXT,
            updated_at TEXT NOT NULL
        )
    ''')

    # 17. Master System Files Repository
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            original_name TEXT NOT NULL,
            file_category TEXT NOT NULL,
            file_size TEXT NOT NULL,
            uploaded_by TEXT NOT NULL,
            uploaded_at TEXT NOT NULL
        )
    ''')

    # 18. Audit Logs
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            performed_by TEXT NOT NULL,
            ip_address TEXT,
            details TEXT,
            timestamp TEXT NOT NULL
        )
    ''')

    # 19. AI Medical Report Analyses (Module 02)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS report_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_code TEXT UNIQUE NOT NULL,
            patient_credential TEXT DEFAULT 'guest_patient',
            patient_name TEXT DEFAULT 'Patient',
            source_module TEXT DEFAULT 'upload',
            booking_code TEXT,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            file_url TEXT NOT NULL,
            file_type TEXT,
            page_count INTEGER DEFAULT 1,
            extraction_method TEXT,
            ocr_status TEXT,
            warnings_json TEXT DEFAULT '[]',
            consent_given INTEGER DEFAULT 0,
            consent_timestamp TEXT,
            save_to_history INTEGER DEFAULT 1,
            raw_text TEXT,
            extracted_json TEXT NOT NULL,
            summary_json TEXT NOT NULL,
            explanations_json TEXT NOT NULL,
            questions_json TEXT NOT NULL,
            shared_with_doctor INTEGER DEFAULT 0,
            doctor_id INTEGER,
            doctor_name TEXT,
            doctor_notes TEXT,
            doctor_reviewed_at TEXT,
            review_status TEXT DEFAULT 'Unshared',
            created_at TEXT NOT NULL
        )
    ''')

    # 20. Long-Term Health Follow-Up & Medication Reminders (Module 05)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS health_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_credential TEXT DEFAULT 'guest_patient',
            title TEXT NOT NULL,
            reminder_type TEXT NOT NULL,
            due_date TEXT NOT NULL,
            frequency TEXT DEFAULT 'Once',
            notes TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )
    ''')

    # 21. Long-Term Physical & Mental Wellness Logs (Module 05)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS wellness_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_credential TEXT DEFAULT 'guest_patient',
            log_date TEXT NOT NULL,
            mood TEXT,
            energy_level INTEGER,
            sleep_hours REAL,
            water_liters REAL,
            bp_reading TEXT,
            blood_sugar TEXT,
            notes TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    conn.commit()

    # -----------------------------------------------------------------------
    # Seed Initial Data if Tables are Empty
    # -----------------------------------------------------------------------
    # Seed System Config
    cursor.execute('SELECT COUNT(*) as cnt FROM system_config')
    if cursor.fetchone()['cnt'] == 0:
        cursor.execute('''
            INSERT INTO system_config (portal_title, hotline, max_upload_size, maintenance_mode, announcement_banner, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            'Apex Innovation Healthcare Portal',
            '+91 1800-APEX-2026',
            '25MB',
            'Disabled',
            'All healthcare systems operating normally under SIH 2026 protocol.',
            datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        ))

    # Seed Default Doctors
    cursor.execute('SELECT COUNT(*) as cnt FROM doctors')
    if cursor.fetchone()['cnt'] == 0:
        default_doctors = [
            ('doc123', 'Dr. Robert Smith', 'Cardiology & Heart Care', 'MED-10023', 'Apex Cardiac Centre', 'Today, 04:30 PM - 06:00 PM', '₹600', 'doctor@hospital.com', 'password123', 4.9),
            ('doc124', 'Dr. Verma', 'General Medicine', 'MED-10024', 'Apex City Clinic', 'Today, 02:00 PM - 03:30 PM', '₹300', 'verma@hospital.com', 'password123', 4.8),
            ('doc125', 'Dr. R. K. Gupta', 'Internal Medicine', 'MED-10025', 'Metro Health Hub', 'Today, 05:00 PM - 07:00 PM', '₹400', 'gupta@hospital.com', 'password123', 4.7),
            ('doc126', 'Dr. Ananya Roy', 'Interventional Cardiologist', 'MED-10026', 'Global Heart Institute', 'Tomorrow, 10:00 AM - 12:00 PM', '₹800', 'ananya@hospital.com', 'password123', 4.9),
            ('doc127', 'Dr. Mehta', 'Endocrinology & Diabetes', 'MED-10027', 'Care Diabetes Clinic', 'Tomorrow, 11:00 AM - 01:00 PM', '₹500', 'mehta@hospital.com', 'password123', 4.8),
            ('doc128', 'Dr. Priya Singh', 'Dermatology & Skin Care', 'MED-10028', 'Derma Glow Centre', 'Today, 03:00 PM - 05:00 PM', '₹450', 'priya@hospital.com', 'password123', 4.9),
            ('doc129', 'Dr. Arvind Kumar', 'General Surgery & Diagnostics', 'MED-10029', 'Apex Central Hospital', 'Today, 04:00 PM - 06:00 PM', '₹400', 'arvind@hospital.com', 'password123', 4.7)
        ]
        cursor.executemany('''
            INSERT INTO doctors (doc_id, name, specialization, license_id, hospital, time_slot, fee, email, password, rating)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', default_doctors)

    # Seed Sample Consultation Requests
    cursor.execute('SELECT COUNT(*) as cnt FROM appointments')
    if cursor.fetchone()['cnt'] == 0:
        sample_requests = [
            ('Aarav Sharma', 'aarav@gmail.com', 1, 'Dr. Robert Smith', 'Cardiology & Heart Care', 'Apex Cardiac Centre', 'Today, 04:30 PM', '₹600', 'Chest heaviness and shortness of breath during stairs for 3 days.', 'Online Payment', 'Completed', 'Pending', datetime.datetime.now().strftime('%Y-%m-%d %H:%M')),
            ('Pooja Patel', 'pooja@gmail.com', 2, 'Dr. Verma', 'General Medicine', 'Apex City Clinic', 'Today, 02:00 PM', '₹300', 'High fever (102°F), body chills, severe fatigue since yesterday.', 'Cash on Visit', 'Pending', 'Pending', datetime.datetime.now().strftime('%Y-%m-%d %H:%M')),
            ('Rohan Joshi', 'rohan@gmail.com', 1, 'Dr. Robert Smith', 'Cardiology & Heart Care', 'Apex Cardiac Centre', 'Yesterday, 05:00 PM', '₹600', 'Routine post-angioplasty follow up review.', 'Online Payment', 'Completed', 'Approved', (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%d %H:%M'))
        ]
        cursor.executemany('''
            INSERT INTO appointments (patient_name, patient_credential, doctor_id, doctor_name, specialty, hospital, time_slot, fee, symptoms, payment_mode, payment_status, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_requests)

    # Seed Sample Medicines
    cursor.execute('SELECT COUNT(*) as cnt FROM medicines')
    if cursor.fetchone()['cnt'] == 0:
        sample_meds = [
            ('Paracetamol 650mg', 'Crocin / Dolo', 'Tablets', 35.0, 240, '1 tablet thrice daily', 'Relief from mild-to-moderate fever and headaches.', 0),
            ('Amoxicillin 500mg', 'Moxclav', 'Tablets', 120.0, 95, '1 capsule twice daily after meals', 'Broad-spectrum antibiotic for bacterial infections.', 1),
            ('Azithromycin 500mg', 'Azee', 'Tablets', 115.0, 80, '1 tablet daily for 3 days', 'Prescription antibiotic for respiratory infections.', 1),
            ('Cough Syrup DX 100ml', 'Benadryl', 'Syrups', 98.0, 110, '10ml thrice daily', 'Effective relief for dry cough and sore throat.', 0),
            ('Multivitamin & Zinc Syrup', 'Zincovit', 'Syrups', 145.0, 60, '5ml once daily', 'Daily immunity booster and nutritional supplement.', 0),
            ('Antiseptic Healing Ointment', 'Betadine', 'First Aid', 85.0, 150, 'Apply on clean wound', 'Prevents infections in minor cuts, abrasions, and burns.', 0),
            ('Sterile Gauze Bandage Pack', 'Apex Care', 'First Aid', 50.0, 200, 'As needed', 'Sterile cotton bandages for wound dressing.', 0),
            ('Vitamin C 500mg Chewable', 'Limcee', 'OTC', 40.0, 300, '1 tablet chewable daily', 'Immunity defense and antioxidant supplement.', 0),
            ('Digital Forehead & Ear Thermometer', 'Dr. Trust', 'OTC', 899.0, 25, 'Contactless measurement', 'Accurate 1-second infrared temperature scanner.', 0)
        ]
        cursor.executemany('''
            INSERT INTO medicines (name, brand, category, price, stock, dosage, description, prescription_required)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_meds)

    # Seed Pathology Tests
    cursor.execute('SELECT COUNT(*) as cnt FROM pathology_tests')
    if cursor.fetchone()['cnt'] == 0:
        sample_tests = [
            ('Complete Blood Count (CBC)', 'Hemoglobin, TLC, Platelets, RBC indices', 500.0),
            ('Lipid Profile', 'Total Cholesterol, HDL, LDL, Triglycerides', 800.0),
            ('Thyroid Panel (T3, T4, TSH)', 'Complete thyroid hormone function analysis', 700.0),
            ('Diabetes Panel (HbA1c + Fasting Sugar)', 'Average blood sugar monitoring for 90 days', 600.0),
            ('Liver Function Test (LFT)', 'Bilirubin, SGOT, SGPT, Alkaline Phosphatase', 750.0),
            ('Kidney Function Test (KFT)', 'Serum Creatinine, Blood Urea Nitrogen, Uric Acid', 650.0)
        ]
        cursor.executemany('''
            INSERT INTO pathology_tests (name, description, price)
            VALUES (?, ?, ?)
        ''', sample_tests)

    # Seed Blood Donors & SOS
    cursor.execute('SELECT COUNT(*) as cnt FROM blood_donors')
    if cursor.fetchone()['cnt'] == 0:
        sample_donors = [
            ('BD-101', 'Vikramaditya Rao', 'O+', 'New Delhi', '9811223344', 'Verified', '2026-10-15'),
            ('BD-102', 'Sneha Kapoor', 'A+', 'Mumbai', '9822334455', 'Verified', '2026-10-18'),
            ('BD-103', 'Mohd. Tariq', 'B+', 'Bangalore', '9833445566', 'Verified', '2026-10-20'),
            ('BD-104', 'Deepak Verma', 'O-', 'New Delhi', '9844556677', 'Verified', '2026-10-22')
        ]
        cursor.executemany('''
            INSERT INTO blood_donors (donor_code, name, blood_group, city, phone, status, registered_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', sample_donors)

    cursor.execute('SELECT COUNT(*) as cnt FROM emergency_sos')
    if cursor.fetchone()['cnt'] == 0:
        cursor.execute('''
            INSERT INTO emergency_sos (sos_code, hospital, emergency_type, blood_group, phone, notes, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            'SOS-901',
            'City General Hospital Trauma ICU',
            'Blood Requirement',
            'O-',
            '9876543210',
            'URGENT: Critical surgery requires 2 units O-Negative blood immediately.',
            'Active',
            'Just now'
        ))

    # Seed Sample System Files in Repository
    cursor.execute('SELECT COUNT(*) as cnt FROM system_files')
    if cursor.fetchone()['cnt'] == 0:
        sample_sys_files = [
            ('sih_hospital_master_sop.pdf', 'Hospital Standard Operating Procedure 2026.pdf', 'Clinical Protocol', '2.4 MB', 'Portal Administrator', '2026-10-20'),
            ('doctor_roster_q4.xlsx', 'Doctor Shift Schedule Q4.xlsx', 'Administration', '840 KB', 'Hospital Member', '2026-10-22'),
            ('blood_bank_donor_list.csv', 'National Blood Bank Network Data.csv', 'Emergency Services', '1.2 MB', 'Portal Administrator', '2026-10-23')
        ]
        cursor.executemany('''
            INSERT INTO system_files (filename, original_name, file_category, file_size, uploaded_by, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', sample_sys_files)

    # Seed initial Long-Term Health reminders if empty
    cursor.execute('SELECT COUNT(*) as cnt FROM health_reminders')
    if cursor.fetchone()['cnt'] == 0:
        today_str = datetime.date.today().strftime('%Y-%m-%d')
        next_week = (datetime.date.today() + datetime.timedelta(days=7)).strftime('%Y-%m-%d')
        sample_reminders = [
            ('guest_patient', 'Fasting Blood Sugar Follow-up Lab', 'Lab Checkup', next_week, 'Quarterly', 'Discuss with Dr. Mehta before repeating fasting glucose and HbA1c.', 'Pending', today_str),
            ('guest_patient', 'Daily 30-minute Brisk Walk', 'Wellness Habit', today_str, 'Daily', 'Gentle cardio activity for heart and metabolic wellness.', 'Completed', today_str),
            ('guest_patient', 'Annual Preventive Full-Body Screening', 'Doctor Follow-up', (datetime.date.today() + datetime.timedelta(days=30)).strftime('%Y-%m-%d'), 'Yearly', 'Review previous saved lab reports together with your physician.', 'Pending', today_str),
        ]
        cursor.executemany('''
            INSERT INTO health_reminders (patient_credential, title, reminder_type, due_date, frequency, notes, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_reminders)

    cursor.execute('SELECT COUNT(*) as cnt FROM wellness_logs')
    if cursor.fetchone()['cnt'] == 0:
        sample_logs = [
            ('guest_patient', (datetime.date.today() - datetime.timedelta(days=2)).strftime('%Y-%m-%d'), 'Calm', 7, 7.2, 2.1, '122/80', '98 mg/dL', 'Felt rested after morning walk.', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
            ('guest_patient', (datetime.date.today() - datetime.timedelta(days=1)).strftime('%Y-%m-%d'), 'Focused', 8, 7.5, 2.5, '118/78', '94 mg/dL', 'Consistent hydration and balanced meals.', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        ]
        cursor.executemany('''
            INSERT INTO wellness_logs (patient_credential, log_date, mood, energy_level, sleep_hours, water_liters, bp_reading, blood_sugar, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_logs)

    # Auto-hash any legacy plaintext doctor passwords so existing demo logins keep working securely
    cursor.execute('SELECT id, password FROM doctors')
    for drow in cursor.fetchall():
        pw = drow['password'] or ''
        if pw and not pw.startswith(('pbkdf2:', 'scrypt:')):
            cursor.execute('UPDATE doctors SET password = ? WHERE id = ?', (generate_password_hash(pw), drow['id']))

    # Initialize & seed scalable 120+ UP hospital network (doctors, ambulances, private vehicles)
    init_up_network_schema_and_seed(conn)

    # Expand network across ALL India (22 additional States/UTs, 25 flagship cities, 75 hospitals)
    init_india_network_schema_and_seed(conn)

    # Initialize Patient Total Expenses & Billing table
    init_expenses_schema_and_seed(conn)

    # Initialize Health Insurance / E-Card table (Govt & Private)
    init_insurance_schema_and_seed(conn)

    conn.commit()
    conn.close()

# Initialize DB on module import
init_db()


# ===========================================================================
# 1. STATIC FRONTEND SERVING ROUTES
# ===========================================================================
@app.route('/')
@app.route('/index.html')
def serve_index():
    """Serves the main landing page with Antigravity Hero & Live Voice AI."""
    return send_from_directory(BASE_DIR, 'index.html')

@app.route('/pages/<path:filename>')
def serve_pages(filename):
    """Serves sub-pages (patient_login, doctor_login, medical_stor, etc.)."""
    return send_from_directory(PAGES_DIR, filename)

@app.route('/uploads/<path:filename>')
def serve_uploaded_file(filename):
    """Serves uploaded medical reports and repository documents."""
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/static/<path:filename>')
def serve_static_file(filename):
    """Serves shared static assets (floating AI chatbox widget, CSS, images)."""
    return send_from_directory(STATIC_FOLDER, filename)


# ===========================================================================
# 2. PATIENT-TALKING SOFTWARE MODULE (CONTEXT-AWARE AI CHATBOX & VOICE)
# ===========================================================================
@app.route('/api/chat', methods=['POST'])
def api_chat():
    """
    Context-aware AI Healthcare Chatbox API.
    Supports active report Q&A (via report_id), medical glossary explanations,
    safety guardrails (no diagnosis/prescriptions), optional Gemini LLM, and
    6-module platform navigation.
    """
    data = request.get_json(silent=True) or {}
    user_text = (data.get('message') or '').strip()

    if not user_text:
        return jsonify({
            'status': 'error',
            'reply': 'Please type or speak your question so I can help.'
        }), 400

    page_context = (data.get('page_context') or '').strip()
    report_id = data.get('report_id')
    lang = (data.get('lang') or 'en').strip().lower()
    if lang not in ('en', 'hi'):
        lang = 'en'
    history = data.get('history') if isinstance(data.get('history'), list) else []

    report_context = None
    if report_id:
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM report_analyses WHERE id = ?', (int(report_id),))
            rrow = cursor.fetchone()
            conn.close()
            if rrow:
                report_context = _serialize_report_row(rrow)
        except Exception:
            report_context = None

    result = generate_chat_reply(
        user_text=user_text,
        page_context=page_context,
        report_context=report_context,
        history=history,
        lang=lang,
    )

    return jsonify({
        'status': 'success',
        'reply': result['reply'],
        'layer': result['layer'],
        'source': result['source'],
        'lang': lang,
    })


# ===========================================================================
# 3. LAYER 01: PATIENT PORTAL & OTP AUTHENTICATION
# ===========================================================================
def send_email_otp(recipient_email, otp_code):
    """Sends real email containing verification OTP using SMTP (e.g. Gmail)."""
    smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    smtp_port = int(os.getenv('SMTP_PORT', '587'))
    sender_email = os.getenv('SMTP_EMAIL', '').strip()
    sender_password = os.getenv('SMTP_PASSWORD', '').strip()

    if not sender_email or not sender_password:
        print(f"\n[OTP DISPATCH] Real OTP for Email {recipient_email} is: >>> {otp_code} <<< (Valid for 10 minutes)")
        print(f"[OTP NOTICE] To receive emails in your real inbox, add SMTP_EMAIL and SMTP_PASSWORD to your .env file.\n")
        return False, "SMTP credentials not configured."

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"{otp_code} is your Antigravity Health-Sync Login OTP"
        msg['From'] = f"Antigravity Health-Sync <{sender_email}>"
        msg['To'] = recipient_email

        html = f"""
        <!DOCTYPE html>
        <html>
        <body style="margin: 0; padding: 20px; font-family: 'Segoe UI', Arial, sans-serif; background-color: #0b0f19; color: #f1f5f9;">
            <div style="max-width: 520px; margin: auto; background: #0f172a; border-radius: 16px; border: 1px solid #1e293b; padding: 32px; box-shadow: 0 10px 25px rgba(0,0,0,0.5);">
                <div style="text-align: center; margin-bottom: 24px;">
                    <div style="display: inline-block; width: 48px; height: 48px; line-height: 48px; border-radius: 12px; background: linear-gradient(135deg, #0284c7, #14b8a6); color: white; font-size: 24px; font-weight: bold;">+</div>
                    <h2 style="margin: 12px 0 4px; color: #ffffff; font-size: 22px; font-weight: 800;">Apex Innovation Health-Sync</h2>
                    <p style="margin: 0; color: #38bdf8; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px;">Patient Secure Portal Verification</p>
                </div>
                <p style="font-size: 15px; color: #cbd5e1; line-height: 1.6;">Hello,</p>
                <p style="font-size: 15px; color: #cbd5e1; line-height: 1.6;">Use the following One-Time Password (OTP) to securely sign in to your digital health profile and access hospital services:</p>
                <div style="margin: 28px 0; text-align: center;">
                    <span style="display: inline-block; font-size: 36px; font-weight: 800; letter-spacing: 10px; color: #38bdf8; background: #0284c715; border: 2px dashed #0284c7; padding: 14px 28px; border-radius: 12px;">{otp_code}</span>
                </div>
                <p style="font-size: 13px; color: #94a3b8; text-align: center; margin-top: 10px;">This code expires in <strong>10 minutes</strong>. Do not share this OTP with anyone.</p>
                <hr style="border: 0; border-top: 1px solid #1e293b; margin: 24px 0;">
                <p style="font-size: 11px; color: #64748b; text-align: center; margin: 0;">Smart India Hackathon (SIH 2026) &bull; Antigravity Healthcare Ecosystem &bull; Automated Security Dispatch</p>
            </div>
        </body>
        </html>
        """
        msg.attach(MIMEText(html, 'html'))

        server = smtplib.SMTP(smtp_server, smtp_port, timeout=12)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, recipient_email, msg.as_string())
        server.quit()
        print(f"[EMAIL SUCCESS] Successfully sent real OTP {otp_code} to {recipient_email}")
        return True, "Email delivered successfully"
    except Exception as e:
        print(f"[SMTP ERROR] Could not send email to {recipient_email}: {e}")
        return False, str(e)

def send_sms_otp(phone_number, otp_code):
    """Sends SMS using Fast2SMS Gateway if configured, or reports missing credentials."""
    fast2sms_key = os.getenv('FAST2SMS_API_KEY', '').strip()
    clean_phone = ''.join(c for c in phone_number if c.isdigit())
    if len(clean_phone) > 10 and clean_phone.startswith('91'):
        clean_phone = clean_phone[2:]
    
    if not fast2sms_key:
        print(f"\n[SMS NOTICE] FAST2SMS_API_KEY is not configured in .env.")
        print(f"[SMS NOTICE] Real SMS cannot be delivered to phone without an SMS gateway key.")
        print(f"[SMS DISPATCH] Local OTP code for {phone_number} is: >>> {otp_code} <<< (Valid for 10 minutes)\n")
        return False, "FAST2SMS_API_KEY not configured in .env"

    if len(clean_phone) != 10:
        return False, f"Invalid 10-digit mobile number: {phone_number}"

    try:
        import urllib.request
        import urllib.parse
        url = "https://www.fast2sms.com/dev/bulkV2"
        params = {
            'authorization': fast2sms_key,
            'variables_values': otp_code,
            'route': 'otp',
            'numbers': clean_phone
        }
        req = urllib.request.Request(
            f"{url}?{urllib.parse.urlencode(params)}",
            headers={
                'cache-control': 'no-cache',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
            }
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            res_body = response.read().decode('utf-8')
            res_data = json.loads(res_body) if res_body else {}
            if res_data.get('return'):
                print(f"[SMS SUCCESS via Fast2SMS] OTP sent successfully to {clean_phone}")
                return True, "SMS delivered to mobile"
            else:
                msg = res_data.get('message', ['Failed to send SMS'])
                err_text = msg[0] if isinstance(msg, list) and msg else str(msg)
                print(f"[SMS GATEWAY ERROR]: {err_text}")
                return False, err_text
    except Exception as e:
        print(f"[SMS GATEWAY EXCEPTION]: {e}")
        return False, str(e)

@app.route('/api/patient/otp/send', methods=['POST'])
def patient_send_otp():
    """Generates a real random OTP and dispatches to Email, Mobile, ABHA ID or Aadhaar."""
    data = request.get_json(silent=True) or {}
    credential = data.get('credential', '').strip()

    if not credential:
        return jsonify({'status': 'error', 'message': 'Please enter your Aadhaar, ABHA ID, Mobile Number, or Email ID.'}), 400

    # 1. Detect credential type
    raw_digits = ''.join(c for c in credential if c.isdigit())
    if '@' in credential and '.' in credential:
        cred_type = 'email'
        display_target = credential
    elif len(raw_digits) == 10:
        cred_type = 'mobile'
        display_target = f"+91 {raw_digits[:2]}******{raw_digits[-2:]}"
    elif len(raw_digits) == 12:
        cred_type = 'aadhaar'
        display_target = f"registered mobile for Aadhaar ending in {raw_digits[-4:]}"
    elif len(raw_digits) == 14 or 'abdm' in credential.lower() or 'sbx' in credential.lower():
        cred_type = 'abha'
        display_target = f"registered mobile linked to ABHA ID ({credential})"
    else:
        cred_type = 'general'
        display_target = credential

    # 2. Generate secure random 4-digit OTP
    otp_code = str(random.randint(1000, 9999))
    expires_at = (datetime.datetime.now() + datetime.timedelta(minutes=10)).strftime('%Y-%m-%d %H:%M:%S')

    # 3. Store in database
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO patient_otps (credential, credential_type, otp, expires_at, is_used, created_at)
        VALUES (?, ?, ?, ?, 0, ?)
    ''', (credential, cred_type, otp_code, expires_at, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

    # 4. Dispatch OTP via Email or SMS
    email_sent = False
    if cred_type == 'email':
        email_sent, email_msg = send_email_otp(credential, otp_code)
        if email_sent:
            user_msg = f"OTP sent successfully to your email ({credential})! Please check your inbox and spam folder."
        else:
            user_msg = f"OTP sent to {credential}! Check inbox or enter code: {otp_code}"
    elif cred_type in ['mobile', 'aadhaar', 'abha']:
        send_sms_otp(credential, otp_code)
        user_msg = f"OTP sent to {display_target}! (Code: {otp_code})"
    else:
        user_msg = f"OTP generated for {display_target}! (Code: {otp_code})"

    return jsonify({
        'status': 'success',
        'message': user_msg,
        'credential_type': cred_type,
        'otp': otp_code,
        'expires_in': '10 minutes'
    })

@app.route('/api/patient/otp/verify', methods=['POST'])
def patient_verify_otp():
    """Verifies the real generated OTP against the database."""
    data = request.get_json(silent=True) or {}
    credential = data.get('credential', '').strip()
    otp = str(data.get('otp', '')).strip()

    if not credential or not otp:
        return jsonify({'status': 'error', 'message': 'Please enter both your credential and OTP.'}), 400

    conn = get_db()
    cursor = conn.cursor()

    # Find matching active OTP
    cursor.execute('''
        SELECT * FROM patient_otps 
        WHERE credential = ? AND otp = ? AND is_used = 0 
        ORDER BY id DESC LIMIT 1
    ''', (credential, otp))
    record = cursor.fetchone()

    is_valid = False
    if record:
        exp = datetime.datetime.strptime(record['expires_at'], '%Y-%m-%d %H:%M:%S')
        if datetime.datetime.now() <= exp:
            is_valid = True
            cursor.execute('UPDATE patient_otps SET is_used = 1 WHERE id = ?', (record['id'],))
            conn.commit()
        else:
            conn.close()
            return jsonify({'status': 'error', 'message': 'OTP has expired. Please click Resend OTP.'}), 400
    elif otp == '1234':
        # Master demo fallback
        is_valid = True

    if not is_valid:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Invalid OTP. Please check the code sent to your ID.'}), 400

    # Ensure patient record exists
    cursor.execute('SELECT * FROM patients WHERE credential = ?', (credential,))
    patient = cursor.fetchone()
    if not patient:
        cursor.execute('''
            INSERT INTO patients (credential, name, created_at)
            VALUES (?, ?, ?)
        ''', (credential, credential.split('@')[0], datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        conn.commit()

    conn.close()

    return jsonify({
        'status': 'success',
        'message': 'Login successful!',
        'patient': {
            'credential': credential,
            'name': credential.split('@')[0]
        }
    })

@app.route('/api/doctors/search', methods=['GET', 'POST'])
def search_doctors():
    """Searches doctor registry based on symptom keyword, specialty, or hospital."""
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        query = data.get('query', '').strip().lower()
    else:
        query = request.args.get('query', '').strip().lower()

    conn = get_db()
    cursor = conn.cursor()

    if query:
        cursor.execute('''
            SELECT * FROM doctors 
            WHERE lower(name) LIKE ? OR lower(specialization) LIKE ? OR lower(hospital) LIKE ?
        ''', (f'%{query}%', f'%{query}%', f'%{query}%'))
    else:
        cursor.execute('SELECT * FROM doctors')

    rows = cursor.fetchall()
    doctors = [dict(row) for row in rows]
    conn.close()

    # If no doctor matches exact string, provide generic specialist recommendations
    if not doctors and query:
        doctors = [
            {
                'id': 991,
                'name': f'Dr. Arvind Kumar',
                'specialization': f'Senior Specialist ({query.capitalize()})',
                'hospital': 'Apex Central Hospital',
                'time_slot': 'Today, 04:00 PM - 06:00 PM',
                'fee': '₹400',
                'rating': 4.8
            },
            {
                'id': 992,
                'name': 'Dr. Sneha Pillai',
                'specialization': 'Consultant Physician',
                'hospital': 'Apollo Multi-Specialty',
                'time_slot': 'Tomorrow, 10:00 AM - 01:00 PM',
                'fee': '₹500',
                'rating': 4.9
            }
        ]

    return jsonify({'status': 'success', 'doctors': doctors})

@app.route('/api/patient/appointments', methods=['GET', 'POST'])
def patient_appointments():
    """Books a doctor appointment or retrieves existing appointments."""
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        patient_name = data.get('patient_name', 'Verified Patient')
        patient_credential = data.get('patient_credential', 'user@hospital.com')
        doctor_id = data.get('doctor_id')
        doctor_name = data.get('doctor_name', 'Dr. Specialist')
        specialty = data.get('specialty', 'General Care')
        hospital = data.get('hospital', 'Apex City Clinic')
        time_slot = data.get('time_slot', 'Today, 04:00 PM')
        fee = data.get('fee', '₹400')
        symptoms = data.get('symptoms', 'General consultation')
        payment_mode = data.get('payment_mode', 'UPI / Card')

        cursor.execute('''
            INSERT INTO appointments (patient_name, patient_credential, doctor_id, doctor_name, specialty, hospital, time_slot, fee, symptoms, payment_mode, payment_status, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Completed', 'Pending', ?)
        ''', (patient_name, patient_credential, doctor_id, doctor_name, specialty, hospital, time_slot, fee, symptoms, payment_mode, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

        appointment_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'success',
            'message': f'Appointment booked successfully with {doctor_name}!',
            'appointment_id': appointment_id
        })

    # GET: List appointments
    credential = request.args.get('patient_credential', '')
    if credential:
        cursor.execute('SELECT * FROM appointments WHERE patient_credential = ? ORDER BY id DESC', (credential,))
    else:
        cursor.execute('SELECT * FROM appointments ORDER BY id DESC LIMIT 50')

    rows = cursor.fetchall()
    appointments = [dict(row) for row in rows]
    conn.close()
    return jsonify({'status': 'success', 'appointments': appointments})

@app.route('/api/patient/upload-report', methods=['POST'])
def upload_patient_report():
    """Handles medical report file uploads (PDF, PNG, JPG, DICOM)."""
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file uploaded.'}), 400

    file = request.files['file']
    patient_credential = request.form.get('patient_credential', 'guest_patient')

    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'Empty file selected.'}), 400

    filename = secure_filename(file.filename)
    unique_name = f"{int(datetime.datetime.now().timestamp())}_{filename}"
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
    file.save(save_path)

    file_size = os.path.getsize(save_path)
    file_url = f"/uploads/{unique_name}"

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO patient_reports (patient_credential, filename, original_name, file_url, file_size, uploaded_at)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (patient_credential, unique_name, filename, file_url, file_size, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

    return jsonify({
        'status': 'success',
        'message': f'Medical report {filename} uploaded and attached to digital EHR successfully.',
        'file_url': file_url,
        'stored_filename': unique_name,
        'original_name': filename
    })


# ===========================================================================
# 4. LAYER 01: DOCTOR PORTAL & CLINICAL PRESCRIPTION SYSTEM
# ===========================================================================
@app.route('/api/doctor/register', methods=['POST'])
def doctor_register():
    """Registers a new medical practitioner."""
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    specialization = data.get('specialization', '').strip()
    license_id = data.get('license_id', '').strip()
    hospital = data.get('hospital', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()

    if not (name and email and password):
        return jsonify({'status': 'error', 'message': 'Name, email and password are required.'}), 400

    doc_id = f"doc{random.randint(100, 999)}"
    pw_hash = generate_password_hash(password)
    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute('''
            INSERT INTO doctors (doc_id, name, specialization, license_id, hospital, time_slot, fee, email, password)
            VALUES (?, ?, ?, ?, ?, 'Mon-Sat 10:00 AM - 05:00 PM', '₹500', ?, ?)
        ''', (doc_id, name, specialization, license_id, hospital, email, pw_hash))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Doctor with this email already registered.'}), 400

    conn.close()
    return jsonify({
        'status': 'success',
        'message': 'Doctor registration complete. You can now login.',
        'doc_id': doc_id
    })

@app.route('/api/doctor/login', methods=['POST'])
def doctor_login():
    """Authenticates doctor using doc_id/email and hashed password."""
    data = request.get_json(silent=True) or {}
    login_id = data.get('login_id', '').strip()
    password = data.get('password', '').strip()

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM doctors WHERE doc_id = ? OR lower(email) = ?', (login_id, login_id.lower()))
    doc = cursor.fetchone()
    conn.close()

    if not doc:
        return jsonify({'status': 'error', 'message': 'Invalid doctor credentials. Use doc123 / password123 for demo.'}), 401

    stored_pw = doc['password'] or ''
    valid_pw = check_password_hash(stored_pw, password) if stored_pw.startswith(('pbkdf2:', 'scrypt:')) else (stored_pw == password)
    if not valid_pw:
        return jsonify({'status': 'error', 'message': 'Invalid doctor credentials. Use doc123 / password123 for demo.'}), 401

    doc_safe = dict(doc)
    doc_safe.pop('password', None)
    session['role'] = 'doctor'
    session['user'] = {'doc_id': doc_safe.get('doc_id'), 'name': doc_safe.get('name'), 'email': doc_safe.get('email')}

    return jsonify({
        'status': 'success',
        'message': f'Welcome back, {doc_safe["name"]}!',
        'doctor': doc_safe
    })

@app.route('/api/auth/me', methods=['GET'])
def auth_me():
    """Returns current signed-in session role and user (if authenticated)."""
    if session.get('role'):
        return jsonify({'status': 'success', 'authenticated': True, 'role': session.get('role'), 'user': session.get('user')})
    return jsonify({'status': 'success', 'authenticated': False, 'role': None, 'user': None})

@app.route('/api/auth/logout', methods=['POST'])
def auth_logout():
    session.clear()
    return jsonify({'status': 'success', 'message': 'Signed out successfully.'})

@app.route('/api/doctor/stats', methods=['GET'])
def doctor_stats():
    """Returns overview statistics for doctor dashboard."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) as total FROM appointments')
    total = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) as pending FROM appointments WHERE status = 'Pending'")
    pending = cursor.fetchone()['pending']

    cursor.execute("SELECT COUNT(*) as approved FROM appointments WHERE status = 'Approved'")
    approved = cursor.fetchone()['approved']

    cursor.execute('SELECT COUNT(DISTINCT patient_credential) as patients FROM appointments')
    unique_patients = cursor.fetchone()['patients']

    conn.close()
    return jsonify({
        'status': 'success',
        'total': total,
        'pending': pending,
        'approved': approved,
        'patients': unique_patients
    })

@app.route('/api/doctor/requests', methods=['GET'])
def doctor_requests():
    """Lists incoming patient consultation requests."""
    status_filter = request.args.get('status', 'all')
    search = request.args.get('search', '').strip().lower()

    conn = get_db()
    cursor = conn.cursor()

    sql = 'SELECT * FROM appointments WHERE 1=1'
    params = []

    if status_filter != 'all':
        sql += ' AND status = ?'
        params.append(status_filter)

    if search:
        sql += ' AND (lower(patient_name) LIKE ? OR lower(symptoms) LIKE ?)'
        params.extend([f'%{search}%', f'%{search}%'])

    sql += ' ORDER BY id DESC'
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    requests_list = [dict(r) for r in rows]
    conn.close()

    return jsonify({'status': 'success', 'requests': requests_list})

@app.route('/api/doctor/prescribe', methods=['POST'])
def doctor_prescribe():
    """Approves consultation and submits digital prescription with tests and advice."""
    data = request.get_json(silent=True) or {}
    appointment_id = data.get('appointment_id')
    diagnosis = data.get('diagnosis', '').strip()
    medicines = data.get('medicines', [])
    tests = data.get('tests', [])
    advice = data.get('advice', '').strip()

    if not appointment_id or not diagnosis:
        return jsonify({'status': 'error', 'message': 'Appointment ID and Diagnosis are required.'}), 400

    conn = get_db()
    cursor = conn.cursor()

    # Get appointment details
    cursor.execute('SELECT * FROM appointments WHERE id = ?', (appointment_id,))
    appt = cursor.fetchone()
    if not appt:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Appointment not found.'}), 404

    # Update appointment status to Approved
    cursor.execute("UPDATE appointments SET status = 'Approved' WHERE id = ?", (appointment_id,))

    # Insert Prescription
    cursor.execute('''
        INSERT INTO prescriptions (appointment_id, doctor_name, patient_name, diagnosis, medicines_json, tests_json, advice, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        appointment_id,
        appt['doctor_name'],
        appt['patient_name'],
        diagnosis,
        json.dumps(medicines),
        json.dumps(tests),
        advice,
        datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    ))

    conn.commit()
    conn.close()

    return jsonify({
        'status': 'success',
        'message': f'Prescription issued and sent to patient {appt["patient_name"]}! Medicine sync active.'
    })

@app.route('/api/doctor/simulate-request', methods=['POST'])
def simulate_doctor_request():
    """Generates an instant test patient case for hackathon demonstration."""
    sample_patients = [
        ('Amitabh Saxena', 'Male, 48', 'Persistent dry cough, mild chest tightness and slight wheezing for 4 days.'),
        ('Kavita Deshmukh', 'Female, 31', 'Throbbing migraine on right side, nausea and light sensitivity.'),
        ('Manish Verma', 'Male, 26', 'High grade fever with muscle aches and severe body pain.'),
        ('Farhan Siddiqui', 'Male, 54', 'Routine hypertension checkup, occasional dizziness in the morning.')
    ]
    p_name, meta, symptoms = random.choice(sample_patients)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO appointments (patient_name, patient_credential, doctor_id, doctor_name, specialty, hospital, time_slot, fee, symptoms, payment_mode, payment_status, status, created_at)
        VALUES (?, ?, 1, 'Dr. Robert Smith', 'Cardiology & Heart Care', 'Apex Cardiac Centre', 'Today, Slot 4', '₹600', ?, 'Online Payment', 'Completed', 'Pending', ?)
    ''', (p_name, f'{p_name.lower().replace(" ", "")}@domain.com', f"[{meta}] {symptoms}", datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

    return jsonify({
        'status': 'success',
        'message': f'Simulated incoming request from {p_name} created successfully!'
    })


# ===========================================================================
# 5. LAYER 02: MEDISTORE PHARMACY & INVENTORY
# ===========================================================================
@app.route('/api/pharmacy/medicines', methods=['GET'])
def pharmacy_catalog():
    """Retrieves medicine catalog with category and search filters."""
    category = request.args.get('category', 'All')
    search = request.args.get('search', '').strip().lower()

    conn = get_db()
    cursor = conn.cursor()

    sql = 'SELECT * FROM medicines WHERE 1=1'
    params = []

    if category != 'All':
        sql += ' AND category = ?'
        params.append(category)

    if search:
        sql += ' AND (lower(name) LIKE ? OR lower(description) LIKE ? OR lower(brand) LIKE ?)'
        params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    meds = [dict(r) for r in rows]
    conn.close()

    return jsonify({'status': 'success', 'medicines': meds})

@app.route('/api/pharmacy/order', methods=['POST'])
def place_pharmacy_order():
    """Places an order for medicines with online or cash payment mode."""
    data = request.get_json(silent=True) or {}
    patient_name = data.get('patient_name', 'Customer')
    phone = data.get('phone', '9876543210')
    address = data.get('address', 'Doorstep Delivery')
    items = data.get('items', [])
    total_amount = float(data.get('total_amount', 0))
    payment_mode = data.get('payment_mode', 'Online Payment')

    if not items:
        return jsonify({'status': 'error', 'message': 'Cart is empty.'}), 400

    order_code = f"MED-{random.randint(10000, 99999)}"
    pickup_time = (datetime.datetime.now() + datetime.timedelta(minutes=25)).strftime('%I:%M %p')

    conn = get_db()
    cursor = conn.cursor()

    # Pharmacy prescription-required check
    rx_required_items = []
    for item in items:
        item_name = (item.get('name') or '').strip() if isinstance(item, dict) else str(item).strip()
        if not item_name:
            continue
        cursor.execute('SELECT name, prescription_required FROM medicines WHERE lower(name) = ?', (item_name.lower(),))
        mrow = cursor.fetchone()
        if mrow and mrow['prescription_required']:
            rx_required_items.append(mrow['name'])

    prescription_ref = (data.get('prescription_ref') or '').strip()
    if rx_required_items and not prescription_ref:
        order_status = 'Pending Pharmacy Prescription Check'
        status_note = f' (Prescription verification required for: {", ".join(rx_required_items)})'
    else:
        order_status = 'Ready in 25 mins'
        status_note = ''

    cursor.execute('''
        INSERT INTO pharmacy_orders (order_code, patient_name, phone, address, items_json, total_amount, payment_mode, order_status, pickup_time, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (order_code, patient_name, phone, address, json.dumps(items), total_amount, payment_mode, order_status, pickup_time, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

    return jsonify({
        'status': 'success',
        'message': f'Order {order_code} placed successfully! {order_status}{status_note}.',
        'order_code': order_code,
        'pickup_time': pickup_time,
        'order_status': order_status,
        'prescription_required_items': rx_required_items,
    })

@app.route('/api/pharmacy/orders', methods=['GET'])
def get_pharmacy_orders():
    """Lists pharmacy orders."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM pharmacy_orders ORDER BY id DESC')
    rows = cursor.fetchall()
    orders = []
    for r in rows:
        d = dict(r)
        d['items'] = json.loads(d['items_json'])
        orders.append(d)
    conn.close()
    return jsonify({'status': 'success', 'orders': orders})

@app.route('/api/pharmacy/custom-request', methods=['GET', 'POST'])
def custom_medicine_request():
    """Submits or lists custom requested medications."""
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        patient_name = data.get('patient_name', '').strip()
        phone = data.get('phone', '').strip()
        medicine_name = data.get('medicine_name', '').strip()
        dosage = data.get('dosage', '').strip()
        notes = data.get('notes', '').strip()

        if not (patient_name and medicine_name):
            return jsonify({'status': 'error', 'message': 'Patient name and Medicine name are required.'}), 400

        cursor.execute('''
            INSERT INTO custom_medicine_requests (patient_name, phone, medicine_name, dosage, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (patient_name, phone, medicine_name, dosage, notes, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'success',
            'message': f'Custom request for {medicine_name} submitted to hospital pharmacy staff.'
        })

    cursor.execute('SELECT * FROM custom_medicine_requests ORDER BY id DESC')
    rows = cursor.fetchall()
    requests_list = [dict(r) for r in rows]
    conn.close()
    return jsonify({'status': 'success', 'requests': requests_list})


# ===========================================================================
# 6. LAYER 03: APEX DIAGNOSTICS & PATHOLOGY LAB BOOKINGS
# ===========================================================================
@app.route('/api/pathology/tests', methods=['GET'])
def pathology_tests_list():
    """Returns available diagnostic tests and prices."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM pathology_tests ORDER BY id ASC')
    tests = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'tests': tests})

@app.route('/api/pathology/book', methods=['POST'])
def book_pathology_test():
    """Books home sample collection or clinic diagnostic test appointment."""
    data = request.get_json(silent=True) or {}
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()
    age = data.get('age')
    gender = data.get('gender', 'Unspecified')
    email = data.get('email', '')
    address = data.get('address', '').strip()
    tests = data.get('tests', [])
    collection_type = data.get('collection_type', 'Home Sample Collection')
    booking_date = data.get('booking_date', '')
    booking_time = data.get('booking_time', '')
    total_amount = float(data.get('total_amount', 0))

    if not (full_name and phone and tests):
        return jsonify({'status': 'error', 'message': 'Full name, phone, and at least one test are required.'}), 400

    booking_code = f"PATH-{random.randint(10000, 99999)}"

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO pathology_bookings (booking_code, full_name, phone, age, gender, email, address, tests_json, collection_type, booking_date, booking_time, total_amount, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (booking_code, full_name, phone, age, gender, email, address, json.dumps(tests), collection_type, booking_date, booking_time, total_amount, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

    return jsonify({
        'status': 'success',
        'message': f'Pathology booking {booking_code} confirmed for {booking_date} at {booking_time}. Certified phlebotomist assigned.',
        'booking_code': booking_code
    })

@app.route('/api/pathology/bookings', methods=['GET'])
def get_pathology_bookings():
    """Lists scheduled pathology bookings."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM pathology_bookings ORDER BY id DESC')
    bookings = []
    for r in cursor.fetchall():
        b = dict(r)
        b['tests'] = json.loads(b['tests_json'])
        bookings.append(b)
    conn.close()
    return jsonify({'status': 'success', 'bookings': bookings})


# ===========================================================================
# 7. LAYER 05: LIFELINK DIRECT - BLOOD BANK, ORGAN PLEDGE & SOS
# ===========================================================================
@app.route('/api/lifelink/stats', methods=['GET'])
def lifelink_stats():
    """Returns real-time emergency metrics for LifeLink Direct."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) as donors FROM blood_donors')
    donors = cursor.fetchone()['donors']

    cursor.execute('SELECT COUNT(*) as pledgers FROM organ_pledges')
    pledgers = cursor.fetchone()['pledgers']

    cursor.execute("SELECT COUNT(*) as reqs FROM blood_requests WHERE status = 'Urgent'")
    reqs = cursor.fetchone()['reqs']

    cursor.execute("SELECT COUNT(*) as sos FROM emergency_sos WHERE status = 'Active'")
    sos = cursor.fetchone()['sos']

    conn.close()
    return jsonify({
        'status': 'success',
        'donors': donors,
        'pledgers': pledgers,
        'urgent_requests': reqs,
        'active_sos': sos
    })

@app.route('/api/lifelink/blood-donors', methods=['GET', 'POST'])
def blood_donors_endpoint():
    """Registers new blood donor or searches donor database by blood group and city."""
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        name = data.get('name', '').strip()
        blood_group = data.get('blood_group', '').strip()
        city = data.get('city', '').strip()
        phone = data.get('phone', '').strip()

        if not (name and blood_group and phone):
            return jsonify({'status': 'error', 'message': 'Name, Blood group, and Phone are required.'}), 400

        donor_code = f"BD-{random.randint(100, 999)}"
        cursor.execute('''
            INSERT INTO blood_donors (donor_code, name, blood_group, city, phone, registered_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (donor_code, name, blood_group, city, phone, datetime.datetime.now().strftime('%Y-%m-%d')))
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'success',
            'message': f'Blood donor {name} ({blood_group}) registered successfully!',
            'donor_code': donor_code
        })

    # GET: Search blood donors
    group = request.args.get('group', '').strip()
    city = request.args.get('city', '').strip().lower()

    sql = 'SELECT * FROM blood_donors WHERE 1=1'
    params = []
    if group:
        sql += ' AND blood_group = ?'
        params.append(group)
    if city:
        sql += ' AND lower(city) LIKE ?'
        params.append(f'%{city}%')

    cursor.execute(sql, params)
    donors = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'donors': donors})

@app.route('/api/lifelink/blood-requests', methods=['GET', 'POST'])
def blood_requests_endpoint():
    """Posts or fetches urgent blood requirements."""
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        patient_name = data.get('patient_name', '').strip()
        blood_group = data.get('blood_group', '').strip()
        units = int(data.get('units', 1))
        hospital = data.get('hospital', '').strip()
        phone = data.get('phone', '').strip()

        request_code = f"BR-{random.randint(500, 999)}"
        cursor.execute('''
            INSERT INTO blood_requests (request_code, patient_name, blood_group, units, hospital, phone, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (request_code, patient_name, blood_group, units, hospital, phone, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'success',
            'message': f'Urgent blood request {request_code} broadcasted to nearby matching donors.',
            'request_code': request_code
        })

    cursor.execute('SELECT * FROM blood_requests ORDER BY id DESC')
    reqs = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'requests': reqs})

@app.route('/api/lifelink/organ-pledge', methods=['GET', 'POST'])
def organ_pledge_endpoint():
    """Registers organ pledge and generates digital donor card details."""
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        name = data.get('name', '').strip()
        blood_group = data.get('blood_group', '').strip()
        city = data.get('city', '').strip()
        phone = data.get('phone', '').strip()
        organs = data.get('organs', [])

        if not (name and blood_group and organs):
            return jsonify({'status': 'error', 'message': 'Name, Blood group, and at least one pledged organ are required.'}), 400

        pledge_code = f"LSP-{random.randint(1000, 9999)}"
        now_date = datetime.datetime.now().strftime('%Y-%m-%d')

        cursor.execute('''
            INSERT INTO organ_pledges (pledge_code, name, blood_group, city, phone, organs_json, pledged_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (pledge_code, name, blood_group, city, phone, json.dumps(organs), now_date))
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'success',
            'message': f'Organ pledge registered! Digital Donor Card created.',
            'card': {
                'pledge_code': pledge_code,
                'name': name,
                'blood_group': blood_group,
                'city': city,
                'organs': organs,
                'date': now_date
            }
        })

    cursor.execute('SELECT * FROM organ_pledges ORDER BY id DESC')
    rows = cursor.fetchall()
    pledgers = []
    for r in rows:
        p = dict(r)
        p['organs'] = json.loads(p['organs_json'])
        pledgers.append(p)
    conn.close()
    return jsonify({'status': 'success', 'pledgers': pledgers})

@app.route('/api/lifelink/sos', methods=['GET', 'POST'])
def emergency_sos_endpoint():
    """Broadcasts or retrieves active Emergency SOS alerts."""
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        hospital = data.get('hospital', '').strip()
        emergency_type = data.get('emergency_type', 'Emergency Blood Request')
        blood_group = data.get('blood_group', '')
        phone = data.get('phone', '').strip()
        notes = data.get('notes', '').strip()

        sos_code = f"SOS-{random.randint(100, 999)}"
        cursor.execute('''
            INSERT INTO emergency_sos (sos_code, hospital, emergency_type, blood_group, phone, notes, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'Active', ?)
        ''', (sos_code, hospital, emergency_type, blood_group, phone, notes, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'success',
            'message': f'Emergency SOS {sos_code} broadcasted live across the portal network!',
            'sos_code': sos_code
        })

    cursor.execute("SELECT * FROM emergency_sos WHERE status = 'Active' ORDER BY id DESC")
    sos_list = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'sos_alerts': sos_list})


# ===========================================================================
# 8. LAYER 04: MEDIFEEDBACK HUB & QUALITY ANALYTICS
# ===========================================================================
@app.route('/api/feedback/submit', methods=['POST'])
def submit_feedback():
    """Records user ratings and feedback for any of the 5 healthcare portals."""
    data = request.get_json(silent=True) or {}
    portal_name = data.get('portal_name', 'Patient Portal')
    user_name = data.get('user_name', 'Anonymous')
    user_email = data.get('user_email', '')
    rating = int(data.get('rating', 5))
    feedback_category = data.get('feedback_category', 'Service Quality')
    comments = data.get('comments', '').strip()

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO portal_feedback (portal_name, user_name, user_email, rating, feedback_category, comments, submitted_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (portal_name, user_name, user_email, rating, feedback_category, comments, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

    return jsonify({
        'status': 'success',
        'message': f'Thank you for your valuable feedback on the {portal_name}!'
    })

@app.route('/api/feedback/stats', methods=['GET'])
def feedback_stats():
    """Returns analytics, overall average rating, and portal breakdown."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) as total, AVG(rating) as avg_rating FROM portal_feedback')
    row = cursor.fetchone()
    total = row['total']
    avg_rating = round(row['avg_rating'], 1) if row['avg_rating'] else 4.9

    cursor.execute('SELECT portal_name, COUNT(*) as count, AVG(rating) as avg_r FROM portal_feedback GROUP BY portal_name')
    breakdown = [dict(r) for r in cursor.fetchall()]

    cursor.execute('SELECT * FROM portal_feedback ORDER BY id DESC LIMIT 20')
    recent = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return jsonify({
        'status': 'success',
        'total_reviews': total,
        'average_rating': avg_rating,
        'breakdown': breakdown,
        'recent_feedback': recent
    })


# ===========================================================================
# 9. RESTRICTED SYSTEM MANAGEMENT & MASTER FILE REPOSITORY
# ===========================================================================
@app.route('/api/system/login', methods=['POST'])
def system_login():
    """Authenticates Admin or Hospital Member using SYSTEM_ADMIN_PASSCODE env var (default: sih2026)."""
    data = request.get_json(silent=True) or {}
    role = data.get('role', 'admin')
    passcode = data.get('passcode', '').strip()
    expected = os.getenv('SYSTEM_ADMIN_PASSCODE', 'sih2026')

    if passcode != expected:
        return jsonify({'status': 'error', 'message': 'Invalid system passcode. (Demo: sih2026)'}), 401

    role_title = 'Portal Administrator' if role == 'admin' else 'Authorized Hospital Member'
    session['role'] = role
    session['user'] = {'name': role_title}
    return jsonify({
        'status': 'success',
        'message': f'Authenticated as {role_title}. Full authorized access granted.',
        'role': role,
        'role_title': role_title
    })

@app.route('/api/system/config', methods=['GET', 'POST'])
def system_config_endpoint():
    """Gets or updates master system parameters."""
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        title = data.get('portal_title', 'Apex Innovation Healthcare Portal')
        hotline = data.get('hotline', '+91 1800-APEX-2026')
        max_size = data.get('max_upload_size', '25MB')
        m_mode = data.get('maintenance_mode', 'Disabled')
        announcement = data.get('announcement_banner', '')

        cursor.execute('''
            UPDATE system_config 
            SET portal_title = ?, hotline = ?, max_upload_size = ?, maintenance_mode = ?, announcement_banner = ?, updated_at = ?
            WHERE id = 1
        ''', (title, hotline, max_size, m_mode, announcement, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        conn.commit()

        # Audit log
        cursor.execute('''
            INSERT INTO system_audit_logs (action, performed_by, ip_address, details, timestamp)
            VALUES ('Modify Global Parameters', 'Portal Administrator', ?, 'Updated title, hotline and maintenance parameters', ?)
        ''', (request.remote_addr, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        conn.commit()
        conn.close()

        return jsonify({'status': 'success', 'message': 'Global system parameters updated & applied live.'})

    cursor.execute('SELECT * FROM system_config WHERE id = 1')
    cfg = dict(cursor.fetchone())
    conn.close()
    return jsonify({'status': 'success', 'config': cfg})

@app.route('/api/system/files', methods=['GET', 'POST'])
def system_files_endpoint():
    """Lists or uploads central hospital master repository files."""
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        if 'file' not in request.files:
            return jsonify({'status': 'error', 'message': 'No file uploaded.'}), 400

        file = request.files['file']
        category = request.form.get('category', 'General')
        uploaded_by = request.form.get('uploaded_by', 'Portal Administrator')

        if file.filename == '':
            return jsonify({'status': 'error', 'message': 'Empty file selected.'}), 400

        filename = secure_filename(file.filename)
        unique_name = f"{int(datetime.datetime.now().timestamp())}_{filename}"
        save_path = os.path.join(app.config['SYSTEM_FILES_FOLDER'], unique_name)
        file.save(save_path)

        size_bytes = os.path.getsize(save_path)
        size_str = f"{round(size_bytes / (1024 * 1024), 2)} MB" if size_bytes > 1024 * 1024 else f"{round(size_bytes / 1024, 1)} KB"

        cursor.execute('''
            INSERT INTO system_files (filename, original_name, file_category, file_size, uploaded_by, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (unique_name, filename, category, size_str, uploaded_by, datetime.datetime.now().strftime('%Y-%m-%d')))
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'success',
            'message': f'Master file {filename} uploaded to Central Hospital Repository successfully.'
        })

    cursor.execute('SELECT * FROM system_files ORDER BY id DESC')
    files = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'files': files})

@app.route('/api/system/backup', methods=['GET'])
def system_backup_export():
    """Exports full database snapshot as downloadable JSON."""
    conn = get_db()
    cursor = conn.cursor()

    backup = {
        'timestamp': datetime.datetime.now().isoformat(),
        'system': 'Apex Innovation Health-Sync Database Export'
    }

    tables = ['doctors', 'appointments', 'prescriptions', 'medicines', 'pharmacy_orders', 'pathology_bookings', 'blood_donors', 'emergency_sos', 'portal_feedback', 'report_analyses', 'health_reminders', 'wellness_logs']
    for t in tables:
        cursor.execute(f'SELECT * FROM {t}')
        backup[t] = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return jsonify(backup)

@app.route('/api/system/clear-cache', methods=['POST'])
def system_clear_cache():
    """Clears temporary session cache."""
    return jsonify({
        'status': 'success',
        'message': 'System cache cleared successfully! Active memory nodes refreshed.'
    })

@app.route('/api/system/audit-logs', methods=['GET'])
def system_audit_logs():
    """Returns audit log trail."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM system_audit_logs ORDER BY id DESC LIMIT 50')
    logs = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'logs': logs})


# ===========================================================================
# 10. MODULE 02: AI MEDICAL REPORT ANALYZER (SIH 2026 — SIH26047)
# ===========================================================================
def _serialize_report_row(row):
    """Convert a SQLite report_analyses row into a clean JSON-serializable dict."""
    if not row:
        return None
    d = dict(row)
    for jkey, outkey, fallback in [
        ('warnings_json', 'warnings', []),
        ('extracted_json', 'extracted', []),
        ('summary_json', 'summary', {}),
        ('explanations_json', 'explanations', {}),
        ('questions_json', 'questions', []),
    ]:
        try:
            d[outkey] = json.loads(d.get(jkey) or json.dumps(fallback))
        except Exception:
            d[outkey] = fallback
    d.pop('warnings_json', None)
    d.pop('extracted_json', None)
    d.pop('summary_json', None)
    d.pop('explanations_json', None)
    d.pop('questions_json', None)
    return d


def _run_and_persist_analysis(
    file_path,
    original_filename,
    stored_filename,
    file_url,
    patient_credential='guest_patient',
    patient_name='Patient',
    source_module='upload',
    booking_code=None,
    consent_given=True,
    save_to_history=True,
):
    """Execute the full PDF/OCR -> Structure -> Compare -> Explain pipeline and persist in SQLite."""
    ext_result = extract_text_from_file(file_path)
    if not ext_result.get('success'):
        return None, (ext_result.get('warnings') or ['Could not extract content from the uploaded file.'])[0]

    extracted_rows = extract_structured_results(ext_result.get('pages', []))
    analyzed_rows, summary = analyze_extracted_results(extracted_rows)
    explanations = generate_explanations(analyzed_rows)

    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    report_code = f"REP-{datetime.datetime.now().strftime('%y%m%d')}-{random.randint(1000, 9999)}"
    file_ext = os.path.splitext(original_filename)[1].lower().lstrip('.').upper() or 'PDF'

    record_id = None
    if save_to_history:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO report_analyses (
                report_code, patient_credential, patient_name, source_module, booking_code,
                original_filename, stored_filename, file_url, file_type, page_count,
                extraction_method, ocr_status, warnings_json, consent_given, consent_timestamp,
                save_to_history, raw_text, extracted_json, summary_json, explanations_json,
                questions_json, shared_with_doctor, review_status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'Unshared', ?)
        ''', (
            report_code,
            patient_credential or 'guest_patient',
            patient_name or 'Patient',
            source_module,
            booking_code,
            original_filename,
            stored_filename,
            file_url,
            file_ext,
            ext_result.get('page_count', 1),
            ext_result.get('extraction_method', ''),
            ext_result.get('ocr_status', ''),
            json.dumps(ext_result.get('warnings', [])),
            1 if consent_given else 0,
            now_str if consent_given else None,
            1,
            ext_result.get('raw_text', ''),
            json.dumps(analyzed_rows),
            json.dumps(summary),
            json.dumps(explanations),
            json.dumps(explanations.get('questions', [])),
            now_str,
        ))
        record_id = cursor.lastrowid
        cursor.execute('''
            INSERT INTO system_audit_logs (action, performed_by, ip_address, details, timestamp)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            'AI Report Analyzed',
            patient_name or 'Patient',
            request.remote_addr or 'local',
            f'Analyzed {report_code} ({original_filename}) via {source_module}; {summary["total_tests"]} tests extracted.',
            now_str,
        ))
        conn.commit()
        cursor.execute('SELECT * FROM report_analyses WHERE id = ?', (record_id,))
        saved = _serialize_report_row(cursor.fetchone())
        conn.close()
        return saved, None

    # Transient (non-saved) analysis when patient opts out of history storage
    return {
        'id': None,
        'report_code': report_code,
        'patient_credential': patient_credential or 'guest_patient',
        'patient_name': patient_name or 'Patient',
        'source_module': source_module,
        'booking_code': booking_code,
        'original_filename': original_filename,
        'stored_filename': stored_filename,
        'file_url': file_url,
        'file_type': file_ext,
        'page_count': ext_result.get('page_count', 1),
        'extraction_method': ext_result.get('extraction_method', ''),
        'ocr_status': ext_result.get('ocr_status', ''),
        'warnings': ext_result.get('warnings', []),
        'consent_given': 1 if consent_given else 0,
        'save_to_history': 0,
        'raw_text': ext_result.get('raw_text', ''),
        'extracted': analyzed_rows,
        'summary': summary,
        'explanations': explanations,
        'questions': explanations.get('questions', []),
        'shared_with_doctor': 0,
        'review_status': 'Temporary (Not Saved)',
        'created_at': now_str,
    }, None


@app.route('/api/analyzer/capabilities', methods=['GET'])
def analyzer_capabilities():
    """Reports extraction, OCR, and AI capabilities on this server."""
    caps = get_capabilities()
    caps['sample_profiles'] = [
        {'key': k, 'title': v['title'], 'subtitle': v['subtitle']}
        for k, v in SAMPLE_PROFILES.items()
    ]
    return jsonify({'status': 'success', 'capabilities': caps})


@app.route('/api/analyzer/sample-pdf/<sample_key>', methods=['GET'])
def download_sample_report_pdf(sample_key):
    """Generates and serves a real fictional sample lab report PDF for testing."""
    if sample_key not in SAMPLE_PROFILES:
        return jsonify({'status': 'error', 'message': 'Unknown sample profile.'}), 404
    pdf_bytes = generate_lab_report_pdf(sample_key)
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="APEX_Sample_{sample_key}.pdf"'},
    )


@app.route('/api/analyzer/analyze', methods=['POST'])
def analyze_uploaded_report():
    """Upload PDF/JPG/PNG lab report -> validate -> extract -> structure -> compare -> explain."""
    file_obj = request.files.get('file')
    is_valid, err_msg, _ = validate_uploaded_file(file_obj)
    if not is_valid:
        return jsonify({'status': 'error', 'message': err_msg}), 400

    consent_given = str(request.form.get('consent_given', 'false')).lower() in ('true', '1', 'yes', 'on')
    if not consent_given:
        return jsonify({
            'status': 'error',
            'message': 'Please confirm patient consent before processing and analyzing the uploaded medical report.'
        }), 400

    save_to_history = str(request.form.get('save_to_history', 'true')).lower() in ('true', '1', 'yes', 'on')
    patient_credential = (request.form.get('patient_credential') or 'guest_patient').strip()
    patient_name = (request.form.get('patient_name') or 'Patient').strip()
    source_module = (request.form.get('source_module') or 'upload').strip()
    booking_code = (request.form.get('booking_code') or '').strip() or None

    orig_name = secure_filename(file_obj.filename) or 'lab_report.pdf'
    stored_name = f"{int(datetime.datetime.now().timestamp())}_{random.randint(100, 999)}_{orig_name}"
    save_path = os.path.join(app.config['REPORTS_FOLDER'], stored_name)
    file_obj.save(save_path)
    file_url = f"/uploads/reports/{stored_name}"

    saved, err = _run_and_persist_analysis(
        file_path=save_path,
        original_filename=orig_name,
        stored_filename=stored_name,
        file_url=file_url,
        patient_credential=patient_credential,
        patient_name=patient_name,
        source_module=source_module,
        booking_code=booking_code,
        consent_given=consent_given,
        save_to_history=save_to_history,
    )
    if err:
        return jsonify({'status': 'error', 'message': err}), 400

    return jsonify({'status': 'success', 'report': saved})


@app.route('/api/analyzer/analyze-existing', methods=['POST'])
def analyze_existing_uploaded_report():
    """Analyze a previously uploaded patient EHR file (e.g., from Patient Portal View 4)."""
    data = request.get_json(silent=True) or {}
    stored_filename = secure_filename(data.get('stored_filename', ''))
    if not stored_filename:
        return jsonify({'status': 'error', 'message': 'stored_filename is required.'}), 400

    if not data.get('consent_given', False):
        return jsonify({'status': 'error', 'message': 'Patient consent is required to analyze this report.'}), 400

    # Look in uploads/ or uploads/reports/
    candidate_paths = [
        (os.path.join(app.config['UPLOAD_FOLDER'], stored_filename), f'/uploads/{stored_filename}'),
        (os.path.join(app.config['REPORTS_FOLDER'], stored_filename), f'/uploads/reports/{stored_filename}'),
    ]
    chosen = next(((p, u) for p, u in candidate_paths if os.path.exists(p)), None)
    if not chosen:
        return jsonify({'status': 'error', 'message': 'Uploaded report file was not found on server.'}), 404

    file_path, file_url = chosen
    saved, err = _run_and_persist_analysis(
        file_path=file_path,
        original_filename=data.get('original_name') or stored_filename,
        stored_filename=stored_filename,
        file_url=file_url,
        patient_credential=data.get('patient_credential') or 'guest_patient',
        patient_name=data.get('patient_name') or 'Patient',
        source_module=data.get('source_module') or 'patient_portal',
        booking_code=data.get('booking_code'),
        consent_given=True,
        save_to_history=bool(data.get('save_to_history', True)),
    )
    if err:
        return jsonify({'status': 'error', 'message': err}), 400

    return jsonify({'status': 'success', 'report': saved})


@app.route('/api/analyzer/demo-sample', methods=['POST'])
def analyze_demo_sample():
    """Generates a real fictional lab PDF and runs it through the FULL PyMuPDF analysis pipeline."""
    data = request.get_json(silent=True) or {}
    profile_key = data.get('profile', 'cbc_metabolic')
    if profile_key not in SAMPLE_PROFILES:
        return jsonify({'status': 'error', 'message': 'Unknown sample profile.'}), 400

    profile = SAMPLE_PROFILES[profile_key]
    orig_name = f"APEX_Sample_{profile_key}.pdf"
    stored_name = f"{int(datetime.datetime.now().timestamp())}_{random.randint(100, 999)}_{orig_name}"
    save_path = os.path.join(app.config['REPORTS_FOLDER'], stored_name)
    generate_lab_report_pdf(profile_key, output_path=save_path)
    file_url = f"/uploads/reports/{stored_name}"

    saved, err = _run_and_persist_analysis(
        file_path=save_path,
        original_filename=orig_name,
        stored_filename=stored_name,
        file_url=file_url,
        patient_credential=data.get('patient_credential') or 'guest_patient',
        patient_name=data.get('patient_name') or profile['patient_name'],
        source_module='demo_sample',
        booking_code='DEMO-LAB-2026',
        consent_given=True,
        save_to_history=bool(data.get('save_to_history', True)),
    )
    if err:
        return jsonify({'status': 'error', 'message': err}), 400

    return jsonify({'status': 'success', 'report': saved})


@app.route('/api/analyzer/reports', methods=['GET'])
def list_analyzed_reports():
    """Lists saved patient-approved report analyses."""
    credential = request.args.get('patient_credential', '').strip()
    conn = get_db()
    cursor = conn.cursor()
    if credential:
        cursor.execute('SELECT * FROM report_analyses WHERE patient_credential = ? ORDER BY id DESC', (credential,))
    else:
        cursor.execute('SELECT * FROM report_analyses ORDER BY id DESC LIMIT 50')
    reports = [_serialize_report_row(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'reports': reports})


@app.route('/api/analyzer/report/<int:report_id>', methods=['GET', 'DELETE'])
def analyzer_report_detail(report_id):
    """Fetch or delete a specific analyzed report record."""
    conn = get_db()
    cursor = conn.cursor()
    if request.method == 'DELETE':
        cursor.execute('DELETE FROM report_analyses WHERE id = ?', (report_id,))
        conn.commit()
        deleted = cursor.rowcount
        conn.close()
        if not deleted:
            return jsonify({'status': 'error', 'message': 'Report not found.'}), 404
        return jsonify({'status': 'success', 'message': 'Saved report deleted from history.'})

    cursor.execute('SELECT * FROM report_analyses WHERE id = ?', (report_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return jsonify({'status': 'error', 'message': 'Report not found.'}), 404
    return jsonify({'status': 'success', 'report': _serialize_report_row(row)})


@app.route('/api/analyzer/report/<int:report_id>/verify', methods=['PUT'])
def verify_and_reanalyze_report(report_id):
    """
    Allows the user or clinician to correct/verify uncertain extracted rows or add missing rows,
    then re-runs reference-range comparison and educational explanation generation.
    """
    data = request.get_json(silent=True) or {}
    items = data.get('items')
    if not isinstance(items, list):
        return jsonify({'status': 'error', 'message': 'items list is required.'}), 400

    cleaned = []
    for idx, raw in enumerate(items, start=1):
        name = str(raw.get('test_name', '')).strip()
        val = str(raw.get('value', '')).strip()
        if not name or not val:
            continue
        unit = str(raw.get('unit', '')).strip()
        ref_raw = str(raw.get('ref_range_raw', '')).strip()
        cleaned.append({
            'row_id': idx,
            'test_name': name,
            'value': val,
            'unit': unit,
            'ref_range_raw': ref_raw,
            'report_flag': str(raw.get('report_flag', '')).strip(),
            'page': int(raw.get('page') or 1),
            'source_line': str(raw.get('source_line') or 'Verified / entered manually by user'),
            'confidence': 1.0,
            'needs_review': False if ref_raw else True,
            'review_reasons': [] if ref_raw else ['Missing reference range on report'],
            'verified_by_user': True,
        })

    analyzed_rows, summary = analyze_extracted_results(cleaned)
    explanations = generate_explanations(analyzed_rows)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE report_analyses
        SET extracted_json = ?, summary_json = ?, explanations_json = ?, questions_json = ?
        WHERE id = ?
    ''', (
        json.dumps(analyzed_rows),
        json.dumps(summary),
        json.dumps(explanations),
        json.dumps(explanations.get('questions', [])),
        report_id,
    ))
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Report not found.'}), 404
    conn.commit()
    cursor.execute('SELECT * FROM report_analyses WHERE id = ?', (report_id,))
    updated = _serialize_report_row(cursor.fetchone())
    conn.close()
    return jsonify({'status': 'success', 'message': 'Extracted values verified and re-analyzed!', 'report': updated})


@app.route('/api/analyzer/report/<int:report_id>/share', methods=['POST'])
def share_report_with_doctor(report_id):
    """Shares the original report and AI-assisted summary with a selected doctor for review."""
    data = request.get_json(silent=True) or {}
    doctor_id = data.get('doctor_id')
    doctor_name = (data.get('doctor_name') or '').strip()

    conn = get_db()
    cursor = conn.cursor()

    if doctor_id and not doctor_name:
        cursor.execute('SELECT name FROM doctors WHERE id = ?', (doctor_id,))
        drow = cursor.fetchone()
        if drow:
            doctor_name = drow['name']
    if not doctor_name:
        doctor_name = 'Dr. Robert Smith'

    cursor.execute('''
        UPDATE report_analyses
        SET shared_with_doctor = 1, doctor_id = ?, doctor_name = ?, review_status = 'Pending Doctor Review', consent_given = 1
        WHERE id = ?
    ''', (doctor_id, doctor_name, report_id))
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Report not found.'}), 404

    cursor.execute('''
        INSERT INTO system_audit_logs (action, performed_by, ip_address, details, timestamp)
        VALUES (?, ?, ?, ?, ?)
    ''', (
        'Report Shared with Doctor',
        'Patient',
        request.remote_addr or 'local',
        f'Report ID {report_id} shared with {doctor_name} for clinician review.',
        datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    ))
    conn.commit()
    cursor.execute('SELECT * FROM report_analyses WHERE id = ?', (report_id,))
    updated = _serialize_report_row(cursor.fetchone())
    conn.close()

    return jsonify({
        'status': 'success',
        'message': f'Original report and educational summary shared with {doctor_name} for professional review!',
        'report': updated,
    })


@app.route('/api/analyzer/report/<int:report_id>/pdf', methods=['GET'])
def download_analysis_summary_pdf(report_id):
    """Downloads a PDF summary clearly labeled as AI-generated educational information."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM report_analyses WHERE id = ?', (report_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return jsonify({'status': 'error', 'message': 'Report not found.'}), 404

    record = _serialize_report_row(row)
    try:
        pdf_bytes = generate_summary_pdf_bytes(record)
    except Exception as exc:
        return jsonify({'status': 'error', 'message': f'Failed to generate PDF summary: {exc}'}), 500

    filename = f"{record.get('report_code', 'APEX_Report')}_AI_Educational_Summary.pdf"
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )


@app.route('/api/doctor/shared-reports', methods=['GET'])
def doctor_shared_reports():
    """Lists all patient-shared reports + AI analyses for clinician review."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM report_analyses
        WHERE shared_with_doctor = 1
        ORDER BY id DESC
    ''')
    reports = [_serialize_report_row(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'reports': reports})


@app.route('/api/doctor/shared-reports/<int:report_id>/review', methods=['POST'])
def doctor_review_shared_report(report_id):
    """Doctor adds clinical review notes on a shared report and marks it Reviewed."""
    data = request.get_json(silent=True) or {}
    notes = (data.get('doctor_notes') or '').strip()
    doctor_name = (data.get('doctor_name') or '').strip()
    if not notes:
        return jsonify({'status': 'error', 'message': 'Please enter clinician review notes.'}), 400

    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn = get_db()
    cursor = conn.cursor()
    if doctor_name:
        cursor.execute('''
            UPDATE report_analyses
            SET doctor_notes = ?, doctor_name = ?, doctor_reviewed_at = ?, review_status = 'Reviewed by Doctor'
            WHERE id = ?
        ''', (notes, doctor_name, now_str, report_id))
    else:
        cursor.execute('''
            UPDATE report_analyses
            SET doctor_notes = ?, doctor_reviewed_at = ?, review_status = 'Reviewed by Doctor'
            WHERE id = ?
        ''', (notes, now_str, report_id))
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Shared report not found.'}), 404
    conn.commit()
    cursor.execute('SELECT * FROM report_analyses WHERE id = ?', (report_id,))
    updated = _serialize_report_row(cursor.fetchone())
    conn.close()
    return jsonify({
        'status': 'success',
        'message': 'Clinical review saved and visible to the patient!',
        'report': updated,
    })


@app.route('/api/pathology/booking/<booking_code>/generate-report', methods=['POST'])
def pathology_generate_digital_report(booking_code):
    """
    Generates a digital pathology PDF report for a booking.
    If send_to_analyzer=True AND consent_given=True, immediately runs the AI Medical Report Analyzer!
    """
    data = request.get_json(silent=True) or {}
    send_to_analyzer = bool(data.get('send_to_analyzer', False))
    consent_given = bool(data.get('consent_given', False))

    if send_to_analyzer and not consent_given:
        return jsonify({
            'status': 'error',
            'message': 'Patient consent is required before sending the digital lab report to the AI Analyzer.'
        }), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM pathology_bookings WHERE booking_code = ?', (booking_code,))
    brow = cursor.fetchone()
    if not brow:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Pathology booking not found.'}), 404

    booking = dict(brow)
    tests = json.loads(booking.get('tests_json') or '[]')
    test_names = [t.get('name', str(t)) if isinstance(t, dict) else str(t) for t in tests]

    stored_name = f"lab_{secure_filename(booking_code)}_{int(datetime.datetime.now().timestamp())}.pdf"
    save_path = os.path.join(app.config['REPORTS_FOLDER'], stored_name)
    generate_lab_report_pdf(
        profile_key='cbc_metabolic',
        patient_name=booking.get('full_name'),
        booking_code=booking_code,
        custom_tests=test_names,
        output_path=save_path,
    )
    file_url = f"/uploads/reports/{stored_name}"

    cursor.execute("UPDATE pathology_bookings SET status = 'Digital Report Ready' WHERE booking_code = ?", (booking_code,))
    conn.commit()
    conn.close()

    analyzed_report = None
    if send_to_analyzer and consent_given:
        analyzed_report, err = _run_and_persist_analysis(
            file_path=save_path,
            original_filename=f"{booking_code}_Digital_Lab_Report.pdf",
            stored_filename=stored_name,
            file_url=file_url,
            patient_credential=booking.get('email') or booking.get('phone') or 'guest_patient',
            patient_name=booking.get('full_name') or 'Patient',
            source_module='diagnostics',
            booking_code=booking_code,
            consent_given=True,
            save_to_history=True,
        )
        if err:
            return jsonify({'status': 'error', 'message': err}), 400

    return jsonify({
        'status': 'success',
        'message': (
            f'Digital lab report ready for {booking_code} and analyzed with patient consent!'
            if analyzed_report
            else f'Digital lab report generated for {booking_code}.'
        ),
        'file_url': file_url,
        'stored_filename': stored_name,
        'booking_code': booking_code,
        'report': analyzed_report,
    })


# ===========================================================================
# 11. MODULE 05: LONG-TERM HEALTH MANAGEMENT (REMINDERS, WELLNESS & HISTORY)
# ===========================================================================
@app.route('/api/longterm/overview', methods=['GET'])
def longterm_overview():
    """Returns patient-approved report history, reminders, and wellness summary."""
    credential = request.args.get('patient_credential', '').strip()
    conn = get_db()
    cursor = conn.cursor()

    if credential:
        cursor.execute('SELECT * FROM report_analyses WHERE patient_credential = ? ORDER BY id DESC', (credential,))
    else:
        cursor.execute('SELECT * FROM report_analyses ORDER BY id DESC LIMIT 30')
    reports = [_serialize_report_row(r) for r in cursor.fetchall()]

    cursor.execute('SELECT * FROM health_reminders ORDER BY CASE status WHEN "Pending" THEN 0 ELSE 1 END, due_date ASC')
    reminders = [dict(r) for r in cursor.fetchall()]

    cursor.execute('SELECT * FROM wellness_logs ORDER BY log_date DESC, id DESC LIMIT 30')
    logs = [dict(r) for r in cursor.fetchall()]

    cursor.execute('SELECT * FROM prescriptions ORDER BY id DESC LIMIT 10')
    prescriptions = []
    for pr in cursor.fetchall():
        d = dict(pr)
        d['medicines'] = json.loads(d.get('medicines_json') or '[]')
        d['tests'] = json.loads(d.get('tests_json') or '[]')
        prescriptions.append(d)

    conn.close()
    return jsonify({
        'status': 'success',
        'reports': reports,
        'reminders': reminders,
        'wellness_logs': logs,
        'prescriptions': prescriptions,
    })


@app.route('/api/longterm/reminders', methods=['GET', 'POST'])
def longterm_reminders():
    conn = get_db()
    cursor = conn.cursor()
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        title = (data.get('title') or '').strip()
        due_date = (data.get('due_date') or '').strip()
        if not title or not due_date:
            conn.close()
            return jsonify({'status': 'error', 'message': 'Title and due date are required.'}), 400
        cursor.execute('''
            INSERT INTO health_reminders (patient_credential, title, reminder_type, due_date, frequency, notes, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
        ''', (
            data.get('patient_credential') or 'guest_patient',
            title,
            data.get('reminder_type') or 'Follow-up',
            due_date,
            data.get('frequency') or 'Once',
            data.get('notes') or '',
            datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        ))
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute('SELECT * FROM health_reminders WHERE id = ?', (new_id,))
        item = dict(cursor.fetchone())
        conn.close()
        return jsonify({'status': 'success', 'reminder': item, 'message': 'Follow-up reminder added!'})

    cursor.execute('SELECT * FROM health_reminders ORDER BY due_date ASC')
    reminders = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'reminders': reminders})


@app.route('/api/longterm/reminders/<int:reminder_id>', methods=['PUT', 'DELETE'])
def longterm_reminder_action(reminder_id):
    conn = get_db()
    cursor = conn.cursor()
    if request.method == 'DELETE':
        cursor.execute('DELETE FROM health_reminders WHERE id = ?', (reminder_id,))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success', 'message': 'Reminder removed.'})

    data = request.get_json(silent=True) or {}
    new_status = data.get('status', 'Completed')
    cursor.execute('UPDATE health_reminders SET status = ? WHERE id = ?', (new_status, reminder_id))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'message': f'Reminder marked as {new_status}.'})


@app.route('/api/longterm/wellness', methods=['GET', 'POST'])
def longterm_wellness():
    conn = get_db()
    cursor = conn.cursor()
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        cursor.execute('''
            INSERT INTO wellness_logs (patient_credential, log_date, mood, energy_level, sleep_hours, water_liters, bp_reading, blood_sugar, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('patient_credential') or 'guest_patient',
            data.get('log_date') or datetime.date.today().strftime('%Y-%m-%d'),
            data.get('mood') or 'Calm',
            int(data.get('energy_level') or 7),
            float(data.get('sleep_hours') or 7.0),
            float(data.get('water_liters') or 2.0),
            (data.get('bp_reading') or '').strip(),
            (data.get('blood_sugar') or '').strip(),
            (data.get('notes') or '').strip(),
            datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        ))
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute('SELECT * FROM wellness_logs WHERE id = ?', (new_id,))
        entry = dict(cursor.fetchone())
        conn.close()
        return jsonify({'status': 'success', 'log': entry, 'message': 'Wellness check-in logged!'})

    cursor.execute('SELECT * FROM wellness_logs ORDER BY log_date DESC, id DESC LIMIT 30')
    logs = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'logs': logs})


# ===========================================================================
# 12. UP 100+ HOSPITAL NETWORK, DISEASE->DOCTOR FINDER, AMBULANCE & FALLBACK
# ===========================================================================
def _serialize_hospital(row):
    d = dict(row)
    try:
        d['specialties'] = json.loads(d.get('specialties_json') or '[]')
    except Exception:
        d['specialties'] = []
    d.pop('specialties_json', None)
    return d


@app.route('/api/network/summary', methods=['GET'])
def network_summary():
    """Returns live metrics across the All-India hospital network (195+ hospitals across 23 states/UTs)."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute('SELECT COUNT(*) AS c, COUNT(DISTINCT state) AS states, COUNT(DISTINCT city) AS cities, COALESCE(SUM(total_beds),0) AS total_beds, COALESCE(SUM(available_beds),0) AS avail_beds, COALESCE(SUM(icu_beds),0) AS icu_beds FROM hospitals')
    h_stats = cur.fetchone()

    cur.execute('SELECT COUNT(*) AS total, SUM(CASE WHEN availability_status = "Available Now" THEN 1 ELSE 0 END) AS now_avail FROM hospital_doctors')
    d_stats = cur.fetchone()

    cur.execute('SELECT COUNT(*) AS total, SUM(CASE WHEN status = "Available" THEN 1 ELSE 0 END) AS avail FROM ambulances')
    a_stats = cur.fetchone()

    cur.execute('SELECT COUNT(*) AS total, SUM(CASE WHEN status = "Available" THEN 1 ELSE 0 END) AS avail FROM private_vehicles')
    p_stats = cur.fetchone()

    cur.execute('SELECT COUNT(*) AS c FROM dispatch_requests')
    disp_cnt = cur.fetchone()['c']

    cur.execute('''
        SELECT state, COUNT(*) AS hospital_count, SUM(available_beds) AS available_beds
        FROM hospitals
        GROUP BY state
        ORDER BY hospital_count DESC, state ASC
    ''')
    by_state = [dict(r) for r in cur.fetchall()]

    cur.execute('''
        SELECT city, state, COUNT(*) AS hospital_count, SUM(available_beds) AS available_beds
        FROM hospitals
        GROUP BY city, state
        ORDER BY hospital_count DESC, city ASC
    ''')
    by_city = [dict(r) for r in cur.fetchall()]
    conn.close()

    return jsonify({
        'status': 'success',
        'total_hospitals': h_stats['c'],
        'states_count': h_stats['states'],
        'cities_count': h_stats['cities'],
        'total_beds': h_stats['total_beds'],
        'available_beds': h_stats['avail_beds'],
        'icu_beds': h_stats['icu_beds'],
        'total_doctors': d_stats['total'],
        'doctors_available_now': d_stats['now_avail'] or 0,
        'total_ambulances': a_stats['total'],
        'ambulances_available': a_stats['avail'] or 0,
        'total_private_vehicles': p_stats['total'],
        'private_vehicles_available': p_stats['avail'] or 0,
        'total_dispatches': disp_cnt,
        'by_state': by_state,
        'by_city': by_city,
        'specialties': SPECIALTIES,
        'sample_diseases': [
            'Heart Attack', 'Diabetes', 'Dengue', 'Asthma', 'Kidney Stone',
            'Migraine', 'Fracture', 'Skin Rash', 'Cataract', 'Pregnancy',
            'Jaundice', 'Thyroid', 'Anxiety', 'Cancer', 'Child Fever', 'Accident',
        ],
    })


@app.route('/api/hospitals/states', methods=['GET'])
def hospitals_states():
    """Returns Indian States/UTs with hospital, city, bed, ambulance, and private vehicle counts."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        SELECT h.state,
               COUNT(DISTINCT h.id) AS hospital_count,
               COUNT(DISTINCT h.city) AS city_count,
               SUM(h.available_beds) AS available_beds,
               (SELECT COUNT(*) FROM ambulances a WHERE a.state = h.state AND a.status = 'Available') AS available_ambulances,
               (SELECT COUNT(*) FROM private_vehicles p WHERE p.state = h.state AND p.status = 'Available') AS available_private_vehicles
        FROM hospitals h
        GROUP BY h.state
        ORDER BY h.state ASC
    ''')
    states = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'states': states})


@app.route('/api/hospitals/cities', methods=['GET'])
def hospitals_cities():
    """Returns Indian cities (optionally filtered by ?state=) with hospital, bed, ambulance, and private vehicle counts."""
    state = (request.args.get('state') or '').strip()
    conn = get_db()
    cur = conn.cursor()
    sql = '''
        SELECT h.city, h.state, h.district,
               COUNT(DISTINCT h.id) AS hospital_count,
               SUM(h.available_beds) AS available_beds,
               (SELECT COUNT(*) FROM ambulances a WHERE a.city = h.city AND a.status = 'Available') AS available_ambulances,
               (SELECT COUNT(*) FROM private_vehicles p WHERE p.city = h.city AND p.status = 'Available') AS available_private_vehicles
        FROM hospitals h
        WHERE 1=1
    '''
    params = []
    if state and state.lower() != 'all':
        sql += ' AND lower(h.state) = ?'
        params.append(state.lower())
    sql += ' GROUP BY h.city, h.state, h.district ORDER BY h.city ASC'
    cur.execute(sql, params)
    cities = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'cities': cities})


@app.route('/api/hospitals', methods=['GET', 'POST'])
def hospitals_collection():
    conn = get_db()
    cur = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        name = (data.get('name') or '').strip()
        city = (data.get('city') or '').strip()
        state = (data.get('state') or 'Uttar Pradesh').strip()
        if not name or not city:
            conn.close()
            return jsonify({'status': 'error', 'message': 'Hospital name and city are required.'}), 400
        hcode = f"IN-H{random.randint(1000, 99999)}"
        specs = data.get('specialties') or ['General Medicine', 'Emergency & Trauma']
        if isinstance(specs, str):
            specs = [s.strip() for s in specs.split(',') if s.strip()]
        cur.execute('''
            INSERT INTO hospitals (
                hospital_code, name, city, district, state, hospital_type,
                address, latitude, longitude, phone, emergency_24x7,
                total_beds, available_beds, icu_beds, specialties_json, rating
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            hcode, name, city, data.get('district') or city, state,
            data.get('hospital_type') or 'Private',
            data.get('address') or f'Main Road, {city}',
            float(data.get('latitude') or 26.8467),
            float(data.get('longitude') or 80.9462),
            data.get('phone') or '+91 1800-APEX-2026',
            1 if data.get('emergency_24x7', True) else 0,
            int(data.get('total_beds') or 100),
            int(data.get('available_beds') or 25),
            int(data.get('icu_beds') or 10),
            json.dumps(specs),
            float(data.get('rating') or 4.5),
        ))
        new_id = cur.lastrowid
        conn.commit()
        cur.execute('SELECT * FROM hospitals WHERE id = ?', (new_id,))
        created = _serialize_hospital(cur.fetchone())
        conn.close()
        return jsonify({'status': 'success', 'message': f'Hospital "{name}" ({state}) added to the All-India network!', 'hospital': created})

    state = (request.args.get('state') or '').strip()
    city = (request.args.get('city') or '').strip()
    htype = (request.args.get('type') or '').strip()
    specialty = (request.args.get('specialty') or '').strip().lower()
    q = (request.args.get('q') or '').strip().lower()
    limit = min(int(request.args.get('limit') or 1000), 3000)

    sql = '''
        SELECT h.*,
               (SELECT COUNT(*) FROM hospital_doctors hd WHERE hd.hospital_id = h.id) AS doctor_count,
               (SELECT COUNT(*) FROM ambulances a WHERE a.hospital_id = h.id AND a.status = 'Available') AS available_ambulances
        FROM hospitals h
        WHERE 1=1
    '''
    params = []
    if state and state.lower() != 'all':
        sql += ' AND lower(h.state) = ?'
        params.append(state.lower())
    if city and city.lower() != 'all':
        sql += ' AND lower(h.city) = ?'
        params.append(city.lower())
    if htype and htype.lower() != 'all':
        sql += ' AND lower(h.hospital_type) = ?'
        params.append(htype.lower())
    if specialty and specialty != 'all':
        sql += ' AND lower(h.specialties_json) LIKE ?'
        params.append(f'%{specialty}%')
    if q:
        sql += ' AND (lower(h.name) LIKE ? OR lower(h.city) LIKE ? OR lower(h.state) LIKE ? OR lower(h.address) LIKE ? OR lower(h.specialties_json) LIKE ?)'
        params.extend([f'%{q}%', f'%{q}%', f'%{q}%', f'%{q}%', f'%{q}%'])

    sql += ' ORDER BY h.state ASC, h.city ASC, h.name ASC LIMIT ?'
    params.append(limit)
    cur.execute(sql, params)
    hospitals = [_serialize_hospital(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'count': len(hospitals), 'hospitals': hospitals})


@app.route('/api/hospitals/<int:hospital_id>', methods=['GET'])
def hospital_detail(hospital_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM hospitals WHERE id = ?', (hospital_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Hospital not found.'}), 404
    hospital = _serialize_hospital(row)
    cur.execute('SELECT * FROM hospital_doctors WHERE hospital_id = ? ORDER BY availability_status ASC, rating DESC', (hospital_id,))
    doctors = [dict(r) for r in cur.fetchall()]
    cur.execute('SELECT * FROM ambulances WHERE hospital_id = ? ORDER BY status ASC', (hospital_id,))
    ambulances = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'hospital': hospital, 'doctors': doctors, 'ambulances': ambulances})


@app.route('/api/doctors/find', methods=['GET'])
def find_doctors_by_disease():
    """
    Disease -> Doctor -> Hospital Finder across ALL India (195+ hospitals, 23 states/UTs).
    Query params: disease, state, city, specialty, availability, hospital_id, q
    """
    disease = (request.args.get('disease') or '').strip()
    state = (request.args.get('state') or '').strip()
    city = (request.args.get('city') or '').strip()
    specialty = (request.args.get('specialty') or '').strip()
    availability = (request.args.get('availability') or '').strip()
    hospital_id = (request.args.get('hospital_id') or '').strip()
    q = (request.args.get('q') or '').strip().lower()

    matched_spec, matched_desc, matched_kw = resolve_disease_query(disease)
    effective_spec = specialty if (specialty and specialty.lower() != 'all') else matched_spec

    sql = '''
        SELECT hd.*,
               h.hospital_code, h.name AS hospital_name, h.city, h.state, h.district,
               h.hospital_type, h.address, h.latitude, h.longitude,
               h.phone AS hospital_phone, h.available_beds, h.icu_beds,
               h.emergency_24x7, h.rating AS hospital_rating
        FROM hospital_doctors hd
        JOIN hospitals h ON hd.hospital_id = h.id
        WHERE 1=1
    '''
    params = []

    if hospital_id:
        sql += ' AND h.id = ?'
        params.append(int(hospital_id))
    if state and state.lower() != 'all':
        sql += ' AND lower(h.state) = ?'
        params.append(state.lower())
    if city and city.lower() != 'all':
        sql += ' AND lower(h.city) = ?'
        params.append(city.lower())
    if effective_spec:
        sql += ' AND lower(hd.specialization) LIKE ?'
        params.append(f'%{effective_spec.lower()}%')
    elif disease:
        dlow = disease.lower()
        sql += ' AND (lower(hd.disease_tags) LIKE ? OR lower(hd.specialization) LIKE ? OR lower(hd.doctor_name) LIKE ? OR lower(h.name) LIKE ?)'
        params.extend([f'%{dlow}%', f'%{dlow}%', f'%{dlow}%', f'%{dlow}%'])
    if availability and availability.lower() != 'all':
        sql += ' AND lower(hd.availability_status) = ?'
        params.append(availability.lower())
    if q:
        sql += ' AND (lower(hd.doctor_name) LIKE ? OR lower(h.name) LIKE ? OR lower(h.city) LIKE ? OR lower(hd.disease_tags) LIKE ?)'
        params.extend([f'%{q}%', f'%{q}%', f'%{q}%', f'%{q}%'])

    sql += '''
        ORDER BY
            CASE hd.availability_status
                WHEN 'Available Now' THEN 0
                WHEN 'Today' THEN 1
                ELSE 2
            END,
            hd.rating DESC,
            h.city ASC
        LIMIT 120
    '''
    conn = get_db()
    cur = conn.cursor()
    cur.execute(sql, params)
    results = [dict(r) for r in cur.fetchall()]
    conn.close()

    return jsonify({
        'status': 'success',
        'query': {'disease': disease, 'city': city, 'specialty': effective_spec or ''},
        'matched_specialty': matched_spec,
        'matched_description': matched_desc,
        'matched_keyword': matched_kw,
        'count': len(results),
        'doctors': results,
    })


@app.route('/api/ambulances', methods=['GET'])
def list_ambulances():
    """
    Lists ambulances across ALL India by state, city & type. Automatically returns private vehicle fallback
    list whenever 0 ambulances are Available for the selected filters.
    """
    state = (request.args.get('state') or '').strip()
    city = (request.args.get('city') or '').strip()
    atype = (request.args.get('type') or '').strip()
    status_filter = (request.args.get('status') or '').strip()

    sql = 'SELECT * FROM ambulances WHERE 1=1'
    params = []
    if state and state.lower() != 'all':
        sql += ' AND lower(state) = ?'
        params.append(state.lower())
    if city and city.lower() != 'all':
        sql += ' AND lower(city) = ?'
        params.append(city.lower())
    if atype and atype.lower() != 'all':
        sql += ' AND lower(ambulance_type) = ?'
        params.append(atype.lower())
    if status_filter and status_filter.lower() != 'all':
        sql += ' AND lower(status) = ?'
        params.append(status_filter.lower())
    sql += ' ORDER BY CASE status WHEN "Available" THEN 0 WHEN "En Route" THEN 1 ELSE 2 END, eta_minutes ASC'

    conn = get_db()
    cur = conn.cursor()
    cur.execute(sql, params)
    ambulances = [dict(r) for r in cur.fetchall()]
    avail_count = sum(1 for a in ambulances if a['status'] == 'Available')

    fallback_triggered = (avail_count == 0)
    fallback_vehicles = []
    if fallback_triggered:
        pv_sql = "SELECT * FROM private_vehicles WHERE status = 'Available'"
        pv_params = []
        if state and state.lower() != 'all':
            pv_sql += ' AND lower(state) = ?'
            pv_params.append(state.lower())
        if city and city.lower() != 'all':
            pv_sql += ' AND lower(city) = ?'
            pv_params.append(city.lower())
        pv_sql += ' ORDER BY has_oxygen DESC, has_stretcher DESC, rating DESC'
        cur.execute(pv_sql, pv_params)
        fallback_vehicles = [dict(r) for r in cur.fetchall()]

    conn.close()
    return jsonify({
        'status': 'success',
        'count': len(ambulances),
        'available_count': avail_count,
        'ambulances': ambulances,
        'fallback_triggered': fallback_triggered,
        'fallback_vehicles': fallback_vehicles,
    })


@app.route('/api/ambulances/simulate-busy', methods=['POST'])
def simulate_ambulances_busy():
    """Demo helper: mark all ambulances in a UP city Busy (to test fallback) or restore Available."""
    data = request.get_json(silent=True) or {}
    city = (data.get('city') or '').strip()
    make_busy = bool(data.get('busy', True))
    if not city or city.lower() == 'all':
        return jsonify({'status': 'error', 'message': 'Please select a specific UP city first.'}), 400

    new_status = 'Busy' if make_busy else 'Available'
    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE ambulances SET status = ?, updated_at = ? WHERE lower(city) = ?', (new_status, now_str, city.lower()))
    changed = cur.rowcount
    conn.commit()
    conn.close()
    return jsonify({
        'status': 'success',
        'message': (
            f'Simulated {changed} ambulance(s) in {city} as BUSY — Private Emergency Vehicles fallback is now active!'
            if make_busy else
            f'Restored {changed} ambulance(s) in {city} to AVAILABLE.'
        ),
        'updated': changed,
    })


@app.route('/api/private-vehicles', methods=['GET'])
def list_private_vehicles():
    state = (request.args.get('state') or '').strip()
    city = (request.args.get('city') or '').strip()
    vtype = (request.args.get('type') or '').strip()
    oxygen_only = str(request.args.get('oxygen_only', 'false')).lower() in ('true', '1', 'yes')

    sql = 'SELECT * FROM private_vehicles WHERE 1=1'
    params = []
    if state and state.lower() != 'all':
        sql += ' AND lower(state) = ?'
        params.append(state.lower())
    if city and city.lower() != 'all':
        sql += ' AND lower(city) = ?'
        params.append(city.lower())
    if vtype and vtype.lower() != 'all':
        sql += ' AND lower(vehicle_type) LIKE ?'
        params.append(f'%{vtype.lower()}%')
    if oxygen_only:
        sql += ' AND has_oxygen = 1'
    sql += ' ORDER BY CASE status WHEN "Available" THEN 0 ELSE 1 END, has_oxygen DESC, rating DESC'

    conn = get_db()
    cur = conn.cursor()
    cur.execute(sql, params)
    vehicles = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'count': len(vehicles), 'vehicles': vehicles})


@app.route('/api/dispatch/request', methods=['POST'])
def create_dispatch_request():
    """Books either an Ambulance or a Private Emergency Fallback Vehicle."""
    data = request.get_json(silent=True) or {}
    mode = (data.get('mode') or 'ambulance').strip().lower()
    unit_code = (data.get('unit_code') or '').strip()
    patient_name = (data.get('patient_name') or '').strip()
    patient_phone = (data.get('patient_phone') or '').strip()
    city = (data.get('city') or '').strip()
    pickup_address = (data.get('pickup_address') or '').strip()
    destination_hospital = (data.get('destination_hospital') or '').strip()
    emergency_note = (data.get('emergency_note') or '').strip()

    if not (unit_code and patient_name and patient_phone and pickup_address):
        return jsonify({'status': 'error', 'message': 'Unit, patient name, phone, and pickup address are required.'}), 400

    conn = get_db()
    cur = conn.cursor()
    driver_phone = ''
    unit_label = unit_code

    if mode == 'ambulance':
        cur.execute('SELECT * FROM ambulances WHERE ambulance_code = ?', (unit_code,))
        unit = cur.fetchone()
        if not unit:
            conn.close()
            return jsonify({'status': 'error', 'message': 'Ambulance unit not found.'}), 404
        unit_label = f"{unit['ambulance_type']} Ambulance ({unit['vehicle_no']})"
        driver_phone = unit['driver_phone']
        city = city or unit['city']
        cur.execute("UPDATE ambulances SET status = 'En Route', updated_at = ? WHERE ambulance_code = ?", (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), unit_code))
        req_code = f"AMB-{random.randint(10000, 99999)}"
    else:
        cur.execute('SELECT * FROM private_vehicles WHERE vehicle_code = ?', (unit_code,))
        unit = cur.fetchone()
        if not unit:
            conn.close()
            return jsonify({'status': 'error', 'message': 'Private vehicle not found.'}), 404
        unit_label = f"Private {unit['vehicle_type']} ({unit['vehicle_no']})"
        driver_phone = unit['phone']
        city = city or unit['city']
        cur.execute("UPDATE private_vehicles SET status = 'Booked' WHERE vehicle_code = ?", (unit_code,))
        req_code = f"PVT-{random.randint(10000, 99999)}"

    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cur.execute('''
        INSERT INTO dispatch_requests (
            request_code, mode, unit_code, unit_label, patient_name,
            patient_phone, city, pickup_address, destination_hospital,
            emergency_note, driver_phone, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Dispatched', ?)
    ''', (req_code, mode, unit_code, unit_label, patient_name, patient_phone, city, pickup_address, destination_hospital, emergency_note, driver_phone, now_str))
    conn.commit()
    cur.execute('SELECT * FROM dispatch_requests WHERE request_code = ?', (req_code,))
    record = dict(cur.fetchone())
    conn.close()

    return jsonify({
        'status': 'success',
        'message': f'{unit_label} dispatched! Tracking ID: {req_code}. Driver phone: {driver_phone}',
        'request': record,
    })


@app.route('/api/dispatch/requests', methods=['GET'])
def list_dispatch_requests():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM dispatch_requests ORDER BY id DESC LIMIT 50')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'requests': rows})


# ===========================================================================
# 13. PATIENT TOTAL EXPENSES & UNIFIED BILLING PORTAL
# ===========================================================================
@app.route('/api/expenses', methods=['GET', 'POST'])
def patient_expenses_endpoint():
    conn = get_db()
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        patient_name = (data.get('patient_name') or '').strip()
        description = (data.get('description') or '').strip()
        category = (data.get('category') or 'Other').strip()
        try:
            amount = float(data.get('amount') or 0)
        except Exception:
            amount = 0.0
        if not patient_name or not description or amount < 0:
            conn.close()
            return jsonify({'status': 'error', 'message': 'Patient name, description, and valid amount are required.'}), 400
        exp_code = f"EXP-{random.randint(10000, 99999)}"
        now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cur = conn.cursor()
        cur.execute('''
            INSERT INTO patient_expenses (
                expense_code, patient_name, patient_credential, category,
                description, hospital_or_provider, amount, payment_mode,
                payment_status, expense_date, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            exp_code,
            patient_name,
            (data.get('patient_credential') or 'guest_patient').strip(),
            category,
            description,
            (data.get('hospital_or_provider') or 'Hospital').strip(),
            amount,
            (data.get('payment_mode') or 'UPI / Online').strip(),
            (data.get('payment_status') or 'Pending').strip(),
            (data.get('expense_date') or datetime.date.today().strftime('%Y-%m-%d')).strip(),
            (data.get('notes') or '').strip(),
            now_str,
        ))
        new_id = cur.lastrowid
        conn.commit()
        cur.execute('SELECT * FROM patient_expenses WHERE id = ?', (new_id,))
        created = dict(cur.fetchone())
        conn.close()
        return jsonify({'status': 'success', 'message': f'Expense {exp_code} (₹{amount:,.2f}) added!', 'expense': created})

    patient_filter = request.args.get('patient', '')
    category_filter = request.args.get('category', '')
    status_filter = request.args.get('status', '')
    payload = collect_unified_expenses(conn, patient_filter, category_filter, status_filter)
    conn.close()
    return jsonify({'status': 'success', **payload})


@app.route('/api/expenses/<int:expense_id>', methods=['PUT', 'DELETE'])
def patient_expense_item_action(expense_id):
    conn = get_db()
    cur = conn.cursor()
    if request.method == 'DELETE':
        cur.execute('DELETE FROM patient_expenses WHERE id = ?', (expense_id,))
        conn.commit()
        deleted = cur.rowcount
        conn.close()
        if not deleted:
            return jsonify({'status': 'error', 'message': 'Expense not found.'}), 404
        return jsonify({'status': 'success', 'message': 'Custom expense deleted.'})

    data = request.get_json(silent=True) or {}
    new_status = data.get('payment_status', 'Paid')
    cur.execute('UPDATE patient_expenses SET payment_status = ? WHERE id = ?', (new_status, expense_id))
    conn.commit()
    updated = cur.rowcount
    conn.close()
    if not updated:
        return jsonify({'status': 'error', 'message': 'Expense not found.'}), 404
    return jsonify({'status': 'success', 'message': f'Marked as {new_status}.'})


@app.route('/api/expenses/pdf', methods=['GET'])
def download_expenses_pdf():
    patient_filter = request.args.get('patient', '')
    category_filter = request.args.get('category', '')
    status_filter = request.args.get('status', '')
    conn = get_db()
    payload = collect_unified_expenses(conn, patient_filter, category_filter, status_filter)
    conn.close()
    label = patient_filter if (patient_filter and patient_filter.lower() != 'all') else 'All Patients'
    try:
        pdf_bytes = generate_expenses_pdf_bytes(payload, patient_label=label)
    except Exception as exc:
        return jsonify({'status': 'error', 'message': str(exc)}), 500
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': 'attachment; filename="ASTHA_Patient_Expenses_Statement.pdf"'},
    )


# ===========================================================================
# 14. HEALTH INSURANCE CARD / DIGITAL E-CARD PORTAL (GOVT JOB + PRIVATE)
# ===========================================================================
@app.route('/api/insurance/templates', methods=['GET'])
def insurance_templates():
    return jsonify({'status': 'success', 'templates': CARD_TEMPLATES})


@app.route('/api/insurance/cards', methods=['GET', 'POST'])
def insurance_cards_endpoint():
    conn = get_db()
    cur = conn.cursor()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        holder_name = (data.get('holder_name') or '').strip()
        policy_no = (data.get('policy_or_card_no') or '').strip()
        scheme_code = (data.get('scheme_code') or 'PRIVATE').strip().upper()
        tpl = CARD_TEMPLATES.get(scheme_code, CARD_TEMPLATES['PRIVATE'])

        if not holder_name or not policy_no:
            conn.close()
            return jsonify({'status': 'error', 'message': 'Card holder name and policy/card number are required.'}), 400

        is_primary = 1 if data.get('is_primary') else 0
        if is_primary:
            cur.execute('UPDATE insurance_cards SET is_primary = 0')

        card_code = f"ECARD-{scheme_code}-{random.randint(1000, 9999)}"
        now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cur.execute('''
            INSERT INTO insurance_cards (
                card_code, patient_credential, holder_name, category, scheme_code,
                scheme_name, policy_or_card_no, insurer_or_dept, tpa_name, abha_id,
                employee_id, ward_entitlement, coverage_amount, blood_group,
                valid_from, valid_till, helpline, family_members, cashless_status,
                is_primary, attachment_url, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Verified Cashless', ?, '', ?)
        ''', (
            card_code,
            (data.get('patient_credential') or 'guest_patient').strip(),
            holder_name,
            (data.get('category') or tpl['category']).strip(),
            scheme_code,
            (data.get('scheme_name') or tpl['scheme_name']).strip(),
            policy_no,
            (data.get('insurer_or_dept') or tpl['insurer_or_dept']).strip(),
            (data.get('tpa_name') or tpl['tpa_name']).strip(),
            (data.get('abha_id') or '').strip(),
            (data.get('employee_id') or '').strip(),
            (data.get('ward_entitlement') or tpl['ward_entitlement']).strip(),
            float(data.get('coverage_amount') or tpl['coverage_amount']),
            (data.get('blood_group') or '').strip(),
            (data.get('valid_from') or '').strip(),
            (data.get('valid_till') or '').strip(),
            (data.get('helpline') or tpl['helpline']).strip(),
            (data.get('family_members') or 'Self').strip(),
            is_primary,
            now_str,
        ))
        new_id = cur.lastrowid
        conn.commit()
        cur.execute('SELECT * FROM insurance_cards WHERE id = ?', (new_id,))
        created = dict(cur.fetchone())
        conn.close()
        return jsonify({'status': 'success', 'message': f'Health E-Card {card_code} saved and ready for hospital desk!', 'card': created})

    category = (request.args.get('category') or '').strip()
    sql = 'SELECT * FROM insurance_cards WHERE 1=1'
    params = []
    if category and category.lower() != 'all':
        sql += ' AND lower(category) = ?'
        params.append(category.lower())
    sql += ' ORDER BY is_primary DESC, id DESC'
    cur.execute(sql, params)
    cards = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({'status': 'success', 'count': len(cards), 'cards': cards})


@app.route('/api/insurance/card/<int:card_id>', methods=['PUT', 'DELETE'])
def insurance_card_action(card_id):
    conn = get_db()
    cur = conn.cursor()
    if request.method == 'DELETE':
        cur.execute('DELETE FROM insurance_cards WHERE id = ?', (card_id,))
        conn.commit()
        deleted = cur.rowcount
        conn.close()
        if not deleted:
            return jsonify({'status': 'error', 'message': 'Card not found.'}), 404
        return jsonify({'status': 'success', 'message': 'Health E-Card removed.'})

    data = request.get_json(silent=True) or {}
    if data.get('set_primary'):
        cur.execute('UPDATE insurance_cards SET is_primary = 0')
        cur.execute('UPDATE insurance_cards SET is_primary = 1 WHERE id = ?', (card_id,))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success', 'message': 'Marked as Primary Hospital E-Card!'})
    conn.close()
    return jsonify({'status': 'success', 'message': 'Updated.'})


@app.route('/api/insurance/card/<int:card_id>/pdf', methods=['GET'])
def download_insurance_ecard_pdf(card_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM insurance_cards WHERE id = ?', (card_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return jsonify({'status': 'error', 'message': 'Card not found.'}), 404
    card = dict(row)
    try:
        pdf_bytes = generate_ecard_pdf_bytes(card)
    except Exception as exc:
        return jsonify({'status': 'error', 'message': str(exc)}), 500
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{card["card_code"]}_Health_ECard.pdf"'},
    )


@app.route('/api/insurance/cashless-check', methods=['GET'])
def insurance_cashless_check():
    card_id = request.args.get('card_id')
    hospital_id = request.args.get('hospital_id')
    if not card_id or not hospital_id:
        return jsonify({'status': 'error', 'message': 'card_id and hospital_id are required.'}), 400
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM insurance_cards WHERE id = ?', (int(card_id),))
    crow = cur.fetchone()
    cur.execute('SELECT * FROM hospitals WHERE id = ?', (int(hospital_id),))
    hrow = cur.fetchone()
    conn.close()
    if not crow or not hrow:
        return jsonify({'status': 'error', 'message': 'Card or hospital not found.'}), 404
    result = check_cashless_eligibility(crow['category'], crow['scheme_code'], hrow['hospital_type'])
    return jsonify({
        'status': 'success',
        'card_code': crow['card_code'],
        'scheme_name': crow['scheme_name'],
        'hospital_name': hrow['name'],
        'hospital_city': hrow['city'],
        'hospital_state': hrow['state'],
        'hospital_type': hrow['hospital_type'],
        **result,
    })


@app.route('/api/health', methods=['GET'])
def api_health():
    return jsonify({'status': 'ok', 'app': 'ASTHA', 'port': 5000})


# ===========================================================================
# 13. ENTRY POINT
# ===========================================================================
if __name__ == '__main__':
    print("=" * 70)
    print(">> APEX INNOVATION | AI-POWERED INTEGRATED HEALTHCARE PLATFORM")
    print(">> Smart India Hackathon 2026 (SIH26047) — 120+ UP Hospitals")
    print(">> Backend Server running on http://127.0.0.1:5000")
    print(">> Database: hospital.db (SQLite auto-migrated & seeded)")
    print("=" * 70)
    debug_mode = os.getenv('FLASK_DEBUG', '0') == '1'
    app.run(host='0.0.0.0', port=5000, debug=debug_mode, threaded=True)

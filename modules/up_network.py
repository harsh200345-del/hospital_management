"""
modules/up_network.py
Scalable Uttar Pradesh (UP) 100+ Hospital Network schema, seed data,
and Disease -> Specialty mapping for APEX Innovation (SIH 2026 — SIH26047).

Seeds idempotently (only when tables are empty):
- 120 hospitals across 20 major UP cities/districts with realistic coordinates
- 180+ doctor-to-hospital availability mappings with disease tags
- 65+ ambulance units (mix of Govt 108/102 and hospital ambulances; Ayodhya & Rampur
  start intentionally busy so the Private Vehicle Fallback can be demoed immediately)
- 40+ verified private emergency transport vehicles across UP
"""

import json
import random
import datetime

# 20 major Uttar Pradesh cities/districts with real lat/lng centers
UP_CITIES = [
    ('Lucknow', 'Lucknow', 26.8467, 80.9462),
    ('Kanpur', 'Kanpur Nagar', 26.4499, 80.3319),
    ('Varanasi', 'Varanasi', 25.3176, 82.9739),
    ('Prayagraj', 'Prayagraj', 25.4358, 81.8463),
    ('Agra', 'Agra', 27.1767, 78.0081),
    ('Noida', 'Gautam Buddha Nagar', 28.5355, 77.3910),
    ('Ghaziabad', 'Ghaziabad', 28.6692, 77.4538),
    ('Meerut', 'Meerut', 28.9845, 77.7064),
    ('Gorakhpur', 'Gorakhpur', 26.7606, 83.3732),
    ('Bareilly', 'Bareilly', 28.3670, 79.4304),
    ('Aligarh', 'Aligarh', 27.8974, 78.0880),
    ('Jhansi', 'Jhansi', 25.4484, 78.5685),
    ('Moradabad', 'Moradabad', 28.8386, 78.7733),
    ('Mathura', 'Mathura', 27.4924, 77.6737),
    ('Ayodhya', 'Ayodhya', 26.7922, 82.1998),
    ('Saharanpur', 'Saharanpur', 29.9680, 77.5552),
    ('Firozabad', 'Firozabad', 27.1591, 78.3957),
    ('Muzaffarnagar', 'Muzaffarnagar', 29.4727, 77.7085),
    ('Rampur', 'Rampur', 28.8033, 79.0250),
    ('Shahjahanpur', 'Shahjahanpur', 27.8837, 79.9122),
]

# Real flagship hospitals per city for authentic UP map demo
FLAGSHIP_HOSPITALS = {
    'Lucknow': [
        ("King George's Medical University (KGMU)", 'Medical College', 'Shah Mina Rd, Chowk, Lucknow'),
        ('SGPGI Super Specialty Hospital', 'Medical College', 'Raebareli Rd, Lucknow'),
        ('Dr. Ram Manohar Lohia Institute (RMLIMS)', 'Medical College', 'Vibhuti Khand, Gomti Nagar, Lucknow'),
        ('Balrampur District Hospital', 'Government', 'Kaiserbagh, Lucknow'),
        ('Apollomedics Super Specialty Hospital', 'Private', 'KBC-31, LDA Colony, Kanpur Rd, Lucknow'),
        ('Medanta Hospital Lucknow', 'Private', 'Shaheed Path, Sushant Golf City, Lucknow'),
    ],
    'Kanpur': [
        ('GSVM Medical College & LLR Hospital', 'Medical College', 'Swaroop Nagar, Kanpur'),
        ('LPS Institute of Cardiology', 'Government', 'GSVM Campus, Rawatpur, Kanpur'),
        ('Ursula Horsman Memorial Hospital', 'Government', 'Mall Rd, Kanpur'),
        ('Regency Hospital Tower', 'Private', 'A-2 Sarvodaya Nagar, Kanpur'),
        ('Mariampur Hospital', 'Private', 'Shastri Nagar, Kanpur'),
        ('Kanpur Trauma & Emergency Centre', 'Trauma Center', 'GT Rd, Kanpur'),
    ],
    'Varanasi': [
        ('Sir Sunderlal Hospital (BHU)', 'Medical College', 'BHU Campus, Lanka, Varanasi'),
        ('Homi Bhabha Cancer Hospital', 'Government', 'Lahartara, Varanasi'),
        ('Pandit Deen Dayal Upadhyay District Hospital', 'Government', 'Pandeypur, Varanasi'),
        ('Apex Super Speciality Hospital', 'Private', 'DLW Hydel Rd, Varanasi'),
        ('Heritage Hospitals Varanasi', 'Private', 'Lanka, BHU Rd, Varanasi'),
        ('Varanasi Trauma Centre (BHU)', 'Trauma Center', 'Susuwahi, Varanasi'),
    ],
    'Prayagraj': [
        ('Swaroop Rani Nehru Hospital (MLNMC)', 'Medical College', 'Mahatma Gandhi Marg, Civil Lines, Prayagraj'),
        ('Tej Bahadur Sapru (Beli) Hospital', 'Government', 'Stanley Rd, Civil Lines, Prayagraj'),
        ('Kamla Nehru Memorial Hospital', 'Private', 'Hashimpur Rd, George Town, Prayagraj'),
        ('Nazareth Hospital Prayagraj', 'Private', 'Kamla Nehru Rd, Prayagraj'),
        ('United Medicity Hospital', 'Private', 'Rawatpur, Prayagraj'),
        ('Prayagraj Trauma & Care Centre', 'Trauma Center', 'Naini Link Rd, Prayagraj'),
    ],
    'Agra': [
        ('Sarojini Naidu Medical College (SNMC)', 'Medical College', 'Hospital Rd, Agra'),
        ('District Hospital Agra', 'Government', 'Chhipitola, Agra'),
        ('Pushpanjali Hospital & Research Centre', 'Private', 'Delhi Gate, Agra'),
        ('Synergy Plus Super Speciality Hospital', 'Private', 'NH-2, Sikandra, Agra'),
        ('Rainbow Hospital Agra', 'Private', 'Sikandra, Agra'),
        ('Agra Highway Trauma Centre', 'Trauma Center', 'NH-19 Bypass, Agra'),
    ],
    'Noida': [
        ('District Combined Hospital Noida', 'Government', 'Sector 30, Noida'),
        ('Post Graduate Institute of Child Health', 'Medical College', 'Sector 30, Noida'),
        ('Max Super Speciality Hospital Noida', 'Private', 'Sector 19, Noida'),
        ('Fortis Hospital Noida', 'Private', 'Sector 62, Noida'),
        ('Kailash Hospital & Heart Institute', 'Private', 'Sector 27, Noida'),
        ('Jaypee Super Speciality Hospital', 'Private', 'Sector 128, Noida'),
    ],
    'Ghaziabad': [
        ('MMG District Hospital Ghaziabad', 'Government', 'Navyug Market, Ghaziabad'),
        ('Yashoda Super Speciality Hospital', 'Private', 'Kaushambi, Ghaziabad'),
        ('Max Super Speciality Vaishali', 'Private', 'Vaishali, Ghaziabad'),
        ('Columbia Asia / Manipal Hospital', 'Private', 'NH-24, Hapur Rd, Ghaziabad'),
        ('Santosh Medical College Hospital', 'Medical College', 'Pratap Vihar, Ghaziabad'),
        ('Ghaziabad Emergency Trauma Centre', 'Trauma Center', 'Raj Nagar Extension, Ghaziabad'),
    ],
    'Meerut': [
        ('LLRM Medical College & SVBP Hospital', 'Medical College', 'Garh Rd, Meerut'),
        ('Pyare Lal Sharma District Hospital', 'Government', 'Begum Bridge Rd, Meerut'),
        ('Subharti Medical College Hospital', 'Medical College', 'NH-58, Subhartipuram, Meerut'),
        ('Anand Hospital Meerut', 'Private', 'Garh Rd, Meerut'),
        ('Nutema Hospital Meerut', 'Private', 'Saket, Meerut'),
        ('Meerut NH-58 Trauma Centre', 'Trauma Center', 'Modipuram, Meerut'),
    ],
    'Gorakhpur': [
        ('AIIMS Gorakhpur', 'Medical College', 'Kunraghat, Gorakhpur'),
        ('BRD Medical College & Nehru Hospital', 'Medical College', 'Medical College Rd, Gorakhpur'),
        ('District Hospital Gorakhpur', 'Government', 'Civil Lines, Gorakhpur'),
        ('Gorakhnath Hospital', 'Private', 'Gorakhnath Temple Rd, Gorakhpur'),
        ('Fatima Hospital Gorakhpur', 'Private', 'Padri Bazar, Gorakhpur'),
        ('Gorakhpur Regional Trauma Centre', 'Trauma Center', 'Taramandal, Gorakhpur'),
    ],
    'Bareilly': [
        ('District Hospital Bareilly', 'Government', 'Civil Lines, Bareilly'),
        ('SRMS Institute of Medical Sciences', 'Medical College', 'Bhojipura, Bareilly'),
        ('Rohilkhand Medical College Hospital', 'Medical College', 'Pilibhit Bypass, Bareilly'),
        ('Clara Swain Mission Hospital', 'Private', 'Civil Lines, Bareilly'),
        ('Gangasheel Advanced Medical Hospital', 'Private', 'Deen Dayal Puram, Bareilly'),
        ('Bareilly Highway Trauma Centre', 'Trauma Center', 'Rampur Rd, Bareilly'),
    ],
    'Aligarh': [
        ('Jawaharlal Nehru Medical College (AMU)', 'Medical College', 'Medical Rd, AMU, Aligarh'),
        ('Malkhan Singh District Hospital', 'Government', 'Centre Point, Aligarh'),
        ('Varun Hospital Aligarh', 'Private', 'Vishnupuri, Aligarh'),
        ('MaxCare Hospital Aligarh', 'Private', 'Ramghat Rd, Aligarh'),
        ('Deen Dayal Upadhyay Combined Hospital', 'Government', 'Ramghat Rd, Aligarh'),
        ('Aligarh Trauma & Ortho Centre', 'Trauma Center', 'GT Rd, Aligarh'),
    ],
    'Jhansi': [
        ('Maharani Laxmi Bai Medical College', 'Medical College', 'Kanpur Rd, Jhansi'),
        ('District Hospital Jhansi', 'Government', 'Civil Lines, Jhansi'),
        ('St. Jude Hospital Jhansi', 'Private', 'Sipri Bazar, Jhansi'),
        ('Jhansi LifeCare Hospital', 'Private', 'Gwalior Rd, Jhansi'),
        ('Bundelkhand Trauma Centre', 'Trauma Center', 'Shivpuri Rd, Jhansi'),
        ('Nirmal Multi Speciality Hospital', 'Private', 'Medical Bypass, Jhansi'),
    ],
    'Moradabad': [
        ('District Hospital Moradabad', 'Government', 'Station Rd, Moradabad'),
        ('Teerthanker Mahaveer Medical College', 'Medical College', 'Delhi Rd, Moradabad'),
        ('Vivekananda Hospital & Research Centre', 'Private', 'Kanth Rd, Moradabad'),
        ('Apex Hospital Moradabad', 'Private', 'Ram Ganga Vihar, Moradabad'),
        ('Sai Hospital Moradabad', 'Private', 'Delhi Rd, Moradabad'),
        ('Moradabad Trauma & Cardiac Centre', 'Trauma Center', 'Kanth Rd, Moradabad'),
    ],
    'Mathura': [
        ('District Hospital Mathura', 'Government', 'Dampier Nagar, Mathura'),
        ('K.D. Medical College Hospital', 'Medical College', 'NH-19, Akbarpur, Mathura'),
        ('Nayati Medicity Mathura', 'Private', 'NH-19, Mathura'),
        ('Brij Chikitsa Sansthan', 'Private', 'Vrindavan Rd, Mathura'),
        ('Ramakrishna Mission Sevashrama', 'Private', 'Vrindavan, Mathura'),
        ('Yamuna Expressway Trauma Centre', 'Trauma Center', 'Raya Cut, Mathura'),
    ],
    'Ayodhya': [
        ('Rajarshi Dashrath Medical College', 'Medical College', 'Darshan Nagar, Ayodhya'),
        ('District Hospital Ayodhya', 'Government', 'Civil Lines, Ayodhya'),
        ('Sriram Hospital Ayodhya', 'Government', 'Naya Ghat, Ayodhya'),
        ('Ayodhya Super Speciality Hospital', 'Private', 'Deokali Bypass, Ayodhya'),
        ('Saryu Care & Maternity Centre', 'Private', 'Naka Rd, Ayodhya'),
        ('Ayodhya Highway Trauma Centre', 'Trauma Center', 'NH-27, Faizabad Rd, Ayodhya'),
    ],
    'Saharanpur': [
        ('Shaikh-ul-Hind Medical College', 'Medical College', 'Pilhani, Saharanpur'),
        ('SBD District Hospital Saharanpur', 'Government', 'Court Rd, Saharanpur'),
        ('Medigram Super Speciality Hospital', 'Private', 'Ambala Rd, Saharanpur'),
        ('Saharanpur Heart & Neuro Centre', 'Private', 'Delhi Rd, Saharanpur'),
        ('Global Care Hospital', 'Private', 'Chilkana Rd, Saharanpur'),
        ('Saharanpur Trauma Centre', 'Trauma Center', 'Dehradun Rd, Saharanpur'),
    ],
    'Firozabad': [
        ('Autonomous State Medical College Firozabad', 'Medical College', 'NH-2, Firozabad'),
        ('District Hospital Firozabad', 'Government', 'Station Rd, Firozabad'),
        ('S.N. Memorial Hospital', 'Private', 'Agra Gate, Firozabad'),
        ('Bansal Multi Speciality Hospital', 'Private', 'Byepass Rd, Firozabad'),
        ('City Care Hospital Firozabad', 'Private', 'Suhag Nagar, Firozabad'),
        ('Firozabad Trauma & Emergency Hub', 'Trauma Center', 'NH-19, Firozabad'),
    ],
    'Muzaffarnagar': [
        ('Muzaffarnagar Medical College', 'Medical College', 'Begrajpur, NH-58, Muzaffarnagar'),
        ('District Hospital Muzaffarnagar', 'Government', 'Civil Lines, Muzaffarnagar'),
        ('Vardhman Hospital Muzaffarnagar', 'Private', 'Jansath Rd, Muzaffarnagar'),
        ('Shree Balaji Multi Speciality', 'Private', 'Roorkee Rd, Muzaffarnagar'),
        ('Navjeevan Care Hospital', 'Private', 'Bhupa Rd, Muzaffarnagar'),
        ('NH-58 Muzaffarnagar Trauma Centre', 'Trauma Center', 'Mansurpur, Muzaffarnagar'),
    ],
    'Rampur': [
        ('District Hospital Rampur', 'Government', 'Civil Lines, Rampur'),
        ('Rampur Women & Child Hospital', 'Government', 'Shahbad Gate, Rampur'),
        ('Jauhar Hospital & Research Centre', 'Private', 'Swar Rd, Rampur'),
        ('Shifa Multi Speciality Hospital', 'Private', 'Bareilly Rd, Rampur'),
        ('City Life Hospital Rampur', 'Private', 'Nainital Rd, Rampur'),
        ('Rampur Emergency Trauma Unit', 'Trauma Center', 'NH-24 Bypass, Rampur'),
    ],
    'Shahjahanpur': [
        ('Pt. Ram Prasad Bismil Medical College', 'Medical College', 'Kachha Katra, Shahjahanpur'),
        ('District Hospital Shahjahanpur', 'Government', 'Civil Lines, Shahjahanpur'),
        ('Varun Arjun Medical Hospital', 'Medical College', 'Banthra, Shahjahanpur'),
        ('Kalyan Care Hospital', 'Private', 'Bareilly Mod, Shahjahanpur'),
        ('Shree Ram Super Speciality', 'Private', 'Sadar Bazar, Shahjahanpur'),
        ('Shahjahanpur Trauma Centre', 'Trauma Center', 'NH-24, Shahjahanpur'),
    ],
}

SPECIALTIES = [
    'Cardiology', 'Endocrinology', 'General Medicine', 'Pulmonology',
    'Nephrology', 'Neurology', 'Orthopedics', 'Dermatology',
    'Ophthalmology', 'Gynecology', 'Gastroenterology', 'Psychiatry',
    'Oncology', 'Pediatrics', 'ENT', 'Emergency & Trauma',
]

# Disease / symptom keywords mapped to specialties
DISEASE_SPECIALTY_MAP = {
    'heart attack': ('Cardiology', 'Chest pain, blocked arteries, heart rhythm & cardiac care'),
    'chest pain': ('Cardiology', 'Cardiac evaluation, ECG, angiography & heart care'),
    'heart': ('Cardiology', 'Heart conditions, blood pressure & valve disorders'),
    'hypertension': ('Cardiology', 'High blood pressure management'),
    'high bp': ('Cardiology', 'High blood pressure management'),
    'diabetes': ('Endocrinology', 'Blood sugar, HbA1c, insulin & metabolic care'),
    'sugar': ('Endocrinology', 'Blood sugar & diabetes management'),
    'thyroid': ('Endocrinology', 'TSH, T3, T4, goiter & hormonal disorders'),
    'pcos': ('Endocrinology', 'Hormonal & metabolic health'),
    'dengue': ('General Medicine', 'Viral fever, platelet monitoring & recovery'),
    'malaria': ('General Medicine', 'Parasitic fever & acute infection care'),
    'typhoid': ('General Medicine', 'Bacterial fever & general medical care'),
    'fever': ('General Medicine', 'Acute fever, flu & general consultation'),
    'infection': ('General Medicine', 'General bacterial and viral infection care'),
    'asthma': ('Pulmonology', 'Breathing difficulty, inhalers & airway care'),
    'tb': ('Pulmonology', 'Tuberculosis diagnosis & lung care'),
    'pneumonia': ('Pulmonology', 'Lung infection & respiratory care'),
    'cough': ('Pulmonology', 'Chronic cough, wheezing & chest care'),
    'breathing': ('Pulmonology', 'Shortness of breath & respiratory care'),
    'kidney stone': ('Nephrology', 'Renal calculi, kidney pain & urinary care'),
    'kidney': ('Nephrology', 'CKD, creatinine, dialysis & kidney care'),
    'uti': ('Nephrology', 'Urinary tract infection & renal evaluation'),
    'migraine': ('Neurology', 'Severe headache, nerve & brain care'),
    'stroke': ('Neurology', 'Brain stroke, paralysis & emergency neuro care'),
    'epilepsy': ('Neurology', 'Seizures & neurological disorders'),
    'headache': ('Neurology', 'Chronic headache & neurological checkup'),
    'fracture': ('Orthopedics', 'Broken bones, plaster & orthopedic surgery'),
    'arthritis': ('Orthopedics', 'Joint pain, swelling & bone care'),
    'back pain': ('Orthopedics', 'Spine, disc & musculoskeletal care'),
    'joint pain': ('Orthopedics', 'Knee, hip & shoulder joint care'),
    'skin rash': ('Dermatology', 'Allergy, rash, eczema & fungal infections'),
    'eczema': ('Dermatology', 'Chronic skin inflammation & dermatology care'),
    'acne': ('Dermatology', 'Skin, hair & dermatological treatment'),
    'cataract': ('Ophthalmology', 'Vision clouding & eye surgery'),
    'eye': ('Ophthalmology', 'Eye checkup, glaucoma & vision care'),
    'glaucoma': ('Ophthalmology', 'Eye pressure & optic nerve care'),
    'pregnancy': ('Gynecology', 'Maternity, prenatal care & delivery'),
    'periods': ('Gynecology', 'Women’s reproductive health & care'),
    'jaundice': ('Gastroenterology', 'Liver bilirubin, hepatitis & digestive care'),
    'hepatitis': ('Gastroenterology', 'Liver infection & GI care'),
    'ulcer': ('Gastroenterology', 'Stomach acidity, ulcer & endoscopy'),
    'liver': ('Gastroenterology', 'Fatty liver, LFT & GI consultation'),
    'stomach': ('Gastroenterology', 'Abdominal pain, digestion & acidity'),
    'depression': ('Psychiatry', 'Mental health counseling & therapy'),
    'anxiety': ('Psychiatry', 'Stress, panic & mental well-being support'),
    'cancer': ('Oncology', 'Tumor screening, biopsy & cancer care'),
    'tumor': ('Oncology', 'Oncology evaluation & treatment planning'),
    'child fever': ('Pediatrics', 'Infant & child health consultation'),
    'vaccination': ('Pediatrics', 'Child immunization & growth check'),
    'ent': ('ENT', 'Ear, nose, throat & sinus disorders'),
    'sinus': ('ENT', 'Sinusitis, nasal block & throat care'),
    'tonsils': ('ENT', 'Throat infection & tonsil care'),
    'accident': ('Emergency & Trauma', 'Immediate trauma, bleeding & ICU care'),
    'burn': ('Emergency & Trauma', 'Burn injury & emergency stabilization'),
    'trauma': ('Emergency & Trauma', '24x7 critical trauma & emergency response'),
}

FIRST_NAMES = [
    'Dr. Rajesh', 'Dr. Priya', 'Dr. Anil', 'Dr. Sunita', 'Dr. Vivek', 'Dr. Ananya',
    'Dr. Pankaj', 'Dr. Neha', 'Dr. Sanjay', 'Dr. Pooja', 'Dr. Arvind', 'Dr. Kavita',
    'Dr. Manoj', 'Dr. Shalini', 'Dr. Deepak', 'Dr. Ritu', 'Dr. Amit', 'Dr. Meera',
    'Dr. Harish', 'Dr. Swati', 'Dr. Suresh', 'Dr. Rekha', 'Dr. Ashok', 'Dr. Divya',
]
LAST_NAMES = [
    'Sharma', 'Verma', 'Gupta', 'Singh', 'Mishra', 'Tiwari', 'Pandey', 'Tripathi',
    'Agarwal', 'Srivastava', 'Rastogi', 'Shukla', 'Khan', 'Siddiqui', 'Yadav', 'Chauhan',
    'Saxena', 'Bajpai', 'Dwivedi', 'Pathak', 'Kapoor', 'Joshi',
]
DRIVER_NAMES = [
    'Ramesh Yadav', 'Suresh Verma', 'Imran Ali', 'Mahesh Kumar', 'Dinesh Chauhan',
    'Ravindra Singh', 'Ajay Maurya', 'Salman Khan', 'Brijesh Tiwari', 'Vinod Sharma',
    'Santosh Patel', 'Naresh Gupta', 'Arjun Nishad', 'Kailash Pal', 'Deepak Raj',
]
TIME_SLOTS = [
    '09:00 AM - 01:00 PM',
    '10:00 AM - 02:00 PM',
    '02:00 PM - 06:00 PM',
    '04:00 PM - 08:00 PM',
    '24×7 Emergency Duty',
]

# Cities intentionally set to all-BUSY ambulances on initial seed to showcase Private Vehicle Fallback
DEFAULT_BUSY_AMBULANCE_CITIES = {'Ayodhya', 'Rampur'}


def init_up_network_schema_and_seed(conn):
    """Create tables + indexes for 100+ UP hospital network and seed idempotently."""
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS hospitals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hospital_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            city TEXT NOT NULL,
            district TEXT NOT NULL,
            state TEXT DEFAULT 'Uttar Pradesh',
            hospital_type TEXT NOT NULL,
            address TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            phone TEXT NOT NULL,
            emergency_24x7 INTEGER DEFAULT 1,
            total_beds INTEGER DEFAULT 100,
            available_beds INTEGER DEFAULT 25,
            icu_beds INTEGER DEFAULT 10,
            specialties_json TEXT NOT NULL,
            rating REAL DEFAULT 4.5
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS hospital_doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hospital_id INTEGER NOT NULL,
            doctor_name TEXT NOT NULL,
            specialization TEXT NOT NULL,
            disease_tags TEXT NOT NULL,
            qualification TEXT NOT NULL,
            experience_years INTEGER DEFAULT 10,
            opd_room TEXT,
            time_slot TEXT NOT NULL,
            fee TEXT NOT NULL,
            availability_status TEXT DEFAULT 'Available Now',
            phone TEXT,
            rating REAL DEFAULT 4.7,
            FOREIGN KEY (hospital_id) REFERENCES hospitals (id)
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS ambulances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ambulance_code TEXT UNIQUE NOT NULL,
            vehicle_no TEXT NOT NULL,
            ambulance_type TEXT NOT NULL,
            hospital_id INTEGER,
            hospital_name TEXT NOT NULL,
            city TEXT NOT NULL,
            driver_name TEXT NOT NULL,
            driver_phone TEXT NOT NULL,
            status TEXT DEFAULT 'Available',
            eta_minutes INTEGER DEFAULT 10,
            cost_label TEXT DEFAULT 'Free (Govt 108)',
            is_govt_108 INTEGER DEFAULT 0,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (hospital_id) REFERENCES hospitals (id)
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS private_vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_code TEXT UNIQUE NOT NULL,
            vehicle_no TEXT NOT NULL,
            vehicle_type TEXT NOT NULL,
            city TEXT NOT NULL,
            owner_driver TEXT NOT NULL,
            phone TEXT NOT NULL,
            rate_per_km REAL DEFAULT 14.0,
            has_oxygen INTEGER DEFAULT 0,
            has_stretcher INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Available',
            rating REAL DEFAULT 4.6,
            area TEXT NOT NULL
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS dispatch_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_code TEXT UNIQUE NOT NULL,
            mode TEXT NOT NULL,
            unit_code TEXT NOT NULL,
            unit_label TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            patient_phone TEXT NOT NULL,
            city TEXT NOT NULL,
            pickup_address TEXT NOT NULL,
            destination_hospital TEXT,
            emergency_note TEXT,
            driver_phone TEXT,
            status TEXT DEFAULT 'Dispatched',
            created_at TEXT NOT NULL
        )
    ''')

    # Performance indexes for scaling past 100+ / 1,000+ hospitals
    cur.execute('CREATE INDEX IF NOT EXISTS idx_hospitals_city ON hospitals (city)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_hospitals_type ON hospitals (hospital_type)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_hdoc_hospital ON hospital_doctors (hospital_id)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_hdoc_spec ON hospital_doctors (specialization)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_amb_city_status ON ambulances (city, status)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_pvt_city_status ON private_vehicles (city, status)')

    # Seed 120 UP hospitals if empty
    cur.execute('SELECT COUNT(*) as cnt FROM hospitals')
    if cur.fetchone()['cnt'] == 0:
        rng = random.Random(2026)  # deterministic realistic coordinates & values
        now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        h_idx = 1

        # Build reverse disease tags per specialty
        spec_diseases = {}
        for dkey, (sp, _) in DISEASE_SPECIALTY_MAP.items():
            spec_diseases.setdefault(sp, []).append(dkey)

        for city, district, base_lat, base_lng in UP_CITIES:
            entries = FLAGSHIP_HOSPITALS[city]
            for pos, (hname, htype, addr) in enumerate(entries):
                hcode = f'UP-H{h_idx:03d}'
                # Slight deterministic scatter around city center (approx 1.5 - 6 km)
                lat = round(base_lat + rng.uniform(-0.045, 0.045), 5)
                lng = round(base_lng + rng.uniform(-0.048, 0.048), 5)

                if htype == 'Medical College':
                    specs = rng.sample(SPECIALTIES, 10)
                    total_beds = rng.randint(450, 1200)
                    icu = rng.randint(40, 120)
                elif htype == 'Trauma Center':
                    specs = ['Emergency & Trauma', 'Orthopedics', 'Neurology', 'Cardiology', 'General Medicine', 'Pulmonology']
                    total_beds = rng.randint(120, 320)
                    icu = rng.randint(20, 60)
                elif htype == 'Government':
                    specs = list(set(['General Medicine', 'Pediatrics', 'Gynecology', 'Orthopedics', 'Emergency & Trauma'] + rng.sample(SPECIALTIES, 4)))
                    total_beds = rng.randint(180, 480)
                    icu = rng.randint(12, 40)
                else:
                    specs = rng.sample(SPECIALTIES, 7)
                    total_beds = rng.randint(80, 380)
                    icu = rng.randint(10, 50)

                avail_beds = max(4, int(total_beds * rng.uniform(0.12, 0.34)))
                phone = f'0522-{rng.randint(2200000, 2999999)}' if city == 'Lucknow' else f'+91 {rng.randint(70000, 99999)}{rng.randint(10000, 99999)}'
                rating = round(rng.uniform(4.1, 4.9), 1)

                cur.execute('''
                    INSERT INTO hospitals (
                        hospital_code, name, city, district, state, hospital_type,
                        address, latitude, longitude, phone, emergency_24x7,
                        total_beds, available_beds, icu_beds, specialties_json, rating
                    ) VALUES (?, ?, ?, ?, 'Uttar Pradesh', ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
                ''', (hcode, hname, city, district, htype, addr, lat, lng, phone, total_beds, avail_beds, icu, json.dumps(specs), rating))
                hid = cur.lastrowid

                # Seed 2 doctors per hospital -> 240 doctor-hospital mappings!
                doc_specs = specs[:2] if len(specs) >= 2 else specs
                for d_i, sp in enumerate(doc_specs):
                    dname = f'{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}'
                    tags = ', '.join(spec_diseases.get(sp, [sp.lower()]))
                    qual = 'MD, DM' if sp in ('Cardiology', 'Endocrinology', 'Neurology', 'Nephrology', 'Gastroenterology', 'Oncology') else ('MS' if sp in ('Orthopedics', 'Ophthalmology', 'Gynecology', 'ENT') else 'MBBS, MD')
                    exp = rng.randint(6, 26)
                    opd = f'OPD-{rng.randint(101, 412)}, Floor {rng.randint(1, 4)}'
                    slot = '24×7 Emergency Duty' if sp == 'Emergency & Trauma' else rng.choice(TIME_SLOTS[:4])
                    fee = '₹0 (Govt OPD)' if htype in ('Government', 'Medical College', 'Trauma Center') else f'₹{rng.choice([400, 500, 600, 750, 900, 1000])}'
                    avail_status = rng.choices(['Available Now', 'Today', 'On Call'], weights=[55, 30, 15])[0]
                    dphone = f'+91 {rng.randint(70000, 99999)}{rng.randint(10000, 99999)}'
                    drating = round(rng.uniform(4.3, 4.9), 1)
                    cur.execute('''
                        INSERT INTO hospital_doctors (
                            hospital_id, doctor_name, specialization, disease_tags,
                            qualification, experience_years, opd_room, time_slot,
                            fee, availability_status, phone, rating
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (hid, dname, sp, tags, qual, exp, opd, slot, fee, avail_status, dphone, drating))

                # Seed 3–4 ambulance units per city (attached to first 3–4 hospitals)
                if pos < 4:
                    amb_type = ['BLS', 'ALS / ICU', 'Cardiac', 'Neonatal'][pos]
                    is_govt = 1 if pos in (0, 1) else 0
                    amb_code = f'UP-AMB-{h_idx:03d}'
                    plate = f'UP-{rng.randint(14, 93)}-{rng.choice(["AG", "BG", "G", "AT"])}-{rng.randint(1000, 9999)}'
                    if city in DEFAULT_BUSY_AMBULANCE_CITIES:
                        amb_status = 'Busy' if pos % 2 == 0 else 'En Route'
                    else:
                        amb_status = 'Available' if pos < 3 else rng.choice(['Available', 'Busy'])
                    eta = rng.randint(6, 18) if amb_status == 'Available' else rng.randint(25, 48)
                    cost = 'Free (Govt 108)' if is_govt else f'₹{rng.choice([800, 1200, 1800, 2200])} base'
                    cur.execute('''
                        INSERT INTO ambulances (
                            ambulance_code, vehicle_no, ambulance_type, hospital_id,
                            hospital_name, city, driver_name, driver_phone, status,
                            eta_minutes, cost_label, is_govt_108, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        amb_code, plate, amb_type, hid, hname, city,
                        rng.choice(DRIVER_NAMES), f'+91 {rng.randint(70000, 99999)}{rng.randint(10000, 99999)}',
                        amb_status, eta, cost, is_govt, now_str,
                    ))

                h_idx += 1

            # Seed 2 private emergency transport vehicles per UP city -> 40 vehicles total
            for pv_i in range(2):
                pv_code = f'UP-PVT-{city[:3].upper()}-{pv_i + 1:02d}'
                vtype = rng.choice(['Equipped Van', 'SUV (Innova/Bolero)', 'Sedan', 'Winger Patient Van', 'E-Rickshaw (Local)'])
                plate = f'UP-{rng.randint(14, 93)}-{rng.choice(["T", "AT", "BT"])}-{rng.randint(1000, 9999)}'
                rate = 9.0 if 'E-Rickshaw' in vtype else (12.0 if vtype == 'Sedan' else rng.choice([15.0, 18.0, 20.0]))
                has_o2 = 1 if ('Van' in vtype or 'SUV' in vtype) else 0
                has_str = 1 if 'Van' in vtype else 0
                area = f'{rng.choice(["Civil Lines", "Station Rd", "Main Bypass", "Bus Stand", "Medical College Gate"])}, {city}'
                cur.execute('''
                    INSERT INTO private_vehicles (
                        vehicle_code, vehicle_no, vehicle_type, city, owner_driver,
                        phone, rate_per_km, has_oxygen, has_stretcher, status, rating, area
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Available', ?, ?)
                ''', (
                    pv_code, plate, vtype, city, rng.choice(DRIVER_NAMES),
                    f'+91 {rng.randint(70000, 99999)}{rng.randint(10000, 99999)}',
                    rate, has_o2, has_str, round(rng.uniform(4.2, 4.9), 1), area,
                ))

        conn.commit()


def resolve_disease_query(disease_text):
    """Return (matched_specialty, explanation, matched_keyword) for a disease/symptom string."""
    q = (disease_text or '').strip().lower()
    if not q:
        return None, None, None
    # Longest key first for precision (e.g. 'heart attack' before 'heart')
    for key in sorted(DISEASE_SPECIALTY_MAP.keys(), key=len, reverse=True):
        if key in q or q in key:
            spec, desc = DISEASE_SPECIALTY_MAP[key]
            return spec, desc, key
    return None, None, None

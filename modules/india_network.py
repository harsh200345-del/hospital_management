"""
modules/india_network.py
Expands APEX Innovation (SIH 2026 — SIH26047) from Uttar Pradesh to a
Pan-India Hospital, Doctor, Ambulance & Private Vehicle Fallback Network.

Runs idempotently alongside modules/up_network.py:
- Preserves ALL existing UP hospitals (including user-added hospitals).
- Safely adds `state` column to `ambulances` & `private_vehicles` if missing.
- Seeds 22 additional Indian States/UTs (25 major cities, 75 flagship hospitals,
  150 doctor mappings, 50 ambulances, and 50 private emergency vehicles).
"""

import json
import random
import datetime
from .up_network import SPECIALTIES, DISEASE_SPECIALTY_MAP, FIRST_NAMES, LAST_NAMES, DRIVER_NAMES, TIME_SLOTS

# (state, city, district, base_lat, base_lng, [(hospital_name, type, address), ...])
INDIA_FLAGSHIPS = [
    ('Delhi NCR', 'New Delhi', 'New Delhi', 28.6139, 77.2090, [
        ('AIIMS New Delhi', 'Medical College', 'Sri Aurobindo Marg, Ansari Nagar, New Delhi'),
        ('Safdarjung Hospital', 'Government', 'Ring Rd, Ansari Nagar East, New Delhi'),
        ('Indraprastha Apollo Hospital', 'Private', 'Sarita Vihar, Delhi Mathura Rd, New Delhi'),
    ]),
    ('Haryana', 'Gurugram', 'Gurugram', 28.4595, 77.0266, [
        ('Medanta - The Medicity', 'Private', 'CH Baktawar Singh Rd, Sector 38, Gurugram'),
        ('Fortis Memorial Research Institute', 'Private', 'Sector 44, Opp. HUDA City Centre, Gurugram'),
        ('Civil Hospital Gurugram', 'Government', 'Sector 10, Gurugram'),
    ]),
    ('Maharashtra', 'Mumbai', 'Mumbai', 19.0760, 72.8777, [
        ('KEM Hospital & Seth GS Medical College', 'Medical College', 'Acharya Donde Marg, Parel, Mumbai'),
        ('Tata Memorial Hospital', 'Government', 'Dr. E Borges Rd, Parel, Mumbai'),
        ('Lilavati Hospital & Research Centre', 'Private', 'A-791, Bandra Reclamation, Mumbai'),
    ]),
    ('Maharashtra', 'Pune', 'Pune', 18.5204, 73.8567, [
        ('Sassoon General Hospital (BJMC)', 'Medical College', 'Jay Prakash Narayan Rd, Pune'),
        ('Ruby Hall Clinic', 'Private', '40, Sassoon Rd, Sangamvadi, Pune'),
        ('Deenanath Mangeshkar Hospital', 'Private', 'Erandwane, Pune'),
    ]),
    ('Karnataka', 'Bengaluru', 'Bengaluru Urban', 12.9716, 77.5946, [
        ('NIMHANS Bengaluru', 'Medical College', 'Hosur Rd, Lakkasandra, Bengaluru'),
        ('Victoria Hospital (BMCRI)', 'Government', 'Fort Rd, Kalasipalya, Bengaluru'),
        ('Manipal Hospital Old Airport Rd', 'Private', '98 HAL Old Airport Rd, Bengaluru'),
    ]),
    ('Tamil Nadu', 'Chennai', 'Chennai', 13.0827, 80.2707, [
        ('Rajiv Gandhi Govt General Hospital', 'Medical College', 'EVR Periyar Salai, Park Town, Chennai'),
        ('Apollo Hospitals Greams Road', 'Private', '21 Greams Lane, Thousand Lights, Chennai'),
        ('MIOT International', 'Private', '4/112 Mount Poonamallee Rd, Manapakkam, Chennai'),
    ]),
    ('Tamil Nadu', 'Vellore', 'Vellore', 12.9165, 79.1325, [
        ('Christian Medical College (CMC)', 'Medical College', 'Ida Scudder Rd, Vellore'),
        ('Government Vellore Medical College', 'Government', 'Adukkamparai, Vellore'),
        ('Sri Narayani Hospital & Research', 'Private', 'Sripuram, Thirumalaikodi, Vellore'),
    ]),
    ('Telangana', 'Hyderabad', 'Hyderabad', 17.3850, 78.4867, [
        ('Nizam’s Institute of Medical Sciences (NIMS)', 'Medical College', 'Punjagutta, Hyderabad'),
        ('Osmania General Hospital', 'Government', 'Afzal Gunj, Hyderabad'),
        ('Yashoda Hospitals Somajiguda', 'Private', 'Raj Bhavan Rd, Somajiguda, Hyderabad'),
    ]),
    ('Andhra Pradesh', 'Visakhapatnam', 'Visakhapatnam', 17.6868, 83.2185, [
        ('King George Hospital (AMC)', 'Medical College', 'Maharani Peta, Visakhapatnam'),
        ('Apollo Hospitals Health City', 'Private', 'Arilova, Chinagadili, Visakhapatnam'),
        ('CARE Hospitals Visakhapatnam', 'Private', 'Ram Nagar, Visakhapatnam'),
    ]),
    ('Kerala', 'Kochi', 'Ernakulam', 9.9312, 76.2673, [
        ('Amrita Institute of Medical Sciences', 'Medical College', 'AIMS Ponekkara, Edappally, Kochi'),
        ('General Hospital Ernakulam', 'Government', 'Hospital Rd, Marine Drive, Kochi'),
        ('Aster Medcity Kochi', 'Private', 'Cheranalloor, South Chittoor, Kochi'),
    ]),
    ('West Bengal', 'Kolkata', 'Kolkata', 22.5726, 88.3639, [
        ('SSKM Hospital (IPGMER)', 'Medical College', '244 AJC Bose Rd, Bhowanipore, Kolkata'),
        ('RG Kar Medical College & Hospital', 'Medical College', '1 Khudiram Bose Sarani, Kolkata'),
        ('Apollo Multispeciality Kolkata', 'Private', '58 Canal Circular Rd, Kankurgachi, Kolkata'),
    ]),
    ('Gujarat', 'Ahmedabad', 'Ahmedabad', 23.0225, 72.5714, [
        ('Civil Hospital Ahmedabad (BJMC)', 'Medical College', 'Asarwa, Ahmedabad'),
        ('Zydus Hospital Ahmedabad', 'Private', 'SG Highway, Thaltej, Ahmedabad'),
        ('Sterling Hospital Ahmedabad', 'Private', 'Memnagar, Ahmedabad'),
    ]),
    ('Rajasthan', 'Jaipur', 'Jaipur', 26.9124, 75.7873, [
        ('SMS Medical College & Hospital', 'Medical College', 'Jawahar Lal Nehru Marg, Jaipur'),
        ('Fortis Escorts Hospital Jaipur', 'Private', 'Malviya Nagar, JLN Marg, Jaipur'),
        ('Narayana Multispeciality Jaipur', 'Private', 'Sector 28, Pratap Nagar, Jaipur'),
    ]),
    ('Madhya Pradesh', 'Bhopal', 'Bhopal', 23.2599, 77.4126, [
        ('AIIMS Bhopal', 'Medical College', 'Saket Nagar, Bhopal'),
        ('Hamidia Hospital (GMC)', 'Government', 'Royal Market, Bhopal'),
        ('Bansal Hospital Bhopal', 'Private', 'Shahpura, Bhopal'),
    ]),
    ('Madhya Pradesh', 'Indore', 'Indore', 22.7196, 75.8577, [
        ('MY Hospital (MGM Medical College)', 'Medical College', 'CRP Line, Indore'),
        ('CHL Hospitals Indore', 'Private', 'AB Rd, LIG Square, Indore'),
        ('Bombay Hospital Indore', 'Private', 'Ring Rd, Scheme 94, Indore'),
    ]),
    ('Bihar', 'Patna', 'Patna', 25.5941, 85.1376, [
        ('AIIMS Patna', 'Medical College', 'Phulwari Sharif, Patna'),
        ('PMCH Patna', 'Medical College', 'Ashok Rajpath, Patna'),
        ('Paras HMRI Hospital Patna', 'Private', 'Raja Bazar, Bailey Rd, Patna'),
    ]),
    ('Punjab', 'Chandigarh', 'Chandigarh', 30.7333, 76.7794, [
        ('PGIMER Chandigarh', 'Medical College', 'Sector 12, Chandigarh'),
        ('GMCH Sector 32', 'Medical College', 'Sector 32, Chandigarh'),
        ('Max Super Speciality Mohali', 'Private', 'Phase 6, Mohali, Chandigarh'),
    ]),
    ('Assam', 'Guwahati', 'Kamrup Metro', 26.1445, 91.7362, [
        ('Gauhati Medical College Hospital', 'Medical College', 'Bhangagarh, Guwahati'),
        ('AIIMS Guwahati', 'Medical College', 'Changsari, Guwahati'),
        ('GNRC Hospital Dispur', 'Private', 'Dispur, Guwahati'),
    ]),
    ('Odisha', 'Bhubaneswar', 'Khordha', 20.2961, 85.8245, [
        ('AIIMS Bhubaneswar', 'Medical College', 'Sijua, Patrapada, Bhubaneswar'),
        ('Capital Hospital Bhubaneswar', 'Government', 'Unit 6, Ganga Nagar, Bhubaneswar'),
        ('Kalinga Institute (KIMS)', 'Medical College', 'KIIT Rd, Patia, Bhubaneswar'),
    ]),
    ('Jharkhand', 'Ranchi', 'Ranchi', 23.3441, 85.3096, [
        ('RIMS Ranchi', 'Medical College', 'Bariatu Rd, Ranchi'),
        ('Sadar Hospital Ranchi', 'Government', 'Purulia Rd, Ranchi'),
        ('Medica Superspecialty Ranchi', 'Private', 'Bariatu, Ranchi'),
    ]),
    ('Chhattisgarh', 'Raipur', 'Raipur', 21.2514, 81.6296, [
        ('AIIMS Raipur', 'Medical College', 'GE Rd, Tatibandh, Raipur'),
        ('Dr. BRAM Hospital (Pt. JNM)', 'Government', 'Jail Rd, Raipur'),
        ('Ramkrishna CARE Hospital', 'Private', 'Pachpedi Naka, Raipur'),
    ]),
    ('Uttarakhand', 'Dehradun', 'Dehradun', 30.3165, 78.0322, [
        ('AIIMS Rishikesh', 'Medical College', 'Virbhadra Rd, Rishikesh, Dehradun'),
        ('Doon Medical College Hospital', 'Government', 'Patel Nagar, Dehradun'),
        ('Max Super Speciality Dehradun', 'Private', 'Mussoorie Diversion Rd, Dehradun'),
    ]),
    ('Himachal Pradesh', 'Shimla', 'Shimla', 31.1048, 77.1734, [
        ('IGMC Shimla', 'Medical College', 'Snowdon, Shimla'),
        ('Deen Dayal Upadhyay Zonal Hospital', 'Government', 'The Mall, Shimla'),
        ('Shimla Trauma & Hill Care Centre', 'Trauma Center', 'Sanjauli Bypass, Shimla'),
    ]),
    ('Jammu & Kashmir', 'Srinagar', 'Srinagar', 34.0837, 74.7973, [
        ('SKIMS Srinagar', 'Medical College', 'Soura, Srinagar'),
        ('SMHS Hospital (GMC)', 'Government', 'Karan Nagar, Srinagar'),
        ('Khyber Medical Institute', 'Private', 'Nowgam Bypass, Srinagar'),
    ]),
    ('Goa', 'Panaji', 'North Goa', 15.4909, 73.8278, [
        ('Goa Medical College (GMC)', 'Medical College', 'Bambolim, Panaji'),
        ('Manipal Hospitals Goa', 'Private', 'Dona Paula, Panaji'),
        ('Healthway Hospitals Goa', 'Private', 'Old Goa Bypass, Panaji'),
    ]),
]

# Cities intentionally starting all-BUSY ambulances to showcase fallback nationwide
INDIA_BUSY_FALLBACK_CITIES = {'Shimla'}

STATE_PLATE_CODES = {
    'Delhi NCR': 'DL', 'Haryana': 'HR', 'Maharashtra': 'MH', 'Karnataka': 'KA',
    'Tamil Nadu': 'TN', 'Telangana': 'TS', 'Andhra Pradesh': 'AP', 'Kerala': 'KL',
    'West Bengal': 'WB', 'Gujarat': 'GJ', 'Rajasthan': 'RJ', 'Madhya Pradesh': 'MP',
    'Bihar': 'BR', 'Punjab': 'CH', 'Assam': 'AS', 'Odisha': 'OD', 'Jharkhand': 'JH',
    'Chhattisgarh': 'CG', 'Uttarakhand': 'UK', 'Himachal Pradesh': 'HP',
    'Jammu & Kashmir': 'JK', 'Goa': 'GA',
}


def _ensure_column(cur, table, col, definition):
    cur.execute(f'PRAGMA table_info({table})')
    existing = {r[1] for r in cur.fetchall()}
    if col not in existing:
        cur.execute(f'ALTER TABLE {table} ADD COLUMN {col} {definition}')


def init_india_network_schema_and_seed(conn):
    """Idempotently upgrades schema with `state` and seeds Pan-India hospitals/doctors/ambulances."""
    cur = conn.cursor()

    # Safely add state column to ambulances and private_vehicles (preserving existing UP data)
    _ensure_column(cur, 'ambulances', 'state', "TEXT DEFAULT 'Uttar Pradesh'")
    _ensure_column(cur, 'private_vehicles', 'state', "TEXT DEFAULT 'Uttar Pradesh'")
    cur.execute("UPDATE ambulances SET state = 'Uttar Pradesh' WHERE state IS NULL OR state = ''")
    cur.execute("UPDATE private_vehicles SET state = 'Uttar Pradesh' WHERE state IS NULL OR state = ''")

    # Add state indexes for fast pan-India filtering
    cur.execute('CREATE INDEX IF NOT EXISTS idx_hospitals_state ON hospitals (state)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_amb_state ON ambulances (state)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_pvt_state ON private_vehicles (state)')

    # Check if Pan-India records already seeded (any hospital outside Uttar Pradesh)
    cur.execute("SELECT COUNT(*) AS cnt FROM hospitals WHERE state != 'Uttar Pradesh'")
    if cur.fetchone()['cnt'] > 0:
        conn.commit()
        return

    rng = random.Random(2027)
    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    h_idx = 1

    spec_diseases = {}
    for dkey, (sp, _) in DISEASE_SPECIALTY_MAP.items():
        spec_diseases.setdefault(sp, []).append(dkey)

    for state, city, district, base_lat, base_lng, entries in INDIA_FLAGSHIPS:
        st_code = STATE_PLATE_CODES.get(state, 'IN')
        for pos, (hname, htype, addr) in enumerate(entries):
            hcode = f'IN-{st_code}-{h_idx:03d}'
            lat = round(base_lat + rng.uniform(-0.04, 0.04), 5)
            lng = round(base_lng + rng.uniform(-0.04, 0.04), 5)

            if htype == 'Medical College':
                specs = rng.sample(SPECIALTIES, 10)
                total_beds = rng.randint(600, 1800)
                icu = rng.randint(55, 180)
            elif htype == 'Trauma Center':
                specs = ['Emergency & Trauma', 'Orthopedics', 'Neurology', 'Cardiology', 'General Medicine', 'Pulmonology']
                total_beds = rng.randint(150, 380)
                icu = rng.randint(25, 70)
            elif htype == 'Government':
                specs = list(set(['General Medicine', 'Pediatrics', 'Gynecology', 'Orthopedics', 'Emergency & Trauma'] + rng.sample(SPECIALTIES, 4)))
                total_beds = rng.randint(280, 900)
                icu = rng.randint(20, 80)
            else:
                specs = rng.sample(SPECIALTIES, 8)
                total_beds = rng.randint(220, 750)
                icu = rng.randint(30, 110)

            avail_beds = max(8, int(total_beds * rng.uniform(0.12, 0.34)))
            phone = f'+91 {rng.randint(70000, 99999)}{rng.randint(10000, 99999)}'
            rating = round(rng.uniform(4.3, 4.9), 1)

            cur.execute('''
                INSERT OR IGNORE INTO hospitals (
                    hospital_code, name, city, district, state, hospital_type,
                    address, latitude, longitude, phone, emergency_24x7,
                    total_beds, available_beds, icu_beds, specialties_json, rating
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
            ''', (hcode, hname, city, district, state, htype, addr, lat, lng, phone, total_beds, avail_beds, icu, json.dumps(specs), rating))

            cur.execute('SELECT id FROM hospitals WHERE hospital_code = ?', (hcode,))
            hid = cur.fetchone()['id']

            # Seed 2 doctors per hospital -> 150 pan-India specialists
            for sp in specs[:2]:
                dname = f'{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}'
                tags = ', '.join(spec_diseases.get(sp, [sp.lower()]))
                qual = 'MD, DM' if sp in ('Cardiology', 'Endocrinology', 'Neurology', 'Nephrology', 'Gastroenterology', 'Oncology') else ('MS' if sp in ('Orthopedics', 'Ophthalmology', 'Gynecology', 'ENT') else 'MBBS, MD')
                exp = rng.randint(7, 28)
                opd = f'OPD-{rng.randint(101, 512)}, Block {rng.choice(["A", "B", "C"])}'
                slot = '24×7 Emergency Duty' if sp == 'Emergency & Trauma' else rng.choice(TIME_SLOTS[:4])
                fee = '₹0 (Govt OPD)' if htype in ('Government', 'Medical College', 'Trauma Center') else f'₹{rng.choice([500, 600, 800, 1000, 1200])}'
                avail_status = rng.choices(['Available Now', 'Today', 'On Call'], weights=[58, 28, 14])[0]
                dphone = f'+91 {rng.randint(70000, 99999)}{rng.randint(10000, 99999)}'
                cur.execute('''
                    INSERT INTO hospital_doctors (
                        hospital_id, doctor_name, specialization, disease_tags,
                        qualification, experience_years, opd_room, time_slot,
                        fee, availability_status, phone, rating
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (hid, dname, sp, tags, qual, exp, opd, slot, fee, avail_status, dphone, round(rng.uniform(4.4, 4.9), 1)))

            # Seed 2 ambulances per city (first 2 hospitals) -> 50 pan-India ambulances
            if pos < 2:
                amb_type = 'ALS / ICU' if pos == 0 else rng.choice(['BLS', 'Cardiac', 'Neonatal'])
                is_govt = 1 if pos == 0 else 0
                amb_code = f'IN-AMB-{st_code}-{h_idx:03d}'
                plate = f'{st_code}-{rng.randint(1, 29):02d}-{rng.choice(["A", "G", "H", "M"])}-{rng.randint(1000, 9999)}'
                amb_status = 'Busy' if city in INDIA_BUSY_FALLBACK_CITIES else rng.choices(['Available', 'Busy'], weights=[78, 22])[0]
                eta = rng.randint(6, 16) if amb_status == 'Available' else rng.randint(24, 45)
                cost = 'Free (Govt 108)' if is_govt else f'₹{rng.choice([1000, 1500, 2000, 2500])} base'
                cur.execute('''
                    INSERT OR IGNORE INTO ambulances (
                        ambulance_code, vehicle_no, ambulance_type, hospital_id,
                        hospital_name, city, state, driver_name, driver_phone, status,
                        eta_minutes, cost_label, is_govt_108, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    amb_code, plate, amb_type, hid, hname, city, state,
                    rng.choice(DRIVER_NAMES), f'+91 {rng.randint(70000, 99999)}{rng.randint(10000, 99999)}',
                    amb_status, eta, cost, is_govt, now_str,
                ))

            h_idx += 1

        # Seed 2 private emergency transport vehicles per city -> 50 nationwide fallback vehicles
        for pv_i in range(2):
            pv_code = f'IN-PVT-{st_code}-{city[:3].upper()}-{pv_i + 1:02d}'
            vtype = rng.choice(['Equipped Van', 'SUV (Innova/Bolero)', 'Sedan', 'Winger Patient Van'])
            plate = f'{st_code}-{rng.randint(1, 29):02d}-T-{rng.randint(1000, 9999)}'
            rate = 12.0 if vtype == 'Sedan' else rng.choice([15.0, 18.0, 22.0])
            has_o2 = 1 if ('Van' in vtype or 'SUV' in vtype) else 0
            has_str = 1 if 'Van' in vtype else 0
            area = f'{rng.choice(["Central Station", "Main Highway", "Hospital Rd", "City Hub"])}, {city}'
            cur.execute('''
                INSERT OR IGNORE INTO private_vehicles (
                    vehicle_code, vehicle_no, vehicle_type, city, state, owner_driver,
                    phone, rate_per_km, has_oxygen, has_stretcher, status, rating, area
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Available', ?, ?)
            ''', (
                pv_code, plate, vtype, city, state, rng.choice(DRIVER_NAMES),
                f'+91 {rng.randint(70000, 99999)}{rng.randint(10000, 99999)}',
                rate, has_o2, has_str, round(rng.uniform(4.3, 4.9), 1), area,
            ))

    conn.commit()

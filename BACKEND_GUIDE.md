# APEX Innovation — AI-Powered Integrated Healthcare Platform (SIH 2026)

**Problem Statement ID:** SIH26047  
**Theme:** MedTech / Biotech / Health Tech  
**Team:** APEX INNOVATION  

> **Important:** The AI Medical Report Analyzer provides educational understanding only. It does **not** diagnose diseases, prescribe medicines, or recommend treatments. Values are compared strictly against the reference ranges printed on the uploaded report.

## Quick Start

1. Open terminal in this folder:
   ```powershell
   cd "c:\Users\Harsh mani pandey\OneDrive\Desktop\patient_talking_software"
   ```
2. Install dependencies (`Flask`, `Werkzeug`, `pymupdf`):
   ```powershell
   pip install -r requirements.txt
   ```
   *(Optional for automatic OCR on phone photos / scanned PDFs: install Tesseract-OCR plus `pytesseract`, `pillow`, and `opencv-python-headless`.)*
3. Double-click **`start.bat`** or run:
   ```powershell
   python app.py
   ```
4. Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/)

## Six Integrated Modules

| Module | Route | Key Features |
|---|---|---|
| **01 Patient + Doctor Portal** | `/pages/patient_login.html`, `/pages/doctor_login.html` | OTP sign-in, symptom search, bookings, prescriptions, report upload, doctor review of shared AI reports |
| **02 AI Medical Report Analyzer** | `/pages/report_analyzer.html` | PDF/JPG/PNG upload & validation, PyMuPDF extraction + optional OCR, structured table, user verification/editing, 4-state range comparison (`Below range`, `Within range`, `Above range`, `Unable to determine`), plain-language explanations, doctor questions, share with doctor, downloadable educational PDF summary, consent-based history |
| **03 Medical Store** | `/pages/medical_stor.html` | Medicine catalog, cart, online/cash payment options, custom medicine requests |
| **04 Diagnostics & Path Lab** | `/pages/pathology.html` | Test selection, home sample collection, digital lab PDF generation, consent-gated transfer to AI Report Analyzer |
| **05 Long-Term Health Management** | `/pages/long_term_health.html` | Patient-approved report history, follow-up & medication reminders, physical & mental wellness check-ins |
| **06 Life-Link Direct** | `/pages/organ.html` | Blood donor registry, urgent requests, organ pledge cards, emergency SOS |

Additional utilities: MediFeedback Hub (`/pages/feedback_portal.html`) and System Management (`/pages/system.html`, passcode `sih2026`).  
Demo Doctor Login: `doc123` / `password123`.

## Project Structure

```
patient_talking_software/
├── app.py                     # Flask REST API & static serving (SQLite auto-migration)
├── requirements.txt
├── start.bat                  # One-click Windows launcher
├── hospital.db                # SQLite database
├── index.html                 # 6-Module landing hub + Voice/Text AI Assistant
├── modules/                   # AI Medical Report Analyzer pipeline
│   ├── ocr.py                 # File validation, PyMuPDF extraction, optional OpenCV+Tesseract OCR
│   ├── extraction.py          # Structured test/value/unit/range extraction (never guesses missing data)
│   ├── analysis.py            # Report-only 4-state reference-range comparison
│   ├── ai_explanation.py      # Curated plain-language glossary + optional Gemini LLM enhancement
│   ├── pdf_summary.py         # Downloadable educational PDF summary generator
│   └── sample_reports.py      # Fictional sample lab PDF generator (for testing/demos)
└── pages/
    ├── report_analyzer.html   # Module 02
    ├── long_term_health.html  # Module 05
    ├── patient_login.html     # Module 01 (Patient)
    ├── doctor_login.html      # Module 01 (Doctor + Shared AI Report Review)
    ├── medical_stor.html      # Module 03
    ├── pathology.html         # Module 04 (Diagnostics + Digital PDF -> AI Analyzer)
    ├── organ.html             # Module 06
    ├── feedback_portal.html
    └── system.html
```

## AI Report Analyzer & Long-Term Health Endpoints

- `GET  /api/analyzer/capabilities` — Runtime PyMuPDF / OpenCV / Tesseract / LLM API status
- `GET  /api/analyzer/sample-pdf/<profile>` — Download fictional sample lab PDF (`cbc_metabolic`, `lipid_thyroid`, `liver_kidney`)
- `POST /api/analyzer/analyze` — Multipart upload + consent check -> full analysis pipeline
- `POST /api/analyzer/analyze-existing` — Analyze previously uploaded patient portal file
- `POST /api/analyzer/demo-sample` — Generate a real sample PDF & run full extraction pipeline
- `GET  /api/analyzer/reports` — List saved patient-approved report analyses
- `GET / DELETE /api/analyzer/report/<id>` — Open or delete a saved report analysis
- `PUT  /api/analyzer/report/<id>/verify` — Verify/edit extracted rows & re-analyze
- `POST /api/analyzer/report/<id>/share` — Share original report & analysis with a selected doctor
- `GET  /api/analyzer/report/<id>/pdf` — Download AI-generated educational PDF summary
- `GET  /api/doctor/shared-reports` — Doctor queue of patient-shared reports
- `POST /api/doctor/shared-reports/<id>/review` — Save clinician review notes
- `POST /api/pathology/booking/<code>/generate-report` — Generate digital lab PDF & optionally analyze with consent
- `GET  /api/longterm/overview` — Report history, reminders, wellness logs & prescriptions
- `GET / POST /api/longterm/reminders` & `PUT / DELETE /api/longterm/reminders/<id>`
- `GET / POST /api/longterm/wellness`

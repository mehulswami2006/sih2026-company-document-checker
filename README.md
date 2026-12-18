# ClearPath — Company Regulatory & Metrology Compliance Checker (SIH 2026 - PPT Round)

Built for **Smart India Hackathon (SIH) 2026 — PPT Round**.

A compliance and regulatory intelligence platform for companies and industrial entities (including 28+ central, state, and municipal approvals via ClearPath, checklist wizard, application tracking, grievance portal, inspection panel, and timeline view), alongside e-commerce packaging compliance auditing.

---

## Key Features

- **Direct Product URL Scraping**: Paste product URLs from Amazon India, Flipkart, or Blinkit to automatically extract title, brand, description, bullet points, price/MRP, category, and high-resolution packaging images.
- **Multi-Image Packaging Upload**: Upload multiple packaging panels for a single product (Front, Back, Side, Nutrition, Ingredients, etc.) associated with one compliance audit.
- **Multi-Image OCR Pipeline**: Run OCR across all packaging panels with contrast enhancement, quality assessment (blur/darkness warnings), bounding box calculation, and unified text combination.
- **Combined Compliance Engine**: Multi-panel context understanding that verifies statutory declarations across all panels without generating duplicate violations.
- **Image-Based Evidence & Annotations**: Visual bounding box highlights on packaging photos connecting violations directly to detected text lines.
- **E-Commerce vs Packaging Comparison**: Compare online listing prices, quantities, titles, and manufacturer details against physical packaging text to identify discrepancies.
- **Audit Records & Reports**: SQLite database preserving full audit histories, exportable to regulator-ready PDF reports and Excel-compatible CSVs.
- **Sample Data**: 15 pre-loaded sample product listings (compliant and non-compliant) for immediate demonstration.

---

## Compliance Rules Checked

| Rule ID | Statutory Rule | Mandatory | Description |
|---------|----------------|-----------|-------------|
| **LM-01** | Rule 6(1)(a) | Yes | Maximum Retail Price (MRP) must be clearly declared on the package. |
| **LM-02** | Rule 6(1)(a) | Yes | MRP must state "inclusive of all taxes" or "Incl. GST". |
| **LM-03** | Rule 6(1)(b) | Yes | Net quantity must be declared in numeric form. |
| **LM-04** | Rule 6(1)(b) | Yes | Net quantity must use standard metric units (g, kg, ml, l, N, nos, pcs). |
| **LM-05** | Rule 6(1)(c) | Yes | Legal name of manufacturer, packer, or importer must be present. |
| **LM-06** | Rule 6(1)(c) | Informational | Complete postal address with PIN code of manufacturer/packer/importer. |
| **LM-07** | Rule 6(1)(d) / Rule 18 | Informational | Unit sale price (price per g/kg/ml/l) declared alongside MRP. |

---

## Architecture

```
legal-metrology-checker/
├── backend/
│   ├── main.py              # FastAPI app, endpoints & pipeline coordinator
│   ├── scraper.py           # Playwright & JSON-LD/Next.js scraper (Amazon, Flipkart, Blinkit)
│   ├── ocr.py               # Multi-image OCR pipeline & quality assessment
│   ├── extractor.py         # Gemini LLM + regex field extractor
│   ├── rules.py             # Deterministic LM PC Rules 2011 compliance engine
│   ├── compare.py           # Online listing vs physical packaging comparison
│   ├── models.py            # Pydantic data models & schemas
│   ├── database.py          # SQLite ORM via SQLAlchemy
│   ├── pdf_report.py        # ReportLab PDF report generator
│   ├── sample_data/         # Synthetic sample listings & images
│   ├── uploads/             # User-uploaded packaging photos
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── components/
    │   │   ├── Dashboard.jsx
    │   │   ├── ListingTable.jsx
    │   │   ├── UploadForm.jsx
    │   │   ├── ScreenCapture.jsx
    │   │   ├── ComplianceBadge.jsx
    │   │   ├── ExportButtons.jsx
    │   │   └── AboutModal.jsx
    │   └── index.css
    └── package.json
```

---

## Setup & Running

### 1. Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

*Optional `.env` settings:*
- `GEMINI_API_KEY`: Google Gemini API key for enhanced extraction.
- `TESSERACT_PATH`: Path to Tesseract executable (if using Tesseract fallback).

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/listings` | List all audited listings (filterable by `?status=COMPLIANT` / `NON_COMPLIANT`) |
| `POST` | `/api/scrape` | Fetch product details & pack images from Amazon India, Flipkart, Blinkit |
| `POST` | `/api/upload` | Upload multiple packaging photos + listing details for combined audit |
| `POST` | `/api/process-samples` | Audit all 15 sample products |
| `GET` | `/api/export/csv` | Download compliance audit records as CSV |
| `GET` | `/api/export/pdf` | Download formatted regulatory PDF report |
| `DELETE` | `/api/listings/{id}` | Delete an audit record |
| `PATCH` | `/api/listings/{id}/review` | Mark a listing as reviewed by inspector |
| `POST` | `/api/listings/{id}/recheck` | Re-run full OCR & compliance check on an existing record |
| `GET` | `/api/stats` | Summary counts (total, compliant, non-compliant) |

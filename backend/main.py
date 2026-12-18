"""
FastAPI backend — ClearPath (SIH26130) + Legacy Legal Metrology Checker.

ClearPath routes (new):
  POST   /api/applicants                            Create applicant profile
  GET    /api/applicants/{id}                       Get applicant
  GET    /api/applicants/{id}/applications          List applicant's applications

  POST   /api/checklist/generate                    Generate AI checklist
  GET    /api/checklist/catalogue                   Full approval catalogue

  POST   /api/applications                          Create application from checklist item
  GET    /api/applications                          List all applications (filters: status, applicant_id)
  GET    /api/applications/{id}                     Get single application with SLA status
  PATCH  /api/applications/{id}/status              Update application status
  PATCH  /api/applications/{id}/validate            Run pre-validation, return score
  DELETE /api/applications/{id}                     Delete application

  POST   /api/applications/{id}/documents           Upload document (multipart) with OCR + validation
  DELETE /api/applications/{id}/documents/{doc_type} Remove document

  POST   /api/applications/{id}/departments/{dept}/action  Department takes action

  POST   /api/inspections                           Schedule inspection
  GET    /api/inspections                           List all inspections
  PATCH  /api/inspections/{id}                      Update inspection status

  POST   /api/grievances                            Raise grievance
  GET    /api/grievances                            List grievances
  PATCH  /api/grievances/{id}                       Update grievance status / response

  GET    /api/clearpath/stats                       Dashboard statistics
  GET    /api/clearpath/alerts                      SLA alerts

Legacy Legal Metrology routes (preserved):
  GET    /api/listings                 List all listings
  POST   /api/upload                   Upload + audit new product
  POST   /api/scrape                   Scrape product URL
  POST   /api/batch-upload             Batch upload
  GET    /api/clusters                 Get clustered listings
  POST   /api/process-samples          Process sample data
  GET    /api/export/csv               Export as CSV
  GET    /api/export/pdf               Export as PDF
  GET    /api/listings/{id}/pdf        Single listing PDF
  DELETE /api/listings/{id}            Delete listing
  PATCH  /api/listings/{id}/review     Mark reviewed
  POST   /api/listings/{id}/recheck    Re-run pipeline
  GET    /api/stats                    Legacy stats
  GET    /                             Health check
"""
from __future__ import annotations

import csv
import io
import json
import logging
import os
import re
import shutil
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from fastapi.responses import StreamingResponse
import io
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

# Load .env early so GEMINI_API_KEY is available before any module imports it
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Legacy imports
from clustering import cluster_products, detect_product_category
from compare import compare_listing_to_packaging
from database import (
    ApplicantORM,
    ApplicationORM,
    GrievanceORM,
    InspectionORM,
    ListingORM,
    ClearpathSessionLocal,
    SessionLocal,
    create_tables,
    get_clearpath_db,
    get_db,
    orm_to_dict,
)
from extractor import extract_fields
from models import ExtractedFields, ScrapeRequest
from ocr import extract_ocr_from_image, extract_ocr_from_images
from pdf_report import generate_pdf
from rules import enrich_rule_results, run_compliance_check
from scraper import ScrapeError, scrape_product_url

# ClearPath imports
from checklist import generate_checklist, list_all_approvals
from regulatory_engine import get_approval_by_code
from timeline import compute_sla_status, get_sla_alerts

# Setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ClearPath — Industrial Approval Management (SIH26130)",
    description=(
        "Unified approval and compliance management for Maharashtra industries. "
        "Includes legacy Legal Metrology Checker routes."
    ),
    version="2.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
BASE_DIR          = Path(__file__).parent
UPLOADS_DIR       = BASE_DIR / "uploads"
SAMPLE_DATA_DIR   = BASE_DIR / "sample_data"
SAMPLE_IMAGES_DIR = SAMPLE_DATA_DIR / "images"
CP_DOCS_DIR       = BASE_DIR / "clearpath_docs"

UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
SAMPLE_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
CP_DOCS_DIR.mkdir(parents=True, exist_ok=True)

# Static files
app.mount("/api/images",        StaticFiles(directory=str(UPLOADS_DIR)),       name="uploaded_images_api")
app.mount("/images",            StaticFiles(directory=str(UPLOADS_DIR)),       name="uploaded_images_root")
app.mount("/api/sample-images", StaticFiles(directory=str(SAMPLE_IMAGES_DIR)), name="sample_images_api")
app.mount("/sample-images",     StaticFiles(directory=str(SAMPLE_IMAGES_DIR)), name="sample_images_root")
app.mount("/api/docs-files",    StaticFiles(directory=str(CP_DOCS_DIR)),       name="clearpath_docs")


@app.on_event("startup")
def startup_event():
    create_tables()
    logger.info("ClearPath + Legacy database tables initialized.")


# Pydantic schemas — ClearPath

class ApplicantCreate(BaseModel):
    name:              str
    entity_type:       Optional[str] = None
    sector:            Optional[str] = None
    sub_sector:        Optional[str] = None
    location_state:    Optional[str] = "Maharashtra"
    location_district: Optional[str] = None
    project_size:      Optional[str] = None
    stage:             Optional[str] = None
    gstin:             Optional[str] = None
    pan:               Optional[str] = None
    contact_email:     Optional[str] = None
    contact_phone:     Optional[str] = None


class ChecklistRequest(BaseModel):
    sector:      str
    entity_type: str
    size:        str
    stage:       str
    district:    str = "Pune"
    description: Optional[str] = ""


class ApplicationCreate(BaseModel):
    applicant_id:  int
    approval_code: str                        # look up from catalogue
    notes:         Optional[str] = None


class StatusUpdate(BaseModel):
    status:           str
    notes:            Optional[str] = None
    rejection_reason: Optional[str] = None


class DeptAction(BaseModel):
    action:  str    # e.g. 'APPROVE', 'REJECT', 'REQUEST_INFO', 'ASSIGN'
    officer: Optional[str] = None
    notes:   Optional[str] = None


class InspectionCreate(BaseModel):
    application_id: int
    scheduled_at:   str            # ISO datetime string
    inspector_name: str
    department:     str
    notes:          Optional[str] = None


class InspectionUpdate(BaseModel):
    status:  str
    notes:   Optional[str] = None


class GrievanceCreate(BaseModel):
    application_id: Optional[int] = None
    applicant_id:   int
    title:          str
    description:    str
    priority:       Optional[str] = "NORMAL"


class GrievanceUpdate(BaseModel):
    status:   Optional[str] = None
    response: Optional[str] = None
    priority: Optional[str] = None


# Helpers

def _parse_iso(dt_str: str) -> datetime:
    """Parse an ISO 8601 datetime string to a UTC-aware datetime."""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid datetime format: {dt_str}") from exc


def _app_to_dict(app_orm: ApplicationORM, include_sla: bool = True) -> dict:
    """Serialize an ApplicationORM to a plain dict."""
    d = {
        "id":                      app_orm.id,
        "applicant_id":            app_orm.applicant_id,
        "approval_type":           app_orm.approval_type,
        "approval_code":           app_orm.approval_code,
        "authority":               app_orm.authority,
        "status":                  app_orm.status,
        "submitted_at":            app_orm.submitted_at.isoformat() if app_orm.submitted_at else None,
        "sla_days":                app_orm.sla_days,
        "sla_deadline":            app_orm.sla_deadline.isoformat() if app_orm.sla_deadline else None,
        "approved_at":             app_orm.approved_at.isoformat() if app_orm.approved_at else None,
        "rejected_at":             app_orm.rejected_at.isoformat() if app_orm.rejected_at else None,
        "rejection_reason":        app_orm.rejection_reason,
        "pre_validation_score":    app_orm.pre_validation_score,
        "pre_validation_notes":    _safe_loads(app_orm.pre_validation_notes_json, []),
        "department_tasks":        _safe_loads(app_orm.department_tasks_json, []),
        "documents":               _safe_loads(app_orm.documents_json, []),
        "checklist_item":          _safe_loads(app_orm.checklist_json, {}),
        "notes":                   app_orm.notes,
        "created_at":              app_orm.created_at.isoformat() if app_orm.created_at else None,
        "updated_at":              app_orm.updated_at.isoformat() if app_orm.updated_at else None,
    }
    if include_sla:
        d["sla_status"] = compute_sla_status(app_orm)
    return d


def _applicant_to_dict(appl: ApplicantORM) -> dict:
    return {
        "id":                appl.id,
        "name":              appl.name,
        "entity_type":       appl.entity_type,
        "sector":            appl.sector,
        "sub_sector":        appl.sub_sector,
        "location_state":    appl.location_state,
        "location_district": appl.location_district,
        "project_size":      appl.project_size,
        "stage":             appl.stage,
        "gstin":             appl.gstin,
        "pan":               appl.pan,
        "contact_email":     appl.contact_email,
        "contact_phone":     appl.contact_phone,
        "created_at":        appl.created_at.isoformat() if appl.created_at else None,
        "verified_docs":     _safe_loads(appl.verified_docs_json, {}),
    }


def _inspection_to_dict(insp: InspectionORM) -> dict:
    return {
        "id":             insp.id,
        "application_id": insp.application_id,
        "scheduled_at":   insp.scheduled_at.isoformat() if insp.scheduled_at else None,
        "inspector_name": insp.inspector_name,
        "department":     insp.department,
        "status":         insp.status,
        "notes":          insp.notes,
        "created_at":     insp.created_at.isoformat() if insp.created_at else None,
    }


def _grievance_to_dict(g: GrievanceORM) -> dict:
    return {
        "id":             g.id,
        "application_id": g.application_id,
        "applicant_id":   g.applicant_id,
        "title":          g.title,
        "description":    g.description,
        "status":         g.status,
        "priority":       g.priority,
        "raised_at":      g.raised_at.isoformat() if g.raised_at else None,
        "resolved_at":    g.resolved_at.isoformat() if g.resolved_at else None,
        "response":       g.response,
    }


def _safe_loads(raw: Optional[str], default: Any = None) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


# Document OCR + validation

_DOC_VALIDATION_PATTERNS: dict[str, list[str]] = {
    "gst certificate":         [r"\d{2}[A-Z]{5}\d{4}[A-Z]{1}\d{1}[Z]{1}[A-Z\d]{1}"],
    "gstin":                   [r"\d{2}[A-Z]{5}\d{4}[A-Z]{1}\d{1}[Z]{1}[A-Z\d]{1}"],
    "pan card":                [r"[A-Z]{5}\d{4}[A-Z]{1}"],
    "aadhaar card":            [r"\d{4}\s?\d{4}\s?\d{4}"],
    "incorporation certificate": [r"CIN\s*:?\s*[A-Z0-9]{21}|U\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}"],
    "fssai license":           [r"\d{14}"],
    "msme udyam":              [r"UDYAM-[A-Z]{2}-\d{2}-\d{7}"],
    "factory license":         [r"[A-Z]{1,3}[\-/]?\d{3,10}"],
    "epf registration":        [r"[A-Z]{2}/[A-Z]{3}/\d{7}/\d{3}"],
    "esic registration":       [r"\d{17}"],
}


def _validate_document(doc_type: str, ocr_text: str) -> str:
    """
    Validate a document's OCR text against known patterns for its type.

    Returns: 'VALID' | 'SUSPICIOUS' | 'UNREADABLE'
    """
    text = ocr_text.strip()
    if not text or len(text) < 10:
        return "UNREADABLE"

    # Normalise doc_type for lookup
    norm = doc_type.lower().strip()
    patterns = None
    for key in _DOC_VALIDATION_PATTERNS:
        if key in norm or norm in key:
            patterns = _DOC_VALIDATION_PATTERNS[key]
            break

    if patterns is None:
        # No pattern registered — accept if text is non-empty
        return "VALID" if len(text) >= 20 else "SUSPICIOUS"

    for pattern in patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return "VALID"

    return "SUSPICIOUS"


# Pre-validation scoring

def _run_pre_validation(app_orm: ApplicationORM, applicant: ApplicantORM) -> tuple[int, list[str]]:
    """
    Compute a pre-validation score (0-100) and a list of notes.

    Rubric:
      25 pts — all required documents are uploaded
      25 pts — all uploaded docs have validation_status == 'VALID'
      25 pts — applicant profile is complete (GSTIN, PAN, email)
      25 pts — no missing mandatory application fields
    """
    notes: list[str] = []
    score = 0

    checklist_item = _safe_loads(app_orm.checklist_json, {})
    required_docs: list[str] = checklist_item.get("required_documents", [])
    uploaded_docs: list[dict] = _safe_loads(app_orm.documents_json, [])
    uploaded_types = {d.get("doc_type", "").lower() for d in uploaded_docs}

    # ── 25 pts: required docs uploaded ──────────────────────────────────────
    if required_docs:
        matched = sum(
            1 for rd in required_docs
            if any(rd.lower() in ut or ut in rd.lower() for ut in uploaded_types)
        )
        doc_score = int((matched / len(required_docs)) * 25)
        score += doc_score
        if doc_score < 25:
            missing = [
                rd for rd in required_docs
                if not any(rd.lower() in ut or ut in rd.lower() for ut in uploaded_types)
            ]
            notes.append(f"Missing documents: {', '.join(missing[:5])}")
    else:
        # No required docs defined — full marks
        score += 25
        notes.append("No required documents defined for this approval type.")

    # ── 25 pts: all docs VALID ───────────────────────────────────────────────
    if uploaded_docs:
        valid_count = sum(1 for d in uploaded_docs if d.get("validation_status") == "VALID")
        valid_score = int((valid_count / len(uploaded_docs)) * 25)
        score += valid_score
        if valid_score < 25:
            suspicious = [
                d.get("doc_type", "unknown")
                for d in uploaded_docs
                if d.get("validation_status") != "VALID"
            ]
            notes.append(f"Documents failing validation: {', '.join(suspicious)}")
    else:
        notes.append("No documents uploaded yet.")

    # ── 25 pts: applicant profile completeness ───────────────────────────────
    profile_fields = {
        "GSTIN":         applicant.gstin,
        "PAN":           applicant.pan,
        "Contact Email": applicant.contact_email,
    }
    present = sum(1 for v in profile_fields.values() if v and str(v).strip())
    profile_score = int((present / len(profile_fields)) * 25)
    score += profile_score
    if profile_score < 25:
        missing_profile = [k for k, v in profile_fields.items() if not (v and str(v).strip())]
        notes.append(f"Incomplete applicant profile — missing: {', '.join(missing_profile)}")

    # ── 25 pts: mandatory application fields ────────────────────────────────
    mandatory_fields = {
        "Approval Type":  app_orm.approval_type,
        "Authority":      app_orm.authority,
        "SLA Days":       app_orm.sla_days,
        "Applicant Name": applicant.name,
    }
    present_mandatory = sum(1 for v in mandatory_fields.values() if v is not None and str(v).strip())
    mandatory_score = int((present_mandatory / len(mandatory_fields)) * 25)
    score += mandatory_score
    if mandatory_score < 25:
        missing_mandatory = [k for k, v in mandatory_fields.items() if not (v is not None and str(v).strip())]
        notes.append(f"Missing mandatory fields: {', '.join(missing_mandatory)}")

    if score == 100:
        notes.append("Application is ready for submission.")
    elif score >= 75:
        notes.append("Application is nearly ready — address the notes above before submitting.")
    else:
        notes.append("Application requires significant work before submission.")

    return min(score, 100), notes


# ──────────────────────────── ClearPath Routes ─────────────────────────────

# Applicants

@app.post("/api/applicants", status_code=201)
def create_applicant(
    payload: ApplicantCreate,
    db: Session = Depends(get_clearpath_db),
):
    """Create a new applicant profile."""
    record = ApplicantORM(
        name=payload.name,
        entity_type=payload.entity_type,
        sector=payload.sector,
        sub_sector=payload.sub_sector,
        location_state=payload.location_state or "Maharashtra",
        location_district=payload.location_district,
        project_size=payload.project_size,
        stage=payload.stage,
        gstin=payload.gstin,
        pan=payload.pan,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("Applicant created: id=%d name=%s", record.id, record.name)
    return _applicant_to_dict(record)


@app.get("/api/applicants/{applicant_id}")
def get_applicant(applicant_id: int, db: Session = Depends(get_clearpath_db)):
    """Get a single applicant profile by ID."""
    record = db.query(ApplicantORM).filter(ApplicantORM.id == applicant_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Applicant not found.")
    return _applicant_to_dict(record)


@app.get("/api/applicants/{applicant_id}/applications")
def list_applicant_applications(
    applicant_id: int,
    db: Session = Depends(get_clearpath_db),
):
    """List all applications submitted by a specific applicant."""
    applicant = db.query(ApplicantORM).filter(ApplicantORM.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Applicant not found.")
    apps = (
        db.query(ApplicationORM)
        .filter(ApplicationORM.applicant_id == applicant_id)
        .order_by(ApplicationORM.created_at.desc())
        .all()
    )
    return [_app_to_dict(a) for a in apps]


# Checklist

@app.post("/api/checklist/generate")
def api_generate_checklist(payload: ChecklistRequest):
    """
    Generate a personalised approval checklist using rule-based filtering
    and optional Gemini AI enrichment.
    """
    try:
        result = generate_checklist(
            sector=payload.sector,
            entity_type=payload.entity_type,
            size=payload.size,
            stage=payload.stage,
            district=payload.district,
            business_description=payload.description or "",
        )
    except Exception as exc:
        logger.exception("Checklist generation failed")
        raise HTTPException(status_code=500, detail=f"Checklist generation failed: {exc}")
    return result


@app.get("/api/checklist/catalogue")
def get_catalogue():
    """Return the full approval catalogue (all entries, unfiltered)."""
    return {"approvals": list_all_approvals(), "total": len(list_all_approvals())}


# Applications

@app.post("/api/applications", status_code=201)
def create_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_clearpath_db),
):
    """
    Create a new application for a specific approval code.
    Looks up the approval from the catalogue and seeds the application.
    """
    applicant = db.query(ApplicantORM).filter(ApplicantORM.id == payload.applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Applicant not found.")

    catalogue_item = get_approval_by_code(payload.approval_code)
    if not catalogue_item:
        raise HTTPException(
            status_code=404,
            detail=f"Approval code '{payload.approval_code}' not found in catalogue.",
        )

    record = ApplicationORM(
        applicant_id=payload.applicant_id,
        approval_type=catalogue_item["name"],
        approval_code=payload.approval_code.upper(),
        authority=catalogue_item["authority"],
        status="DRAFT",
        sla_days=catalogue_item.get("sla_days", 30),
        checklist_json=json.dumps(catalogue_item),
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info(
        "Application created: id=%d code=%s applicant=%d",
        record.id, record.approval_code, record.applicant_id,
    )
    return _app_to_dict(record)


@app.get("/api/applications")
def list_applications(
    status:       Optional[str] = None,
    applicant_id: Optional[int] = None,
    db: Session = Depends(get_clearpath_db),
):
    """
    List all applications with optional filters.

    Query params:
      status       — e.g. DRAFT, SUBMITTED, APPROVED
      applicant_id — filter by applicant
    """
    query = db.query(ApplicationORM).order_by(ApplicationORM.created_at.desc())
    if status:
        query = query.filter(ApplicationORM.status == status.upper())
    if applicant_id:
        query = query.filter(ApplicationORM.applicant_id == applicant_id)
    apps = query.all()
    return [_app_to_dict(a) for a in apps]


@app.get("/api/applications/{application_id}")
def get_application(
    application_id: int,
    db: Session = Depends(get_clearpath_db),
):
    """Get a single application with full SLA status."""
    record = db.query(ApplicationORM).filter(ApplicationORM.id == application_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Application not found.")
    return _app_to_dict(record)


@app.patch("/api/applications/{application_id}/status")
def update_application_status(
    application_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_clearpath_db),
):
    """
    Update the status of an application.

    Allowed transitions:
      DRAFT → SUBMITTED → UNDER_REVIEW → APPROVED | REJECTED
      Any status → RENEWAL_DUE
    """
    record = db.query(ApplicationORM).filter(ApplicationORM.id == application_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Application not found.")

    new_status = payload.status.upper()
    valid_statuses = {"DRAFT", "SUBMITTED", "UNDER_REVIEW", "APPROVED", "REJECTED", "RENEWAL_DUE"}
    if new_status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{new_status}'. Must be one of: {', '.join(valid_statuses)}",
        )

    now = datetime.now(timezone.utc)

    if new_status in ("SUBMITTED", "UNDER_REVIEW") and record.submitted_at is None:
        record.submitted_at = now
        record.sla_deadline = now + timedelta(days=record.sla_days or 30)

    if new_status == "APPROVED":
        record.approved_at = now
    elif new_status == "REJECTED":
        record.rejected_at = now
        if payload.rejection_reason:
            record.rejection_reason = payload.rejection_reason

    record.status = new_status
    record.updated_at = now
    if payload.notes:
        record.notes = payload.notes

    db.commit()
    db.refresh(record)
    logger.info("Application %d status → %s", application_id, new_status)
    return _app_to_dict(record)


@app.patch("/api/applications/{application_id}/validate")
def validate_application(
    application_id: int,
    db: Session = Depends(get_clearpath_db),
):
    """
    Run pre-validation checks on an application.

    Scoring rubric (25 pts each):
      1. All required documents uploaded
      2. All uploaded docs validated as VALID
      3. Applicant profile complete (GSTIN, PAN, email)
      4. No missing mandatory application fields

    Returns { score, notes, ready_to_submit }
    """
    record = db.query(ApplicationORM).filter(ApplicationORM.id == application_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Application not found.")

    applicant = db.query(ApplicantORM).filter(ApplicantORM.id == record.applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Associated applicant not found.")

    score, notes = _run_pre_validation(record, applicant)

    record.pre_validation_score = score
    record.pre_validation_notes_json = json.dumps(notes)
    record.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "application_id":  application_id,
        "score":           score,
        "notes":           notes,
        "ready_to_submit": score >= 75,
    }


@app.delete("/api/applications/{application_id}")
def delete_application(
    application_id: int,
    db: Session = Depends(get_clearpath_db),
):
    """Delete an application by ID."""
    record = db.query(ApplicationORM).filter(ApplicationORM.id == application_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(record)
    db.commit()
    return {"success": True, "deleted_id": application_id}


# Documents

@app.post("/api/applications/{application_id}/documents")
async def upload_application_document(
    application_id: int,
    doc_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_clearpath_db),
):
    """
    Upload a document for an application.

    Steps:
      1. Save file to clearpath_docs/
      2. OCR the file (using existing ocr.py)
      3. Validate OCR text against known patterns for doc_type
      4. Store metadata in application's documents_json

    Returns: { doc_type, filename, validation_status, ocr_preview }
    """
    record = db.query(ApplicationORM).filter(ApplicationORM.id == application_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Application not found.")

    if not file or not getattr(file, "filename", None):
        raise HTTPException(status_code=400, detail="No file provided.")

    # Save file
    ext      = Path(file.filename or "").suffix or ".pdf"
    filename = f"app{application_id}_{uuid.uuid4().hex}{ext}"
    save_path = CP_DOCS_DIR / filename

    try:
        content = await file.read()
        if len(content) < 10:
            raise HTTPException(status_code=400, detail="File is empty or too small.")
        with open(save_path, "wb") as fh:
            fh.write(content)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {exc}")

    # OCR
    ocr_text = ""
    if ext.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"):
        try:
            ocr_result = extract_ocr_from_image(str(save_path), label=doc_type)
            ocr_text = ocr_result.get("text", "")
        except Exception as exc:
            logger.warning("OCR failed for %s: %s", save_path, exc)
            ocr_text = ""
    else:
        # For PDFs and other non-image formats, skip OCR for now
        ocr_text = ""

    # Validate
    validation_status = _validate_document(doc_type, ocr_text)

    # Update documents_json
    docs: list[dict] = _safe_loads(record.documents_json, [])
    # Remove any existing entry with same doc_type
    docs = [d for d in docs if d.get("doc_type", "").lower() != doc_type.lower()]
    docs.append({
        "doc_type":          doc_type,
        "filename":          filename,
        "path":              str(save_path),
        "validation_status": validation_status,
        "ocr_preview":       ocr_text[:300] if ocr_text else "",
        "uploaded_at":       datetime.now(timezone.utc).isoformat(),
    })

    record.documents_json = json.dumps(docs)
    record.updated_at = datetime.now(timezone.utc)
    db.commit()

    logger.info(
        "Document uploaded: app=%d doc_type=%s status=%s",
        application_id, doc_type, validation_status,
    )
    return {
        "success":           True,
        "application_id":    application_id,
        "doc_type":          doc_type,
        "filename":          filename,
        "validation_status": validation_status,
        "ocr_preview":       ocr_text[:300] if ocr_text else "",
    }


@app.delete("/api/applications/{application_id}/documents/{doc_type}")
def remove_application_document(
    application_id: int,
    doc_type:       str,
    db: Session = Depends(get_clearpath_db),
):
    """Remove a specific document from an application by doc_type."""
    record = db.query(ApplicationORM).filter(ApplicationORM.id == application_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Application not found.")

    docs: list[dict] = _safe_loads(record.documents_json, [])
    matched = [d for d in docs if d.get("doc_type", "").lower() == doc_type.lower()]
    if not matched:
        raise HTTPException(status_code=404, detail=f"Document '{doc_type}' not found.")

    # Optionally delete the file from disk
    for doc in matched:
        try:
            Path(doc["path"]).unlink(missing_ok=True)
        except Exception:
            pass

    docs = [d for d in docs if d.get("doc_type", "").lower() != doc_type.lower()]
    record.documents_json = json.dumps(docs)
    record.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {"success": True, "removed_doc_type": doc_type, "application_id": application_id}


# Department Actions

@app.post("/api/applications/{application_id}/departments/{dept}/action")
def department_action(
    application_id: int,
    dept:           str,
    payload:        DeptAction,
    db: Session = Depends(get_clearpath_db),
):
    """
    Record a department-level action on an application.

    Appends to department_tasks_json.
    Supported actions: APPROVE, REJECT, REQUEST_INFO, ASSIGN, COMMENT.
    """
    record = db.query(ApplicationORM).filter(ApplicationORM.id == application_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Application not found.")

    action = payload.action.upper()
    valid_actions = {"APPROVE", "REJECT", "REQUEST_INFO", "ASSIGN", "COMMENT"}
    if action not in valid_actions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid action '{action}'. Must be one of: {', '.join(valid_actions)}",
        )

    tasks: list[dict] = _safe_loads(record.department_tasks_json, [])
    now = datetime.now(timezone.utc).isoformat()
    tasks.append({
        "dept":       dept,
        "action":     action,
        "officer":    payload.officer,
        "notes":      payload.notes,
        "updated_at": now,
    })

    record.department_tasks_json = json.dumps(tasks)
    record.updated_at = datetime.now(timezone.utc)

    # Auto-advance application status based on department action
    if action == "APPROVE" and record.status == "UNDER_REVIEW":
        record.status = "APPROVED"
        record.approved_at = datetime.now(timezone.utc)
    elif action == "REJECT" and record.status in ("UNDER_REVIEW", "SUBMITTED"):
        record.status = "REJECTED"
        record.rejected_at = datetime.now(timezone.utc)
        if payload.notes:
            record.rejection_reason = payload.notes
    elif action in ("ASSIGN", "REQUEST_INFO") and record.status == "SUBMITTED":
        record.status = "UNDER_REVIEW"

    db.commit()
    db.refresh(record)
    return _app_to_dict(record)


# Inspections

@app.post("/api/inspections", status_code=201)
def create_inspection(
    payload: InspectionCreate,
    db: Session = Depends(get_clearpath_db),
):
    """Schedule an inspection for an application."""
    app_record = db.query(ApplicationORM).filter(ApplicationORM.id == payload.application_id).first()
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found.")

    scheduled_at = _parse_iso(payload.scheduled_at)

    record = InspectionORM(
        application_id=payload.application_id,
        scheduled_at=scheduled_at,
        inspector_name=payload.inspector_name,
        department=payload.department,
        status="SCHEDULED",
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("Inspection scheduled: id=%d app=%d", record.id, record.application_id)
    return _inspection_to_dict(record)


@app.get("/api/inspections")
def list_inspections(
    application_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_clearpath_db),
):
    """List all inspections with optional filters."""
    query = db.query(InspectionORM).order_by(InspectionORM.scheduled_at.asc())
    if application_id:
        query = query.filter(InspectionORM.application_id == application_id)
    if status:
        query = query.filter(InspectionORM.status == status.upper())
    return [_inspection_to_dict(i) for i in query.all()]


@app.patch("/api/inspections/{inspection_id}")
def update_inspection(
    inspection_id: int,
    payload: InspectionUpdate,
    db: Session = Depends(get_clearpath_db),
):
    """Update inspection status and/or notes."""
    record = db.query(InspectionORM).filter(InspectionORM.id == inspection_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Inspection not found.")

    valid_statuses = {"SCHEDULED", "COMPLETED", "CANCELLED"}
    new_status = payload.status.upper()
    if new_status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{new_status}'. Must be one of: {', '.join(valid_statuses)}",
        )

    record.status = new_status
    if payload.notes:
        record.notes = payload.notes
    db.commit()
    db.refresh(record)
    return _inspection_to_dict(record)


# Grievances

@app.post("/api/grievances", status_code=201)
def create_grievance(
    payload: GrievanceCreate,
    db: Session = Depends(get_clearpath_db),
):
    """Raise a grievance from an applicant."""
    applicant = db.query(ApplicantORM).filter(ApplicantORM.id == payload.applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Applicant not found.")

    if payload.application_id:
        app_record = db.query(ApplicationORM).filter(ApplicationORM.id == payload.application_id).first()
        if not app_record:
            raise HTTPException(status_code=404, detail="Application not found.")

    priority = (payload.priority or "NORMAL").upper()
    valid_priorities = {"LOW", "NORMAL", "HIGH", "URGENT"}
    if priority not in valid_priorities:
        priority = "NORMAL"

    record = GrievanceORM(
        application_id=payload.application_id,
        applicant_id=payload.applicant_id,
        title=payload.title,
        description=payload.description,
        priority=priority,
        status="OPEN",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("Grievance raised: id=%d applicant=%d", record.id, record.applicant_id)
    return _grievance_to_dict(record)


@app.get("/api/grievances")
def list_grievances(
    status:       Optional[str] = None,
    applicant_id: Optional[int] = None,
    priority:     Optional[str] = None,
    db: Session = Depends(get_clearpath_db),
):
    """List all grievances with optional filters."""
    query = db.query(GrievanceORM).order_by(GrievanceORM.raised_at.desc())
    if status:
        query = query.filter(GrievanceORM.status == status.upper())
    if applicant_id:
        query = query.filter(GrievanceORM.applicant_id == applicant_id)
    if priority:
        query = query.filter(GrievanceORM.priority == priority.upper())
    return [_grievance_to_dict(g) for g in query.all()]


@app.patch("/api/grievances/{grievance_id}")
def update_grievance(
    grievance_id: int,
    payload: GrievanceUpdate,
    db: Session = Depends(get_clearpath_db),
):
    """Update grievance status, response, or priority."""
    record = db.query(GrievanceORM).filter(GrievanceORM.id == grievance_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Grievance not found.")

    now = datetime.now(timezone.utc)

    if payload.status:
        valid_statuses = {"OPEN", "IN_PROGRESS", "RESOLVED", "ESCALATED"}
        new_status = payload.status.upper()
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status '{new_status}'. Must be one of: {', '.join(valid_statuses)}",
            )
        record.status = new_status
        if new_status == "RESOLVED":
            record.resolved_at = now

    if payload.response is not None:
        record.response = payload.response

    if payload.priority:
        valid_priorities = {"LOW", "NORMAL", "HIGH", "URGENT"}
        p = payload.priority.upper()
        if p in valid_priorities:
            record.priority = p

    db.commit()
    db.refresh(record)
    return _grievance_to_dict(record)


# ClearPath Dashboard Stats & Alerts

@app.get("/api/clearpath/stats")
def clearpath_stats(db: Session = Depends(get_clearpath_db)):
    """
    Aggregate dashboard statistics for ClearPath.

    Returns counts by status, average SLA compliance, and breach counts.
    """
    total = db.query(ApplicationORM).count()

    status_counts: dict[str, int] = {}
    for status in ("DRAFT", "SUBMITTED", "UNDER_REVIEW", "APPROVED", "REJECTED", "RENEWAL_DUE"):
        status_counts[status] = (
            db.query(ApplicationORM)
            .filter(ApplicationORM.status == status)
            .count()
        )

    # SLA stats — only for submitted/active applications
    active_apps = (
        db.query(ApplicationORM)
        .filter(ApplicationORM.status.in_(["SUBMITTED", "UNDER_REVIEW", "RENEWAL_DUE"]))
        .all()
    )
    breached = 0
    at_risk  = 0
    on_track = 0
    for app in active_apps:
        sla = compute_sla_status(app)
        if sla["status"] == "BREACHED":
            breached += 1
        elif sla["status"] == "AT_RISK":
            at_risk += 1
        elif sla["status"] == "ON_TRACK":
            on_track += 1

    # Average pre-validation score for all non-draft applications
    non_draft = (
        db.query(ApplicationORM)
        .filter(ApplicationORM.status != "DRAFT")
        .all()
    )
    avg_score = (
        round(sum(a.pre_validation_score or 0 for a in non_draft) / len(non_draft), 1)
        if non_draft
        else 0.0
    )

    # Grievance summary
    grievance_open   = db.query(GrievanceORM).filter(GrievanceORM.status == "OPEN").count()
    grievance_urgent = (
        db.query(GrievanceORM)
        .filter(GrievanceORM.status != "RESOLVED", GrievanceORM.priority == "URGENT")
        .count()
    )

    total_applicants   = db.query(ApplicantORM).count()
    total_inspections  = db.query(InspectionORM).count()

    return {
        "total_applications":      total,
        "by_status":               status_counts,
        "sla": {
            "active_count":        len(active_apps),
            "on_track":            on_track,
            "at_risk":             at_risk,
            "breached":            breached,
        },
        "avg_pre_validation_score": avg_score,
        "grievances": {
            "open":   grievance_open,
            "urgent": grievance_urgent,
        },
        "total_applicants":         total_applicants,
        "total_inspections":        total_inspections,
    }


@app.get("/api/clearpath/alerts")
def clearpath_alerts(db: Session = Depends(get_clearpath_db)):
    """
    Return SLA breaches and at-risk applications for the dashboard alert panel.
    Sorted with BREACHED first, then AT_RISK, then by days_remaining ascending.
    """
    alerts = get_sla_alerts(db)
    return {
        "total_alerts": len(alerts),
        "alerts":       alerts,
    }


# ─────────────────── Legacy Legal Metrology Routes (unchanged) ─────────────

def _run_pipeline(
    product_name: str,
    image_path: Optional[str],
    listing_text: Optional[str],
    db: Session,
    image_paths: Optional[List[str]] = None,
    image_labels: Optional[List[str]] = None,
    source_url: Optional[str] = None,
    listing_snapshot: Optional[dict] = None,
) -> ListingORM:
    """
    Run the full OCR → extraction → rules pipeline and persist to DB.
    Multiple packaging images belong to a single audit record.
    """
    paths  = [p for p in (image_paths or ([image_path] if image_path else [])) if p]
    labels = image_labels or []

    ocr_results, raw_ocr_text, ocr_warnings = extract_ocr_from_images(paths, labels)
    logger.info("[%s] Combined OCR: %.80s...", product_name, raw_ocr_text)

    fields: ExtractedFields = extract_fields(
        ocr_text=raw_ocr_text,
        listing_text=listing_text or "",
        product_name=product_name,
    )

    combined_text = f"{listing_text or ''}\n{raw_ocr_text or ''}"
    compliance    = run_compliance_check(fields, combined_text)
    compliance    = enrich_rule_results(compliance, fields, ocr_results, ocr_warnings)

    comparison          = compare_listing_to_packaging(listing_snapshot, fields, raw_ocr_text or "")
    compliance.comparison = comparison

    if not paths:
        compliance.warnings = list(compliance.warnings or []) + [
            "No packaging images were attached. Results are based on listing text only."
        ]

    images_meta = []
    for i, p in enumerate(paths):
        images_meta.append({
            "filename": Path(p).name,
            "path":     p,
            "label":    labels[i] if i < len(labels) else "",
        })

    cat, icon, _ = detect_product_category(
        product_name=product_name,
        ocr_text=raw_ocr_text or "",
        brand=fields.brand or "",
    )

    record = ListingORM(
        product_name=product_name,
        image_path=paths[0] if paths else None,
        listing_text=listing_text,
        raw_ocr_text=raw_ocr_text,
        extracted_fields_json=fields.model_dump_json(),
        compliance_results_json=compliance.model_dump_json(),
        overall_status=compliance.overall_status,
        source_url=source_url,
        images_json=json.dumps(images_meta) if images_meta else None,
        ocr_results_json=json.dumps(ocr_results) if ocr_results else None,
        listing_snapshot_json=json.dumps(listing_snapshot) if listing_snapshot else None,
        comparison_json=comparison.model_dump_json(),
        overall_score=compliance.overall_score,
        category=cat,
        cluster_name=cat,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info(
        "[%s] Saved listing id=%d status=%s category=%s",
        product_name, record.id, record.overall_status, cat,
    )
    return record


@app.get("/api/listings")
def get_listings(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    List all product listings.
    Query param: status=COMPLIANT | NON_COMPLIANT (case-insensitive)
    """
    query = db.query(ListingORM).order_by(ListingORM.id.desc())
    if status:
        query = query.filter(ListingORM.overall_status == status.upper())
    listings = query.all()
    return [orm_to_dict(l) for l in listings]


@app.post("/api/scrape")
def scrape_listing(payload: ScrapeRequest):
    """
    Fetch product details and packaging-style images from Amazon India, Flipkart, or Blinkit.
    Failures are returned as structured errors so the user can continue with a manual upload.
    """
    try:
        snapshot, warnings = scrape_product_url(payload.url, UPLOADS_DIR)
        public_images = snapshot.get("images") or []
        return {
            "ok":              True,
            "product_name":    snapshot.get("title") or "",
            "listing_text":    snapshot.get("listing_text") or "",
            "source_url":      snapshot.get("url"),
            "snapshot": {
                k: snapshot.get(k)
                for k in (
                    "platform", "url", "title", "brand", "description",
                    "bullet_points", "price", "mrp", "net_quantity_text", "category",
                )
            },
            "images":            public_images,
            "scraped_filenames": [img["filename"] for img in public_images],
            "warnings":          warnings,
        }
    except ScrapeError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "ok":           False,
                "error_code":   exc.code,
                "detail":       exc.message,
                "allow_manual": True,
            },
        )
    except Exception as exc:
        logger.exception("Unexpected scrape error")
        return JSONResponse(
            status_code=500,
            content={
                "ok":           False,
                "error_code":   "scrape_failed",
                "detail":       f"Scraping failed: {exc}. Continue with a manual image upload.",
                "allow_manual": True,
            },
        )


@app.post("/api/upload")
async def upload_listing(
    image: Optional[UploadFile] = File(None),
    images: Optional[List[UploadFile]] = File(None),
    product_name: str = Form(...),
    listing_text: Optional[str] = Form(None),
    source_url: Optional[str] = Form(None),
    listing_snapshot: Optional[str] = Form(None),
    image_labels: Optional[str] = Form(None),
    scraped_filenames: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """
    Upload one or more packaging images (and optional listing text / scraped URL)
    and run a single combined compliance audit.
    """
    files: List[UploadFile] = []
    if images:
        files.extend([f for f in images if f and getattr(f, "filename", None)])
    if image and getattr(image, "filename", None):
        files.append(image)

    saved_paths: List[str] = []
    labels: List[str] = []
    try:
        label_list = json.loads(image_labels) if image_labels else []
    except Exception:
        label_list = []
    try:
        extra_names = json.loads(scraped_filenames) if scraped_filenames else []
    except Exception:
        extra_names = []

    snapshot = None
    if listing_snapshot:
        try:
            snapshot = json.loads(listing_snapshot)
        except Exception:
            snapshot = None

    try:
        for idx, upload in enumerate(files):
            ext      = Path(upload.filename or "").suffix or ".jpg"
            filename = f"{uuid.uuid4().hex}{ext}"
            save_path = UPLOADS_DIR / filename
            content  = await upload.read()
            if len(content) < 100:
                continue
            with open(save_path, "wb") as f:
                f.write(content)
            saved_paths.append(str(save_path))
            labels.append(label_list[idx] if idx < len(label_list) else "")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save image: {exc}")

    for name in extra_names:
        candidate = UPLOADS_DIR / Path(str(name)).name
        if candidate.exists() and str(candidate) not in saved_paths:
            saved_paths.append(str(candidate))
            labels.append("Listing image")

    if not saved_paths and not (listing_text and listing_text.strip()):
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one packaging image, or paste listing text after a failed scrape.",
        )

    try:
        record = _run_pipeline(
            product_name=product_name,
            image_path=saved_paths[0] if saved_paths else None,
            listing_text=listing_text,
            db=db,
            image_paths=saved_paths,
            image_labels=labels,
            source_url=source_url,
            listing_snapshot=snapshot,
        )
    except Exception as exc:
        logger.exception("Pipeline failed")
        raise HTTPException(
            status_code=500,
            detail=f"Audit failed ({exc}). You can retry with clearer photos or listing text.",
        )

    return {
        "success": True,
        "listing": orm_to_dict(record),
        "message": f"Listing processed. Status: {record.overall_status}",
        "warnings": (json.loads(record.compliance_results_json) or {}).get("warnings")
            if record.compliance_results_json else [],
    }


@app.post("/api/batch-upload")
async def batch_upload_listings(
    images: Optional[List[UploadFile]] = File(None),
    product_names: Optional[str] = Form(None),
    listing_texts: Optional[str] = Form(None),
    product_urls: Optional[str] = Form(None),
    scraped_items: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """
    Upload multiple products via images OR e-commerce product URLs.
    Processes each product through OCR, field extraction, and Legal Metrology compliance,
    then clusters/arranges similar products together by category and brand.
    """
    saved_records: List[ListingORM] = []
    failed_items:  List[Dict[str, str]] = []

    names_list = []
    texts_list = []
    if product_names:
        try:
            names_list = json.loads(product_names)
        except Exception:
            names_list = []

    if listing_texts:
        try:
            texts_list = json.loads(listing_texts)
        except Exception:
            texts_list = []

    if images:
        for idx, upload in enumerate(images):
            if not upload or not getattr(upload, "filename", None):
                continue
            try:
                content = await upload.read()
                if len(content) < 100:
                    continue

                ext      = Path(upload.filename or "").suffix or ".jpg"
                filename = f"{uuid.uuid4().hex}{ext}"
                save_path = UPLOADS_DIR / filename
                with open(save_path, "wb") as f:
                    f.write(content)

                p_name = ""
                if idx < len(names_list) and names_list[idx] and str(names_list[idx]).strip():
                    p_name = str(names_list[idx]).strip()
                else:
                    base_name = Path(upload.filename).stem.replace("_", " ").replace("-", " ").strip()
                    p_name = base_name if len(base_name) > 2 else f"Product {idx + 1}"

                p_desc = str(texts_list[idx]).strip() if idx < len(texts_list) and texts_list[idx] else None

                record = _run_pipeline(
                    product_name=p_name,
                    image_path=str(save_path),
                    listing_text=p_desc,
                    db=db,
                    image_paths=[str(save_path)],
                    image_labels=["Packaging Photo"],
                )
                saved_records.append(record)
            except Exception as exc:
                logger.error("Failed processing batch image %s: %s", upload.filename, exc)
                failed_items.append({"item": upload.filename, "error": str(exc)})

    if scraped_items:
        try:
            items_data = json.loads(scraped_items)
            for item in items_data:
                try:
                    p_name      = item.get("product_name") or item.get("title") or "Scraped Product"
                    img_files   = item.get("scraped_filenames") or []
                    image_paths = [str(UPLOADS_DIR / f) for f in img_files if (UPLOADS_DIR / f).exists()]
                    record = _run_pipeline(
                        product_name=p_name,
                        image_path=image_paths[0] if image_paths else None,
                        listing_text=item.get("listing_text"),
                        db=db,
                        image_paths=image_paths,
                        image_labels=["Scraped packaging"] * len(image_paths),
                        source_url=item.get("source_url") or item.get("url"),
                        listing_snapshot=item.get("snapshot"),
                    )
                    saved_records.append(record)
                except Exception as exc:
                    logger.error("Failed processing pre-scraped item %s: %s", item, exc)
                    failed_items.append({"item": str(item.get("product_name")), "error": str(exc)})
        except Exception as exc:
            logger.error("Failed parsing scraped_items JSON: %s", exc)

    if product_urls:
        url_list = []
        try:
            parsed = json.loads(product_urls)
            if isinstance(parsed, list):
                url_list = [str(u).strip() for u in parsed if str(u).strip()]
            elif isinstance(parsed, str):
                url_list = [u.strip() for u in parsed.splitlines() if u.strip()]
        except Exception:
            url_list = [u.strip() for u in product_urls.splitlines() if u.strip()]

        for raw_url in url_list:
            try:
                snapshot, warnings = scrape_product_url(raw_url, UPLOADS_DIR)
                public_images = snapshot.get("images") or []
                image_paths   = [img.get("path") for img in public_images if img.get("path")]
                record = _run_pipeline(
                    product_name=snapshot.get("title") or f"Product ({raw_url[:30]}…)",
                    image_path=image_paths[0] if image_paths else None,
                    listing_text=snapshot.get("listing_text"),
                    db=db,
                    image_paths=image_paths,
                    image_labels=[img.get("label", "Scraped packaging") for img in public_images],
                    source_url=snapshot.get("url") or raw_url,
                    listing_snapshot=snapshot,
                )
                saved_records.append(record)
            except Exception as exc:
                logger.error("Failed processing batch URL %s: %s", raw_url, exc)
                failed_items.append({"item": raw_url, "error": str(exc)})

    if not saved_records:
        raise HTTPException(
            status_code=400,
            detail="Failed to process products in batch. Upload product images or provide valid product URLs.",
        )

    dict_listings     = [orm_to_dict(r) for r in saved_records]
    clusters          = cluster_products(dict_listings)
    compliant_count   = sum(1 for r in saved_records if r.overall_status == "COMPLIANT")
    non_compliant_count = len(saved_records) - compliant_count

    return {
        "success":           True,
        "total_processed":   len(saved_records),
        "compliant_count":   compliant_count,
        "non_compliant_count": non_compliant_count,
        "failed_count":      len(failed_items),
        "clusters":          clusters,
        "listings":          dict_listings,
        "message": (
            f"Successfully audited and grouped {len(saved_records)} products "
            f"across {len(clusters)} similarity clusters."
        ),
    }


@app.get("/api/clusters")
def get_clusters(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Retrieve all listings organized into similarity clusters."""
    query = db.query(ListingORM)
    if status:
        query = query.filter(ListingORM.overall_status == status.upper())
    listings      = query.order_by(ListingORM.created_at.desc()).all()
    dict_listings = [orm_to_dict(l) for l in listings]
    clusters      = cluster_products(dict_listings)
    return {
        "total_products": len(dict_listings),
        "total_clusters": len(clusters),
        "clusters":       clusters,
    }


@app.post("/api/process-samples")
def process_samples(db: Session = Depends(get_db)):
    """
    Process all synthetic sample listings from sample_data/listings.json.
    Skips products already in the DB (by name).
    """
    listings_file = SAMPLE_DATA_DIR / "listings.json"
    if not listings_file.exists():
        raise HTTPException(
            status_code=404,
            detail="Sample data not found. Run: python sample_data/generate_samples.py",
        )

    with open(listings_file, "r", encoding="utf-8") as f:
        samples = json.load(f)

    existing  = {r.product_name for r in db.query(ListingORM.product_name).all()}
    processed = []
    skipped   = []

    for sample in samples:
        name = sample["product_name"]
        if name in existing:
            skipped.append(name)
            continue

        listing_text_parts = []
        if sample.get("title"):
            listing_text_parts.append(f"Title: {sample['title']}")
        if sample.get("description"):
            listing_text_parts.append(f"Description: {sample['description']}")
        if sample.get("bullet_points"):
            listing_text_parts.append("Bullet points: " + " | ".join(sample["bullet_points"]))
        listing_text = "\n".join(listing_text_parts)

        image_filename = sample.get("image_filename")
        image_path     = None
        if image_filename:
            candidate = SAMPLE_DATA_DIR / "images" / image_filename
            if candidate.exists():
                image_path = str(candidate)

        record = _run_pipeline(
            product_name=name,
            image_path=image_path,
            listing_text=listing_text,
            db=db,
        )
        processed.append(name)

    return {
        "processed":       len(processed),
        "skipped":         len(skipped),
        "total":           len(samples),
        "processed_names": processed,
    }



@app.get("/api/clearpath/export/pdf")
def export_clearpath_pdf(
    applicant_id: Optional[int] = None,
    db: Session = Depends(get_clearpath_db),
):
    """
    Export a full ClearPath compliance status report as PDF.
    Uses ReportLab. Returns a downloadable PDF file.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    elements = []
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle('Title', fontName='Helvetica-Bold', fontSize=18, textColor=colors.HexColor("#0038FF"), spaceAfter=10)
    h2_style = ParagraphStyle('H2', fontName='Helvetica-Bold', fontSize=14, textColor=colors.HexColor("#0D0D0D"), spaceAfter=10, spaceBefore=20)
    normal_style = styles['Normal']
    
    # 1. Header
    elements.append(Paragraph("ClearPath — Approval Status Report", title_style))
    elements.append(Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC", normal_style))
    elements.append(Paragraph("Government of Maharashtra — SIH26130", normal_style))
    elements.append(Spacer(1, 20))
    
    # Fetch Data
    apps_query = db.query(ApplicationORM)
    if applicant_id:
        apps_query = apps_query.filter(ApplicationORM.applicant_id == applicant_id)
    applications = apps_query.all()
    
    inspections_query = db.query(InspectionORM)
    if applicant_id:
        inspections_query = inspections_query.filter(InspectionORM.application_id.in_([a.id for a in applications]))
    inspections = inspections_query.all()
    
    # 2. Stats Table
    total = len(applications)
    approved = sum(1 for a in applications if a.status == 'APPROVED')
    pending = sum(1 for a in applications if a.status in ['SUBMITTED', 'UNDER_REVIEW'])
    
    from timeline import compute_sla_status
    breaches = 0
    apps_data = []
    for a in applications:
        sla = compute_sla_status(a)
        if sla.get('status') == 'BREACHED':
            breaches += 1
        apps_data.append((a, sla))
        
    stats_data = [
        ["Total Applications", "Approved", "Pending", "SLA Breaches"],
        [str(total), str(approved), str(pending), str(breaches)]
    ]
    t = Table(stats_data, colWidths=[130]*4)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#0D0D0D")),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, 1), colors.white),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#E8E6E1"))
    ]))
    elements.append(Paragraph("Summary Statistics", h2_style))
    elements.append(t)
    elements.append(Spacer(1, 20))
    
    # 3. Applications Table
    elements.append(Paragraph("Applications", h2_style))
    app_table_data = [["ID", "Type", "Status", "SLA Status", "Deadline"]]
    for a, sla in apps_data:
        app_table_data.append([
            f"#{a.id}",
            a.approval_type[:30] + ('...' if len(a.approval_type) > 30 else ''),
            a.status,
            sla.get('status', '—').replace('_', ' '),
            sla.get('sla_deadline', '—')[:10] if sla.get('sla_deadline') else '—'
        ])
        
    t_apps = Table(app_table_data, colWidths=[40, 200, 100, 90, 90])
    t_apps.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0038FF")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#E8E6E1")),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
    ]))
    # Add some color coding for rows based on SLA
    for i, (a, sla) in enumerate(apps_data, start=1):
        status_color = colors.black
        if sla.get('status') == 'ON_TRACK' or a.status == 'APPROVED':
            status_color = colors.HexColor("#1A6B1A") # ok
        elif sla.get('status') == 'AT_RISK':
            status_color = colors.HexColor("#8B5000") # warn
        elif sla.get('status') == 'BREACHED' or a.status == 'REJECTED':
            status_color = colors.HexColor("#B91010") # danger
        t_apps.setStyle(TableStyle([('TEXTCOLOR', (3, i), (3, i), status_color)]))
        
    elements.append(t_apps)
    elements.append(Spacer(1, 20))
    
    # 4. Inspections Table
    if inspections:
        elements.append(Paragraph("Inspections", h2_style))
        ins_table_data = [["ID", "App ID", "Inspector", "Status", "Scheduled"]]
        for ins in inspections:
            ins_table_data.append([
                f"#{ins.id}",
                f"#{ins.application_id}",
                ins.inspector_name[:25],
                ins.status,
                ins.scheduled_at.strftime('%Y-%m-%d %H:%M') if ins.scheduled_at else '—'
            ])
        t_ins = Table(ins_table_data, colWidths=[40, 60, 180, 100, 140])
        t_ins.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0038FF")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#E8E6E1")),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
        ]))
        elements.append(t_ins)
        elements.append(Spacer(1, 20))
        
    # 5. Footer
    elements.append(Spacer(1, 30))
    elements.append(Paragraph("Generated by ClearPath · SIH26130 · Government of Maharashtra", normal_style))
    
    doc.build(elements)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=clearpath-report.pdf"}
    )

@app.get("/api/export/csv")
def export_csv(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Export all listings (or filtered by status) as a CSV file."""
    query = db.query(ListingORM).order_by(ListingORM.id.asc())
    if status:
        query = query.filter(ListingORM.overall_status == status.upper())
    listings = [orm_to_dict(l) for l in query.all()]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Product Name", "Status", "MRP", "Net Quantity", "Net Qty Unit",
        "Manufacturer Name", "Manufacturer Address", "Unit Price",
        "Failed Rules", "Failed Reasons", "Source URL", "Score", "Processed At",
    ])

    for l in listings:
        ef           = l.get("extracted_fields") or {}
        cr           = l.get("compliance_result") or {}
        rule_results = cr.get("rule_results", [])
        failed_rules   = [r["rule_id"] for r in rule_results if not r["passed"]]
        failed_reasons = [r["reason"]  for r in rule_results if not r["passed"]]

        writer.writerow([
            l["id"],
            l["product_name"],
            l["overall_status"],
            ef.get("mrp") or "",
            ef.get("net_quantity") or "",
            ef.get("net_quantity_unit") or "",
            ef.get("manufacturer_name") or "",
            ef.get("manufacturer_address") or "",
            ef.get("unit_price") or "",
            ", ".join(failed_rules),
            " | ".join(failed_reasons),
            l.get("source_url") or "",
            l.get("overall_score") if l.get("overall_score") is not None else "",
            l["created_at"],
        ])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8-sig")),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="compliance_report.csv"'},
    )


@app.get("/api/export/pdf")
def export_pdf(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Export all listings (or filtered by status) as a formatted PDF report."""
    query = db.query(ListingORM).order_by(ListingORM.id.asc())
    if status:
        query = query.filter(ListingORM.overall_status == status.upper())
    listings = [orm_to_dict(l) for l in query.all()]

    if not listings:
        raise HTTPException(status_code=404, detail="No listings found to export.")

    pdf_bytes = generate_pdf(listings)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="compliance_report.pdf"'},
    )


@app.get("/api/listings/{listing_id}/pdf")
def export_single_listing_pdf(
    listing_id: int,
    db: Session = Depends(get_db),
):
    """Export an individual product listing audit report as a formatted PDF."""
    record = db.query(ListingORM).filter(ListingORM.id == listing_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Listing not found.")
    listing   = orm_to_dict(record)
    pdf_bytes = generate_pdf([listing])
    clean_name = re.sub(r"[^\w\-]+", "_", record.product_name or f"product_{listing_id}")[:30].strip("_")
    filename   = f"audit_report_{clean_name}_{listing_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.delete("/api/listings/{listing_id}")
def delete_listing(listing_id: int, db: Session = Depends(get_db)):
    """Delete a listing by ID."""
    record = db.query(ListingORM).filter(ListingORM.id == listing_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Listing not found.")
    db.delete(record)
    db.commit()
    return {"success": True, "deleted_id": listing_id}


@app.patch("/api/listings/{listing_id}/review")
def mark_reviewed(listing_id: int, db: Session = Depends(get_db)):
    """Mark a listing as manually reviewed."""
    record = db.query(ListingORM).filter(ListingORM.id == listing_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Listing not found.")
    cr = json.loads(record.compliance_results_json or "{}")
    cr["reviewed_at"] = datetime.now(timezone.utc).isoformat()
    record.compliance_results_json = json.dumps(cr)
    db.commit()
    db.refresh(record)
    return {"success": True, "reviewed_at": cr["reviewed_at"]}


@app.post("/api/listings/{listing_id}/recheck")
def recheck_listing(listing_id: int, db: Session = Depends(get_db)):
    """Re-run the full OCR → extraction → compliance pipeline on an existing listing."""
    record = db.query(ListingORM).filter(ListingORM.id == listing_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Listing not found.")
    extra_paths  = []
    extra_labels = []
    try:
        extra_paths  = [img.get("path") for img in json.loads(record.images_json or "[]") if img.get("path")]
        extra_labels = [img.get("label") or "" for img in json.loads(record.images_json or "[]")]
    except Exception:
        extra_paths  = [record.image_path] if record.image_path else []
    snapshot = None
    try:
        snapshot = json.loads(record.listing_snapshot_json) if record.listing_snapshot_json else None
    except Exception:
        snapshot = None
    updated = _run_pipeline(
        product_name=record.product_name,
        image_path=record.image_path,
        listing_text=record.listing_text,
        db=db,
        image_paths=extra_paths or ([record.image_path] if record.image_path else []),
        image_labels=extra_labels,
        source_url=getattr(record, "source_url", None),
        listing_snapshot=snapshot,
    )
    db.delete(record)
    db.commit()
    return {"success": True, "listing": orm_to_dict(updated)}


@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    """Get legacy Legal Metrology summary statistics."""
    total       = db.query(ListingORM).count()
    compliant   = db.query(ListingORM).filter(ListingORM.overall_status == "COMPLIANT").count()
    non_compliant = db.query(ListingORM).filter(ListingORM.overall_status == "NON_COMPLIANT").count()
    return {
        "total":         total,
        "compliant":     compliant,
        "non_compliant": non_compliant,
    }


@app.get("/")
def root():
    return {
        "message": "ClearPath — Industrial Approval Management (SIH26130)",
        "docs":    "/docs",
        "version": "2.0.0",
    }

"""
SQLite database setup using SQLAlchemy.

Serves two systems:
  1. Legal Metrology Compliance Checker (legacy — listings table kept intact)
  2. ClearPath — Industrial Approval & Compliance Management (new tables)
"""
import json
from datetime import datetime, timezone
from sqlalchemy import (
    create_engine, Column, Integer, String, Text, DateTime,
    ForeignKey, text,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Legacy DB (legal metrology listings)
DATABASE_URL = "sqlite:///./legal_metrology.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ClearPath DB
CLEARPATH_DATABASE_URL = "sqlite:///./clearpath.db"

clearpath_engine = create_engine(
    CLEARPATH_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
ClearpathSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=clearpath_engine)
ClearpathBase = declarative_base()


# Legacy ORM — UNCHANGED

class ListingORM(Base):
    """ORM model for product listings table."""
    __tablename__ = "listings"

    id = Column(Integer, primary_key=True, index=True)
    product_name = Column(String(500), nullable=False)
    image_path = Column(String(1000), nullable=True)
    listing_text = Column(Text, nullable=True)
    raw_ocr_text = Column(Text, nullable=True)
    extracted_fields_json = Column(Text, nullable=True)
    compliance_results_json = Column(Text, nullable=True)
    overall_status = Column(String(20), nullable=False, default="PENDING")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    source_url = Column(String(2000), nullable=True)
    images_json = Column(Text, nullable=True)
    ocr_results_json = Column(Text, nullable=True)
    listing_snapshot_json = Column(Text, nullable=True)
    comparison_json = Column(Text, nullable=True)
    overall_score = Column(Integer, nullable=True)
    category = Column(String(200), nullable=True)
    cluster_name = Column(String(200), nullable=True)


def _ensure_columns():
    """Add new columns to existing SQLite databases without wiping history."""
    extras = {
        "source_url": "VARCHAR(2000)",
        "images_json": "TEXT",
        "ocr_results_json": "TEXT",
        "listing_snapshot_json": "TEXT",
        "comparison_json": "TEXT",
        "overall_score": "INTEGER",
        "category": "VARCHAR(200)",
        "cluster_name": "VARCHAR(200)",
    }
    with engine.connect() as conn:
        existing = {
            row[1] for row in conn.execute(text("PRAGMA table_info(listings)")).fetchall()
        }
        for name, coltype in extras.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE listings ADD COLUMN {name} {coltype}"))
        conn.commit()


# ClearPath ORM models

class ApplicantORM(ClearpathBase):
    """Business / individual applicant profile."""
    __tablename__ = "applicants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(500), nullable=False)
    # individual / proprietorship / pvt_ltd / llp / partnership
    entity_type = Column(String(100))
    # manufacturing / food / construction / it / retail / logistics
    sector = Column(String(200))
    sub_sector = Column(String(200))
    location_state = Column(String(100), default="Maharashtra")
    location_district = Column(String(100))
    # micro / small / medium / large
    project_size = Column(String(50))
    # greenfield / expansion / renewal / closure
    stage = Column(String(50))
    gstin = Column(String(20))
    pan = Column(String(20))
    contact_email = Column(String(300))
    contact_phone = Column(String(20))
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    # JSON: {doc_type: {filename, ocr_text, verified_at}}
    verified_docs_json = Column(Text, default="{}")


class ApplicationORM(ClearpathBase):
    """A single approval application submitted by an applicant."""
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    applicant_id = Column(Integer, ForeignKey("applicants.id"))
    approval_type = Column(String(300))    # e.g. 'Factory License'
    approval_code = Column(String(50))     # e.g. 'FAC-001'
    authority = Column(String(300))        # issuing authority name
    # DRAFT / SUBMITTED / UNDER_REVIEW / APPROVED / REJECTED / RENEWAL_DUE
    status = Column(String(50), default="DRAFT")
    submitted_at = Column(DateTime, nullable=True)
    sla_days = Column(Integer)             # statutory deadline in working days
    sla_deadline = Column(DateTime, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    pre_validation_score = Column(Integer, default=0)   # 0-100
    pre_validation_notes_json = Column(Text, default="[]")
    # list of {dept, status, officer, updated_at}
    department_tasks_json = Column(Text, default="[]")
    # list of {doc_type, filename, path, status, ocr_text}
    documents_json = Column(Text, default="[]")
    # full approval catalogue entry stored at creation
    checklist_json = Column(Text, default="{}")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    notes = Column(Text, nullable=True)


class InspectionORM(ClearpathBase):
    """Scheduled or completed inspection for an application."""
    __tablename__ = "inspections"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"))
    scheduled_at = Column(DateTime)
    inspector_name = Column(String(200))
    department = Column(String(200))
    # SCHEDULED / COMPLETED / CANCELLED
    status = Column(String(50), default="SCHEDULED")
    notes = Column(Text)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class GrievanceORM(ClearpathBase):
    """Grievance raised by an applicant against an application or process."""
    __tablename__ = "grievances"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"))
    applicant_id = Column(Integer, ForeignKey("applicants.id"))
    title = Column(String(500))
    description = Column(Text)
    # OPEN / IN_PROGRESS / RESOLVED / ESCALATED
    status = Column(String(50), default="OPEN")
    # LOW / NORMAL / HIGH / URGENT
    priority = Column(String(20), default="NORMAL")
    raised_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    resolved_at = Column(DateTime, nullable=True)
    response = Column(Text, nullable=True)


# Migration helper for ClearPath tables

def _ensure_new_tables():
    """
    Idempotent migration: create ClearPath tables if they don't exist.
    Called from create_tables() so startup is always safe.
    """
    ClearpathBase.metadata.create_all(bind=clearpath_engine)


# Initialisation

def create_tables():
    """Create all tables if they don't exist, then migrate extra columns."""
    # Legacy DB
    Base.metadata.create_all(bind=engine)
    try:
        _ensure_columns()
    except Exception:
        pass
    # ClearPath DB
    try:
        _ensure_new_tables()
    except Exception:
        pass


def get_db():
    """FastAPI dependency: yields a legacy database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_clearpath_db():
    """FastAPI dependency: yields a ClearPath database session."""
    db = ClearpathSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Helpers

def _loads(raw: str):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def orm_to_dict(listing: ListingORM) -> dict:
    """Convert an ORM listing to a plain dict for Pydantic serialisation."""
    extracted = _loads(listing.extracted_fields_json)
    compliance = _loads(listing.compliance_results_json)
    images = _loads(listing.images_json) if getattr(listing, "images_json", None) else None
    ocr_results = _loads(listing.ocr_results_json) if getattr(listing, "ocr_results_json", None) else None
    listing_snapshot = _loads(listing.listing_snapshot_json) if getattr(listing, "listing_snapshot_json", None) else None
    comparison = _loads(listing.comparison_json) if getattr(listing, "comparison_json", None) else None
    if comparison is None and isinstance(compliance, dict):
        comparison = compliance.get("comparison")

    return {
        "id": listing.id,
        "product_name": listing.product_name,
        "image_path": listing.image_path,
        "listing_text": listing.listing_text,
        "raw_ocr_text": listing.raw_ocr_text,
        "extracted_fields": extracted,
        "compliance_result": compliance,
        "overall_status": listing.overall_status,
        "created_at": listing.created_at.isoformat() if listing.created_at else "",
        "source_url": getattr(listing, "source_url", None),
        "images": images,
        "ocr_results": ocr_results,
        "listing_snapshot": listing_snapshot,
        "comparison": comparison,
        "overall_score": getattr(listing, "overall_score", None),
        "category": getattr(listing, "category", None),
        "cluster_name": getattr(listing, "cluster_name", None),
    }

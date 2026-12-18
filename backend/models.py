"""
Pydantic schemas for the Legal Metrology Compliance Checker.
"""
from __future__ import annotations
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field


class ExtractedFields(BaseModel):
    """Fields extracted from a product listing via OCR + LLM or regex."""
    mrp: Optional[float] = Field(None, description="Maximum Retail Price in INR")
    mrp_text_raw: Optional[str] = Field(None, description="Raw MRP string as found in text")
    net_quantity: Optional[float] = Field(None, description="Numeric net quantity value")
    net_quantity_unit: Optional[str] = Field(None, description="Unit of net quantity: g/kg/ml/l/N")
    manufacturer_name: Optional[str] = Field(None, description="Manufacturer/packer/importer name")
    manufacturer_address: Optional[str] = Field(None, description="Manufacturer/packer/importer address")
    unit_price: Optional[float] = Field(None, description="Price per standard unit, e.g. price per 100g")
    unit_price_basis: Optional[str] = Field(None, description="Basis for unit price, e.g. '100g'")
    brand: Optional[str] = Field(None, description="Brand name if declared")
    category: Optional[str] = Field(None, description="Product category if available")


class RuleResult(BaseModel):
    """Result of a single compliance rule check."""
    rule_id: str
    rule_name: str
    passed: bool
    reason: str
    severity: str = "critical"
    evidence: Optional[str] = None
    why: Optional[str] = None
    regulation: Optional[str] = None
    correction: Optional[str] = None
    confidence: Optional[float] = None
    image_filename: Optional[str] = None
    bbox: Optional[List[float]] = None


class ListingMismatch(BaseModel):
    """A discrepancy between the e-commerce listing and physical packaging."""
    field: str
    label: str
    listing_value: Optional[str] = None
    packaging_value: Optional[str] = None
    severity: str = "warning"
    explanation: str


class ListingComparison(BaseModel):
    has_listing: bool = False
    mismatches: List[ListingMismatch] = Field(default_factory=list)


class ComplianceResult(BaseModel):
    """Aggregated compliance result for a product listing."""
    overall_status: str  # "COMPLIANT" | "NON_COMPLIANT"
    rule_results: List[RuleResult]
    failed_count: int
    passed_count: int
    overall_score: Optional[int] = None
    warnings: List[str] = Field(default_factory=list)
    comparison: Optional[ListingComparison] = None


class ListingRecord(BaseModel):
    """Full record for a product listing as stored in the DB."""
    id: int
    product_name: str
    image_path: Optional[str]
    listing_text: Optional[str]
    raw_ocr_text: Optional[str]
    extracted_fields: Optional[ExtractedFields]
    compliance_result: Optional[ComplianceResult]
    overall_status: str
    created_at: str
    source_url: Optional[str] = None
    images: Optional[List[Dict[str, Any]]] = None
    ocr_results: Optional[List[Dict[str, Any]]] = None
    listing_snapshot: Optional[Dict[str, Any]] = None
    comparison: Optional[Dict[str, Any]] = None
    overall_score: Optional[int] = None
    category: Optional[str] = None
    cluster_name: Optional[str] = None

    class Config:
        from_attributes = True


class UploadRequest(BaseModel):
    listing_text: Optional[str] = None


class ListingCreateResponse(BaseModel):
    success: bool
    listing: ListingRecord
    message: str


class ScrapeRequest(BaseModel):
    url: str


class ClusterGroup(BaseModel):
    cluster_id: str
    cluster_name: str
    category: str
    icon: str = "📦"
    total_products: int
    compliant_count: int
    non_compliant_count: int
    average_score: int
    items: List[Dict[str, Any]] = Field(default_factory=list)


class BatchUploadResponse(BaseModel):
    success: bool
    total_processed: int
    compliant_count: int
    non_compliant_count: int
    clusters: List[ClusterGroup]
    listings: List[ListingRecord]
    message: str

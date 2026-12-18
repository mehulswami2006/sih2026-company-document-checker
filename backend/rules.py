"""
Deterministic compliance rule engine for India's Legal Metrology
(Packaged Commodities) Rules, 2011.

Every check is a pure function: (ExtractedFields, optional listing_text) -> RuleResult.
No AI/ML is used here. Rules are applied sequentially and aggregated.
"""
from __future__ import annotations

import re
from typing import List, Optional

from models import ComplianceResult, ExtractedFields, RuleResult

# Per-rule copy used to enrich results for the existing checklist UI.
_RULE_DETAIL = {
    "LM-01": {
        "severity": "critical",
        "regulation": "Rule 6(1)(a), Legal Metrology (Packaged Commodities) Rules, 2011 — MRP must be declared on the package.",
        "why_fail": "Without a printed MRP, the consumer cannot verify the maximum lawful selling price.",
        "correction": "Print MRP in Indian rupees on the principal display panel, clearly visible.",
        "keywords": ["mrp", "m.r.p", "max. retail", "₹", "rs."],
    },
    "LM-02": {
        "severity": "minor",
        "regulation": "Rule 6(1)(a) — MRP tax inclusivity declaration (optional / advisory).",
        "why_fail": "Tax-inclusive wording is optional and advisory when MRP is declared.",
        "correction": "Optional: Add “inclusive of all taxes” or “Incl. of all taxes” next to MRP.",
        "keywords": ["inclusive", "incl", "tax", "gst"],
    },
    "LM-03": {
        "severity": "critical",
        "regulation": "Rule 6(1)(b) — Net quantity must be declared in standard units.",
        "why_fail": "Consumers cannot compare value or detect shrinkflation without a net quantity.",
        "correction": "Declare net quantity (e.g. 500 g, 1 L, 10 N) on the package using a standard unit.",
        "keywords": ["net qty", "net quantity", "net wt", "net content", "net vol"],
    },
    "LM-04": {
        "severity": "critical",
        "regulation": "Rule 6(1)(b) — Quantity must use standard metric units (g, kg, ml, l, number).",
        "why_fail": "Non-standard units obscure the true quantity being sold.",
        "correction": "Use g, kg, ml, l, or number (N/nos/pcs) — not informal pack descriptions alone.",
        "keywords": ["net qty", "net quantity", " g", "kg", "ml"],
    },
    "LM-05": {
        "severity": "critical",
        "regulation": "Rule 6(1)(c) — Name of manufacturer, marketer, packer, or seller on the packet.",
        "why_fail": "Without a declared company, marketer, manufacturer, or seller name, consumers cannot identify the responsible entity.",
        "correction": "Declare the company, marketer, manufacturer, or seller name (e.g. 'Marketed by' / 'Manufactured by') on the packet.",
        "keywords": ["marketed by", "manufactured by", "mfg by", "packed by", "distributed by", "imported by", "mfd", "seller", "brand", "pvt", "ltd"],
    },
    "LM-07": {
        "severity": "minor",
        "regulation": "Rule 6(1)(d) / Rule 18 — Unit sale price (optional / not always required for all pack sizes/commodities).",
        "why_fail": "Unit sale price cannot always be provided and is optional / conditionally required.",
        "correction": "Declare unit sale price (₹ per g / ₹ per 100g / ₹ per ml) where applicable.",
        "keywords": ["unit price", "usp", "price per", "per g", "per 100"],
    },
}

# Helper

_TAX_INCLUSIVE_PATTERN = re.compile(
    # Standard full phrase (with optional spacing/OCR merges)
    r"inclu?s?i?ve?\s*of\s*all\s*tax|"
    r"inclu?s?i?ve?\s*ofall\s*tax|"
    r"inclusive\s*of\s*tax|"
    # Abbreviated forms
    r"incl\.?\s*(?:of\s+)?(?:all\s+)?tax|"
    r"incl\.?\s*gst|"
    r"inc\.?\s*(?:of\s+)?(?:all\s+)?tax|"
    # Reversed / alternative phrasings
    r"all\s+taxes?\s+incl|"
    r"tax\s+incl|"
    r"including\s+(?:all\s+)?tax|"
    r"includes?\s+(?:all\s+)?tax|"
    # Common OCR noise variants (missing spaces)
    r"inclusiveofall|"
    r"inclofalltax|"
    # GST specific
    r"(?:\+\s*gst|incl\.?\s*gst|with\s+gst|gst\s+incl)",
    re.IGNORECASE,
)

_VALID_UNITS = {"g", "kg", "ml", "l", "n", "nos", "pcs"}


def _rule(rule_id: str, rule_name: str, passed: bool, reason: str) -> RuleResult:
    return RuleResult(rule_id=rule_id, rule_name=rule_name, passed=passed, reason=reason)


# Individual rule checks

def check_mrp_present(fields: ExtractedFields, listing_text: str = "") -> RuleResult:
    """Rule LM-01: MRP must be declared on the label."""
    passed = fields.mrp is not None
    return _rule(
        "LM-01",
        "MRP Declared",
        passed,
        "MRP is declared." if passed else "MRP not declared on label.",
    )


def check_mrp_tax_language(fields: ExtractedFields, listing_text: str = "") -> RuleResult:
    """Rule LM-02: MRP tax inclusivity (optional / advisory)."""
    if fields.mrp is None:
        return _rule(
            "LM-02",
            "MRP Tax Inclusivity (Optional)",
            True,
            "Tax inclusivity statement not applicable (MRP not found).",
        )

    # Search across ALL available text
    texts_to_check = [
        fields.mrp_text_raw or "",
        listing_text or "",
    ]
    combined = " ".join(texts_to_check)
    combined_nospace = combined.replace(" ", "")

    has_tax_lang = bool(
        _TAX_INCLUSIVE_PATTERN.search(combined) or
        _TAX_INCLUSIVE_PATTERN.search(combined_nospace)
    )

    if has_tax_lang:
        return _rule(
            "LM-02",
            "MRP Tax Inclusivity (Optional)",
            True,
            "MRP states it is inclusive of all taxes.",
        )
    else:
        return _rule(
            "LM-02",
            "MRP Tax Inclusivity (Optional)",
            True,
            "MRP is declared (tax inclusivity wording is optional/advisory).",
        )


def check_net_quantity_present(fields: ExtractedFields, listing_text: str = "") -> RuleResult:
    """Rule LM-03: Net quantity must be declared."""
    passed = fields.net_quantity is not None
    return _rule(
        "LM-03",
        "Net Quantity Declared",
        passed,
        "Net quantity is declared." if passed else "Net quantity not declared on label.",
    )


def check_net_quantity_unit(fields: ExtractedFields, listing_text: str = "") -> RuleResult:
    """Rule LM-04: Net quantity unit must be a standard Legal Metrology unit."""
    if fields.net_quantity is None:
        return _rule(
            "LM-04",
            "Net Quantity Unit Valid",
            False,
            "Cannot verify unit: net quantity not found.",
        )

    unit = (fields.net_quantity_unit or "").lower().strip()
    passed = unit in _VALID_UNITS
    return _rule(
        "LM-04",
        "Net Quantity Unit Valid",
        passed,
        f"Net quantity unit '{unit}' is a valid Legal Metrology unit." if passed
        else f"Net quantity unit '{unit or '(missing)'}' is not a valid standard unit "
             f"(expected one of: g, kg, ml, l, N/nos/pcs).",
    )


def check_manufacturer_name(fields: ExtractedFields, listing_text: str = "") -> RuleResult:
    """Rule LM-05: Manufacturer / Marketer / Packer / Seller name declared under any company title."""
    passed = bool(fields.manufacturer_name and fields.manufacturer_name.strip())
    return _rule(
        "LM-05",
        "Manufacturer / Marketer Name Present",
        passed,
        f"Company/marketer/seller name declared: {fields.manufacturer_name}." if passed
        else "Company, marketer, manufacturer, or seller name not declared on packet.",
    )


def check_unit_price(fields: ExtractedFields, listing_text: str = "") -> RuleResult:
    """
    Rule LM-07: Unit sale price (optional / not always required for all pack sizes/commodities).
    """
    if fields.unit_price is not None:
        basis = fields.unit_price_basis or "unit"
        return _rule(
            "LM-07",
            "Unit Price Declared",
            True,
            f"Unit sale price declared (₹{fields.unit_price} / {basis}).",
        )

    return _rule(
        "LM-07",
        "Unit Price Declared",
        True,
        "Unit sale price not provided (optional / commodity dependent).",
    )


# Rule registry — add new rules here in order of application

_RULES = [
    check_mrp_present,
    check_mrp_tax_language,
    check_net_quantity_present,
    check_net_quantity_unit,
    check_manufacturer_name,
    check_unit_price,
]


# Aggregator

def run_compliance_check(
    fields: ExtractedFields,
    listing_text: str = "",
) -> ComplianceResult:
    """
    Run all Legal Metrology compliance rules against extracted fields.

    Args:
        fields: Structured fields extracted from the product listing.
        listing_text: Optional original listing text for additional context.

    Returns:
        ComplianceResult with per-rule results and overall status.
    """
    results: List[RuleResult] = []
    seen = set()
    for rule_fn in _RULES:
        result = rule_fn(fields, listing_text)
        # Combined multi-image text is checked once per rule — never duplicate IDs.
        if result.rule_id in seen:
            continue
        seen.add(result.rule_id)
        results.append(result)

    # LM-02 (tax inclusivity) and LM-07 (unit price) are optional / advisory
    _OPTIONAL_RULES = {"LM-02", "LM-07"}
    mandatory = [r for r in results if r.rule_id not in _OPTIONAL_RULES]
    mandatory_failed = [r for r in mandatory if not r.passed]
    failed = [r for r in results if not r.passed]
    passed = [r for r in results if r.passed]
    overall = "COMPLIANT" if not mandatory_failed else "NON_COMPLIANT"
    score = round(100 * (len(mandatory) - len(mandatory_failed)) / len(mandatory)) if mandatory else 0

    return ComplianceResult(
        overall_status=overall,
        rule_results=results,
        failed_count=len(failed),
        passed_count=len(passed),
        overall_score=score,
    )


def _best_ocr_match(ocr_results: Optional[list], keywords: list) -> tuple:
    """Return (filename, evidence snippet, bbox, confidence) from combined image OCR."""
    if not ocr_results:
        return None, None, None, None
    best = None
    for page in ocr_results:
        filename = page.get("filename")
        for line in page.get("lines") or []:
            text = (line.get("text") or "").lower()
            if any(k.lower() in text for k in keywords):
                conf = float(line.get("confidence") or 0)
                if best is None or conf > best[3]:
                    best = (filename, line.get("text"), line.get("bbox"), conf)
    if best:
        return best
    # Fall back to first image that produced any text (for missing-field cases).
    for page in ocr_results:
        if page.get("text"):
            return page.get("filename"), None, None, page.get("mean_confidence")
    return None, None, None, None


def enrich_rule_results(
    result: ComplianceResult,
    fields: ExtractedFields,
    ocr_results: Optional[list] = None,
    warnings: Optional[list] = None,
) -> ComplianceResult:
    """Attach evidence, regulation text, corrections, confidence, and image boxes."""
    ocr_ok = any((p or {}).get("ok") for p in (ocr_results or []))
    mean_ocr = 0.0
    if ocr_results:
        confs = [float(p.get("mean_confidence") or 0) for p in ocr_results if p.get("ok")]
        mean_ocr = sum(confs) / len(confs) if confs else 0.0

    enriched: List[RuleResult] = []
    for rule in result.rule_results:
        detail = _RULE_DETAIL.get(rule.rule_id, {})
        filename, snippet, bbox, line_conf = _best_ocr_match(
            ocr_results, detail.get("keywords") or []
        )
        if rule.passed:
            why = None
            evidence = snippet or rule.reason
            correction = None
            confidence = round(max(0.55, min(0.98, (line_conf or mean_ocr or 0.7))), 2)
        else:
            why = detail.get("why_fail")
            evidence = snippet or "Not detected on any uploaded packaging image (or listing text)."
            correction = detail.get("correction")
            if not ocr_ok:
                confidence = 0.35
            elif mean_ocr < 0.45:
                confidence = 0.45
            else:
                confidence = 0.82

        data = rule.model_dump()
        data.update({
            "severity": detail.get("severity") or ("critical" if rule.rule_id not in {"LM-06", "LM-07"} else "minor"),
            "evidence": evidence,
            "why": why,
            "regulation": detail.get("regulation"),
            "correction": correction,
            "confidence": confidence,
            "image_filename": filename,
            "bbox": bbox,
        })
        enriched.append(RuleResult(**data))

    result.rule_results = enriched
    if warnings:
        existing = list(result.warnings or [])
        for w in warnings:
            if w not in existing:
                existing.append(w)
        result.warnings = existing
    return result

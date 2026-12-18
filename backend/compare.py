"""
Compare e-commerce listing data against fields read from physical packaging.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

from models import ExtractedFields, ListingComparison, ListingMismatch


def _norm_text(value: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


def _parse_qty(text: Optional[str]):
    if not text:
        return None, None
    match = re.search(
        r"([\d,]+(?:\.\d+)?)\s*(g|gm|kg|ml|l|litre|n|nos|pcs)\b",
        str(text),
        re.IGNORECASE,
    )
    if not match:
        return None, None
    try:
        qty = float(match.group(1).replace(",", ""))
    except Exception:
        return None, None
    unit = match.group(2).lower()
    if unit in {"gm"}:
        unit = "g"
    if unit in {"litre"}:
        unit = "l"
    return qty, unit


def _qty_close(a: Optional[float], b: Optional[float]) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) <= max(0.05 * max(abs(a), abs(b)), 0.5)


def _name_similar(a: str, b: str) -> bool:
    if not a or not b:
        return True
    a_tok = set(re.findall(r"[a-z0-9]+", a.lower()))
    b_tok = set(re.findall(r"[a-z0-9]+", b.lower()))
    if not a_tok or not b_tok:
        return True
    overlap = len(a_tok & b_tok) / max(1, min(len(a_tok), len(b_tok)))
    return overlap >= 0.35


def compare_listing_to_packaging(
    snapshot: Optional[Dict[str, Any]],
    fields: ExtractedFields,
    packaging_text: str = "",
) -> ListingComparison:
    if not snapshot:
        return ListingComparison(has_listing=False, mismatches=[])

    mismatches = []
    listing_title = snapshot.get("title") or snapshot.get("product_name") or ""
    listing_mrp = snapshot.get("mrp") or snapshot.get("price")
    listing_qty = snapshot.get("net_quantity_text") or snapshot.get("quantity") or ""
    listing_brand = snapshot.get("brand") or ""
    listing_desc = snapshot.get("description") or ""
    listing_bullets = snapshot.get("bullet_points") or []
    listing_mfr = snapshot.get("manufacturer") or snapshot.get("manufacturer_name") or ""

    if listing_mrp not in (None, "") and fields.mrp is not None:
        try:
            listing_mrp_n = float(str(listing_mrp).replace(",", "").replace("₹", "").strip())
        except Exception:
            listing_mrp_n = None
        if listing_mrp_n is not None and abs(listing_mrp_n - fields.mrp) > 0.5:
            mismatches.append(ListingMismatch(
                field="mrp",
                label="MRP difference",
                listing_value=f"₹ {listing_mrp_n}",
                packaging_value=f"₹ {fields.mrp}",
                severity="critical",
                explanation="The MRP/price shown on the online listing does not match the MRP read from the physical pack.",
            ))

    lq, lu = _parse_qty(str(listing_qty)) if listing_qty else (None, None)
    if lq is None:
        lq, lu = _parse_qty(listing_title)
    if lq is not None and fields.net_quantity is not None and not _qty_close(lq, fields.net_quantity):
        mismatches.append(ListingMismatch(
            field="net_quantity",
            label="Quantity difference",
            listing_value=f"{lq} {lu or ''}".strip(),
            packaging_value=f"{fields.net_quantity} {fields.net_quantity_unit or ''}".strip(),
            severity="critical",
            explanation="Net quantity on the listing does not match the quantity declared on the package.",
        ))

    pack_name_src = packaging_text[:400]
    if listing_title and pack_name_src and not _name_similar(listing_title, pack_name_src):
        # Only flag if packaging OCR is substantial enough to compare.
        if len(_norm_text(pack_name_src)) > 20:
            mismatches.append(ListingMismatch(
                field="product_name",
                label="Product-name difference",
                listing_value=listing_title[:160],
                packaging_value=pack_name_src[:160],
                severity="warning",
                explanation="The online product title does not closely match text on the physical packaging.",
            ))

    listing_blob = " ".join([
        listing_title,
        listing_desc,
        " ".join(listing_bullets if isinstance(listing_bullets, list) else [str(listing_bullets)]),
        listing_mfr,
        listing_brand,
    ])

    if fields.manufacturer_name and not re.search(
        r"manufactur|packer|importer|packed by|mfg", listing_blob, re.IGNORECASE
    ):
        mismatches.append(ListingMismatch(
            field="manufacturer",
            label="Missing manufacturer/importer on listing",
            listing_value="Not found on listing",
            packaging_value=fields.manufacturer_name,
            severity="warning",
            explanation="The package names a manufacturer/packer/importer, but the online listing does not clearly disclose it.",
        ))

    if fields.mrp is not None and not re.search(r"\bmrp\b|inclusive of all tax", listing_blob, re.IGNORECASE):
        mismatches.append(ListingMismatch(
            field="mrp_declaration",
            label="Missing MRP declaration on listing",
            listing_value="MRP / tax-inclusive wording not found",
            packaging_value=fields.mrp_text_raw or str(fields.mrp),
            severity="warning",
            explanation="Mandatory MRP language visible on the pack is not clearly repeated on the e-commerce listing.",
        ))

    if fields.net_quantity is not None and not re.search(
        r"net\s*(qty|quantity|wt|weight|content)|[\d.]+\s*(g|kg|ml|l)\b",
        listing_blob,
        re.IGNORECASE,
    ):
        mismatches.append(ListingMismatch(
            field="quantity_declaration",
            label="Missing quantity declaration on listing",
            listing_value="Net quantity not clearly stated",
            packaging_value=f"{fields.net_quantity} {fields.net_quantity_unit or ''}".strip(),
            severity="warning",
            explanation="Net quantity is on the package but is not clearly stated in the online listing.",
        ))

    if listing_desc and packaging_text and len(listing_desc) > 40 and len(packaging_text) > 40:
        desc_tok = set(re.findall(r"[a-z]{4,}", listing_desc.lower()))
        pack_tok = set(re.findall(r"[a-z]{4,}", packaging_text.lower()))
        if desc_tok and pack_tok:
            overlap = len(desc_tok & pack_tok) / max(1, min(len(desc_tok), 40))
            if overlap < 0.08:
                mismatches.append(ListingMismatch(
                    field="description",
                    label="Inconsistent product description",
                    listing_value=listing_desc[:180],
                    packaging_value="Packaging OCR does not support the listing description.",
                    severity="info",
                    explanation="The listing description shares very little wording with the physical pack text.",
                ))

    return ListingComparison(has_listing=True, mismatches=mismatches)

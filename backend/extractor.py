"""
Field extraction module for the Legal Metrology Compliance Checker.

Two extraction paths:
1. LLM extraction via Google Gemini API (primary)
2. Regex-based extraction (fallback, also runs in parallel for disagreement logging)

Both paths produce an ExtractedFields object. Disagreements between the two
are logged at WARNING level for audit purposes.
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Optional

from models import ExtractedFields

logger = logging.getLogger(__name__)

# Gemini LLM extraction

GEMINI_MODEL = "gemini-flash-latest"

EXTRACTION_PROMPT = """You are a legal compliance data extractor for India's Legal Metrology (Packaged Commodities) Rules.

Given the following product label OCR text and listing text, extract EXACTLY these fields and return ONLY a valid JSON object with no markdown, no commentary, no extra text:

{{
  "mrp": <number or null>,
  "mrp_text_raw": <string - exact MRP text found including 'MRP', 'Rs', 'Rs.', 'inclusive' etc., or null>,
  "net_quantity": <number or null>,
  "net_quantity_unit": <one of: "g", "kg", "ml", "l", "N", "nos", "pcs" or null>,
  "manufacturer_name": <string - name of company, brand, marketer, manufacturer, packer, distributor, or seller found on the packet under 'Marketed by', 'Manufactured by', 'Packed by', 'Distributed by', 'Imported by', 'Seller', 'Sold by', or by any title with the company/seller name on the packet, or null>,
  "manufacturer_address": null,
  "unit_price": <number or null>,
  "unit_price_basis": <string like "100g", "100ml", "1g" or null>,
  "brand": <string or null>,
  "category": <string or null>
}}

Rules:
- mrp must be a plain number (e.g. 120.00), not a string.
- net_quantity must be a plain number.
- unit_price must be a plain number (note: unit price is optional and cannot always be provided).
- For manufacturer_name: on the back of the packet (or anywhere on the packet), if it is written 'Marketed by', 'Manufactured by', 'Packed by', 'Distributed by', 'Imported by', 'Seller:', or by any title with the name of the company of the packet or seller, use it as manufacturer_name.
- manufacturer_address is not required and should be null.
- If a field is not found anywhere in the text, return null for that field.
- Treat all OCR panels as one product. Do not treat missing fields on a single panel as absent if they appear on another panel.
- Do not infer or guess. Only extract what is explicitly stated.
- Return ONLY the JSON object. No explanation.

--- OCR TEXT (may include multiple packaging panels of the SAME product) ---
{ocr_text}

--- LISTING TEXT ---
{listing_text}

JSON:"""


def extract_fields_llm(ocr_text: str, listing_text: str) -> Optional[ExtractedFields]:
    """
    Extract structured fields from product text using Google Gemini (google-genai SDK).
    Automatically retries on 429 rate-limit errors (up to 2 attempts with backoff).

    Returns ExtractedFields on success, None on failure.
    """
    import time

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY not set; skipping LLM extraction.")
        return None

    from google import genai
    from google.genai import types as genai_types

    client = genai.Client(api_key=api_key)

    prompt = EXTRACTION_PROMPT.format(
        ocr_text=ocr_text or "(no OCR text)",
        listing_text=listing_text or "(no listing text)",
    )

    # Retry up to 2 times on rate limit (429), with 35s wait
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    temperature=0.0,
                ),
            )

            raw = response.text.strip()

            # Strip markdown code fences if present
            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)

            data = json.loads(raw)
            fields = ExtractedFields(**data)
            logger.info("LLM extraction succeeded (attempt %d).", attempt + 1)
            return fields

        except json.JSONDecodeError as exc:
            logger.error("LLM returned non-JSON: %s | raw: %.200s", exc, raw if 'raw' in locals() else '')
            return None
        except Exception as exc:
            err_str = str(exc)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                if attempt == 0:
                    logger.warning("Gemini rate limit hit — waiting 35s before retry...")
                    time.sleep(35)
                    continue
            logger.error("LLM extraction failed: %s", exc)
            return None

    return None


# Regex-based extraction (fallback + disagreement checker)


_MRP_PATTERN = re.compile(
    r"(?:MRP|M\.R\.P\.?|Max\.?\s*Retail\s*Price)"
    r"[\s\S]{0,180}?"
    r"(?:tax(?:es)?\s*\)?\s*[:=]\s*)"
    r"([\d,]+(?:\.\d{1,2})?)"
    r"|"
    r"(?:MRP|M\.R\.P\.?|Max\.?\s*Retail\s*Price)"
    r"[\s:=₹Rs\.]*"
    r"([\d,]+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)

# Keep enough surrounding OCR text for the tax-inclusivity rule.
_MRP_RAW_PATTERN = re.compile(
    r"(?:MRP|M\.R\.P\.?|Max\.?\s*Retail\s*Price)[\s\S]{0,180}",
    re.IGNORECASE,
)

_QUANTITY_PATTERN = re.compile(
    r"(?:Net\s*(?:Qty|Quantity|Wt\.?|Weight|Content|Vol\.?|Volume))?"
    r"[\s:]*"
    r"([\d,]+(?:\.\d+)?)\s*"
    r"(g|gm|gms|gram|grams|kg|kilograms?|ml|millilitres?|l|litre|liters?|N|nos?\.?|pcs?\.?|pieces?)",
    re.IGNORECASE,
)

# Specific regex for "Marketed by", "Manufactured by", "Packed by", "Distributed by", "Imported by", "Seller", "Brand", etc.
_MANUF_EXPLICIT_PATTERN = re.compile(
    r"(?:Marketed\s+by|Manufactured\s+by|Packed\s+by|Packed\s*(?:&|and)\s*Marketed\s+by|Distributed\s+by|Imported\s+by|Mfg\.?\s*by|Mfd\.?\s*by|Seller\s*[:\-]|Sold\s+by|Brand\s*[:\-])"
    r"[\s:]*([^\r\n,;]{2,80})",
    re.IGNORECASE,
)

# Find Indian legal company names anywhere in OCR text.
_COMPANY_NAME_PATTERN = re.compile(
    r"\b([A-Za-z][A-Za-z0-9&().,\- ]{2,80}?"
    r"(?:Pvt\.?\s*Ltd\.?|Private\s+Limited|Limited|Ltd\.?|LLP))\b",
    re.IGNORECASE,
)

_UNIT_NORMALIZE = {
    "gm": "g", "gms": "g", "gram": "g", "grams": "g",
    "kilograms": "kg", "kilogram": "kg",
    "ml": "ml", "millilitre": "ml", "millilitres": "ml",
    "litre": "l", "liter": "l", "liters": "l",
    "no": "N", "nos": "N", "nos.": "N", "pcs": "N", "pcs.": "N",
    "pc": "N", "pieces": "N", "piece": "N",
}


def _parse_number(s: str) -> Optional[float]:
    try:
        return float(s.replace(",", ""))
    except Exception:
        return None


def _extract_unit_price(combined: str) -> Tuple[Optional[float], Optional[str]]:
    """Extract unit sale price and its basis (e.g. 0.20, '1g' or 25.0, '100g')."""
    # 1. USP / Unit Price with explicit value and unit (e.g. USP Rs. 0.20 per g / USP: ₹25.00/100g)
    p1 = re.search(
        r"(?:USP|Unit\s*(?:Sale\s*)?Price)\s*[:\-\s]*[₹Rs\.]*\s*([\d,]+(?:\.\d{1,2})?)\s*(?:per|\/|\s)\s*(100\s*g|100\s*ml|10\s*g|10\s*ml|1\s*g|1\s*kg|1\s*ml|1\s*l|g|gm|gms|gram|grams|kg|ml|l|unit|piece|count|nos?)",
        combined,
        re.IGNORECASE,
    )
    if p1:
        val = _parse_number(p1.group(1))
        unit = p1.group(2).strip().lower()
        norm_unit = _UNIT_NORMALIZE.get(unit, unit)
        return val, norm_unit

    # 2. USP (Per g) : 0.20 or Price per 100g : ₹45.00
    p2 = re.search(
        r"(?:USP\s*\(\s*Per\s*(100\s*g|100\s*ml|g|kg|ml|l|unit|piece)\s*\)|Price\s*per\s*(100\s*g|100\s*ml|g|kg|ml|l|unit|piece))\s*[:\-\s]*[₹Rs\.]*\s*([\d,]+(?:\.\d{1,2})?)",
        combined,
        re.IGNORECASE,
    )
    if p2:
        unit = (p2.group(1) or p2.group(2) or "").strip().lower()
        val = _parse_number(p2.group(3))
        norm_unit = _UNIT_NORMALIZE.get(unit, unit)
        return val, norm_unit

    # 3. Explicit slash format: ₹0.20 / g or Rs. 25.00 / 100g or (₹0.25 / count)
    p3 = re.search(
        r"(?:₹|Rs\.?)\s*([\d,]+(?:\.\d{1,2})?)\s*(?:\/|per)\s*(100\s*g|100\s*ml|10\s*g|10\s*ml|1\s*g|1\s*kg|1\s*ml|1\s*l|g|gm|gms|gram|grams|kg|ml|l|unit|piece|count|nos?)",
        combined,
        re.IGNORECASE,
    )
    if p3:
        val = _parse_number(p3.group(1))
        unit = p3.group(2).strip().lower()
        norm_unit = _UNIT_NORMALIZE.get(unit, unit)
        return val, norm_unit

    # 4. Standard Unit Price prefix followed by number
    p4 = re.search(
        r"(?:Unit\s*(?:Sale\s*)?Price|USP)\s*[:\-\s]*[₹Rs\.]*\s*([\d,]+(?:\.\d{1,2})?)",
        combined,
        re.IGNORECASE,
    )
    if p4:
        val = _parse_number(p4.group(1))
        sub = combined[p4.end():p4.end()+30]
        u_match = re.search(r"(?:per|\/|\s)\s*(100\s*g|100\s*ml|1\s*g|1\s*kg|1\s*ml|g|gm|kg|ml|l|unit|piece|count)", sub, re.IGNORECASE)
        unit = u_match.group(1).strip().lower() if u_match else "1g"
        norm_unit = _UNIT_NORMALIZE.get(unit, unit)
        return val, norm_unit

    # 5. Nearby decimal if USP keyword is present in text
    if re.search(r"\bUSP\b", combined, re.IGNORECASE):
        decimal_values = [
            _parse_number(value)
            for value in re.findall(r"(?<!\d)(\d+\.\d{1,2})(?!\d)", combined)
        ]
        plausible = [v for v in decimal_values if v is not None and 0 < v < 100]
        if plausible:
            return min(plausible), "1g"

    return None, None


def extract_fields_regex(ocr_text: str, listing_text: str) -> ExtractedFields:
    """Extract structured fields from OCR/listing text using resilient regex rules."""
    combined = f"{ocr_text or ''}\n{listing_text or ''}"

    # MRP
    mrp_val = None
    mrp_match = _MRP_PATTERN.search(combined)
    if mrp_match:
        mrp_val = _parse_number(mrp_match.group(1) or mrp_match.group(2))

    mrp_raw = None
    mrp_raw_match = _MRP_RAW_PATTERN.search(combined)
    if mrp_raw_match:
        mrp_raw = mrp_raw_match.group(0).strip()

    # Net quantity
    qty_val = None
    qty_unit = None
    qty_match = _QUANTITY_PATTERN.search(combined)
    if qty_match:
        qty_val = _parse_number(qty_match.group(1))
        raw_unit = qty_match.group(2).lower().rstrip(".")
        qty_unit = _UNIT_NORMALIZE.get(raw_unit, raw_unit)

    # Manufacturer / marketer / seller name
    manuf_name = None
    manuf_match = _MANUF_EXPLICIT_PATTERN.search(combined)
    if manuf_match:
        manuf_name = manuf_match.group(1).strip()
    else:
        company_candidates = _COMPANY_NAME_PATTERN.findall(combined)
        manuf_name = max(company_candidates, key=len).strip() if company_candidates else None

    # Unit price & basis
    unit_price_val, unit_basis = _extract_unit_price(combined)

    return ExtractedFields(
        mrp=mrp_val,
        mrp_text_raw=mrp_raw,
        net_quantity=qty_val,
        net_quantity_unit=qty_unit,
        manufacturer_name=manuf_name,
        manufacturer_address=None,
        unit_price=unit_price_val,
        unit_price_basis=unit_basis,
    )

# Combined extraction with disagreement logging

def _fields_disagree(llm: ExtractedFields, regex: ExtractedFields) -> list[str]:
    """Return list of field names where LLM and regex disagree significantly."""
    disagreements = []
    for field in ("mrp", "net_quantity", "net_quantity_unit", "unit_price"):
        llm_val = getattr(llm, field)
        regex_val = getattr(regex, field)
        if llm_val != regex_val:
            # Tolerate minor float rounding differences
            if isinstance(llm_val, float) and isinstance(regex_val, float):
                if abs(llm_val - regex_val) < 0.01:
                    continue
            disagreements.append(
                f"{field}: LLM={llm_val!r} vs regex={regex_val!r}"
            )
    return disagreements


def extract_fields(
    ocr_text: str,
    listing_text: str,
    product_name: str = "",
) -> ExtractedFields:
    """
    Run both LLM and regex extraction. Return LLM result if available,
    fallback to regex if LLM fails. Log any disagreements.

    Args:
        ocr_text: Raw text from OCR.
        listing_text: Product listing text from e-commerce platform.
        product_name: Product name for logging context.

    Returns:
        ExtractedFields with best available data.
    """
    # Always run regex (cheap, deterministic, used for disagreement check)
    regex_fields = extract_fields_regex(ocr_text, listing_text)

    # Try LLM
    llm_fields = extract_fields_llm(ocr_text, listing_text)

    if llm_fields is None:
        logger.warning("[%s] LLM failed; using regex fallback.", product_name)
        return regex_fields

    # Compare and log disagreements
    disagreements = _fields_disagree(llm_fields, regex_fields)
    if disagreements:
        logger.warning(
            "[%s] LLM/regex disagreement detected: %s",
            product_name,
            " | ".join(disagreements),
        )

    return ExtractedFields(
        mrp=llm_fields.mrp if llm_fields.mrp is not None else regex_fields.mrp,
        mrp_text_raw=llm_fields.mrp_text_raw or regex_fields.mrp_text_raw,
        net_quantity=llm_fields.net_quantity if llm_fields.net_quantity is not None else regex_fields.net_quantity,
        net_quantity_unit=llm_fields.net_quantity_unit or regex_fields.net_quantity_unit,
        manufacturer_name=llm_fields.manufacturer_name or regex_fields.manufacturer_name,
        manufacturer_address=llm_fields.manufacturer_address or regex_fields.manufacturer_address,
        unit_price=llm_fields.unit_price if llm_fields.unit_price is not None else regex_fields.unit_price,
        unit_price_basis=llm_fields.unit_price_basis or regex_fields.unit_price_basis,
        brand=llm_fields.brand or regex_fields.brand,
        category=llm_fields.category or regex_fields.category,
    )

import sys
sys.path.insert(0, '.')
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from compare import compare_listing_to_packaging
from database import ListingORM, create_tables, orm_to_dict
from extractor import extract_fields_regex
from models import ExtractedFields
from ocr import extract_ocr_from_images
from rules import enrich_rule_results, run_compliance_check
from scraper import detect_platform, validate_product_url, ScrapeError, _from_next_data, _from_meta_tags

print("=" * 60)
print("TEST 1: URL Validation & Platform Detection")
print("=" * 60)

urls_to_test = [
    ("https://www.amazon.in/dp/B08N5WRWNW", "amazon"),
    ("https://amzn.in/d/abc1234", "amazon"),
    ("https://amzn.to/3xyz", "amazon"),
    ("https://www.flipkart.com/britannia-good-day/p/itm123", "flipkart"),
    ("https://blinkit.com/prn/britannia-cookies/prid/123", "blinkit"),
    ("https://grofers.com/prn/item/prid/456", "blinkit"),
]

for url, expected_plat in urls_to_test:
    validated = validate_product_url(url)
    plat = detect_platform(validated)
    assert plat == expected_plat, f"Expected {expected_plat} for {url}, got {plat}"
    print(f"  [PASS] {url} -> {plat}")

try:
    validate_product_url("https://www.google.com")
    assert False, "Should have raised ScrapeError for unsupported site"
except ScrapeError as exc:
    print(f"  [PASS] Unsupported site correctly rejected: {exc.code} - {exc.message}")

try:
    validate_product_url("not a url")
    assert False, "Should have raised ScrapeError for invalid url"
except ScrapeError as exc:
    print(f"  [PASS] Invalid URL correctly rejected: {exc.code} - {exc.message}")

print("\n" + "=" * 60)
print("TEST 2: Multi-Panel Regex Field Extraction & Rule Checks")
print("=" * 60)

# Simulate 3 packaging panels of the SAME product
panel1_ocr = "--- Image 1 (Front packaging) ---\nBritannia Good Day Butter Cookies\nNet Qty: 600 g"
panel2_ocr = "--- Image 2 (Back packaging) ---\nMRP Rs. 120.00 (Inclusive of all taxes)\nUSP: Rs. 0.20 per g"
panel3_ocr = "--- Image 3 (Side panel) ---\nManufactured by Britannia Industries Ltd.\n5/1A Hungerford Street, Kolkata - 700017"

combined_ocr = f"{panel1_ocr}\n\n{panel2_ocr}\n\n{panel3_ocr}"
extracted = extract_fields_regex(combined_ocr, "")

print("Extracted fields:")
print(f"  MRP: {extracted.mrp}")
print(f"  MRP Raw: {extracted.mrp_text_raw}")
print(f"  Net Qty: {extracted.net_quantity} {extracted.net_quantity_unit}")
print(f"  Manufacturer: {extracted.manufacturer_name}")
print(f"  Address: {extracted.manufacturer_address}")
print(f"  Unit Price: {extracted.unit_price} ({extracted.unit_price_basis})")

assert extracted.mrp == 120.0, f"Expected 120.0, got {extracted.mrp}"
assert extracted.net_quantity == 600.0, f"Expected 600.0, got {extracted.net_quantity}"
assert extracted.net_quantity_unit == "g", f"Expected 'g', got {extracted.net_quantity_unit}"
assert extracted.manufacturer_name and "Britannia" in extracted.manufacturer_name

compliance = run_compliance_check(extracted, combined_ocr)
print(f"\nCompliance Overall Status: {compliance.overall_status}")
print(f"Compliance Overall Score: {compliance.overall_score}%")

for r in compliance.rule_results:
    res_str = "PASS" if r.passed else "FAIL"
    print(f"  [{r.rule_id}] {r.rule_name} -> {res_str}: {r.reason}")

assert compliance.overall_status == "COMPLIANT", f"Expected COMPLIANT, got {compliance.overall_status}"
assert compliance.overall_score == 100, f"Expected 100, got {compliance.overall_score}"

print("\n" + "=" * 60)
print("TEST 3: E-Commerce Listing vs Packaging Comparison")
print("=" * 60)

# Online listing has mismatch: MRP Rs. 140 (pack has 120), Qty 500g (pack has 600g)
online_snapshot = {
    "title": "Britannia Good Day Cookies 500g",
    "mrp": 140.0,
    "price": 140.0,
    "net_quantity_text": "500 g",
    "brand": "Britannia",
    "description": "Crispy butter cookies",
}

comparison = compare_listing_to_packaging(online_snapshot, extracted, combined_ocr)
assert comparison.has_listing is True
print(f"Detected {len(comparison.mismatches)} mismatches:")
for m in comparison.mismatches:
    print(f"  - [{m.severity.upper()}] {m.label}: Listing='{m.listing_value}' vs Pack='{m.packaging_value}'")
    print(f"    Why: {m.explanation}")

mismatch_fields = [m.field for m in comparison.mismatches]
assert "mrp" in mismatch_fields, "Expected MRP mismatch"
assert "net_quantity" in mismatch_fields, "Expected net quantity mismatch"

print("\n" + "=" * 60)
print("ALL TESTS PASSED SUCCESSFULLY!")
print("=" * 60)


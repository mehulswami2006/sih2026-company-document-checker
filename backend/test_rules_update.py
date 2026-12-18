import sys
sys.path.insert(0, '.')
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from models import ExtractedFields
from rules import run_compliance_check, check_mrp_tax_language, check_unit_price, check_manufacturer_name
from extractor import extract_fields_regex

print("=" * 60)
print("TEST 1: Rule LM-02 (Tax Inclusivity is Optional)")
print("=" * 60)

# Product with MRP but NO "inclusive of all taxes" phrase
f1 = ExtractedFields(
    mrp=150.0,
    mrp_text_raw="MRP Rs. 150.00",
    net_quantity=500.0,
    net_quantity_unit="g",
    manufacturer_name="Tata Consumer Products Ltd",
    unit_price=None # No unit price
)

res1 = run_compliance_check(f1, listing_text="Title: Tata Sampann Dal 500g")
print(f"Status: {res1.overall_status}, Score: {res1.overall_score}%")
for r in res1.rule_results:
    print(f"  - [{r.rule_id}] {r.rule_name}: Passed={r.passed} | Reason: {r.reason}")

assert res1.overall_status == "COMPLIANT", f"Expected COMPLIANT, got {res1.overall_status}"
assert not any(r.rule_id == "LM-06" for r in res1.rule_results), "LM-06 address rule should be removed"

print("\n" + "=" * 60)
print("TEST 2: Marketed By / Company / Seller Name Extraction")
print("=" * 60)

sample_ocr_marketed = """
DORITOS NACHO CHEESE FLAVOURED TORTILLA CHIPS
Net Qty: 150g
MRP: Rs. 50.00
Marketed by: PepsiCo India Holdings Pvt. Ltd.
For feedback write to Consumer Care
"""

extracted_m = extract_fields_regex(sample_ocr_marketed, "")
print(f"Extracted Company/Marketer Name: {extracted_m.manufacturer_name}")
print(f"Extracted Address (should be None): {extracted_m.manufacturer_address}")
print(f"Extracted Net Qty: {extracted_m.net_quantity} {extracted_m.net_quantity_unit}")
print(f"Extracted MRP: Rs. {extracted_m.mrp}")

assert "PepsiCo India" in (extracted_m.manufacturer_name or ""), f"Wrong manuf/marketer name: {extracted_m.manufacturer_name}"
assert extracted_m.manufacturer_address is None, f"Address should be None: {extracted_m.manufacturer_address}"

print("\n" + "=" * 60)
print("TEST 3: Unit Price Optionality")
print("=" * 60)
r_unit = check_unit_price(ExtractedFields(net_quantity=100.0, net_quantity_unit="g", unit_price=None))
print(f"Unit price check (missing): Passed={r_unit.passed}, Reason={r_unit.reason}")
assert r_unit.passed == True

print("\n" + "=" * 60)
print("ALL NEW RULE ADJUSTMENT TESTS PASSED SUCCESSFULLY!")
print("=" * 60)

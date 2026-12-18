import sys
sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv()
from database import SessionLocal, ListingORM
from extractor import extract_fields_regex
from rules import run_compliance_check

db = SessionLocal()
names_to_fix = [
    "Bisleri Mineral Water 500ml (Pack of 24)",
    "Bertolli Extra Virgin Olive Oil 500ml"
]

for name in names_to_fix:
    record = db.query(ListingORM).filter(ListingORM.product_name == name).first()
    if not record:
        print(f"NOT FOUND: {name}")
        continue

    # Use regex only (no Gemini) since key is invalid
    fields = extract_fields_regex(
        ocr_text=record.raw_ocr_text or "",
        listing_text=record.listing_text or "",
    )
    print(f"\n{name}")
    print(f"  Address: {fields.manufacturer_address}")
    print(f"  MRP: {fields.mrp} | Qty: {fields.net_quantity} {fields.net_quantity_unit}")

    combined_text = f"{record.listing_text or ''}\n{record.raw_ocr_text or ''}"
    compliance = run_compliance_check(fields, combined_text)
    print(f"  Result: {compliance.overall_status}")
    for r in compliance.rule_results:
        if not r.passed:
            print(f"    FAIL [{r.rule_id}]: {r.reason}")

    record.extracted_fields_json = fields.model_dump_json()
    record.compliance_results_json = compliance.model_dump_json()
    record.overall_status = compliance.overall_status
    db.commit()
    print(f"  Updated in DB.")

db.close()
print("\nDone.")

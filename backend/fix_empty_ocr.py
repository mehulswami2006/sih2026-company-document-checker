import sys
sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv()
from database import SessionLocal, ListingORM
from extractor import extract_fields_regex
from rules import run_compliance_check
from ocr import extract_text_from_image

db = SessionLocal()

# Find all listings where OCR returned empty but image exists
listings = db.query(ListingORM).filter(
    ListingORM.raw_ocr_text == "",
    ListingORM.image_path != None
).all()

print(f"Found {len(listings)} listings with empty OCR")

for record in listings:
    print(f"\nFixing: {record.product_name}")
    
    # Re-run OCR
    ocr_text = extract_text_from_image(record.image_path)
    print(f"  OCR now: {len(ocr_text)} chars")
    if ocr_text:
        print(f"  Preview: {ocr_text[:100]}")
    
    # Re-extract and re-check
    fields = extract_fields_regex(ocr_text, record.listing_text or "")
    combined = f"{record.listing_text or ''}\n{ocr_text}"
    compliance = run_compliance_check(fields, combined)
    
    print(f"  Result: {compliance.overall_status}")
    for r in compliance.rule_results:
        if not r.passed:
            print(f"    FAIL [{r.rule_id}]: {r.reason}")
    
    # Update DB
    record.raw_ocr_text = ocr_text
    record.extracted_fields_json = fields.model_dump_json()
    record.compliance_results_json = compliance.model_dump_json()
    record.overall_status = compliance.overall_status
    db.commit()
    print(f"  Updated -> {compliance.overall_status}")

db.close()
print("\nDone.")

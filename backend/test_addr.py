import sys; sys.path.insert(0, '.')
from extractor import extract_fields_regex

tests = [
    ("Bisleri", "", "Description: MRP: Rs. 20 per bottle, inclusive of all taxes. Net Content per bottle: 500 ml. Pack of 24 N. Unit Price Rs. 4.00 per 100ml. Manufactured by Bisleri International Pvt. Ltd., Vile Parle (E), Mumbai - 400 099."),
    ("Bertolli", "", "Description: MRP Rs. 750 inclusive of all taxes. Net Content: 500ml. Unit Price: Rs. 150 per 100ml. Imported by: Hindustan Unilever Limited, Unilever House, Andheri (E), Mumbai - 400 099."),
]
for name, ocr, listing in tests:
    r = extract_fields_regex(ocr, listing)
    print(f"{name}: name='{r.manufacturer_name}' addr='{r.manufacturer_address}'")

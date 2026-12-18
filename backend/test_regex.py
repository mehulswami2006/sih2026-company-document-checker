import sys; sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv()
from extractor import extract_fields_regex

# Test with actual sample listing text format
tests = [
    ("Nature's Harvest Atta", "",
     "Title: Nature's Harvest Whole Wheat Atta 5kg\nDescription: MRP Rs. 260 inclusive of all taxes. Net Qty: 5 kg. Unit Price: Rs. 5.20 per 100g. Manufactured by Agri Foods Pvt. Ltd., Plot 14, Industrial Area, Sector 5, Ludhiana, Punjab - 141 003."),
    ("Britannia Cookies", "",
     "Title: Britannia Good Day Cashew Cookies 600g\nDescription: MRP Rs. 80 (Incl. all taxes). Net Wt. 600g. Manufactured by Britannia Industries Ltd., 5/1A Hungerford Street, Kolkata - 700 017. Unit Price: Rs. 13.33 per 100g"),
    ("Bertolli Olive Oil", "",
     "Title: Bertolli Extra Virgin Olive Oil 500ml\nDescription: MRP Rs. 599 (Inclusive of all taxes). Net Volume: 500 ml. Imported by: Saffola Foods Pvt. Ltd., 252 Veer Savarkar Marg, Mumbai - 400 025. Unit Price: Rs. 119.80 per 100ml"),
]

for name, ocr, listing in tests:
    r = extract_fields_regex(ocr, listing)
    print(f"\n=== {name} ===")
    print(f"  MRP: {r.mrp} | mrp_raw: {r.mrp_text_raw}")
    print(f"  Qty: {r.net_quantity} {r.net_quantity_unit}")
    print(f"  Name: {r.manufacturer_name}")
    print(f"  Addr: {r.manufacturer_address}")
    print(f"  Unit $: {r.unit_price}")

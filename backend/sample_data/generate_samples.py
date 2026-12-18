"""
Generates ~15 synthetic product listing images and a listings.json file
for demonstrating the Legal Metrology Compliance Checker pipeline.

Images are realistic product label mockups created using Pillow.
Mix of compliant and non-compliant listings.

Run once before starting the backend:
    python sample_data/generate_samples.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from textwrap import wrap

# Ensure we can import from backend root
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("ERROR: Pillow not installed. Run: pip install Pillow")
    sys.exit(1)

OUTPUT_DIR = Path(__file__).parent / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LISTINGS_FILE = Path(__file__).parent / "listings.json"

# Label image generation

def _get_font(size: int):
    """Try to get a system font, fall back to default."""
    candidates = [
        "arial.ttf", "Arial.ttf",
        "DejaVuSans.ttf", "LiberationSans-Regular.ttf",
        "FreeSans.ttf",
    ]
    font_dirs = [
        "C:/Windows/Fonts/",
        "/usr/share/fonts/truetype/",
        "/usr/share/fonts/truetype/dejavu/",
        "/usr/share/fonts/truetype/liberation/",
    ]
    for d in font_dirs:
        for f in candidates:
            try:
                return ImageFont.truetype(os.path.join(d, f), size)
            except Exception:
                pass
    return ImageFont.load_default()


def generate_label_image(
    product_name: str,
    label_lines: list[str],
    filename: str,
    bg_color: tuple = (245, 245, 240),
    header_color: tuple = (30, 58, 95),
    accent_color: tuple = (220, 38, 38),
    width: int = 420,
    height: int = 560,
) -> str:
    """Create a product label image with Pillow."""
    img = Image.new("RGB", (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Border
    draw.rectangle([4, 4, width - 5, height - 5], outline=header_color, width=3)
    draw.rectangle([8, 8, width - 9, height - 9], outline=header_color, width=1)

    # Header band
    draw.rectangle([0, 0, width, 70], fill=header_color)

    # Product name in header
    font_title = _get_font(16)
    font_body = _get_font(12)
    font_small = _get_font(10)
    font_label = _get_font(11)

    # Wrap and draw product name
    name_lines = wrap(product_name, 32)
    y = 12
    for line in name_lines[:2]:
        draw.text((width // 2, y), line, fill=(255, 255, 255), font=font_title, anchor="mm")
        y += 22

    # "PRODUCT LABEL" sub-header
    draw.text((width // 2, 56), "PRODUCT LABEL", fill=(180, 200, 220), font=font_small, anchor="mm")

    # Red accent line
    draw.rectangle([0, 70, width, 74], fill=accent_color)

    # Body content
    y = 90
    for line in label_lines:
        if line.startswith("**"):  # Bold section header
            text = line.strip("*")
            wrapped = wrap(text, 45)
            for wl in wrapped:
                draw.text((20, y), wl, fill=(30, 58, 95), font=font_label)
                y += 18
            draw.line([(20, y), (width - 20, y)], fill=(200, 200, 200), width=1)
            y += 6
        elif line.startswith("  "):  # Indented
            wrapped = wrap(line.strip(), 50)
            for wl in wrapped:
                draw.text((30, y), wl, fill=(80, 80, 80), font=font_small)
                y += 15
        else:
            wrapped = wrap(line, 50)
            for wl in wrapped:
                draw.text((20, y), wl, fill=(40, 40, 40), font=font_body)
                y += 17
        y += 2

        if y > height - 40:
            break

    # Footer
    draw.rectangle([0, height - 35, width, height], fill=header_color)
    draw.text(
        (width // 2, height - 18),
        "For queries: consumer@brand.in | 1800-xxx-xxxx",
        fill=(180, 200, 220),
        font=font_small,
        anchor="mm",
    )

    save_path = OUTPUT_DIR / filename
    img.save(save_path, "PNG", dpi=(150, 150))
    return filename


# Sample product definitions
# Each entry: product_name, image_label_lines, listing_metadata, is_compliant
# Label lines are what the OCR would "see" on the image.

SAMPLES = [
    # 1. COMPLIANT — Atta (Wheat Flour)
    {
        "product_name": "Nature's Harvest Whole Wheat Atta 5kg",
        "is_compliant": True,
        "label_lines": [
            "**Nature's Harvest Whole Wheat Atta",
            "Net Qty: 5 kg",
            "MRP: Rs. 260.00 (Inclusive of all taxes)",
            "Unit Price: Rs. 5.20 per 100g",
            "**Manufactured by:",
            "  Agri Foods Pvt. Ltd.",
            "  Plot 14, Industrial Area, Sector 5,",
            "  Ludhiana, Punjab - 141 003",
            "Mfg. Date: 10/2025",
            "Best Before: 6 months from Mfg.",
            "FSSAI Lic. No.: 10019999000000",
            "Customer Care: 1800-222-1234",
        ],
        "title": "Nature's Harvest Whole Wheat Atta 5kg | High Fibre | Stone Ground",
        "description": (
            "MRP Rs. 260 inclusive of all taxes. Net Qty: 5 kg. "
            "Unit Price: Rs. 5.20 per 100g. "
            "Manufactured by Agri Foods Pvt. Ltd., Plot 14, Industrial Area, Sector 5, "
            "Ludhiana, Punjab - 141 003."
        ),
        "bullet_points": [
            "Net Quantity: 5 kg",
            "MRP: Rs. 260 (Inclusive of all taxes)",
            "100% stone-ground whole wheat",
            "Manufacturer: Agri Foods Pvt. Ltd., Ludhiana",
            "Unit Price: Rs. 5.20 per 100g",
        ],
    },

    # 2. COMPLIANT — Olive Oil
    {
        "product_name": "Bertolli Extra Virgin Olive Oil 500ml",
        "is_compliant": True,
        "label_lines": [
            "**BERTOLLI Extra Virgin Olive Oil",
            "Net Content: 500 ml",
            "MRP Rs. 750.00 Incl. of all taxes",
            "Unit Price: Rs. 150.00 per 100ml",
            "**Imported by:",
            "  Hindustan Unilever Limited",
            "  Unilever House, B.D. Sawant Marg,",
            "  Chakala, Andheri (E), Mumbai - 400 099",
            "Country of Origin: Italy",
            "Best Before: 24 months from Mfg.",
            "FSSAI Importer Lic.: 13325004001765",
        ],
        "title": "Bertolli Extra Virgin Olive Oil 500ml | Cold Pressed | Imported from Italy",
        "description": (
            "MRP Rs. 750 inclusive of all taxes. Net Content: 500ml. "
            "Unit Price: Rs. 150 per 100ml. "
            "Imported by: Hindustan Unilever Limited, Unilever House, Andheri (E), Mumbai - 400 099."
        ),
        "bullet_points": [
            "Net Content: 500 ml",
            "MRP: Rs. 750 (Inclusive of all taxes)",
            "Cold pressed, extra virgin grade",
            "Importer: Hindustan Unilever Limited, Mumbai",
            "Unit Price: Rs. 150 per 100ml",
        ],
    },

    # 3. COMPLIANT — Biscuits
    {
        "product_name": "Britannia Good Day Cashew Cookies 600g",
        "is_compliant": True,
        "label_lines": [
            "**BRITANNIA Good Day Cashew Cookies",
            "Net Wt.: 600 g",
            "MRP: Rs. 80.00 (Inclusive of all taxes)",
            "Unit Price: Rs. 13.33 per 100g",
            "**Manufactured by:",
            "  Britannia Industries Limited",
            "  5/1A, Hungerford Street,",
            "  Kolkata - 700 017, West Bengal",
            "Mfg. Date: Sep 2025",
            "Best Before: 6 months from Mfg.",
            "Lot No.: B250914",
            "FSSAI Lic. No.: 10016011002283",
        ],
        "title": "Britannia Good Day Cashew Cookies 600g",
        "description": (
            "MRP Rs. 80 inclusive of all taxes. Net Wt: 600g. "
            "Unit Price: Rs. 13.33 per 100g. "
            "Manufactured by Britannia Industries Limited, 5/1A Hungerford Street, Kolkata - 700 017."
        ),
        "bullet_points": [
            "Net Weight: 600g",
            "MRP: Rs. 80 (Inclusive of all taxes)",
            "Real cashew pieces baked in",
            "Manufacturer: Britannia Industries Limited, Kolkata",
            "Unit Price: Rs. 13.33 per 100g",
        ],
    },

    # 4. COMPLIANT — Shampoo
    {
        "product_name": "Dove Intense Repair Shampoo 340ml",
        "is_compliant": True,
        "label_lines": [
            "**DOVE Intense Repair Shampoo",
            "Net Content: 340 ml",
            "MRP: Rs. 295 (Inclusive of all taxes)",
            "Unit Price: Rs. 86.76 per 100ml",
            "**Manufactured by:",
            "  Hindustan Unilever Limited",
            "  Silvassa, D&NH - 396 230",
            "  Marketed by: HUL, Mumbai",
            "Country of Manufacture: India",
            "FSSAI: Not Applicable (Cosmetic)",
        ],
        "title": "Dove Intense Repair Shampoo 340ml | Damage Repair | With Keratin Actives",
        "description": (
            "MRP Rs. 295 inclusive of all taxes. Net Content: 340ml. "
            "Unit Price Rs. 86.76 per 100ml. "
            "Manufactured by Hindustan Unilever Limited, Silvassa, D&NH."
        ),
        "bullet_points": [
            "Net Content: 340 ml",
            "MRP: Rs. 295 (Inclusive of all taxes)",
            "Keratin actives for intense repair",
            "Manufacturer: HUL, Silvassa, D&NH - 396 230",
            "Unit Price: Rs. 86.76 per 100ml",
        ],
    },

    # 5. COMPLIANT — Mineral Water (count/N)
    {
        "product_name": "Bisleri Mineral Water 500ml (Pack of 24)",
        "is_compliant": True,
        "label_lines": [
            "**BISLERI Mineral Water",
            "Pack of: 24 N",
            "Net Content per Bottle: 500 ml",
            "MRP per Bottle: Rs. 20.00 Inclusive of all taxes",
            "Unit Price: Rs. 4.00 per 100ml",
            "**Manufactured by:",
            "  Bisleri International Pvt. Ltd.",
            "  Airport Road, Vile Parle (E),",
            "  Mumbai - 400 099, Maharashtra",
            "BIS Licence No.: IS 14543",
        ],
        "title": "Bisleri Mineral Water 500ml - Pack of 24 | Bisleri",
        "description": (
            "MRP: Rs. 20 per bottle, inclusive of all taxes. Net Content per bottle: 500 ml. "
            "Pack of 24 N. Unit Price Rs. 4.00 per 100ml. "
            "Manufactured by Bisleri International Pvt. Ltd., Vile Parle (E), Mumbai - 400 099."
        ),
        "bullet_points": [
            "Pack of 24 N",
            "Net Content per bottle: 500 ml",
            "MRP per bottle: Rs. 20 (Inclusive of all taxes)",
            "Manufacturer: Bisleri International Pvt. Ltd., Mumbai",
            "Unit Price: Rs. 4.00 per 100ml",
        ],
    },

    # 6. NON-COMPLIANT — Missing MRP entirely
    {
        "product_name": "GreenFarm Organic Turmeric Powder 200g",
        "is_compliant": False,
        "label_lines": [
            "**GreenFarm Organic Turmeric Powder",
            "Net Qty: 200 g",
            "Unit Price: Rs. 4.50 per 100g",
            "**Manufactured by:",
            "  GreenFarm Organics",
            "  Village Rampur, Dist. Satna,",
            "  Madhya Pradesh - 485 001",
            "FSSAI: 13316026000015",
            "Organic Cert: NPOP-MP-01-2024",
        ],
        "title": "GreenFarm Organic Turmeric Powder 200g | NPOP Certified",
        "description": (
            "Net Qty: 200g. Unit Price Rs. 4.50 per 100g. "
            "Manufactured by GreenFarm Organics, Village Rampur, Satna, MP - 485 001. "
            "Price: Contact seller."
        ),
        "bullet_points": [
            "Net Quantity: 200g",
            "NPOP Organic Certified",
            "No artificial colours or preservatives",
            "Manufacturer: GreenFarm Organics, Satna, MP",
        ],
    },

    # 7. NON-COMPLIANT — MRP present but no tax inclusivity language
    {
        "product_name": "ZestUp Energy Drink 250ml",
        "is_compliant": False,
        "label_lines": [
            "**ZestUp Energy Drink",
            "Net Content: 250 ml",
            "MRP: Rs. 99.00",
            "Unit Price: Rs. 39.60 per 100ml",
            "**Manufactured by:",
            "  ZestUp Beverages Ltd.",
            "  Plot B-7, Sector 57, Gurugram",
            "  Haryana - 122 002",
            "Best Before: 12 months from Mfg.",
        ],
        "title": "ZestUp Energy Drink 250ml | Caffeine + Vitamins | Tropical Flavour",
        "description": (
            "MRP Rs. 99. Net Content: 250ml. "
            "Unit Price Rs. 39.60 per 100ml. "
            "Manufactured by ZestUp Beverages Ltd., Gurugram, Haryana."
        ),
        "bullet_points": [
            "Net Content: 250 ml",
            "MRP: Rs. 99",
            "Contains caffeine: 32mg per 100ml",
            "Manufacturer: ZestUp Beverages Ltd., Gurugram",
            "Unit Price: Rs. 39.60 per 100ml",
        ],
    },

    # 8. NON-COMPLIANT — Missing manufacturer name and address
    {
        "product_name": "CrispBite Potato Chips Masala 100g",
        "is_compliant": False,
        "label_lines": [
            "**CrispBite Potato Chips Masala Flavour",
            "Net Wt.: 100 g",
            "MRP: Rs. 30.00 (Inclusive of all taxes)",
            "Unit Price: Rs. 30.00 per 100g",
            "Best Before: 3 months from Mfg.",
            "Lot: CP250910",
            "For feedback: feedback@crispbite.com",
        ],
        "title": "CrispBite Masala Potato Chips 100g | Extra Crispy | No Preservatives",
        "description": (
            "MRP Rs. 30 inclusive of all taxes. Net Wt: 100g. "
            "Unit Price Rs. 30 per 100g. "
            "Best before 3 months from manufacture."
        ),
        "bullet_points": [
            "Net Weight: 100g",
            "MRP: Rs. 30 (Inclusive of all taxes)",
            "Masala flavoured, extra crispy",
            "Unit Price: Rs. 30.00 per 100g",
        ],
    },

    # 9. NON-COMPLIANT — Invalid/missing net quantity unit
    {
        "product_name": "PureBlend Cold Pressed Coconut Oil 500 units",
        "is_compliant": False,
        "label_lines": [
            "**PureBlend Cold Pressed Coconut Oil",
            "Net Qty: 500 units",
            "MRP: Rs. 380 (Inclusive of all taxes)",
            "**Manufactured by:",
            "  Kerala Naturals Pvt. Ltd.",
            "  Thrissur, Kerala - 680 001",
            "Expiry: 18 months from Mfg.",
        ],
        "title": "PureBlend Cold Pressed Coconut Oil 500 units | Kerala Origin",
        "description": (
            "Net Qty: 500 units. MRP: Rs. 380 inclusive of all taxes. "
            "No unit price declared. "
            "Manufactured by Kerala Naturals Pvt. Ltd., Thrissur, Kerala."
        ),
        "bullet_points": [
            "Net Quantity: 500 units (non-standard)",
            "MRP: Rs. 380 (Inclusive of all taxes)",
            "Cold pressed, no chemicals",
            "Manufacturer: Kerala Naturals Pvt. Ltd., Thrissur, Kerala",
        ],
    },

    # 10. NON-COMPLIANT — Missing unit price (net qty present)
    {
        "product_name": "DailyNeed Basmati Rice Premium 1kg",
        "is_compliant": False,
        "label_lines": [
            "**DailyNeed Premium Basmati Rice",
            "Net Wt.: 1 kg",
            "MRP: Rs. 120.00 (Inclusive of all taxes)",
            "**Packed by:",
            "  Amrit Foodgrains Pvt. Ltd.",
            "  A-45, Food Park, Karnal,",
            "  Haryana - 132 001",
            "Mfg.: Oct 2025  Best Before: 18 months",
            "FSSAI: 10013022001567",
        ],
        "title": "DailyNeed Basmati Rice Premium 1kg | Long Grain | Aged",
        "description": (
            "MRP Rs. 120 inclusive of all taxes. Net Wt: 1 kg. "
            "Packed by Amrit Foodgrains Pvt. Ltd., A-45 Food Park, Karnal, Haryana - 132 001. "
            "No unit price mentioned."
        ),
        "bullet_points": [
            "Net Weight: 1 kg",
            "MRP: Rs. 120 (Inclusive of all taxes)",
            "Long grain, 2-year aged basmati",
            "Packer: Amrit Foodgrains Pvt. Ltd., Karnal",
        ],
    },

    # 11. NON-COMPLIANT — Missing manufacturer address only
    {
        "product_name": "QuickBrew Green Tea 25 bags",
        "is_compliant": False,
        "label_lines": [
            "**QuickBrew Premium Green Tea",
            "Pack of: 25 N",
            "MRP: Rs. 150.00 (Inclusive of all taxes)",
            "Unit Price: Rs. 6.00 per bag",
            "**Manufactured by:",
            "  Himalayan Tea Co. Ltd.",
            "Best Before: 24 months from Mfg.",
            "FSSAI: 10016022001890",
        ],
        "title": "QuickBrew Green Tea Bags 25N | Himalayan Origin | Natural Antioxidants",
        "description": (
            "MRP Rs. 150 inclusive of all taxes. Pack of 25 N. "
            "Unit Price Rs. 6.00 per bag. "
            "Manufactured by Himalayan Tea Co. Ltd. No address provided."
        ),
        "bullet_points": [
            "Pack of 25 bags (25 N)",
            "MRP: Rs. 150 (Inclusive of all taxes)",
            "Unit Price: Rs. 6.00 per bag",
            "Manufacturer: Himalayan Tea Co. Ltd. (address not stated)",
        ],
    },

    # 12. NON-COMPLIANT — Multiple issues: no MRP, no unit price
    {
        "product_name": "FreshBake Multigrain Bread 400g",
        "is_compliant": False,
        "label_lines": [
            "**FreshBake Multigrain Bread",
            "Net Wt.: 400 g",
            "**Manufactured by:",
            "  FreshBake Bakeries Ltd.",
            "  Plot 22, Phase II, Noida",
            "  Uttar Pradesh - 201 301",
            "Mfg.: Daily Fresh",
            "Consume within 5 days of purchase.",
        ],
        "title": "FreshBake Multigrain Bread 400g | 7 Grains | No Maida",
        "description": (
            "Net Wt: 400g. No MRP declared on label. "
            "Manufactured by FreshBake Bakeries Ltd., Plot 22, Phase II, Noida, UP - 201 301. "
            "No unit price declared."
        ),
        "bullet_points": [
            "Net Weight: 400g",
            "7-grain blend including oats, ragi, jowar",
            "Manufacturer: FreshBake Bakeries Ltd., Noida, UP",
            "No MRP, no unit price declared",
        ],
    },

    # 13. COMPLIANT — Detergent powder
    {
        "product_name": "Surf Excel Easy Wash Detergent 1kg",
        "is_compliant": True,
        "label_lines": [
            "**SURF EXCEL Easy Wash Detergent Powder",
            "Net Qty: 1 kg",
            "MRP: Rs. 145 (Inclusive of all taxes)",
            "Unit Price: Rs. 14.50 per 100g",
            "**Manufactured by:",
            "  Hindustan Unilever Limited",
            "  76, Leighton Road, Kolkata",
            "  West Bengal - 700 017",
            "Customer Care: 1800-22-9999",
            "www.surfexcel.in",
        ],
        "title": "Surf Excel Easy Wash Detergent Powder 1kg | Superior Stain Removal",
        "description": (
            "MRP Rs. 145 inclusive of all taxes. Net Qty: 1 kg. "
            "Unit Price Rs. 14.50 per 100g. "
            "Manufactured by Hindustan Unilever Limited, 76 Leighton Road, Kolkata, WB - 700 017."
        ),
        "bullet_points": [
            "Net Quantity: 1 kg",
            "MRP: Rs. 145 (Inclusive of all taxes)",
            "Easy-wash formula for hand and machine wash",
            "Manufacturer: Hindustan Unilever Limited, Kolkata",
            "Unit Price: Rs. 14.50 per 100g",
        ],
    },

    # 14. NON-COMPLIANT — All fields missing (worst case)
    {
        "product_name": "Mystery Spice Blend 50g",
        "is_compliant": False,
        "label_lines": [
            "**Mystery Spice Blend",
            "A premium blend of exotic spices",
            "Handcrafted in small batches",
            "Use for marinades, curries, and rubs",
            "Store in a cool, dry place",
            "Keep away from direct sunlight",
        ],
        "title": "Mystery Spice Blend | Premium Exotic Spices | Artisanal",
        "description": (
            "A mysterious blend of exotic spices. No MRP, no net quantity, "
            "no manufacturer details, no unit price provided."
        ),
        "bullet_points": [
            "Premium artisanal spice blend",
            "Small batch crafted",
            "No regulatory information on label",
        ],
    },

    # 15. COMPLIANT — Face cream (cosmetic, N/A unit price)
    {
        "product_name": "Lakme 9to5 Naturale Day Cream SPF30 50g",
        "is_compliant": True,
        "label_lines": [
            "**Lakme 9to5 Naturale Day Cream SPF30",
            "Net Wt.: 50 g",
            "MRP: Rs. 235.00 (Inclusive of all taxes)",
            "Unit Price: Rs. 470.00 per 100g",
            "**Manufactured by:",
            "  Hindustan Unilever Limited",
            "  Opp. Anand Nagar, Silvassa",
            "  Dadra & Nagar Haveli - 396 230",
            "Batch No.: LC250901",
            "Mfg.: Sep 2025  Best Before: 30 months",
            "CDSCO Cosmetic: Imported Cosmetic / Domestic",
        ],
        "title": "Lakme 9to5 Naturale Day Cream SPF30 50g | Natural Extracts | Sun Protection",
        "description": (
            "MRP Rs. 235 inclusive of all taxes. Net Wt: 50g. "
            "Unit Price Rs. 470 per 100g. "
            "Manufactured by Hindustan Unilever Limited, Opp. Anand Nagar, Silvassa, "
            "Dadra & Nagar Haveli - 396 230."
        ),
        "bullet_points": [
            "Net Weight: 50g",
            "MRP: Rs. 235 (Inclusive of all taxes)",
            "SPF 30 sun protection",
            "Manufacturer: HUL, Silvassa, Dadra & Nagar Haveli",
            "Unit Price: Rs. 470 per 100g",
        ],
    },
]


# Main generation logic

def generate_all():
    """Generate all sample images and the listings.json file."""
    listings = []

    for i, sample in enumerate(SAMPLES, 1):
        image_filename = f"product_{i:02d}.png"
        print(f"[{i}/{len(SAMPLES)}] Generating: {sample['product_name']}")

        # Choose colors: blue/green for compliant, red/orange for non-compliant
        if sample["is_compliant"]:
            header_color = (30, 58, 95)
            accent_color = (22, 163, 74)
        else:
            header_color = (153, 27, 27)
            accent_color = (234, 88, 12)

        generate_label_image(
            product_name=sample["product_name"],
            label_lines=sample["label_lines"],
            filename=image_filename,
            header_color=header_color,
            accent_color=accent_color,
        )

        listings.append({
            "product_name": sample["product_name"],
            "image_filename": image_filename,
            "is_compliant_expected": sample["is_compliant"],
            "title": sample.get("title", sample["product_name"]),
            "description": sample.get("description", ""),
            "bullet_points": sample.get("bullet_points", []),
        })

    with open(LISTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(listings, f, indent=2, ensure_ascii=False)

    print(f"\nDone! Generated {len(SAMPLES)} product images in: {OUTPUT_DIR}")
    print(f"Listings JSON written to: {LISTINGS_FILE}")
    compliant_count = sum(1 for s in SAMPLES if s["is_compliant"])
    print(f"Compliant: {compliant_count} | Non-compliant: {len(SAMPLES) - compliant_count}")


if __name__ == "__main__":
    generate_all()

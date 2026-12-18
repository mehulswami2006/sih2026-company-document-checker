"""
Semantic categorization and similarity clustering for Legal Metrology product audits.
Groups multiple products into coherent clusters (e.g., Biscuits, Flours, Beverages, Personal Care).
"""
from __future__ import annotations
import re
from collections import defaultdict
from typing import List, Dict, Any, Tuple, Optional


# Taxonomy dictionary mapping category names to keywords and regex patterns
CATEGORY_TAXONOMY: Dict[str, Dict[str, Any]] = {
    "Biscuits & Bakery": {
        "icon": "🍪",
        "keywords": [
            "biscuit", "cookie", "cookies", "cracker", "toast", "rusk", "bread",
            "cake", "muffin", "wafer", "bakery", "butter cookie", "bourbon",
            "digestive", "marie", "cream biscuit", "chocochip", "good day",
            "treat", "hide & seek", "parle-g", "oreo", "unibic"
        ],
    },
    "Flours, Grains & Staples": {
        "icon": "🌾",
        "keywords": [
            "atta", "flour", "wheat", "rice", "basmati", "maida", "sooji", "rava",
            "besan", "dalia", "poha", "grain", "oats", "millet", "jowar", "bajra",
            "ragi", "quinoa", "whole wheat", "chakki"
        ],
    },
    "Snacks & Namkeen": {
        "icon": "🍿",
        "keywords": [
            "chips", "snack", "snacks", "namkeen", "bhujia", "sev", "mixture",
            "nachos", "popcorn", "crisps", "kurkure", "lays", "doritos", "bingo",
            "peanut", "cashew", "almond", "munch", "cracker snack"
        ],
    },
    "Edible Oils & Ghee": {
        "icon": "🫒",
        "keywords": [
            "oil", "edible oil", "mustard oil", "sunflower oil", "olive oil",
            "groundnut oil", "soybean oil", "rice bran", "ghee", "cow ghee",
            "desi ghee", "butter", "cooking oil", "refined oil", "kachi ghani",
            "fortune", "saffola", "dhara"
        ],
    },
    "Beverages & Drinks": {
        "icon": "🥤",
        "keywords": [
            "juice", "drink", "beverage", "tea", "coffee", "chai", "green tea",
            "soda", "cola", "water", "mineral water", "energy drink", "squash",
            "syrup", "health drink", "horlicks", "bournvita", "boost", "nescafe",
            "tata tea", "red label", "frooti", "real juice"
        ],
    },
    "Spices, Condiments & Sauces": {
        "icon": "🧂",
        "keywords": [
            "masala", "spice", "spices", "chilli powder", "turmeric", "haldi",
            "coriander", "dhaniya", "cumin", "jeera", "garam masala", "salt",
            "sugar", "sauce", "ketchup", "mayonnaise", "vinegar", "pickle",
            "achar", "pasta sauce", "maggi masala", "catch", "mdh", "everest"
        ],
    },
    "Dairy & Breakfast": {
        "icon": "🥛",
        "keywords": [
            "milk", "curd", "dahi", "paneer", "cheese", "yogurt", "lassi",
            "buttermilk", "chhas", "condensed milk", "cereal", "corn flakes",
            "muesli", "amul", "mother dairy", "britannia cheese"
        ],
    },
    "Noodles, Pasta & Instant Food": {
        "icon": "🍜",
        "keywords": [
            "noodle", "noodles", "pasta", "macaroni", "instant mix", "ready to eat",
            "soup", "maggi", "yippee", "knorr", "hakka noodles", "ramen",
            "vermicelli", "semiya"
        ],
    },
    "Personal Care & Hygiene": {
        "icon": "🧴",
        "keywords": [
            "soap", "shampoo", "conditioner", "toothpaste", "toothbrush",
            "face wash", "cream", "lotion", "moisturizer", "sunscreen",
            "body wash", "handwash", "sanitizer", "hair oil", "deodorant",
            "perfume", "serum", "dettol", "lifebuoy", "dove", "colgate",
            "pepsodent", "nivea", "himalaya"
        ],
    },
    "Household & Cleaning": {
        "icon": "🧼",
        "keywords": [
            "detergent", "dishwash", "cleaner", "floor cleaner", "toilet cleaner",
            "fabric conditioner", "bleach", "scrub", "surf excel", "ariel",
            "tide", "vim", "pril", "harpic", "lizol", "colin"
        ],
    },
    "Chocolates & Confectionery": {
        "icon": "🍫",
        "keywords": [
            "chocolate", "candy", "toffee", "gum", "lollipop", "sweet", "mithai",
            "cadbury", "dairy milk", "kitkat", "snickers", "amul dark", "gems",
            "mint", "mentos", "eclairs"
        ],
    },
}


def _tokenize(text: str) -> set[str]:
    """Tokenize text into lowercase alphanumeric words of length >= 3."""
    if not text:
        return set()
    return set(re.findall(r"[a-z0-9]{3,}", text.lower()))


def detect_product_category(
    product_name: str,
    ocr_text: str = "",
    brand: str = "",
) -> Tuple[str, str, float]:
    """
    Classify a product into a standard category based on title, OCR text, and brand.
    Returns: (category_name, category_icon, confidence_score)
    """
    combined = f"{product_name} {brand} {ocr_text[:500]}".lower()
    best_cat = "General Packaged Goods"
    best_icon = "📦"
    best_score = 0.0

    for cat, data in CATEGORY_TAXONOMY.items():
        score = 0
        for kw in data["keywords"]:
            if " " in kw:
                if kw in combined:
                    score += 3
            else:
                if re.search(r"\b" + re.escape(kw) + r"\b", combined):
                    score += 2
                elif kw in combined:
                    score += 1

        # Weight matches that appear in product title higher
        for kw in data["keywords"]:
            if kw in product_name.lower():
                score += 3

        if score > best_score:
            best_score = score
            best_cat = cat
            best_icon = data["icon"]

    # Normalize confidence score
    confidence = min(0.98, max(0.50, round(0.40 + (best_score * 0.1), 2))) if best_score > 0 else 0.40
    return best_cat, best_icon, confidence


def compute_similarity(
    prod_a: Dict[str, Any],
    prod_b: Dict[str, Any],
) -> float:
    """
    Compute pairwise similarity (0.0 to 1.0) between two products based on
    category match, brand match, and title token overlap.
    """
    cat_a = prod_a.get("category") or ""
    cat_b = prod_b.get("category") or ""
    brand_a = (prod_a.get("brand") or "").lower().strip()
    brand_b = (prod_b.get("brand") or "").lower().strip()
    
    score = 0.0
    
    # 1. Category match (weight: 0.45)
    if cat_a and cat_b and cat_a == cat_b:
        score += 0.45
    
    # 2. Brand match (weight: 0.35)
    if brand_a and brand_b and (brand_a in brand_b or brand_b in brand_a):
        score += 0.35
    elif brand_a and brand_b and brand_a == brand_b:
        score += 0.35

    # 3. Title token Jaccard similarity (weight: 0.20)
    tok_a = _tokenize(prod_a.get("product_name") or "")
    tok_b = _tokenize(prod_b.get("product_name") or "")
    if tok_a and tok_b:
        jaccard = len(tok_a & tok_b) / len(tok_a | tok_b)
        score += jaccard * 0.20

    return min(1.0, round(score, 3))


def cluster_products(
    products: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Cluster a list of product dictionaries into semantic similarity groups.
    Each product dict is expected to contain:
      id, product_name, category, brand, overall_status, overall_score, etc.
    
    Returns a list of cluster dictionaries.
    """
    if not products:
        return []

    # First ensure each product has a detected category
    enriched = []
    for p in products:
        item = dict(p)
        cat = item.get("category")
        icon = "📦"
        if not cat or cat == "General Packaged Goods":
            cat, icon, _ = detect_product_category(
                product_name=item.get("product_name") or "",
                ocr_text=item.get("raw_ocr_text") or "",
                brand=item.get("brand") or "",
            )
            item["category"] = cat
        else:
            icon = CATEGORY_TAXONOMY.get(cat, {}).get("icon", "📦")
        item["category_icon"] = icon
        enriched.append(item)

    # Group by category primary key
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for item in enriched:
        cat_key = item.get("category") or "General Packaged Goods"
        grouped[cat_key].append(item)

    clusters: List[Dict[str, Any]] = []

    for cat_name, items in grouped.items():
        icon = CATEGORY_TAXONOMY.get(cat_name, {}).get("icon", "📦")
        total = len(items)
        compliant = sum(1 for x in items if (x.get("overall_status") or "").upper() == "COMPLIANT")
        non_compliant = total - compliant
        scores = [x.get("overall_score") for x in items if isinstance(x.get("overall_score"), (int, float))]
        avg_score = round(sum(scores) / len(scores)) if scores else (100 if compliant == total else 50)

        # Sort items inside cluster: non-compliant first, then by name
        sorted_items = sorted(
            items,
            key=lambda x: (0 if x.get("overall_status") == "NON_COMPLIANT" else 1, x.get("product_name") or ""),
        )

        slug = re.sub(r"[^a-z0-9]+", "-", cat_name.lower()).strip("-")
        clusters.append({
            "cluster_id": f"cluster-{slug}",
            "cluster_name": cat_name,
            "category": cat_name,
            "icon": icon,
            "total_products": total,
            "compliant_count": compliant,
            "non_compliant_count": non_compliant,
            "average_score": avg_score,
            "items": sorted_items,
        })

    # Sort clusters by total products descending, then by cluster name
    clusters.sort(key=lambda c: (-c["total_products"], c["cluster_name"]))
    return clusters

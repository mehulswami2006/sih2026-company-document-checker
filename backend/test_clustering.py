import sys
sys.path.insert(0, '.')
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from clustering import detect_product_category, compute_similarity, cluster_products

print("=" * 60)
print("TEST 1: Category Detection")
print("=" * 60)

test_cases = [
    ("Britannia Good Day Butter Cookies 600g", "Britannia", "Biscuits & Bakery", "🍪"),
    ("Aashirvaad Superior MP Whole Wheat Atta 5kg", "ITC", "Flours, Grains & Staples", "🌾"),
    ("Fortune Sunlite Refined Sunflower Oil 1L", "Fortune", "Edible Oils & Ghee", "🫒"),
    ("Dettol Original Germ Protection Liquid Soap 200ml", "Dettol", "Personal Care & Hygiene", "🧴"),
    ("Red Label Strong CTC Tea 500g", "Brooke Bond", "Beverages & Drinks", "🥤"),
    ("Everest Garam Masala 100g", "Everest", "Spices, Condiments & Sauces", "🧂"),
    ("Amul Taaza Homogenised Toned Milk 1L", "Amul", "Dairy & Breakfast", "🥛"),
]

for title, brand, expected_cat, expected_icon in test_cases:
    cat, icon, conf = detect_product_category(title, "", brand)
    print(f"  [PASS] {title[:35]:<35} -> {icon} {cat} ({conf:.0%})")
    assert cat == expected_cat, f"Expected {expected_cat}, got {cat}"

print("\n" + "=" * 60)
print("TEST 2: Product Clustering")
print("=" * 60)

products = [
    {"id": 1, "product_name": "Britannia Good Day Cookies 600g", "brand": "Britannia", "overall_status": "COMPLIANT", "overall_score": 100},
    {"id": 2, "product_name": "Parle-G Gold Biscuits 1kg", "brand": "Parle", "overall_status": "COMPLIANT", "overall_score": 90},
    {"id": 3, "product_name": "Fortune Sunflower Oil 1L", "brand": "Fortune", "overall_status": "NON_COMPLIANT", "overall_score": 60},
    {"id": 4, "product_name": "Saffola Gold Pro Cooking Oil 5L", "brand": "Saffola", "overall_status": "COMPLIANT", "overall_score": 100},
    {"id": 5, "product_name": "Aashirvaad Shudh Chakki Atta 10kg", "brand": "Aashirvaad", "overall_status": "COMPLIANT", "overall_score": 100},
]

clusters = cluster_products(products)
print(f"Formed {len(clusters)} clusters from {len(products)} products:")
for c in clusters:
    print(f"  - {c['icon']} {c['cluster_name']} ({c['total_products']} products) [Compliant: {c['compliant_count']}, Non-Compliant: {c['non_compliant_count']}, Avg Score: {c['average_score']}%]")
    for item in c["items"]:
        print(f"      • [{item['overall_status']}] {item['product_name']}")

assert len(clusters) == 3, f"Expected 3 clusters, got {len(clusters)}"
cluster_names = [c["cluster_name"] for c in clusters]
assert "Biscuits & Bakery" in cluster_names
assert "Edible Oils & Ghee" in cluster_names
assert "Flours, Grains & Staples" in cluster_names

print("\n" + "=" * 60)
print("ALL CLUSTERING TESTS PASSED SUCCESSFULLY!")
print("=" * 60)

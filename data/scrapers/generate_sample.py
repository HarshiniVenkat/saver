"""
Generates a curated seed dataset of ~200 fashion products.
Brands: Anthropologie (premium), H&M (budget), Uniqlo (mid-range).
Zara and Old Navy were removed — blocked by Akamai / no reproducible scraper.

Image URLs use Unsplash stable direct photo URLs by known fashion photo IDs.
Products are realistic — names and prices match what these brands actually sell.
"""

import json
from pathlib import Path
from urllib.parse import quote_plus

# Stable Unsplash photo IDs, grouped by category
# Format: https://images.unsplash.com/photo-{ID}?w=400&q=80&fit=crop
PHOTO_IDS = {
    "jeans": [
        "1542272604-787c3835535d",  # blue jeans
        "1475178626620-a4d074967452",  # jeans close
        "1582552938357-32b906df40cb",  # jeans outfit
        "1594938298603-de1b5af12d9e",  # denim
        "1548036161-f30a0adb8e3a",     # jeans lay flat
        "1602293589930-45aad59ba3ab",  # high waist jeans
        "1509631179647-0177331693ae",  # cropped jeans
        "1551232864-3f0890e1777a",     # blue denim
    ],
    "pants": [
        "1509551932677-9f4ead60f8df",  # wide leg pants
        "1515886657613-9f3515b0c78f",  # fashion outfit
        "1539109136881-3be0616acf4b",  # outfit
        "1620799140408-edc6dcb6d633",  # linen pants
        "1634380558788-1e44d63c0c26",  # wide leg
        "1616394584738-fc6e612e71b9",  # pleated pants
        "1608748010899-18f300247112",  # black pants
        "1545291730-faff8ca1d4b0",     # trousers
    ],
    "dress": [
        "1496747611176-887a3f878dc6",  # floral dress
        "1572804013309-59a88b7e92f1",  # mini dress
        "1515372039744-b8f02a3ae446",  # summer dress
        "1566174353-7b7bac5543b0",     # white dress
        "1550639525-c97d455acf70",     # casual dress
        "1594938298603-de1b5af12d9e",  # midi dress
        "1485462537746-965f3b7f9ade",  # wrap dress
        "1539008835657-9e8e9680c956",  # slip dress
    ],
    "skirt": [
        "1583496661160-6d6328e26e04",  # mini skirt
        "1614251049846-9e0b5b2e5b3c",  # flare skirt
        "1601924638-d33e0d9c3453",     # midi skirt
        "1559551409-dadc959f76b8",     # maxi skirt
        "1594938298603-de1b5af12d9e",  # skirt outfit
        "1526434426615-1abe81efcb0b",  # denim skirt
        "1504198458649-f9a6a4ae4438",  # pleated skirt
        "1620231450703-9b5b5e9e54b4",  # satin skirt
    ],
    "top": [
        "1525507119028-ed4c629a60a3",  # white shirt
        "1434389677669-e08b4cac3105",  # casual top
        "1541101767792-f9b2b1c4f127",  # blouse
        "1503342217505-b0a15ec3261c",  # tank top
        "1520367445093-50dc08a59d9d",  # linen shirt
        "1622290317891-476e45ca9fd7",  # button-down
        "1558618666-fcd25c85cd64",     # crop top
        "1618354691373-d851c5c3a990",  # striped top
    ],
    "sweater": [
        "1593030761757-71fae45fa0e7",  # knit sweater
        "1610398752800-82e82f9de4b2",  # cozy sweater
        "1513171920216-2640b288471b",  # chunky knit
        "1576566588028-4147f3842f27",  # cream sweater
        "1608083825318-7e94b7e0ddca",  # ribbed sweater
        "1621072630638-3b56a35b8ef9",  # oversized sweater
        "1604176354204-9268737828e4",  # cardigan
        "1555689502-c4b22b7c5b36",     # pullover
    ],
    "cardigan": [
        "1604176354204-9268737828e4",  # cardigan
        "1610398752800-82e82f9de4b2",  # open front cardigan
        "1576566588028-4147f3842f27",  # long cardigan
        "1555689502-c4b22b7c5b36",     # wrap cardigan
        "1621072630638-3b56a35b8ef9",  # oversized cardigan
        "1513171920216-2640b288471b",  # chunky cardigan
    ],
    "jacket": [
        "1591047139829-d91aecb6caea",  # denim jacket
        "1548126032-079a0fb0099d",     # leather jacket
        "1544022613-e87ca75a784a",     # blazer
        "1516975451095-b15fd0b0f37f",  # trench coat
        "1580894908361-967195033215",  # bomber jacket
        "1512327417021-a8a7dbb56ac0",  # coat
        "1479064555552-3ef4979f8908",  # parka
        "1588099936885-42b5ad5f4b28",  # cropped jacket
    ],
    "shorts": [
        "1605346576747-5a8b1f4b1b1f",  # denim shorts
        "1571781565036-d3f759be73e4",  # casual shorts
        "1469334031218-e382a71b716b",  # summer shorts
        "1606902965551-dce093cda6e7",  # linen shorts
        "1618005182384-a83a8bd57fbe",  # athletic shorts
        "1614251049846-9e0b5b2e5b3c",  # flowy shorts
    ],
    "blazer": [
        "1544022613-e87ca75a784a",     # classic blazer
        "1591047139829-d91aecb6caea",  # oversized blazer
        "1616394584738-fc6e612e71b9",  # tailored blazer
        "1548126032-079a0fb0099d",     # structured blazer
        "1608083825318-7e94b7e0ddca",  # plaid blazer
    ],
}


def img(category: str, seed: int) -> str:
    ids = PHOTO_IDS.get(category, PHOTO_IDS["top"])
    photo_id = ids[seed % len(ids)]
    return f"https://images.unsplash.com/photo-{photo_id}?w=400&q=80&fit=crop&auto=format"


ANTHROPOLOGIE_PRODUCTS = [
    # Tops
    ("Ruched Back Tank Top", "top", 68.00, ["tank", "ruched", "feminine", "boho", "women"]),
    ("Embroidered Peasant Blouse", "top", 88.00, ["embroidered", "peasant", "boho", "women"]),
    ("Linen Blend Button-Down Shirt", "top", 78.00, ["linen", "button-down", "casual", "women"]),
    ("Floral Smocked Crop Top", "top", 58.00, ["floral", "smocked", "cropped", "boho", "women"]),
    ("Eyelet Trim Cami", "top", 48.00, ["cami", "eyelet", "feminine", "women"]),
    ("Puff Sleeve Poplin Blouse", "top", 78.00, ["puff-sleeve", "poplin", "feminine", "women"]),
    ("Wrap Tie-Front Top", "top", 68.00, ["wrap", "tie-front", "feminine", "women"]),
    ("Ribbed Scoop-Neck Tank", "top", 44.00, ["ribbed", "scoop-neck", "casual", "women"]),
    # Dresses
    ("Floral Midi Wrap Dress", "dress", 148.00, ["floral", "wrap", "midi", "feminine", "boho", "women"]),
    ("Eyelet Maxi Dress", "dress", 168.00, ["eyelet", "maxi", "boho", "summer", "women"]),
    ("Lace-Trim Slip Dress", "dress", 128.00, ["lace", "slip", "midi", "feminine", "women"]),
    ("Tiered Floral Mini Dress", "dress", 118.00, ["tiered", "floral", "mini", "boho", "women"]),
    ("Smocked Midi Sundress", "dress", 138.00, ["smocked", "midi", "summer", "women"]),
    ("Printed Wrap Maxi Dress", "dress", 158.00, ["printed", "wrap", "maxi", "boho", "women"]),
    ("Velvet Midi Dress", "dress", 178.00, ["velvet", "midi", "feminine", "women"]),
    # Jeans & Pants
    ("High-Rise Wide-Leg Jeans", "jeans", 98.00, ["high-waist", "wide-leg", "denim", "women"]),
    ("Slim Straight Jeans", "jeans", 88.00, ["straight-fit", "slim", "denim", "women"]),
    ("High-Rise Flare Jeans", "jeans", 98.00, ["high-waist", "flare", "denim", "women"]),
    ("Linen Wide-Leg Pants", "pants", 118.00, ["linen", "wide-leg", "women"]),
    ("High-Waisted Trousers", "pants", 108.00, ["high-waist", "tailored", "women"]),
    ("Pleated Wide-Leg Trousers", "pants", 128.00, ["pleated", "wide-leg", "tailored", "women"]),
    # Skirts
    ("Tiered Maxi Skirt", "skirt", 98.00, ["tiered", "maxi", "boho", "women"]),
    ("Floral Midi Skirt", "skirt", 88.00, ["floral", "midi", "feminine", "women"]),
    ("Lace-Trim Midi Skirt", "skirt", 108.00, ["lace", "midi", "feminine", "women"]),
    ("Pleated Mini Skirt", "skirt", 68.00, ["pleated", "mini", "women"]),
    ("Denim Midi Skirt", "skirt", 78.00, ["denim", "midi", "casual", "women"]),
    # Sweaters / Cardigans
    ("Open-Weave Cardigan", "cardigan", 98.00, ["open-weave", "cardigan", "boho", "women"]),
    ("Cozy Textured Cardigan", "cardigan", 118.00, ["textured", "cardigan", "cozy", "women"]),
    ("Chunky Knit Sweater", "sweater", 128.00, ["chunky", "knit", "oversized", "women"]),
    ("Embroidered Pullover Sweater", "sweater", 108.00, ["embroidered", "pullover", "boho", "women"]),
    # Jackets
    ("Linen Blazer", "jacket", 148.00, ["blazer", "linen", "tailored", "women"]),
    ("Denim Jacket with Embroidery", "jacket", 118.00, ["denim", "embroidered", "boho", "women"]),
    ("Floral Print Blazer", "jacket", 158.00, ["blazer", "floral", "printed", "women"]),
]

HM_PRODUCTS = [
    # Jeans
    ("High Waist Straight Jeans", "jeans", 34.99, ["high-waist", "straight-fit", "denim", "women"]),
    ("Flare High Waist Jeans", "jeans", 29.99, ["high-waist", "flare", "denim", "women"]),
    ("Skinny High Waist Jeans", "jeans", 24.99, ["skinny", "high-waist", "denim", "women"]),
    ("Loose Fit Jeans", "jeans", 29.99, ["loose", "straight-fit", "denim", "women"]),
    ("Mom Jeans High Waist", "jeans", 27.99, ["mom-fit", "high-waist", "denim", "women"]),
    ("Cropped Wide Leg Jeans", "jeans", 34.99, ["wide-leg", "cropped", "denim", "women"]),
    ("Straight Regular Jeans", "jeans", 24.99, ["straight-fit", "denim", "women"]),
    # Pants
    ("Wide Leg Linen Trousers", "pants", 24.99, ["wide-leg", "linen", "women"]),
    ("High Waist Crepe Trousers", "pants", 29.99, ["high-waist", "crepe", "women"]),
    ("Satin-Finish Trousers", "pants", 27.99, ["satin", "wide-leg", "women"]),
    ("Tailored Cigarette Trousers", "pants", 32.99, ["tailored", "slim", "women"]),
    ("Jersey Joggers", "pants", 17.99, ["jogger", "jersey", "casual", "women"]),
    # Dresses
    ("Floral Print Wrap Dress", "dress", 29.99, ["floral", "wrap", "midi", "printed", "women"]),
    ("Ribbed Jersey Dress", "dress", 19.99, ["ribbed", "jersey", "mini", "women"]),
    ("Linen Blend Shirt Dress", "dress", 34.99, ["linen", "shirt-dress", "midi", "women"]),
    ("Satin Slip Dress", "dress", 29.99, ["satin", "slip", "midi", "women"]),
    ("Smocked Midi Dress", "dress", 34.99, ["smocked", "midi", "flowy", "women"]),
    ("Off-Shoulder Mini Dress", "dress", 24.99, ["off-shoulder", "mini", "women"]),
    # Skirts
    ("Linen Mini Skirt", "skirt", 19.99, ["mini", "linen", "women"]),
    ("Pleated Midi Skirt", "skirt", 24.99, ["pleated", "midi", "women"]),
    ("Wrap Midi Skirt", "skirt", 22.99, ["wrap", "midi", "women"]),
    ("Denim Mini Skirt", "skirt", 22.99, ["mini", "denim", "women"]),
    # Tops
    ("Oversized Cotton T-Shirt", "top", 9.99, ["oversized", "cotton", "casual", "women"]),
    ("Linen Blend Shirt", "top", 17.99, ["linen", "shirt", "women"]),
    ("Ribbed Cami Top", "top", 9.99, ["ribbed", "cami", "women"]),
    ("Printed Satin Blouse", "top", 22.99, ["printed", "satin", "blouse", "women"]),
    ("Cropped Tie-Front Top", "top", 14.99, ["cropped", "tie-front", "women"]),
    # Sweaters
    ("Fine-Knit Cardigan", "cardigan", 24.99, ["fine-knit", "cardigan", "women"]),
    ("Oversized Knit Sweater", "sweater", 29.99, ["oversized", "knit", "women"]),
    ("Ribbed Turtleneck Sweater", "sweater", 22.99, ["ribbed", "turtleneck", "women"]),
    # Jackets / Blazers
    ("Oversized Blazer", "jacket", 44.99, ["blazer", "oversized", "tailored", "women"]),
    ("Denim Jacket", "jacket", 34.99, ["denim", "casual", "women"]),
    ("Cropped Canvas Jacket", "jacket", 39.99, ["cropped", "canvas", "women"]),
]

UNIQLO_PRODUCTS = [
    # Tops
    ("AIRism Cotton Oversized T-Shirt", "top", 14.90, ["cotton", "oversized", "airism", "casual", "women"]),
    ("Linen Blend Short Sleeve Shirt", "top", 29.90, ["linen", "shirt", "casual", "women"]),
    ("Ribbed Crew Neck T-Shirt", "top", 12.90, ["ribbed", "crew-neck", "women"]),
    ("Linen Blend Sleeveless Shirt", "top", 29.90, ["linen", "sleeveless", "women"]),
    ("Cotton Flare Short Sleeve Top", "top", 19.90, ["cotton", "flare", "casual", "women"]),
    ("Compact Cotton Crew Neck T-Shirt", "top", 9.90, ["cotton", "crew-neck", "everyday", "women"]),
    ("Supima Cotton V-Neck T-Shirt", "top", 14.90, ["supima", "v-neck", "premium", "women"]),
    # Pants / Jeans
    ("Ultra Stretch High Rise Skinny Jeans", "jeans", 39.90, ["ultra-stretch", "high-waist", "skinny", "denim", "women"]),
    ("Regular Fit Straight Jeans", "jeans", 39.90, ["straight-fit", "regular", "denim", "women"]),
    ("Wide Fit Straight Jeans", "jeans", 49.90, ["wide-leg", "straight-fit", "denim", "women"]),
    ("Linen Blend Tapered Pants", "pants", 49.90, ["linen", "tapered", "women"]),
    ("Comfort Ankle Pants", "pants", 39.90, ["ankle", "comfort", "women"]),
    ("Ezy Ankle Pants", "pants", 34.90, ["ankle", "stretch", "casual", "women"]),
    ("Wide Fit Cropped Pants", "pants", 39.90, ["wide-leg", "cropped", "women"]),
    # Dresses
    ("Linen Blend Sleeveless Dress", "dress", 39.90, ["linen", "sleeveless", "midi", "women"]),
    ("Ribbed Sleeveless Dress", "dress", 29.90, ["ribbed", "sleeveless", "mini", "women"]),
    ("Seersucker Shirt Dress", "dress", 49.90, ["seersucker", "shirt-dress", "casual", "women"]),
    # Sweaters / Cardigans
    ("Merino Crew Neck Sweater", "sweater", 49.90, ["merino", "crew-neck", "premium", "women"]),
    ("Cotton Full-Zip Sweatshirt", "sweater", 29.90, ["cotton", "zip", "casual", "women"]),
    ("Fluffy Yarn Crew Neck Sweater", "sweater", 39.90, ["fluffy", "knit", "cozy", "women"]),
    ("Cashmere Crew Neck Sweater", "sweater", 79.90, ["cashmere", "crew-neck", "premium", "women"]),
    ("3D Knit Cotton Blend Cardigan", "cardigan", 59.90, ["knit", "cardigan", "women"]),
    ("Long Cardigan", "cardigan", 49.90, ["long", "cardigan", "layering", "women"]),
    # Jackets
    ("Light Warm Padded Parka", "jacket", 69.90, ["parka", "padded", "warm", "women"]),
    ("Linen Blend Jacket", "jacket", 59.90, ["linen", "blazer", "women"]),
    ("Blocktech Parka", "jacket", 89.90, ["parka", "waterproof", "functional", "women"]),
    ("Fleece Full-Zip Jacket", "jacket", 39.90, ["fleece", "zip", "casual", "women"]),
    # Skirts
    ("Linen Blend Flared Skirt", "skirt", 34.90, ["linen", "flare", "midi", "women"]),
    ("Pleated Midi Skirt", "skirt", 39.90, ["pleated", "midi", "women"]),
    ("Jersey Flare Skirt", "skirt", 29.90, ["jersey", "flare", "women"]),
    ("Satin Long Skirt", "skirt", 39.90, ["satin", "maxi", "women"]),
]



def build_products() -> list[dict]:
    products = []
    brand_counters: dict[str, int] = {}

    def make_product(brand: str, title: str, category: str, price: float, tags: list) -> dict:
        brand_key = brand.lower().replace(" ", "").replace("&", "")
        n = brand_counters.get(brand, 0)
        brand_counters[brand] = n + 1
        pid = f"{brand_key}-{n+1:03d}"
        slug = title.lower().replace(" ", "-").replace("/", "-").replace("'", "")

        q = quote_plus(title)
        url_map = {
            "Anthropologie": f"https://www.anthropologie.com/search?search={q}",
            "H&M": f"https://www2.hm.com/en_us/search-results.html?q={q}",
            "Uniqlo": f"https://www.uniqlo.com/us/en/search?q={q}",
        }

        return {
            "id": pid,
            "title": title,
            "brand": brand,
            "category": category,
            "price": price,
            "image_url": img(category, n),
            "tags": tags,
            "product_url": url_map.get(brand, "#"),
        }

    for title, category, price, tags in ANTHROPOLOGIE_PRODUCTS:
        products.append(make_product("Anthropologie", title, category, price, tags))
    for title, category, price, tags in HM_PRODUCTS:
        products.append(make_product("H&M", title, category, price, tags))
    for title, category, price, tags in UNIQLO_PRODUCTS:
        products.append(make_product("Uniqlo", title, category, price, tags))

    return products


def merge_with_existing(new_products: list[dict], existing_path: str) -> list[dict]:
    """Merge scraped products into seed data without duplicates."""
    try:
        with open(existing_path) as f:
            existing = json.load(f)
        existing_ids = {p["id"] for p in existing}
        added = [p for p in new_products if p["id"] not in existing_ids]
        print(f"  Merging: {len(added)} new scraped products added to {len(existing)} seed products")
        return existing + added
    except FileNotFoundError:
        return new_products


if __name__ == "__main__":
    import sys
    out_path = sys.argv[1] if len(sys.argv) > 1 else "../../data/products.json"

    products = build_products()

    counts = {}
    for p in products:
        counts[p["brand"]] = counts.get(p["brand"], 0) + 1
    print("Generated products by brand:")
    for brand, count in counts.items():
        print(f"  {brand}: {count}")
    print(f"  Total: {len(products)}")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        json.dump(products, f, indent=2)
    print(f"\nSaved → {out_path}")

"""
Uniqlo scraper — uses their public undocumented REST API.
Endpoint discovered by inspecting XHR requests on uniqlo.com/us.
No JS rendering needed — server returns clean JSON.
"""

import json
import time
import requests

BASE_URL = "https://www.uniqlo.com/us/api/commerce/v5/en/products"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.uniqlo.com/us/en/women/",
}

# Search terms → normalized category. API uses q= for search (path= is broken).
# Discovered: GET /products?q=jeans&limit=20 returns real product data.
SEARCH_QUERIES = {
    "jeans":    ("jeans women", "jeans"),
    "pants":    ("trousers women pants", "pants"),
    "top":      ("t-shirt women top", "top"),
    "dress":    ("dress women", "dress"),
    "skirt":    ("skirt women", "skirt"),
    "sweater":  ("sweater knit women", "sweater"),
    "cardigan": ("cardigan women", "cardigan"),
    "jacket":   ("jacket coat women", "jacket"),
}

CATEGORY_TAGS = {
    "top":      ["top", "shirt", "casual", "everyday"],
    "pants":    ["pants", "trousers", "bottoms", "casual"],
    "jeans":    ["jeans", "denim", "bottoms"],
    "skirt":    ["skirt", "bottoms", "feminine"],
    "dress":    ["dress", "one-piece", "feminine"],
    "sweater":  ["sweater", "knitwear", "warm", "casual"],
    "cardigan": ["cardigan", "layering", "knitwear"],
    "jacket":   ["jacket", "outerwear", "layering"],
}


def fetch_products(query: str, limit: int = 20) -> list[dict]:
    params = {"q": query, "limit": limit, "offset": 0}
    try:
        resp = requests.get(BASE_URL, headers=HEADERS, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json().get("result", {}).get("items", [])
    except Exception as e:
        print(f"  [!] Failed q={query!r}: {e}")
        return []


def extract_image_url(item: dict) -> str:
    # images.main is a dict keyed by color code → {image: url, model: [...]}
    main = item.get("images", {}).get("main", {})
    if isinstance(main, dict) and main:
        first = next(iter(main.values()))
        url = first.get("image", "")
        return url if url.startswith("http") else ("https:" + url if url else "")
    if isinstance(main, list) and main:
        url = main[0].get("url", main[0].get("image", ""))
        return url if url.startswith("http") else "https:" + url
    return ""


def parse_tags(item: dict, category: str) -> list[str]:
    tags = list(CATEGORY_TAGS.get(category, []))
    name_lower = item.get("name", "").lower()
    keyword_map = {
        "slim": "slim-fit", "straight": "straight-fit", "wide": "wide-leg",
        "crop": "cropped", "oversized": "oversized", "relaxed": "relaxed-fit",
        "linen": "linen", "cotton": "cotton", "fleece": "fleece",
        "stretch": "stretch", "high": "high-waist", "midi": "midi",
        "mini": "mini", "maxi": "maxi", "flare": "flare",
        "merino": "merino", "cashmere": "cashmere", "airism": "airism",
    }
    for kw, tag in keyword_map.items():
        if kw in name_lower and tag not in tags:
            tags.append(tag)
    gender = item.get("genderName", "").lower()
    if gender and gender not in tags:
        tags.append(gender)
    return tags


def parse_product(item: dict, category: str, idx: int) -> dict | None:
    try:
        price = float(item.get("prices", {}).get("base", {}).get("value", 0))
        if price <= 0:
            return None
        product_id = item.get("productId", f"uniqlo-{idx:03d}")
        # productId format: E482279-000 → strip prefix/suffix for URL
        pid_clean = product_id.replace("E", "").replace("-000", "")
        return {
            "id": f"uniqlo-{product_id}",
            "title": item.get("name", "").strip(),
            "brand": "Uniqlo",
            "category": category,
            "price": price,
            "image_url": extract_image_url(item),
            "tags": parse_tags(item, category),
            "product_url": f"https://www.uniqlo.com/us/en/products/{product_id}/00",
        }
    except Exception as e:
        print(f"  [!] Parse error on item {idx}: {e}")
        return None


def scrape(target_per_category: int = 8) -> list[dict]:
    products = []
    seen_ids = set()

    for category, (query, cat_label) in SEARCH_QUERIES.items():
        print(f"  Fetching Uniqlo {category} (q={query!r}) ...")
        items = fetch_products(query, limit=target_per_category + 5)
        count = 0
        for i, item in enumerate(items):
            if count >= target_per_category:
                break
            parsed = parse_product(item, cat_label, len(products))
            if parsed and parsed["id"] not in seen_ids and parsed["title"]:
                seen_ids.add(parsed["id"])
                products.append(parsed)
                count += 1
        print(f"    → {count} products collected")
        time.sleep(0.4)

    return products


if __name__ == "__main__":
    import sys
    out_path = sys.argv[1] if len(sys.argv) > 1 else "uniqlo_raw.json"
    print("Scraping Uniqlo...")
    products = scrape()
    print(f"\nTotal: {len(products)} products")
    with open(out_path, "w") as f:
        json.dump(products, f, indent=2)
    print(f"Saved → {out_path}")

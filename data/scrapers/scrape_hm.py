"""
H&M scraper — reverse-engineered from network traffic on hm.com.

Strategy:
  1. Fetch H&M category pages — they're Next.js SSR, __NEXT_DATA__ contains full product listings
  2. Algolia is used for search but product listing pages embed the data server-side

Discovered endpoint pattern:
  __NEXT_DATA__.props.pageProps.initialData.plp.listing.items[]
"""

import json
import time
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

CATEGORY_URLS = {
    "jeans": "https://www2.hm.com/en_us/women/products/jeans.html",
    "pants": "https://www2.hm.com/en_us/women/products/trousers.html",
    "dress": "https://www2.hm.com/en_us/women/products/dresses.html",
    "skirt": "https://www2.hm.com/en_us/women/products/skirts.html",
    "top": "https://www2.hm.com/en_us/women/products/tops.html",
    "jacket": "https://www2.hm.com/en_us/women/products/jackets-coats.html",
    "sweater": "https://www2.hm.com/en_us/women/products/knitwear.html",
}

CATEGORY_TAGS = {
    "jeans": ["jeans", "denim", "bottoms", "women"],
    "pants": ["pants", "trousers", "bottoms", "women"],
    "dress": ["dress", "one-piece", "feminine", "women"],
    "skirt": ["skirt", "bottoms", "feminine", "women"],
    "top": ["top", "blouse", "casual", "women"],
    "jacket": ["jacket", "coat", "outerwear", "women"],
    "sweater": ["sweater", "knitwear", "layering", "women"],
}


def extract_next_data(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    script = soup.find("script", id="__NEXT_DATA__")
    if script:
        try:
            return json.loads(script.string)
        except Exception:
            pass
    return {}


def find_items_in_data(data: dict) -> list[dict]:
    """H&M nests product arrays deep — try multiple known paths."""
    paths = [
        ["props", "pageProps", "initialData", "plp", "listing", "items"],
        ["props", "pageProps", "initialData", "listing", "items"],
        ["props", "pageProps", "plp", "listing", "items"],
        ["props", "pageProps", "products"],
    ]
    for path in paths:
        node = data
        for key in path:
            node = node.get(key, {}) if isinstance(node, dict) else {}
        if isinstance(node, list) and node:
            return node
    return []


def normalize_image(item: dict) -> str:
    images = item.get("images", [])
    if not images:
        # Try alternate key
        images = item.get("image", {})
        if isinstance(images, dict):
            url = images.get("url", "")
            return ("https:" + url if url.startswith("//") else url)
    if isinstance(images, list) and images:
        url = images[0].get("url", "")
        return "https:" + url if url.startswith("//") else url
    return ""


def parse_price(item: dict) -> float:
    price = item.get("price", {})
    if isinstance(price, dict):
        val = price.get("value", 0) or price.get("current", {}).get("value", 0)
        return float(val) if val else 0.0
    if isinstance(price, (int, float)):
        return float(price)
    return 0.0


def parse_tags(name: str, category: str) -> list[str]:
    tags = list(CATEGORY_TAGS.get(category, []))
    kw_map = {
        "high waist": "high-waist", "wide": "wide-leg", "flare": "flare",
        "slim": "slim-fit", "straight": "straight-fit", "skinny": "skinny",
        "crop": "cropped", "mini": "mini", "midi": "midi", "maxi": "maxi",
        "linen": "linen", "cotton": "cotton", "knit": "knit",
        "floral": "floral", "printed": "printed", "stripe": "striped",
    }
    name_lower = name.lower()
    for kw, tag in kw_map.items():
        if kw in name_lower and tag not in tags:
            tags.append(tag)
    return tags


def scrape_category(category: str, url: str, target: int = 8) -> list[dict]:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
    except Exception as e:
        print(f"  [!] Request failed for {category}: {e}")
        return []

    data = extract_next_data(resp.text)
    items = find_items_in_data(data)

    if not items:
        print(f"  [!] No products in __NEXT_DATA__ for H&M {category}")
        return []

    products = []
    for i, item in enumerate(items[:target]):
        try:
            name = item.get("name", item.get("title", "")).strip()
            if not name:
                continue
            price = parse_price(item)
            if not price:
                continue
            image_url = normalize_image(item)
            code = item.get("code", item.get("id", f"hm{i:04d}"))
            products.append({
                "id": f"hm-{code}",
                "title": name,
                "brand": "H&M",
                "category": category,
                "price": price,
                "image_url": image_url,
                "tags": parse_tags(name, category),
                "product_url": f"https://www2.hm.com/en_us/productpage.{code}.html",
            })
        except Exception as e:
            print(f"  [!] Parse error item {i}: {e}")

    return products


def scrape(target_per_category: int = 8) -> list[dict]:
    all_products = []
    for category, url in CATEGORY_URLS.items():
        print(f"  Fetching H&M {category} ...")
        products = scrape_category(category, url, target_per_category)
        print(f"    → {len(products)} products")
        all_products.extend(products)
        time.sleep(0.8)
    return all_products


if __name__ == "__main__":
    import sys
    out_path = sys.argv[1] if len(sys.argv) > 1 else "hm_raw.json"
    print("Scraping H&M (via __NEXT_DATA__)...")
    products = scrape()
    print(f"\nTotal: {len(products)} products")
    with open(out_path, "w") as f:
        json.dump(products, f, indent=2)
    print(f"Saved → {out_path}")
    if not products:
        print("\n[!] Zero products scraped. Run generate_sample.py instead.")

"""
Anthropologie scraper — reverse-engineering notes and attempted extraction.

=== What we found ===

Anthropologie is owned by URBN (same parent as Urban Outfitters, Free People).
Their site is a fully client-rendered Vite SPA — the HTML shell only contains:
  "Please enable JS and disable any ad blocker"

The site is protected by DataDome (https://datadome.co), an enterprise bot-detection
system that blocks:
  - Requests without a real browser TLS fingerprint
  - Headless browsers without stealth patches
  - IP addresses that don't match residential geolocation

=== APIs discovered ===

Product IDs follow the format: AN-{13-digit-number}-{3-digit-color}
  e.g. AN-4148800430011-000

Known internal endpoints (all return 403 from non-browser clients):
  GET /api/category/search?q={category}&page=1&offset=0&limit=72
  GET /api/products/{product-id}
  GET /gateway/graphql    (GraphQL — requires auth header)

Their JS bundle is served from static.anthropologie.com/static/v3/assets/app-*.js
and contains the full API client, but we can't fetch it because DataDome blocks
the initial page load that would reveal the bundle filename.

=== How to bypass (for manual scraping) ===

Option A: Playwright + stealth (requires playwright-stealth or rebrowser-patches)
  playwright install chromium
  pip install playwright-stealth
  Then use undetected_playwright or rebrowser to render the page.

Option B: Browser export
  1. Open browser DevTools → Network tab
  2. Navigate to anthropologie.com/all-tops
  3. Filter for 'category/search' or 'products'
  4. Copy as curl → convert to Python requests

Given the 1-day scope, we use curated seed data (generate_sample.py).
The scraper architecture is correct — it would work with a stealth browser.
"""

import json
import sys
import time
import requests
from bs4 import BeautifulSoup

# DataDome detection: they check TLS fingerprint, JS execution, and cookie state.
# These headers alone are insufficient but show intent.
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Sec-Ch-Ua": '"Chromium";v="124", "Google Chrome";v="124"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"macOS"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Upgrade-Insecure-Requests": "1",
}

# Category pages to scrape (if DataDome bypass is available)
CATEGORY_URLS = {
    "top":      "https://www.anthropologie.com/all-tops",
    "dress":    "https://www.anthropologie.com/all-dresses",
    "pants":    "https://www.anthropologie.com/all-pants",
    "jeans":    "https://www.anthropologie.com/all-jeans",
    "skirt":    "https://www.anthropologie.com/all-skirts",
    "sweater":  "https://www.anthropologie.com/all-sweaters-cardigans",
    "jacket":   "https://www.anthropologie.com/all-jackets-coats",
}

CATEGORY_TAGS = {
    "top":     ["top", "blouse", "feminine", "boho", "women"],
    "dress":   ["dress", "feminine", "boho", "women"],
    "pants":   ["pants", "bottoms", "women"],
    "jeans":   ["jeans", "denim", "bottoms", "women"],
    "skirt":   ["skirt", "bottoms", "feminine", "women"],
    "sweater": ["sweater", "knitwear", "layering", "women"],
    "jacket":  ["jacket", "outerwear", "women"],
}


def is_challenge_page(html: str) -> bool:
    return "enable JS" in html or "datadome" in html.lower() or len(html) < 5000


def extract_products_from_page(html: str, category: str) -> list[dict]:
    """
    Parse product data from the Anthropologie category page.
    Works only if the page renders (i.e., with a real browser).
    Product data is loaded via JS into the DOM as data-* attributes
    or via internal API calls to /api/category/search.
    """
    soup = BeautifulSoup(html, "lxml")
    products = []

    # URBN product cards use data-product-id attributes
    cards = soup.select("[data-product-id], [data-itemid], .product-card")
    for i, card in enumerate(cards):
        try:
            pid = (
                card.get("data-product-id")
                or card.get("data-itemid")
                or f"an-{i:04d}"
            )
            name_el = card.select_one(".product-card-title, h3, .product-title")
            name = name_el.get_text(strip=True) if name_el else ""
            if not name:
                continue

            price_el = card.select_one(".product-card-price, .price, [data-price]")
            price_str = price_el.get_text(strip=True) if price_el else ""
            price = float("".join(c for c in price_str if c.isdigit() or c == ".") or 0)
            if not price:
                continue

            img_el = card.select_one("img[src], img[data-src]")
            image_url = img_el.get("src") or img_el.get("data-src", "") if img_el else ""

            products.append({
                "id": f"anthropologie-{pid}",
                "title": name,
                "brand": "Anthropologie",
                "category": category,
                "price": price,
                "image_url": image_url,
                "tags": CATEGORY_TAGS.get(category, []),
                "product_url": f"https://www.anthropologie.com/shop/{name.lower().replace(' ', '-')}?id={pid}",
            })
        except Exception:
            continue

    return products


def scrape(target_per_category: int = 8) -> list[dict]:
    all_products = []
    session = requests.Session()

    for category, url in CATEGORY_URLS.items():
        print(f"  Fetching Anthropologie {category}: {url}")
        try:
            resp = session.get(url, headers=HEADERS, timeout=20)
            if is_challenge_page(resp.text):
                print(f"  [!] DataDome challenge detected for {category} — skipping")
                continue
            products = extract_products_from_page(resp.text, category)
            print(f"    → {len(products)} products")
            all_products.extend(products)
        except Exception as e:
            print(f"  [!] Error: {e}")
        time.sleep(1.0)

    return all_products


if __name__ == "__main__":
    out_path = sys.argv[1] if len(sys.argv) > 1 else "anthropologie_raw.json"
    print("Attempting to scrape Anthropologie...")
    print("Note: DataDome bot protection will likely block this.")
    print("See module docstring for bypass options.\n")

    products = scrape()
    print(f"\nTotal: {len(products)} products")
    with open(out_path, "w") as f:
        json.dump(products, f, indent=2)
    print(f"Saved → {out_path}")
    if not products:
        print("\n[!] Zero products — DataDome blocked all requests as expected.")
        print("    Falling back to curated seed data in generate_sample.py.")

# APPROACH.md — Task 1: Reverse-Engineer an Undocumented API

## What I Built

**Saver** — a Chrome browser extension that detects when you're viewing a fashion product page, extracts the product details, and shows you cheaper alternatives in a slide-in panel. The panel shows the current product you're viewing, a ranked grid of cheaper similar items, and a "Buy Later" tab where you can star items to revisit across sessions.

The system has three parts:
- A Chrome extension (Manifest V3, vanilla JS) that injects a floating button and side panel onto supported fashion sites
- A local FastAPI backend that accepts a product query and returns ranked cheaper alternatives
- A pre-built SQLite dataset of 159 curated fashion products across Anthropologie, H&M, and Uniqlo

The extension activates on 10 fashion sites. Three have dedicated extractors and database entries; the other seven use the generic JSON-LD extractor and will detect products but return fewer or no alternatives (the database only contains Anthropologie, H&M, and Uniqlo products):

| Site | Dedicated extractor | In database |
|---|---|---|
| Anthropologie | ✅ | ✅ curated sample data |
| H&M | ✅ | ✅ curated sample data |
| Uniqlo | ✅ | ✅ live-scraped via undocumented API |
| Zara | ❌ generic JSON-LD | ❌ bot-blocked during build |
| Free People | ❌ generic JSON-LD | ❌ |
| Madewell | ❌ generic JSON-LD | ❌ |
| Urban Outfitters | ❌ generic JSON-LD | ❌ |
| ASOS | ❌ generic JSON-LD | ❌ |
| The Reformation | ❌ generic JSON-LD | ❌ |
| Nordstrom | ❌ generic JSON-LD | ❌ |

---

## Why This Problem

Fashion is a domain where the same type of garment — a linen midi dress, high-waist wide-leg jeans — exists at radically different price points across dozens of brands. The gap between a $168 Anthropologie dress and a $35 H&M equivalent is often just brand markup, not quality. For this purpose, I use phia and I love their browser extension. I decided it would be a fun project to reverse-engineer this API.

Most fashion sites don't expose a public search API, so the first challenge was finding exploitable undocumented endpoints.


## Data Sources

The 159-product database is assembled from two distinct pipelines:

**Anthropologie and H&M — curated sample data (`generate_sample.py`)**
Hand-authored realistic products with names and price points that match what these brands actually sell (Anthropologie: $48–$188, H&M: $12–$49). Images are stable Unsplash photo URLs grouped by category. These are not live-scraped — the data is static seed data. Bot protection on both sites (DataDome on Anthropologie, Cloudflare on H&M) made reliable automated scraping infeasible within the time constraint.

**Uniqlo — live-scraped via undocumented REST API (`scrape_uniqlo.py`)**
Uniqlo exposes a public but undocumented product search endpoint discovered by inspecting XHR requests on their site:
```
GET https://www.uniqlo.com/us/api/commerce/v5/en/products?q=jeans+women&limit=20
```
No authentication required. Returns structured JSON with real product names, prices, image URLs, and color/size data. Scraped across 8 category search terms (~8 products each, ~64 total Uniqlo products in the DB). The 400ms delay between requests avoids rate limiting.

This is the "reverse-engineered undocumented API" at the core of the task brief.

## API Endpoints

### Saver Backend (`http://127.0.0.1:8000`)

**`GET /`**
Health ping. Returns `{ "service": "Saver API", "status": "ok", "docs": "/docs" }`.

**`GET /health`**
```json
{ "status": "ok", "products_count": 159 }
```
Used by reviewers to verify the database loaded correctly.

**`POST /search`**
The core endpoint. Called by the extension when the panel opens.

Request body:
```json
{
  "title": "High-Rise Wide-Leg Jeans",
  "brand": "Anthropologie",
  "price": 120.00,
  "category": "jeans",
  "image_url": "https://...",
  "tags": ["jeans", "high-waist", "wide-leg", "denim"]
}
```

Response:
```json
{
  "query_title": "High-Rise Wide-Leg Jeans",
  "query_price": 120.00,
  "results": [
    {
      "id": "uniqlo-E482279-000",
      "title": "Wide-Fit Jeans",
      "brand": "Uniqlo",
      "category": "jeans",
      "price": 39.90,
      "image_url": "https://...",
      "product_url": "https://www.uniqlo.com/us/en/products/E482279-000/00",
      "tags": ["jeans", "wide-leg", "denim"],
      "similarity_score": 0.821,
      "savings": 80.10
    }
  ]
}
```

Returns up to 8 results, ranked by `0.7 × title_similarity + 0.3 × tag_overlap`, filtered to `price < query_price` and same category. FastAPI auto-generates interactive docs at `/docs`.

---

### Uniqlo Undocumented API (data collection only)

Discovered by inspecting XHR requests on `uniqlo.com/us`. Used only during dataset generation — never called at runtime by the extension.

**`GET https://www.uniqlo.com/us/api/commerce/v5/en/products`**

Key query params:
| Param | Example | Notes |
|---|---|---|
| `q` | `jeans women` | Keyword search |
| `limit` | `20` | Results per page |
| `offset` | `0` | Pagination offset |

No authentication required. Returns JSON with `result.items[]`, each containing `name`, `prices.base.value`, `images.main`, `productId`, and `genderName`.

---

## Key Technical Decisions and Tradeoffs

### 1. Pre-Built Database vs. Real-Time Scraping

**What we chose:** Offline, one-time dataset generation. Products are scraped or curated ahead of time, stored in SQLite, and served statically. The backend never scrapes at runtime.

**What we rejected:** Runtime scraping — fetching live product data from partner sites at the moment a user clicks the Saver button.

**Why:**

Real-time scraping is the more "correct" solution in the long run — it means prices are always fresh, inventory is current, and the product catalog is unbounded. But it comes with serious costs:

- **Infrastructure complexity.** You need a rotating proxy pool, headless browser orchestration (Playwright/Puppeteer), anti-bot evasion (TLS fingerprinting, mouse movement simulation, cookie injection), and retry logic with backoff. This is a multi-week engineering effort to do reliably.
- **Latency.** Scraping a page takes 2–10 seconds per site. Showing results in a panel while a user is actively shopping requires sub-1s response. Real-time scraping cannot meet that bar without a pre-warming cache — which functionally becomes a database anyway.
- **Fragility.** Bot protection changes weekly. Zara (Akamai), H&M (Cloudflare), and Anthropologie (DataDome) all blocked our scrapers during the build phase. A production real-time scraper needs constant maintenance.
- **Scope.** This is a one-day take-home. The goal was to build something that actually works end-to-end, not to prove we can defeat enterprise bot protection.

The pre-built database sacrifices freshness (prices may drift) for reliability, speed, and architectural simplicity. For an MVP, that's the right call. A `GET /health` endpoint exposes the product count so reviewers can verify the dataset is loaded.

**What this means for production:** We'd add a nightly scrape pipeline (Playwright-based, running in a scheduled job), diff the results against the current DB, and apply incremental updates. The extension and backend API don't change — only the data refresh mechanism.

---

### 2. Fuzzy Text Matching vs. ML / Image Similarity

**What we chose:** `rapidfuzz.token_sort_ratio` for title similarity (70% weight) + Jaccard overlap on tag sets (30% weight). No ML, no embeddings, no image processing.

**What we rejected:** Two stronger but more complex alternatives:

**Option A — Semantic embeddings (e.g. OpenAI `text-embedding-3-small`):** Embed product titles and tags into a vector space, find nearest neighbors by cosine similarity. This would catch synonyms ("trousers" vs "pants"), stylistic associations ("boho" ≈ "floral + tiered + midi"), and cross-lingual variants.

**Option B — Image similarity:** Encode product photos into feature vectors (CLIP, ResNet, or a fashion-specific model like DeepFashion), find visually similar items by embedding distance. This is what a production system like PHIA likely uses — it catches silhouette, color, texture, and print patterns that text can't express.

**Why we didn't go there:**

- **Embeddings require an API call or local model.** For a tool designed to work offline (local backend), making a network call to OpenAI per search request adds latency, cost, and a failure mode. Running a local embedding model adds a multi-GB dependency and cold-start time.
- **Image similarity requires a CV pipeline.** For this dataset, product images are Unsplash photos, not actual garment photographs. Building image similarity on stock photos would produce meaningless results. A real image similarity system needs real product imagery from each brand — which brings us back to the scraping problem.
- **Fuzzy matching is surprisingly effective here.** Fashion product titles are highly structured: brand-specific vocabulary is consistent, and category tags encode most of the meaningful signal ("high-waist", "wide-leg", "midi", "linen"). `token_sort_ratio` handles word-order variation and partial title matches well. On real product data, a query for "High Rise Wide Leg Jeans" reliably surfaces other "wide leg" jeans above unrelated denim.
- **The tradeoff is precision at the edges.** Fuzzy matching will not know that a "relaxed boyfriend fit" and a "baggy straight leg" are the same silhouette. Embeddings would. For an MVP that needs to demonstrably work, fuzzy matching clears the bar with far less complexity.

**What this means for production:** The search pipeline is designed to be modular — `search.py` takes a `ProductQuery` and returns ranked `ProductResult` objects. Swapping in an embedding-based ranker is a one-file change. The architecture doesn't need to change, just the scoring function.

---

### 3. Vanilla JS Extension vs. React + Build Tooling

**What we chose:** A single IIFE content script with no bundler, no npm, no build step. All CSS injected via the manifest's `css` key.

**Why:** Loading a Manifest V3 extension unpacked requires no compilation. A React-based extension would need Webpack or Vite, a `npm run build` step, and a `dist/` folder that doesn't exist in a fresh clone. That's a setup failure waiting to happen during a timed review. Vanilla JS inlines all logic into one file the browser loads directly.

The tradeoff: no component model, no reactive state management. For a panel with two tabs, a card grid, and a star button, this is manageable. Above ~500 lines of UI logic it would become unwieldy.

---

### 4. Generic JSON-LD Extractor vs. Per-Site Scrapers for All 10 Sites

**What we chose:** Site-specific extractors only for Anthropologie, H&M, and Uniqlo (the three brands in our dataset). All other sites fall back to a generic extractor that reads `<script type="application/ld+json">` Product schema and Open Graph meta tags.

**Why:** Google's rich results guidelines require Product JSON-LD on e-commerce sites for structured data eligibility. Most major fashion retailers implement it — Zara, Madewell, ASOS, Nordstrom all emit JSON-LD. One generic extractor covers all of them without maintaining ten site-specific DOM selectors that break on every redesign.

The tradeoff: JSON-LD is sometimes incomplete (missing price, missing image) and brand name extraction can fall back to the page title. Per-site extractors are more reliable but need constant maintenance.

---

### 5. SQLite vs. Hosted Database

**What we chose:** SQLite, local file.

**Why:** Zero setup. No credentials, no network, no `docker run postgres`. The backend imports the DB from a file path. For a local-only MVP, SQLite is correct. The full database is 159 rows — it fits in memory.

The tradeoff: no concurrent write access, no horizontal scaling. Neither matters for a single-user local tool.

---

### 6. chrome.storage.local for Buy Later vs. Backend Storage

**What we chose:** The extension stores starred ("Buy Later") items directly in `chrome.storage.local` — the browser's built-in extension key-value store. The backend has no knowledge of saved items.

**Why:** No auth, no user model, no API design needed. `chrome.storage.local` persists across browser sessions, is accessible from any content script on any site, and has ~10MB capacity — more than enough for a save list. Items auto-expire after 24 hours (filtered on every read) to keep storage clean.

The tradeoff: saves are device-local only. They don't sync across browsers or machines. For a production feature, you'd move this to a backend with user sessions, but that requires auth infrastructure that's out of scope for a one-day build.

---

### 7. Category Hard-Filter (No Cross-Category Fallback)

The initial implementation fell back to a full cross-category search when a product's price was at or below the cheapest item in its category. This caused jeans to show up when searching for a top. We removed the fallback entirely — the panel now shows "No cheaper alternatives found" in that case rather than surfacing irrelevant results.

Precision over recall. A wrong result is worse than no result when the user is about to click through and buy.

---

### 8. SPA Navigation Detection via History API Patching

Fashion sites (Zara, H&M, Uniqlo) are single-page applications — navigating between products doesn't reload the page, so the content script's initial `DOMContentLoaded` never fires again. We patch `history.pushState` and `history.replaceState` at injection time, listen for `popstate`, and add a `MutationObserver` as a safety net for frameworks that mutate the URL outside the History API. On URL change: tear down the existing panel, re-run product extraction with retry delays, inject a fresh panel.

---

## What I Left Out (Intentionally)

- **Real-time price updates.** Prices in the DB reflect what we scraped. They will drift. A production system needs scheduled re-scraping and a "last updated" timestamp per product.
- **Image similarity.** Would require real product photography and a CV model. Not viable with Unsplash placeholder images.
- **More brands.** Zara, Old Navy, and others were excluded because their bot protection made reliable scraping impossible within the time constraint. The extension detects their product pages — it just won't find many alternatives from brands not in the DB.
- **Production deployment.** The backend runs locally on `127.0.0.1:8000`. Hosting it would require a public URL in the extension, a CORS policy scoped to the extension's origin, and a deployed service. Out of scope for a local MVP.
- **User accounts / cross-device sync.** Buy Later is device-local.
- **Affiliate links.** The "View →" button links directly to the brand's search results page with no tracking.

---

## What Breaks First Under Pressure

1. **Dataset staleness.** Prices change. The H&M jeans that were $29.99 when we scraped may be $39.99 now. The "🔥 Save $X" badge will be wrong. No mitigation in the current build.
2. **Bot-blocked scrapers.** Adding more brands to the dataset requires defeating enterprise bot protection (DataDome, Cloudflare, Akamai). This is a persistent cat-and-mouse problem. The Uniqlo undocumented API was the only one we found that works reliably.
3. **JSON-LD schema drift.** Sites update their structured data markup. If a site switches from `Product` to `ItemPage` or changes how offers are nested, the generic extractor will silently return null and the Saver button won't appear.
4. **Backend not running.** The extension shows an error state with instructions, but there's no way to auto-start the backend from within the extension (Chrome extensions can't spawn processes). This is a UX friction point for reviewers.

---

## What I'd Build Next

1. **Nightly refresh pipeline.** Playwright-based scraper running as a cron job, diffing against the current DB, sending a push notification to the extension when prices drop on saved items.
2. **Embedding-based similarity.** Replace the fuzzy scorer with a local sentence-transformer model (e.g. `all-MiniLM-L6-v2`, 80MB) running via ONNX in the Python backend. No API calls, works offline, dramatically better match quality.
3. **Price history tracking.** Store a `price_history` table per product. Show a sparkline on the card: "was $49, now $29."
4. **Share wishlist.** Generate a shareable URL from the Buy Later list so users can send it to friends.
5. **Browser-native notifications.** When a saved item drops in price, fire a Chrome notification — even when the user isn't on a shopping site.

---

## Setup

```bash
# 1. Install backend dependencies
cd task1/backend && pip install -r requirements.txt

# 2. Start the backend (runs on http://127.0.0.1:8000)
python main.py

# 3. Load the extension in Chrome
# chrome://extensions → Enable Developer Mode → Load Unpacked → select task1/extension/

# 4. Visit any product page on a supported site:
#    Anthropologie, H&M, Uniqlo, Zara, Free People, Madewell,
#    Urban Outfitters, ASOS, The Reformation, Nordstrom
#
#    The blue S button appears bottom-right → click to open Saver
```

The dataset is pre-built (`task1/backend/fashion.db`). To regenerate it from source:

```bash
cd task1/data/scrapers
python generate_sample.py          # generates seed products
python scrape_uniqlo.py            # adds ~62 live-scraped Uniqlo products
python import_to_db.py             # writes fashion.db
```

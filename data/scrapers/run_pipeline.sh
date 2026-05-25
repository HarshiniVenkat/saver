#!/usr/bin/env bash
# One-command dataset pipeline.
# Runs all scrapers, merges results, falls back to seed data, imports to SQLite.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SCRAPERS="$(cd "$(dirname "$0")" && pwd)"
PRODUCTS_JSON="$ROOT/data/products.json"
FASHION_DB="$ROOT/backend/fashion.db"

echo "=== Fashion Dataset Pipeline ==="
echo "Root: $ROOT"

# Step 1 — Install dependencies
echo ""
echo "--- Step 1: Installing scraper dependencies ---"
pip install -q -r "$SCRAPERS/requirements.txt"

# Step 2 — Generate seed data (always runs, provides ~130 curated products)
echo ""
echo "--- Step 2: Generating seed dataset ---"
python "$SCRAPERS/generate_sample.py" "$PRODUCTS_JSON"

# Step 3 — Try live scrapers; merge any results into products.json
echo ""
echo "--- Step 3: Running live scrapers (best-effort) ---"

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

try_scrape() {
    local name="$1"
    local script="$2"
    local out="$TMP_DIR/${name}_raw.json"
    echo "  Scraping $name ..."
    if python "$script" "$out" 2>/dev/null && [ -s "$out" ]; then
        echo "  ✓ $name scraped successfully — merging ..."
        python - <<EOF
import json, sys
with open("$out") as f:
    scraped = json.load(f)
with open("$PRODUCTS_JSON") as f:
    existing = json.load(f)
existing_ids = {p["id"] for p in existing}
added = [p for p in scraped if p["id"] not in existing_ids and p.get("title") and p.get("price")]
merged = existing + added
with open("$PRODUCTS_JSON", "w") as f:
    json.dump(merged, f, indent=2)
print(f"    Merged {len(added)} new products from $name (total: {len(merged)})")
EOF
    else
        echo "  ✗ $name scraper returned no data — using seed data only"
    fi
}

try_scrape "Uniqlo"        "$SCRAPERS/scrape_uniqlo.py"
try_scrape "H&M"           "$SCRAPERS/scrape_hm.py"
try_scrape "Anthropologie" "$SCRAPERS/scrape_anthropologie.py"

# Step 4 — Import to SQLite
echo ""
echo "--- Step 4: Importing to SQLite ---"
python "$SCRAPERS/import_to_db.py" "$PRODUCTS_JSON" "$FASHION_DB"

echo ""
echo "=== Pipeline complete ==="
echo "  products.json → $PRODUCTS_JSON"
echo "  fashion.db    → $FASHION_DB"

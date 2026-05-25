"""
Imports products.json into a SQLite database (fashion.db).
Run after generate_sample.py or after the scrapers have populated products.json.
Idempotent — safe to re-run.
"""

import json
import sqlite3
import sys
from pathlib import Path

DEFAULT_JSON = Path(__file__).parent.parent / "products.json"
DEFAULT_DB = Path(__file__).parent.parent.parent / "backend" / "fashion.db"


def create_schema(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id          TEXT PRIMARY KEY,
            title       TEXT NOT NULL,
            brand       TEXT NOT NULL,
            category    TEXT NOT NULL,
            price       REAL NOT NULL,
            image_url   TEXT,
            tags        TEXT,
            product_url TEXT
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_category ON products(category)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_brand    ON products(brand)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_price    ON products(price)")
    conn.commit()


def load_products(json_path: Path) -> list[dict]:
    with open(json_path) as f:
        return json.load(f)


def insert_products(conn: sqlite3.Connection, products: list[dict]) -> int:
    inserted = 0
    for p in products:
        tags = p.get("tags", [])
        tags_str = json.dumps(tags) if isinstance(tags, list) else tags
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO products
                    (id, title, brand, category, price, image_url, tags, product_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["id"],
                    p["title"],
                    p["brand"],
                    p["category"],
                    float(p["price"]),
                    p.get("image_url", ""),
                    tags_str,
                    p.get("product_url", ""),
                ),
            )
            inserted += 1
        except Exception as e:
            print(f"  [!] Skipping {p.get('id', '?')}: {e}")
    conn.commit()
    return inserted


def main(json_path: Path, db_path: Path) -> None:
    if not json_path.exists():
        print(f"[!] products.json not found at {json_path}")
        print("    Run generate_sample.py first.")
        sys.exit(1)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    products = load_products(json_path)
    print(f"Loaded {len(products)} products from {json_path}")

    conn = sqlite3.connect(db_path)
    create_schema(conn)
    inserted = insert_products(conn, products)
    conn.close()

    print(f"Inserted/updated {inserted} products → {db_path}")

    # Quick stats
    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT brand, COUNT(*) FROM products GROUP BY brand").fetchall()
    print("\nDatabase summary:")
    for brand, count in rows:
        print(f"  {brand}: {count}")
    total = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    print(f"  Total: {total}")
    conn.close()


if __name__ == "__main__":
    json_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_JSON
    db_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_DB
    main(json_path, db_path)

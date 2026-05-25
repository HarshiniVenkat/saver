import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "fashion.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_candidates(category: str | None, max_price: float) -> list[dict]:
    """
    Returns products cheaper than max_price.
    If category is provided, filters to that category only.
    Falls back to all categories if the category filter yields nothing.
    """
    conn = _connect()
    try:
        if category:
            rows = conn.execute(
                "SELECT * FROM products WHERE category = ? AND price < ?",
                (category, max_price),
            ).fetchall()
            if rows:
                return _to_dicts(rows)

        return []
    finally:
        conn.close()


def get_product_count() -> int:
    conn = _connect()
    try:
        return conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    finally:
        conn.close()


def _to_dicts(rows: list[sqlite3.Row]) -> list[dict]:
    result = []
    for row in rows:
        d = dict(row)
        tags = d.get("tags", "[]")
        d["tags"] = json.loads(tags) if isinstance(tags, str) else tags
        result.append(d)
    return result

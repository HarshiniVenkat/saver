# Saver

Chrome extension that finds cheaper similar fashion items while you shop. On supported product pages, click the blue **S** button to open a slide-in panel with ranked alternatives and a **Buy Later** list.

**Stack:** Manifest V3 extension + local FastAPI backend + SQLite catalog (~159 products across Anthropologie, H&M, and Uniqlo).

**Supported sites:** Anthropologie, H&M, Uniqlo (best results), plus Zara, Free People, Madewell, Urban Outfitters, ASOS, The Reformation, and Nordstrom (product detection via JSON-LD; fewer alternatives outside the three brands in the database).

## Video walkthrough

[Loom — Task 1 demo](https://www.loom.com/share/f8f7e9c041df4ecfa140037406e10b91)

## Setup

```bash
# Backend (http://127.0.0.1:8000)
cd backend
pip install -r requirements.txt
python main.py

# Extension — Chrome → Extensions → Developer mode → Load unpacked → select `extension/`
```

Visit a product page on a supported site and open Saver from the floating button.

The database ships at `backend/fashion.db`. To regenerate from scrapers:

```bash
cd data/scrapers
python generate_sample.py
python scrape_uniqlo.py
python import_to_db.py
```

API docs: `http://127.0.0.1:8000/docs` after the backend is running.

## How it works (short)

1. The extension extracts product details from the page (site-specific parsers for Anthropologie, H&M, Uniqlo; generic JSON-LD elsewhere).
2. It POSTs to `POST /search` on the local backend.
3. The backend ranks cheaper items in the same category using fuzzy title match + tag overlap.

Uniqlo products in the catalog were collected via an undocumented REST API discovered during build (see [APPROACH.md](APPROACH.md)).

## MVP notes

- Prices come from a pre-built dataset, not live scraping.
- The backend must be running locally.
- Buy Later is stored in `chrome.storage.local` (device-only).

## More detail

Design decisions, API notes, and tradeoffs: [APPROACH.md](APPROACH.md)

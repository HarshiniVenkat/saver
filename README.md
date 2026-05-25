# Saver

Chrome extension that finds cheaper similar fashion items while you shop. Shows a slide-in panel on product pages with ranked alternatives and a **Buy Later** list.

**Stack:** Manifest V3 extension + local FastAPI backend + SQLite catalog (~159 products across Anthropologie, H&M, Uniqlo).

**Supported sites:** Anthropologie, H&M, Uniqlo, Zara, Free People, Madewell, Urban Outfitters, ASOS, The Reformation, Nordstrom.

## Setup

```bash
# Backend
cd backend && pip install -r requirements.txt && python main.py

# Extension — Chrome → Extensions → Developer mode → Load unpacked → select `extension/`
```

Visit a product page on a supported site. Click the blue **S** button (bottom-right) to open Saver.

The database is included at `backend/fashion.db`. To rebuild from scrapers, see `data/scrapers/`.

## MVP notes

- Prices are from a pre-built dataset (not live scraping).
- Backend must be running at `http://127.0.0.1:8000`.
- Buy Later is stored locally in the browser.

More detail: [APPROACH.md](APPROACH.md).

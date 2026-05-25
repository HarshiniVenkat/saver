from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import db
import search
from models import HealthResponse, ProductQuery, SearchResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    count = db.get_product_count()
    print(f"[Saver] fashion.db loaded — {count} products ready")
    yield


app = FastAPI(title="Saver API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"service": "Saver API", "status": "ok", "docs": "/docs"}


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", products_count=db.get_product_count())


@app.post("/search", response_model=SearchResponse)
def search_products(query: ProductQuery):
    if query.price <= 0:
        raise HTTPException(status_code=400, detail="price must be > 0")

    candidates = db.get_candidates(category=query.category, max_price=query.price)
    results = search.rank(query, candidates)

    return SearchResponse(
        results=results,
        query_title=query.title,
        query_price=query.price,
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)

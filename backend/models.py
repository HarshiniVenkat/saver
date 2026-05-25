from pydantic import BaseModel


class ProductQuery(BaseModel):
    title: str
    brand: str
    price: float
    category: str | None = None
    image_url: str | None = None
    tags: list[str] = []


class ProductResult(BaseModel):
    id: str
    title: str
    brand: str
    category: str
    price: float
    image_url: str
    product_url: str
    tags: list[str]
    similarity_score: float
    savings: float


class SearchResponse(BaseModel):
    results: list[ProductResult]
    query_title: str
    query_price: float


class HealthResponse(BaseModel):
    status: str
    products_count: int

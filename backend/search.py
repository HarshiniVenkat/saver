from rapidfuzz import fuzz

from models import ProductQuery, ProductResult

MAX_RESULTS = 8


def rank(query: ProductQuery, candidates: list[dict]) -> list[ProductResult]:
    """
    Scores each candidate against the query and returns the top MAX_RESULTS.

    Scoring:
      text_score  = rapidfuzz token_sort_ratio on titles        (0–1, weight 0.7)
      tag_score   = Jaccard overlap of tag sets                 (0–1, weight 0.3)
      combined    = 0.7 * text_score + 0.3 * tag_score
    """
    query_tags = set(t.lower() for t in query.tags)
    scored = []

    for c in candidates:
        text_score = fuzz.token_sort_ratio(query.title, c["title"]) / 100.0

        candidate_tags = set(t.lower() for t in c.get("tags", []))
        if query_tags or candidate_tags:
            intersection = len(query_tags & candidate_tags)
            union = len(query_tags | candidate_tags)
            tag_score = intersection / union if union else 0.0
        else:
            tag_score = 0.0

        combined = 0.7 * text_score + 0.3 * tag_score
        scored.append((combined, c))

    scored.sort(key=lambda x: (-x[0], x[1]["price"]))

    results = []
    for score, c in scored[:MAX_RESULTS]:
        results.append(
            ProductResult(
                id=c["id"],
                title=c["title"],
                brand=c["brand"],
                category=c["category"],
                price=c["price"],
                image_url=c.get("image_url", ""),
                product_url=c.get("product_url", ""),
                tags=c.get("tags", []),
                similarity_score=round(score, 3),
                savings=round(query.price - c["price"], 2),
            )
        )
    return results

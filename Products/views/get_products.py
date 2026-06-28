from fastapi import Query
from typing import Optional
import core.database as _db

def format_product(p):
    number = p.get("whatsapp_number", "")
    return {
        "id": str(p["_id"]),
        "title": p.get("title", ""),
        "description": p.get("description"),
        "price": p.get("price", 0),
        "category": p.get("category", ""),
        "condition": p.get("condition", "USED"),
        "status": p.get("status", "AVAILABLE"),
        "whatsapp_url": p.get("whatsapp_url") or (f"https://wa.me/{''.join(filter(str.isdigit, number))}" if number else None),
        "images": [{"image_url": img["image_url"]} for img in p.get("images", []) if "image_url" in img]
    }

SORT_OPTIONS = {
    "relevance": None,
    "price_low_to_high": ("price", 1),
    "price_high_to_low": ("price", -1),
}

async def get_products(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None),
    sort: Optional[str] = Query("relevance", description="relevance | price_low_to_high | price_high_to_low")
):
    query = {}
    if category:
        query["category"] = category

    if sort not in SORT_OPTIONS:
        sort = "relevance"

    total = await _db.products_collection.count_documents(query)
    cursor = _db.products_collection.find(query)

    sort_opt = SORT_OPTIONS[sort]
    if sort_opt:
        cursor = cursor.sort(sort_opt[0], sort_opt[1])

    cursor = cursor.skip((page - 1) * limit).limit(limit)
    products = await cursor.to_list(length=limit)

    return {
        "success": True,
        "data": [format_product(p) for p in products],
        "total": total,
        "page": page,
        "limit": limit,
        "sort": sort
    }

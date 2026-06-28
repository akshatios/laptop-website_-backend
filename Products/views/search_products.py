from fastapi import Query, HTTPException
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

async def search_products(
    q: str = Query(..., min_length=1, description="Search query"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100)
):
    query = {
        "$or": [
            {"title": {"$regex": q, "$options": "i"}},
            {"description": {"$regex": q, "$options": "i"}}
        ]
    }

    total = await _db.products_collection.count_documents(query)
    cursor = _db.products_collection.find(query).skip((page - 1) * limit).limit(limit)
    products = await cursor.to_list(length=limit)

    return {
        "success": True,
        "data": [format_product(p) for p in products],
        "total": total,
        "page": page,
        "limit": limit,
        "query": q
    }

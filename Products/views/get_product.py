from fastapi import HTTPException
from bson import ObjectId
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

async def get_product(product_id: str):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=400, detail={"success": False, "message": "Invalid product ID"})

    product = await _db.products_collection.find_one({"_id": ObjectId(product_id)})
    if not product:
        raise HTTPException(status_code=404, detail={"success": False, "message": "Product not found"})

    return {"success": True, "data": format_product(product)}

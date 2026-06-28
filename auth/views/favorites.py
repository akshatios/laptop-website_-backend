from fastapi import HTTPException, Header
import core.database as _db
from jose import jwt, JWTError
from core.config import auth_settings
from bson import ObjectId

def get_user_id(authorization: str) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail={"success": False, "message": "Token not provided"})
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, auth_settings.JWT_SECRET, algorithms=["HS256"])
        return payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail={"success": False, "message": "Invalid or expired token"})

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

async def add_favorite(product_id: str, authorization: str = Header(None)):
    user_id = get_user_id(authorization)

    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=400, detail={"success": False, "message": "Invalid product ID"})

    product = await _db.products_collection.find_one({"_id": ObjectId(product_id)})
    if not product:
        raise HTTPException(status_code=404, detail={"success": False, "message": "Product not found"})

    user = await _db.web_register_collection.find_one({"_id": ObjectId(user_id)})
    if product_id in user.get("favorites", []):
        raise HTTPException(status_code=400, detail={"success": False, "message": "Already in favorites"})

    await _db.web_register_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$addToSet": {"favorites": product_id}}
    )
    return {"success": True, "message": "Added to favorites"}

async def remove_favorite(product_id: str, authorization: str = Header(None)):
    user_id = get_user_id(authorization)

    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=400, detail={"success": False, "message": "Invalid product ID"})

    await _db.web_register_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$pull": {"favorites": product_id}}
    )
    return {"success": True, "message": "Removed from favorites"}

async def get_favorites(authorization: str = Header(None)):
    user_id = get_user_id(authorization)

    user = await _db.web_register_collection.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail={"success": False, "message": "User not found"})

    favorite_ids = [ObjectId(fid) for fid in user.get("favorites", []) if ObjectId.is_valid(fid)]

    if not favorite_ids:
        return {"success": True, "data": [], "total": 0}

    cursor = _db.products_collection.find({"_id": {"$in": favorite_ids}})
    products = await cursor.to_list(length=len(favorite_ids))

    return {"success": True, "data": [format_product(p) for p in products], "total": len(products)}

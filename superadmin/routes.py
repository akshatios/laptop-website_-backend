from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile
from typing import List, Optional
from jose import jwt, JWTError
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
from datetime import datetime, timezone
import math, re, asyncio, cloudinary, cloudinary.uploader

from core.config import superadmin_settings

cloudinary.config(
    cloud_name=superadmin_settings.CLOUDINARY_CLOUD_NAME,
    api_key=superadmin_settings.CLOUDINARY_API_KEY,
    api_secret=superadmin_settings.CLOUDINARY_API_SECRET,
    secure=True,
)

router = APIRouter(prefix="/api/superadmin", tags=["Superadmin"])

# ── DB ──────────────────────────────────────────────────────
import core.database as _db

def get_products_col():
    return _db.products_collection

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}


# ── Auth dependency ─────────────────────────────────────────
def verify_superadmin(token: str = Header(...)):
    try:
        payload = jwt.decode(token, superadmin_settings.ADMIN_SUGAR_VALUE, algorithms=["HS256"])
        if payload.get("role") != "superadmin":
            raise HTTPException(status_code=403, detail={"success": False, "message": "Superadmin access required"})
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail={"success": False, "message": "Invalid or expired token"})


# ── Helpers ─────────────────────────────────────────────────
def whatsapp_url(number: str) -> str:
    return f"https://wa.me/{''.join(filter(str.isdigit, number))}"

def doc_to_out(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "title": doc["title"],
        "description": doc.get("description"),
        "price": doc["price"],
        "category": doc["category"],
        "condition": doc["condition"],
        "status": doc["status"],
        "whatsapp_number": doc["whatsapp_number"],
        "whatsapp_url": whatsapp_url(doc["whatsapp_number"]),
        "images": [{"image_url": img["image_url"], "created_at": img["created_at"]} for img in doc.get("images", [])],
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }

async def upload_image(file: UploadFile) -> str:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid file type: {file.content_type}")
    content = await file.read()
    result = cloudinary.uploader.upload(content, folder="laptop-marketplace", resource_type="image")
    return result["secure_url"]


# ── Routes ──────────────────────────────────────────────────

@router.get("/stats")
async def get_stats(_: dict = Depends(verify_superadmin)):
    col = get_products_col()
    total, available, sold = await asyncio.gather(
        col.count_documents({}),
        col.count_documents({"status": "AVAILABLE"}),
        col.count_documents({"status": "SOLD"}),
    )
    pipeline = [{"$project": {"image_count": {"$size": {"$ifNull": ["$images", []]}}}}, {"$group": {"_id": None, "total": {"$sum": "$image_count"}}}]
    img_result = await col.aggregate(pipeline).to_list(length=1)
    total_images = img_result[0]["total"] if img_result else 0
    return {
        "success": True,
        "data": {
            "total_listings": total,
            "available": available,
            "sold": sold,
            "total_images": total_images,
        }
    }

@router.get("/products")
async def get_products(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    category: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    _: dict = Depends(verify_superadmin),
):
    filters = {}
    if category:
        filters["category"] = {"$regex": f"^{re.escape(category)}$", "$options": "i"}
    if status:
        filters["status"] = status
    if search:
        pattern = re.escape(search)
        filters["$or"] = [
            {"title": {"$regex": pattern, "$options": "i"}},
            {"description": {"$regex": pattern, "$options": "i"}},
        ]

    products_col = get_products_col()
    total = await products_col.count_documents(filters)
    cursor = products_col.find(filters).sort("created_at", -1).skip((page - 1) * limit).limit(limit)
    products = await cursor.to_list(length=limit)

    return {
        "success": True,
        "data": [doc_to_out(p) for p in products],
        "pagination": {
            "page": page, "limit": limit, "total": total,
            "total_pages": math.ceil(total / limit) if total else 0,
        },
    }


@router.get("/products/{product_id}")
async def get_product(product_id: str, _: dict = Depends(verify_superadmin)):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=400, detail="Invalid product ID")
    products_col = get_products_col()
    doc = await products_col.find_one({"_id": ObjectId(product_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"success": True, "data": doc_to_out(doc)}


@router.post("/products", status_code=201)
async def create_product(
    _: dict = Depends(verify_superadmin),
    title: str = Form(...),
    price: float = Form(..., gt=0),
    category: str = Form(...),
    condition: str = Form(...),
    whatsapp_number: str = Form(...),
    status: str = Form(default="AVAILABLE"),
    description: Optional[str] = Form(default=None),
    images: List[UploadFile] = File(default=[]),
):
    products_col = get_products_col()
    image_urls = [await upload_image(f) for f in images if f.filename]
    now = datetime.now(timezone.utc)
    doc = {
        "title": title, "description": description, "price": float(price),
        "category": category, "condition": condition, "status": status,
        "whatsapp_number": whatsapp_number,
        "images": [{"image_url": url, "created_at": now} for url in image_urls],
        "created_at": now, "updated_at": now,
    }
    result = await products_col.insert_one(doc)
    doc["_id"] = result.inserted_id
    return {"success": True, "message": "Product created successfully", "data": doc_to_out(doc)}


@router.put("/products/{product_id}")
async def update_product(
    product_id: str,
    _: dict = Depends(verify_superadmin),
    title: Optional[str] = Form(default=None),
    price: Optional[float] = Form(default=None),
    category: Optional[str] = Form(default=None),
    condition: Optional[str] = Form(default=None),
    whatsapp_number: Optional[str] = Form(default=None),
    status: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    images: List[UploadFile] = File(default=[]),
):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=400, detail="Invalid product ID")

    products_col = get_products_col()
    updates = {k: v for k, v in {
        "title": title, "description": description, "price": float(price) if price else None,
        "category": category, "condition": condition, "status": status,
        "whatsapp_number": whatsapp_number,
    }.items() if v is not None}

    new_files = [f for f in images if f.filename]
    if new_files:
        now = datetime.now(timezone.utc)
        updates["images"] = [{"image_url": await upload_image(f), "created_at": now} for f in new_files]

    updates["updated_at"] = datetime.now(timezone.utc)
    result = await products_col.update_one({"_id": ObjectId(product_id)}, {"$set": updates})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")

    updated = await products_col.find_one({"_id": ObjectId(product_id)})
    return {"success": True, "message": "Product updated successfully", "data": doc_to_out(updated)}


@router.delete("/products/{product_id}")
async def delete_product(product_id: str, _: dict = Depends(verify_superadmin)):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=400, detail="Invalid product ID")
    products_col = get_products_col()
    result = await products_col.delete_one({"_id": ObjectId(product_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"success": True, "message": "Product deleted successfully"}

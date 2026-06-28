# Backend Development Guide — FastAPI (Python)

## Project Overview
Second-hand electronics marketplace (TECHNOVA) — FastAPI backend serving a React frontend.

- **Base URL:** `http://10.111.80.174:8000`
- **Frontend ENV:** `VITE_API_BASE_URL=http://10.111.80.174:8000`

---

## Folder Structure

```
backend/
├── main.py
├── database.py
├── models.py
├── schemas.py
├── routers/
│   └── products.py
├── requirements.txt
└── .env
```

---

## 1. requirements.txt

```
fastapi
uvicorn[standard]
sqlalchemy
python-dotenv
pillow
python-multipart
```

---

## 2. .env

```
DATABASE_URL=sqlite:///./technova.db
```
> SQLite for local dev. Switch to PostgreSQL in production.

---

## 3. database.py

```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./technova.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---

## 4. models.py

```python
from sqlalchemy import Column, Integer, String, Float, Enum, ForeignKey
from sqlalchemy.orm import relationship
from database import Base
import enum

class ConditionEnum(str, enum.Enum):
    NEW = "NEW"
    USED = "USED"
    REFURBISHED = "REFURBISHED"

class StatusEnum(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    SOLD = "SOLD"

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    price = Column(Float, nullable=False)
    category = Column(String, nullable=False)   # Laptop | Mobile | Accessories
    condition = Column(Enum(ConditionEnum), default=ConditionEnum.USED)
    status = Column(Enum(StatusEnum), default=StatusEnum.AVAILABLE)
    whatsapp_url = Column(String, nullable=True)

    images = relationship("ProductImage", back_populates="product", cascade="all, delete")

class ProductImage(Base):
    __tablename__ = "product_images"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    image_url = Column(String, nullable=False)

    product = relationship("Product", back_populates="images")
```

---

## 5. schemas.py

```python
from pydantic import BaseModel
from typing import List, Optional
from enum import Enum

class ConditionEnum(str, Enum):
    NEW = "NEW"
    USED = "USED"
    REFURBISHED = "REFURBISHED"

class StatusEnum(str, Enum):
    AVAILABLE = "AVAILABLE"
    SOLD = "SOLD"

class ProductImageOut(BaseModel):
    id: int
    image_url: str
    class Config:
        from_attributes = True

class ProductOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    price: float
    category: str
    condition: ConditionEnum
    status: StatusEnum
    whatsapp_url: Optional[str]
    images: List[ProductImageOut] = []
    class Config:
        from_attributes = True

class ProductCreate(BaseModel):
    title: str
    description: Optional[str] = None
    price: float
    category: str
    condition: ConditionEnum = ConditionEnum.USED
    status: StatusEnum = StatusEnum.AVAILABLE
    whatsapp_url: Optional[str] = None
    image_urls: List[str] = []

class PaginatedProducts(BaseModel):
    success: bool
    data: List[ProductOut]
    total: int
    page: int
    limit: int
```

---

## 6. routers/products.py

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
from models import Product, ProductImage
from schemas import ProductCreate, ProductOut, PaginatedProducts

router = APIRouter(prefix="/api/products", tags=["products"])

@router.get("", response_model=PaginatedProducts)
def get_products(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Product)
    if category:
        query = query.filter(Product.category == category)
    total = query.count()
    products = query.offset((page - 1) * limit).limit(limit).all()
    return {"success": True, "data": products, "total": total, "page": page, "limit": limit}

@router.get("/{product_id}", response_model=dict)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"success": True, "data": ProductOut.from_orm(product)}

@router.post("", response_model=dict)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    product = Product(
        title=payload.title,
        description=payload.description,
        price=payload.price,
        category=payload.category,
        condition=payload.condition,
        status=payload.status,
        whatsapp_url=payload.whatsapp_url,
    )
    db.add(product)
    db.flush()
    for url in payload.image_urls:
        db.add(ProductImage(product_id=product.id, image_url=url))
    db.commit()
    db.refresh(product)
    return {"success": True, "data": ProductOut.from_orm(product)}

@router.put("/{product_id}", response_model=dict)
def update_product(product_id: int, payload: ProductCreate, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    for field, value in payload.dict(exclude={"image_urls"}).items():
        setattr(product, field, value)
    db.query(ProductImage).filter(ProductImage.product_id == product_id).delete()
    for url in payload.image_urls:
        db.add(ProductImage(product_id=product.id, image_url=url))
    db.commit()
    db.refresh(product)
    return {"success": True, "data": ProductOut.from_orm(product)}

@router.delete("/{product_id}", response_model=dict)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    db.delete(product)
    db.commit()
    return {"success": True, "message": "Deleted"}
```

---

## 7. main.py

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import Base, engine
from routers import products

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TECHNOVA API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # production me frontend URL daalo
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(products.router)
```

---

## API Endpoints — Summary

| Method | Endpoint | Frontend Use |
|--------|----------|-------------|
| GET | `/api/products?page=1&limit=20` | Home.jsx — all products |
| GET | `/api/products?page=1&limit=20&category=Laptop` | Home.jsx — category filter |
| GET | `/api/products/{id}` | ProductDetail.jsx |
| POST | `/api/products` | Add new product (admin) |
| PUT | `/api/products/{id}` | Edit product (admin) |
| DELETE | `/api/products/{id}` | Delete product (admin) |

---

## Categories (Frontend se match karo)

```
All, Laptop, Mobile, Accessories
```
> CategoryFilter.jsx mein yahi 4 categories hain — DB mein same string daalna.

---

## Product Response Shape (Frontend expects)

```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "title": "MacBook Pro M2",
      "description": "...",
      "price": 85000.0,
      "category": "Laptop",
      "condition": "USED",
      "status": "AVAILABLE",
      "whatsapp_url": "https://wa.me/91XXXXXXXXXX",
      "images": [
        { "id": 1, "image_url": "https://..." }
      ]
    }
  ]
}
```

---

## Setup & Run

```bash
# 1. Virtual environment
python -m venv venv
venv\Scripts\activate          # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Server `http://10.111.80.174:8000` pe start hoga — frontend ka `.env` match karega.

---

## Swagger Docs

`http://10.111.80.174:8000/docs` — auto-generated API docs

---

## Seed Data (Optional — test ke liye)

```python
# seed.py
from database import SessionLocal
from models import Product, ProductImage, ConditionEnum, StatusEnum

db = SessionLocal()

p = Product(
    title="Dell Latitude 5490",
    description="i5 8th gen, 8GB RAM, 256GB SSD",
    price=22000,
    category="Laptop",
    condition=ConditionEnum.USED,
    status=StatusEnum.AVAILABLE,
    whatsapp_url="https://wa.me/91XXXXXXXXXX"
)
db.add(p)
db.flush()
db.add(ProductImage(product_id=p.id, image_url="https://your-image-url.com/laptop.jpg"))
db.commit()
print("Seeded!")
```

```bash
python seed.py
```

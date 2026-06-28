from fastapi import APIRouter
from Products.views.get_products import get_products
from Products.views.get_product import get_product
from Products.views.search_products import search_products

products_router = APIRouter(prefix="/api/products", tags=["products"])

products_router.add_api_route("", get_products, methods=["GET"])
products_router.add_api_route("/search", search_products, methods=["GET"])
products_router.add_api_route("/{product_id}", get_product, methods=["GET"])

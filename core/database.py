from motor.motor_asyncio import AsyncIOMotorClient
from core.config import db_settings
import certifi

client: AsyncIOMotorClient = None
db = None

products_collection = None
otp_collection = None
web_register_collection = None


async def connect_db():
    global client, db, products_collection, otp_collection, web_register_collection
    client = AsyncIOMotorClient(
        db_settings.MONGODB_URI,
        serverSelectionTimeoutMS=10000,
        tlsCAFile=certifi.where(),
    )
    db = client[db_settings.DB_NAME]
    products_collection = db["products"]
    otp_collection = db["otps"]
    web_register_collection = db["web_register"]


async def close_db():
    global client
    if client:
        client.close()

from fastapi import HTTPException
import core.database as _db
from schemas import GoogleLoginRequest
from jose import jwt
from datetime import datetime, timedelta
from core.config import auth_settings
import httpx

def create_token(user_id: str):
    payload = {"sub": user_id, "exp": datetime.utcnow() + timedelta(days=7)}
    return jwt.encode(payload, auth_settings.JWT_SECRET, algorithm="HS256")

async def google_login(payload: GoogleLoginRequest):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {payload.token}"}
        )

    if response.status_code != 200:
        raise HTTPException(status_code=401, detail={"success": False, "message": "Invalid Google token"})

    info = response.json()
    email = info.get("email")
    full_name = info.get("name", "")

    user = await _db.web_register_collection.find_one({"email": email})
    if not user:
        result = await _db.web_register_collection.insert_one({
            "full_name": full_name,
            "email": email,
            "mobile": None,
            "password": None,
            "auth_provider": "google"
        })
        user_id = str(result.inserted_id)
    else:
        user_id = str(user["_id"])

    token = create_token(user_id)
    return {
        "success": True,
        "token": token,
        "user": {"id": user_id, "full_name": full_name, "email": email}
    }

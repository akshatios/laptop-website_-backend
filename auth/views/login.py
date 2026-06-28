from fastapi import HTTPException
import core.database as _db
from schemas import LoginRequest
import bcrypt
from jose import jwt
from datetime import datetime, timedelta
from core.config import auth_settings, superadmin_settings

def create_token(user_id: str):
    payload = {"sub": user_id, "exp": datetime.utcnow() + timedelta(days=7)}
    return jwt.encode(payload, auth_settings.JWT_SECRET, algorithm="HS256")

def create_superadmin_token():
    payload = {
        "id": "superadmin",
        "role": "superadmin",
        "token_version": 0,
        "exp": datetime.utcnow() + timedelta(days=7),
    }
    return jwt.encode(payload, superadmin_settings.ADMIN_SUGAR_VALUE, algorithm="HS256")

async def login(payload: LoginRequest):
    if payload.identifier == superadmin_settings.SUPERADMIN_EMAIL:
        if payload.password != superadmin_settings.SUPERADMIN_PASSWORD:
            raise HTTPException(status_code=401, detail={"success": False, "message": "Invalid credentials"})
        token = create_superadmin_token()
        return {
            "success": True,
            "token": token,
            "user": {"id": "superadmin", "full_name": "Super Admin", "email": superadmin_settings.SUPERADMIN_EMAIL, "role": "superadmin"}
        }

    user = await _db.web_register_collection.find_one({
        "$or": [{"email": payload.identifier}, {"mobile": payload.identifier}]
    })
    if not user or not bcrypt.checkpw(payload.password.encode(), user.get("password", "").encode()):
        raise HTTPException(status_code=401, detail={"success": False, "message": "Invalid credentials"})

    token = create_token(str(user["_id"]))
    return {
        "success": True,
        "token": token,
        "user": {"id": str(user["_id"]), "full_name": user["full_name"], "email": user["email"]}
    }

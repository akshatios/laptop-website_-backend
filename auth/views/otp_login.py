from fastapi import HTTPException
import core.database as _db
from schemas import OTPSendRequest, OTPVerifyRequest
from jose import jwt
from datetime import datetime, timedelta
from core.config import auth_settings
import random

def create_token(user_id: str):
    payload = {"sub": user_id, "exp": datetime.utcnow() + timedelta(days=7)}
    return jwt.encode(payload, auth_settings.JWT_SECRET, algorithm="HS256")

async def send_otp(payload: OTPSendRequest):
    user = await _db.web_register_collection.find_one({"mobile": payload.mobile})
    if not user:
        raise HTTPException(status_code=404, detail={"success": False, "message": "Mobile not registered"})

    otp = str(random.randint(100000, 999999))
    expires_at = datetime.utcnow() + timedelta(minutes=5)

    await _db.otp_collection.update_one(
        {"mobile": payload.mobile},
        {"$set": {"otp": otp, "expires_at": expires_at}},
        upsert=True
    )

    print(f"OTP for {payload.mobile}: {otp}")
    return {"success": True, "message": "OTP sent successfully"}

async def verify_otp(payload: OTPVerifyRequest):
    record = await _db.otp_collection.find_one({"mobile": payload.mobile})
    if not record:
        raise HTTPException(status_code=400, detail={"success": False, "message": "OTP not found"})
    if record["otp"] != payload.otp:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Invalid OTP"})
    if datetime.utcnow() > record["expires_at"]:
        raise HTTPException(status_code=400, detail={"success": False, "message": "OTP expired"})

    await _db.otp_collection.delete_one({"mobile": payload.mobile})
    user = await _db.web_register_collection.find_one({"mobile": payload.mobile})
    token = create_token(str(user["_id"]))
    return {
        "success": True,
        "token": token,
        "user": {"id": str(user["_id"]), "full_name": user["full_name"], "email": user["email"]}
    }

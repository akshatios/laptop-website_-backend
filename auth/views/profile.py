from fastapi import HTTPException, Header
import core.database as _db
from schemas import UpdateProfileRequest, ChangeEmailSendOTPRequest, ChangeEmailVerifyOTPRequest
from core.config import auth_settings
from jose import jwt, JWTError
from bson import ObjectId
import bcrypt
import random
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText

def get_user_id(authorization: str) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail={"success": False, "message": "Token not provided"})
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, auth_settings.JWT_SECRET, algorithms=["HS256"])
        return payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail={"success": False, "message": "Invalid or expired token"})

async def send_email_otp(email: str, otp: str):
    msg = MIMEText(f"Your TECHNOVA email change OTP is: {otp}\n\nValid for 5 minutes.")
    msg["Subject"] = "TECHNOVA - Email Change Verification"
    msg["From"] = auth_settings.SMTP_EMAIL
    msg["To"] = email
    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.ehlo()
            server.starttls()
            server.login(auth_settings.SMTP_EMAIL, auth_settings.SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        raise HTTPException(status_code=500, detail={"success": False, "message": f"Failed to send email: {str(e)}"})

async def get_profile(authorization: str = Header(None)):
    user_id = get_user_id(authorization)
    user = await _db.web_register_collection.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail={"success": False, "message": "User not found"})
    return {
        "success": True,
        "user": {
            "id": str(user["_id"]),
            "full_name": user.get("full_name"),
            "email": user.get("email"),
            "mobile": user.get("mobile"),
            "auth_provider": user.get("auth_provider")
        }
    }

async def update_profile(payload: UpdateProfileRequest, authorization: str = Header(None)):
    user_id = get_user_id(authorization)
    user = await _db.web_register_collection.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail={"success": False, "message": "User not found"})

    updates = {}
    if payload.full_name:
        updates["full_name"] = payload.full_name
    if payload.new_password:
        if not payload.current_password:
            raise HTTPException(status_code=400, detail={"success": False, "message": "Current password required"})
        if not bcrypt.checkpw(payload.current_password.encode(), user["password"].encode()):
            raise HTTPException(status_code=400, detail={"success": False, "message": "Current password is incorrect"})
        updates["password"] = bcrypt.hashpw(payload.new_password.encode(), bcrypt.gensalt()).decode()

    if not updates:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Nothing to update"})

    await _db.web_register_collection.update_one({"_id": ObjectId(user_id)}, {"$set": updates})
    updated = await _db.web_register_collection.find_one({"_id": ObjectId(user_id)})
    return {
        "success": True,
        "message": "Profile updated successfully",
        "user": {"id": user_id, "full_name": updated["full_name"], "email": updated["email"]}
    }

async def change_email_send_otp(payload: ChangeEmailSendOTPRequest, authorization: str = Header(None)):
    user_id = get_user_id(authorization)
    existing = await _db.web_register_collection.find_one({"email": payload.new_email})
    if existing:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Email already in use"})

    otp = str(random.randint(100000, 999999))
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    await _db.otp_collection.update_one(
        {"user_id": user_id, "type": "email_change"},
        {"$set": {"otp": otp, "expires_at": expires_at, "new_email": payload.new_email}},
        upsert=True
    )
    await send_email_otp(payload.new_email, otp)
    return {"success": True, "message": "OTP sent to new email"}

async def change_email_verify_otp(payload: ChangeEmailVerifyOTPRequest, authorization: str = Header(None)):
    user_id = get_user_id(authorization)
    record = await _db.otp_collection.find_one({"user_id": user_id, "type": "email_change"})
    if not record:
        raise HTTPException(status_code=400, detail={"success": False, "message": "OTP not found"})
    if record["otp"] != payload.otp:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Invalid OTP"})
    if datetime.utcnow() > record["expires_at"]:
        await _db.otp_collection.delete_one({"user_id": user_id, "type": "email_change"})
        raise HTTPException(status_code=400, detail={"success": False, "message": "OTP expired"})
    if record["new_email"] != payload.new_email:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Email mismatch"})

    await _db.web_register_collection.update_one({"_id": ObjectId(user_id)}, {"$set": {"email": payload.new_email}})
    await _db.otp_collection.delete_one({"user_id": user_id, "type": "email_change"})
    return {"success": True, "message": "Email updated successfully"}

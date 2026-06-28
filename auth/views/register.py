from fastapi import HTTPException
import core.database as _db
from schemas import RegisterSendOTPRequest, RegisterVerifyOTPRequest
from core.config import auth_settings
import bcrypt
import random
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText

def generate_otp():
    return str(random.randint(100000, 999999))

async def send_email_otp(email: str, otp: str):
    msg = MIMEText(f"Your TECHNOVA verification OTP is: {otp}\n\nValid for 5 minutes.")
    msg["Subject"] = "TECHNOVA - Email Verification OTP"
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

async def send_register_otp(payload: RegisterSendOTPRequest):
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Passwords do not match"})

    existing = await _db.web_register_collection.find_one({
        "$or": [{"email": payload.email}, {"mobile": payload.mobile}]
    })
    if existing:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Email or mobile already registered"})

    otp = generate_otp()
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    hashed = bcrypt.hashpw(payload.password.encode(), bcrypt.gensalt()).decode()

    await _db.otp_collection.update_one(
        {"email": payload.email},
        {"$set": {
            "otp": otp,
            "expires_at": expires_at,
            "pending_user": {
                "full_name": payload.full_name,
                "email": payload.email,
                "mobile": payload.mobile,
                "password": hashed,
                "auth_provider": "local"
            }
        }},
        upsert=True
    )

    if payload.via == "mobile":
        print(f"OTP for {payload.mobile}: {otp}")
    else:
        await send_email_otp(payload.email, otp)

    return {"success": True, "message": f"OTP sent to your {'mobile' if payload.via == 'mobile' else 'email'}"}

async def verify_register_otp(payload: RegisterVerifyOTPRequest):
    if not payload.email and not payload.mobile:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Email or mobile required"})

    query = {"email": payload.email} if payload.email else {"pending_user.mobile": payload.mobile}
    record = await _db.otp_collection.find_one(query)

    if not record:
        raise HTTPException(status_code=400, detail={"success": False, "message": "OTP not found, please register again"})

    if record["otp"] != payload.otp:
        raise HTTPException(status_code=400, detail={"success": False, "message": "Invalid OTP"})

    if datetime.utcnow() > record["expires_at"]:
        await _db.otp_collection.delete_one(query)
        raise HTTPException(status_code=400, detail={"success": False, "message": "OTP expired, please register again"})

    result = await _db.web_register_collection.insert_one(record["pending_user"])
    await _db.otp_collection.delete_one(query)

    return {"success": True, "message": "Account created successfully", "user_id": str(result.inserted_id)}

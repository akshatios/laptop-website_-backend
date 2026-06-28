from pydantic import BaseModel, EmailStr
from typing import List, Optional
from enum import Enum

# --- Product Schemas ---

class ConditionEnum(str, Enum):
    NEW = "NEW"
    USED = "USED"
    REFURBISHED = "REFURBISHED"

class StatusEnum(str, Enum):
    AVAILABLE = "AVAILABLE"
    SOLD = "SOLD"

class ProductImageOut(BaseModel):
    id: str
    image_url: str

class ProductOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    price: float
    category: str
    condition: ConditionEnum
    status: StatusEnum
    whatsapp_url: Optional[str] = None
    images: List[ProductImageOut] = []

# --- Auth Schemas ---

class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    mobile: str
    password: str
    confirm_password: str

class RegisterSendOTPRequest(BaseModel):
    full_name: str
    email: EmailStr
    mobile: str
    password: str
    confirm_password: str
    via: str = "email"  # "email" or "mobile"

class RegisterVerifyOTPRequest(BaseModel):
    email: Optional[EmailStr] = None
    mobile: Optional[str] = None
    otp: str

class LoginRequest(BaseModel):
    identifier: str
    password: str

class OTPSendRequest(BaseModel):
    mobile: str

class OTPVerifyRequest(BaseModel):
    mobile: str
    otp: str

class GoogleLoginRequest(BaseModel):
    token: str

# --- Profile Schemas ---

class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None

class ChangeEmailSendOTPRequest(BaseModel):
    new_email: EmailStr

class ChangeEmailVerifyOTPRequest(BaseModel):
    new_email: EmailStr
    otp: str

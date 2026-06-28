from pydantic_settings import BaseSettings

class DatabaseSettings(BaseSettings):
    MONGODB_URI: str
    DB_NAME: str
    class Config:
        env_file = ".env"
        extra = "ignore"

class AuthSettings(BaseSettings):
    JWT_SECRET: str
    GOOGLE_CLIENT_ID: str
    SMTP_EMAIL: str
    SMTP_PASSWORD: str
    class Config:
        env_file = ".env"
        extra = "ignore"

class SuperAdminSettings(BaseSettings):
    SUPERADMIN_EMAIL: str = "superadmin@gmail.com"
    SUPERADMIN_PASSWORD: str = "superadmin123"
    ADMIN_SUGAR_VALUE: str = "your-super-secret-key-change-in-production-min-32-chars"
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    class Config:
        env_file = ".env"
        extra = "ignore"

db_settings = DatabaseSettings()
auth_settings = AuthSettings()
superadmin_settings = SuperAdminSettings()

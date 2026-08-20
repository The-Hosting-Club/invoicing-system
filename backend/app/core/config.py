"""
Application configuration.
All secrets from environment variables.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""
    
    # App
    APP_NAME: str = "Invoicing System"
    APP_ENV: str = "production"
    SECRET_KEY: str
    API_KEY_SALT: str
    
    # Database
    DATABASE_URL: str
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 480
    
    # Admin
    ADMIN_EMAIL: str
    ADMIN_PASSWORD: str
    
    # KrossBooking
    KROSS_API_KEY: Optional[str] = None
    KROSS_HOTEL_ID: Optional[str] = None
    KROSS_USERNAME: Optional[str] = None
    KROSS_PASSWORD: Optional[str] = None
    
    # Google
    GOOGLE_DRIVE_CREDENTIALS_JSON: Optional[str] = None
    GOOGLE_DRIVE_FOLDER_ID: Optional[str] = None
    GOOGLE_SHEETS_SPREADSHEET_ID: Optional[str] = None
    GOOGLE_SHEETS_SHEET_NAME: str = "Invoices"
    
    # Storage
    STORAGE_BACKEND: str = "local"
    S3_ENDPOINT: Optional[str] = None
    S3_ACCESS_KEY: Optional[str] = None
    S3_SECRET_KEY: Optional[str] = None
    S3_BUCKET: str = "invoicing"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

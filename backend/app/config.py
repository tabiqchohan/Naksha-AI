import os
import secrets
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "NakshaAI Core API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "https://naksha-ai.vercel.app")
    BACKEND_CORS_ORIGINS: str = os.getenv("BACKEND_CORS_ORIGINS", "")
    RATE_LIMIT_AUTH_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_AUTH_PER_MINUTE", "30"))
    RATE_LIMIT_API_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_API_PER_MINUTE", "120"))
    MAX_REQUEST_BODY_BYTES: int = int(os.getenv("MAX_REQUEST_BODY_BYTES", "1048576"))
    AI_PROVIDER_TIMEOUT_SECONDS: float = float(os.getenv("AI_PROVIDER_TIMEOUT_SECONDS", "8"))
    AI_PROVIDER_MAX_ATTEMPTS: int = int(os.getenv("AI_PROVIDER_MAX_ATTEMPTS", "2"))
    AI_TOTAL_TIMEOUT_SECONDS: float = float(os.getenv("AI_TOTAL_TIMEOUT_SECONDS", "20"))
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "5"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    DB_POOL_TIMEOUT_SECONDS: int = int(os.getenv("DB_POOL_TIMEOUT_SECONDS", "30"))
    DB_POOL_RECYCLE_SECONDS: int = int(os.getenv("DB_POOL_RECYCLE_SECONDS", "1800"))

    # LLM API Keys (Free Tiers Supported)
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY", "")
    GROQ_API_KEY: Optional[str] = os.getenv("GROQ_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    # Auth
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")

    # Payments
    STRIPE_SECRET_KEY: Optional[str] = os.getenv("STRIPE_SECRET_KEY", "")
    STRIPE_PUBLISHABLE_KEY: Optional[str] = os.getenv("STRIPE_PUBLISHABLE_KEY", "")
    JAZZCASH_MERCHANT_ID: Optional[str] = os.getenv("JAZZCASH_MERCHANT_ID", "")
    EASYPAISA_MERCHANT_ID: Optional[str] = os.getenv("EASYPAISA_MERCHANT_ID") or os.getenv("EASYPAYSA_MERCHANT_ID", "")
    SUBSCRIPTIONS_ENABLED: bool = os.getenv("SUBSCRIPTIONS_ENABLED", "false").lower() == "true"

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./nakshai.db")

    # Defaults
    DEFAULT_RATE_PKR_PER_SQFT: float = 3200.0  # Current standard grey structure rate
    PKR_TO_USD_RATE: float = 278.0

    @property
    def cors_origins(self) -> list[str]:
        origins = [
            "https://naksha-ai.vercel.app",
            "http://localhost:3000",
            "http://localhost:5173",
        ]
        raw = (self.BACKEND_CORS_ORIGINS or "").strip()
        if raw:
            for origin in raw.split(","):
                value = origin.strip().rstrip("/")
                if value:
                    origins.append(value)
        if self.FRONTEND_URL:
            origins.append(self.FRONTEND_URL.rstrip("/"))
        # Keep explicit Vercel preview compatibility for this project only.
        origins.append("https://naksha-ai-xyz.vercel.app")
        return list(dict.fromkeys(origins))

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @model_validator(mode="after")
    def validate_production_secret(self):
        env = (self.ENVIRONMENT or "").strip().lower()
        key = (self.SECRET_KEY or "").strip()
        if env == "production":
            if not key:
                raise ValueError("SECRET_KEY must be configured when ENVIRONMENT=production")
            if len(key) < 32:
                raise ValueError("SECRET_KEY must be at least 32 characters when ENVIRONMENT=production")
        else:
            if not key:
                self.SECRET_KEY = secrets.token_urlsafe(48)
            else:
                self.SECRET_KEY = key
        return self

    model_config = SettingsConfigDict(env_file=".env", extra="allow")

settings = Settings()

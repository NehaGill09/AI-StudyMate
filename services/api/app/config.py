from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI StudyMate API"
    app_env: str = "development"
    app_secret_key: str = "unsafe-development-key-change-me"
    database_url: str = "sqlite:///./studymate.db"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    ai_provider: str = "disabled"
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    max_upload_mb: int = 20
    access_token_minutes: int = 60
    auth_cookie_secure: bool = False
    auth_cookie_samesite: str = "lax"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @model_validator(mode="after")
    def validate_production_security(self):
        if self.app_env.lower() == "production":
            if len(self.app_secret_key) < 32 or self.app_secret_key == "unsafe-development-key-change-me":
                raise ValueError("APP_SECRET_KEY must be a unique secret of at least 32 characters in production")
            if not self.auth_cookie_secure:
                raise ValueError("AUTH_COOKIE_SECURE must be true in production")
            if not self.allowed_origins or any(origin == "*" or not origin.startswith("https://") for origin in self.allowed_origins):
                raise ValueError("Production CORS_ORIGINS must contain only explicit HTTPS origins")
            if self.auth_cookie_samesite.lower() not in {"lax", "strict", "none"}:
                raise ValueError("AUTH_COOKIE_SAMESITE must be lax, strict, or none")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

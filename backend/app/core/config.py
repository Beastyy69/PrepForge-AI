# ===== Yeh file kya karti hai =====
# Saari settings yahan hain. Values .env file se aati hain (secrets code me nahi likhte).
# Kahin bhi setting chahiye to: from app.core.config import settings

"""Configuration loaded from environment variables (backend/.env).

Secrets kabhi code me hardcode nahi karne - sab .env se aate hain.
"""

from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = API_DIR / ".env"


# Har field = ek setting. .env me same naam (CAPITAL letters) se value di ja sakti hai.
class Settings(BaseSettings):
    """Application settings with safe development defaults."""

    app_name: str = "PrepForge AI"
    environment: str = "development"  # development | test | production
    log_level: str = "INFO"

    # --- PostgreSQL ---
    # PostgreSQL database ki details.
    database_host: str = "localhost"
    database_port: int = 5432
    database_user: str = "postgres"
    database_password: str = "12345"
    database_name: str = "prepforge_ai_dev"
    test_database_name: str = "prepforge_ai_test"

    # --- Auth ---
    # Login token (JWT) sign karne ki secret key.
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60 * 8
    auth_cookie_name: str = "pf_access"
    auth_cookie_secure: bool = False  # set true behind HTTPS in production

    # --- HTTP ---
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    rate_limit_auth_per_minute: int = 10
    rate_limit_ai_per_minute: int = 30

    model_config = SettingsConfigDict(env_file=ENV_PATH, env_file_encoding="utf-8", extra="ignore")

    # Database ka connection URL banata hai (password ko safe tareeke se encode karke).
    def database_url(self, name: str | None = None) -> str:
        password = quote_plus(self.database_password)
        db = name or self.database_name
        return (
            f"postgresql+psycopg://{self.database_user}:{password}"
            f"@{self.database_host}:{self.database_port}/{db}"
        )

    # Production (asli live server) hai ya nahi.
    @property
    def is_production(self) -> bool:
        return self.environment == "production"


# Settings ek hi baar load hoti hain aur cache ho jaati hain.
@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

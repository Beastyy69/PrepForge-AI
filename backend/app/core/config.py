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
from prepforge_ai.config import AISettings, use_settings
from pydantic_settings import SettingsConfigDict

API_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = API_DIR / ".env"


# Har field = ek setting. .env me same naam (CAPITAL letters) se value di ja sakti hai.
class Settings(AISettings):
    """Application settings with safe development defaults (AI settings inherited)."""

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

    # --- Forgot password (migration 0013) ---
    # Reset link = FRONTEND_URL/reset-password?token=... ; link ek baar chalta hai aur itne minute me expire.
    frontend_url: str = "http://localhost:3000"
    password_reset_minutes: int = Field(default=30, ge=5, le=24 * 60)
    rate_limit_reset_per_hour: int = 5  # per email address

    # --- Email (reset links) ---
    # console = link API log me print (sirf development; production me band) | memory = tests
    # brevo / resend = HTTP API (Render free plan SMTP ports block karta hai) | smtp = koi bhi SMTP server
    # none = email band: admin console se reset link banake user ko do.
    email_provider: str = "console"
    email_from: str = ""  # e.g. "PrepForge AI <no-reply@yourdomain.com>" - provider pe verified sender
    email_api_key: str = ""  # brevo / resend API key
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""

    # --- HTTP ---
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    rate_limit_auth_per_minute: int = 10
    rate_limit_ai_per_minute: int = 30

    # --- Uploads ---
    max_resume_bytes: int = 5 * 1024 * 1024
    max_resume_pages: int = 10
    max_audio_bytes: int = 10 * 1024 * 1024

    # AI provider settings (LLM, embeddings, rerank, STT, answer search) come from
    # AISettings in ai-service/prepforge_ai/config.py.

    # --- Vector index (Qdrant) ---
    # Qdrant = vector search database. Khaali ho to local folder me chalta hai.
    qdrant_url: str = ""  # empty => embedded local mode at qdrant_path
    qdrant_api_key: str = ""
    qdrant_path: str = str(API_DIR / "storage" / "qdrant")
    # Server start pe index khaali mile to khud bana do (background me).
    search_auto_index: bool = True

    # --- Code execution ---
    # wandbox = free public runner (no key) | judge0 = self-hosted or RapidAPI Judge0 (settings below)
    code_runner: str = "judge0"
    wandbox_url: str = "https://wandbox.org"

    # --- Judge0 ---
    # Judge0 = code chalane wali safe sandbox. Khaali ho to coding run band rahega.
    judge0_url: str = ""  # empty => coding execution is shown as unavailable
    judge0_auth_token: str = ""
    # Hosted Judge0 on RapidAPI: key set => JUDGE0_URL defaults to https://<host>
    judge0_rapidapi_key: str = ""
    judge0_rapidapi_host: str = "judge0-ce.p.rapidapi.com"

    # --- Question pool batches (migration 0005) ---
    # Naya batch sirf tab jab active batch ke itne questions users ko mil chuke hon.
    question_batch_size: int = 675
    question_batch_threshold: float = Field(default=0.9, gt=0, le=1)
    question_pool_ai_ratio: float = Field(default=0.7, gt=0, lt=1)  # 70% AI / 30% authentic
    question_batch_auto_generate: bool = True  # attempt ke baad threshold check -> background next-batch
    question_batch_generate_ai: bool = True  # next-batch me AI generator se kami poori karo (NVIDIA key chahiye)
    # Authentic kam pade to documented pattern topics se naye authentic (pattern-based, auto-generated) banao.
    question_batch_generate_authentic: bool = True
    # Match na mile to bhi one-off naya question kabhi nahi banta (sirf log). True = admin ne explicitly chaha.
    question_pool_allow_one_off: bool = False

    # --- Practice tests: negative marking per attempt ---
    # Har naye template/company test attempt pe randomly decide: negative marking hogi ya nahi.
    practice_random_negative_marking: bool = True
    practice_negative_marking_chance: float = Field(default=0.5, ge=0, le=1)
    practice_negative_marks: float = Field(default=0.25, gt=0, le=10)  # jab template ka apna value 0 ho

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
# AI package (prepforge_ai) bhi yahi settings object padhega.
use_settings(settings)

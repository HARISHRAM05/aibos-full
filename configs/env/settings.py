from pydantic_settings import BaseSettings
from typing import List
import json


class Settings(BaseSettings):

    # ── App ───────────────────────────────────────────────────────────────────
    APP_NAME: str          = 'AI-BOS'
    APP_VERSION: str       = '2.0.0'
    ENVIRONMENT: str       = 'development'
    API_PREFIX: str        = '/api/v1'
    LOG_LEVEL: str         = 'INFO'
    APP_DOMAIN: str        = 'yourdomain.com'
    DEBUG: bool            = False

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str      = 'postgresql+asyncpg://postgres:password@localhost:5432/aibos'
    REDIS_URL: str         = 'redis://localhost:6379/0'
    QDRANT_URL: str        = 'http://localhost:6333'
    REDIS_STREAM_NAME: str = 'aibos_task_queue'

    # Phase 3 Fix 3 — Safe default: never silently delete queued jobs on restart
    # Set to true in .env for local development only
    CLEAR_QUEUE_ON_START: bool = False

    # ── Auth & Security ───────────────────────────────────────────────────────
    JWT_SECRET: str                      = 'change-this-minimum-32-char-secret'
    JWT_EXPIRY_HOURS: int                = 24
    GOOGLE_CLIENT_ID: str                = ''
    GOOGLE_CLIENT_SECRET: str            = ''
    REDIRECT_URI: str                    = ''
    JWT_ALGORITHM: str                   = 'HS256'
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int   = 7
    ALLOWED_ORIGINS: List[str]           = ['http://localhost:3000']
    METRICS_SECRET_TOKEN: str            = 'change-this-metrics-token'

    # ── AI / LLM ──────────────────────────────────────────────────────────────
    GEMINI_API_KEY: str            = ''
    OPENAI_API_KEY: str            = ''
    ANTHROPIC_API_KEY: str         = ''
    LLM_TIMEOUT_SECONDS: int       = 30
    LLM_MAX_RETRIES: int           = 3
    COST_BUDGET_USD_MONTHLY: float = 50.0

    # ── Meta / WhatsApp / Instagram / Facebook (Phase 2) ─────────────────────
    META_APP_SECRET: str               = ''
    META_WEBHOOK_VERIFY_TOKEN: str     = ''
    WHATSAPP_PHONE_NUMBER_ID: str      = ''
    WHATSAPP_ACCESS_TOKEN: str         = ''
    WHATSAPP_BUSINESS_ACCOUNT_ID: str  = ''
    INSTAGRAM_BUSINESS_ACCOUNT_ID: str = ''
    INSTAGRAM_ACCESS_TOKEN: str        = ''
    FACEBOOK_PAGE_ACCESS_TOKEN: str    = ''
    FACEBOOK_PAGE_ID: str              = ''

    # ── SendGrid Email (Phase 2) ──────────────────────────────────────────────
    SENDGRID_API_KEY: str   = ''
    EMAIL_FROM_ADDRESS: str = 'noreply@yourdomain.com'
    EMAIL_FROM_NAME: str    = 'AI-BOS'

    # Legacy SMTP — for OTP emails (existing system)
    SMTP_HOST: str     = 'smtp.gmail.com'
    SMTP_PORT: int     = 587
    SMTP_USER: str     = ''
    SMTP_PASSWORD: str = ''
    EMAIL_FROM: str    = ''

    # ── Apollo (Phase 2) ──────────────────────────────────────────────────────
    APOLLO_API_KEY: str  = ''
    APOLLO_BASE_URL: str = 'https://api.apollo.io/v1'

    # ── Stripe (Phase 2) ──────────────────────────────────────────────────────
    STRIPE_SECRET_KEY: str      = ''
    STRIPE_WEBHOOK_SECRET: str  = ''
    STRIPE_PUBLISHABLE_KEY: str = ''

    # ── Google Calendar (Phase 2) ─────────────────────────────────────────────
    GOOGLE_CALENDAR_ID: str       = ''
    GOOGLE_CREDENTIALS_JSON: str  = '{}'
    GOOGLE_TOKEN_JSON: str        = '{}'
    MEETING_DURATION_MINUTES: int = 30
    MEETING_BUFFER_MINUTES: int   = 15

    # ── Twilio SMS (Phase 2) ──────────────────────────────────────────────────
    TWILIO_ACCOUNT_SID: str  = ''
    TWILIO_AUTH_TOKEN: str   = ''
    TWILIO_PHONE_NUMBER: str = ''
    OWNER_PHONE_NUMBER: str  = ''

    # ── Vault ─────────────────────────────────────────────────────────────────
    VAULT_URL: str   = 'http://localhost:8200'
    VAULT_TOKEN: str = ''

    # ── Monitoring ────────────────────────────────────────────────────────────
    SENTRY_DSN: str             = ''
    GRAFANA_ADMIN_PASSWORD: str = 'change-this-before-production'

    # ── Search ────────────────────────────────────────────────────────────────
    SEARXNG_URL: str = 'http://localhost:8080'

    class Config:
        env_file = '.env'
        env_file_encoding = 'utf-8'
        # Ignore any extra variables in .env that are not defined above
        extra = 'ignore'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Parse ALLOWED_ORIGINS if it comes in as a JSON string from .env
        if isinstance(self.ALLOWED_ORIGINS, str):
            try:
                self.ALLOWED_ORIGINS = json.loads(self.ALLOWED_ORIGINS)
            except Exception:
                self.ALLOWED_ORIGINS = [self.ALLOWED_ORIGINS]


settings = Settings()
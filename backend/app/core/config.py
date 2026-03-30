from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"

    # Database
    DATABASE_URL: str

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # OpenAI
    OPENAI_API_KEY: str = ""

    # Meta / WhatsApp
    META_VERIFY_TOKEN: str = ""
    META_APP_SECRET: str = ""
    META_PHONE_NUMBER_ID: str = ""

    # Cloudflare R2
    CLOUDFLARE_R2_BUCKET: str = "agentcrm"
    CLOUDFLARE_R2_ACCESS_KEY: str = ""
    CLOUDFLARE_R2_SECRET_KEY: str = ""
    CLOUDFLARE_R2_ENDPOINT: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

from pydantic import ConfigDict
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    PROJECT_NAME: str = "MianMianMaster Backend"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "your-super-secret-key-for-jwt-and-passwords"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days

    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "mianmian"
    POSTGRES_PORT: str = "5432"

    # 本地开发可选：设置后优先使用（如 sqlite:///./mianmian_local.db）
    DATABASE_URL: Optional[str] = None

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # AI Interview LLM default channels (optional; frontend settings can override)
    SMART_LLM_API_KEY: Optional[str] = None
    SMART_LLM_BASE_URL: str = "https://api.openai.com/v1"
    SMART_LLM_MODEL: str = "gpt-4o-mini"

    FAST_LLM_API_KEY: Optional[str] = None
    FAST_LLM_BASE_URL: str = "https://api.openai.com/v1"
    FAST_LLM_MODEL: str = "gpt-4o-mini"

    VOICE_LLM_API_KEY: Optional[str] = None
    VOICE_LLM_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    VOICE_LLM_MODEL: str = "qwen3-omni-flash-2025-12-01"

    model_config = ConfigDict(case_sensitive=True, env_file=".env", extra="ignore")


settings = Settings()

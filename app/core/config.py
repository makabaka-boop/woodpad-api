from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "木版拓包领还与墨垫损耗管理系统"
    PROJECT_VERSION: str = "1.0.0"

    SQLALCHEMY_DATABASE_URL: str = "sqlite:///./woodblock.db"
    TEST_DATABASE_URL: str = "sqlite:///./test.db"

    SECRET_KEY: str = "your-secret-key-here-change-in-production-please-1234567890"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_PASSWORD: str = "admin123"

    RETURN_OVERDUE_HOURS: int = 4
    HIGH_LOSS_THRESHOLD: int = 3
    INK_RECHECK_HOURS: int = 24
    DEFAULT_RESERVATION_ENABLED: bool = True
    DEFAULT_MAX_RESERVE_MINUTES: int = 60

    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8097

    class Config:
        env_file = ".env"


settings = Settings()

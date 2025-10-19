from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    # Core environment variables
    API_KEY: str = os.getenv("API_KEY","tempkey")
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY","tempsecret")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES",30) )
    ALGORITHM: str = os.getenv("ALGORITHM","HS256")

    # 	Sets default if .env doesn't specify
    ALLOWED_ORIGINS: List[str] = os.getenv("ALLOWED_ORIGINS", "http://localhost").split(",")
    LOG_DIR: str = os.getenv("LOG_DIR","logs" )
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")    # Options: DEBUG, INFO, WARNING, ERROR
    DEBUG: bool = False
    ENV: str = "development"          # Options: development, production
    LOG_FILE_NAME : str = os.getenv("LOG_FILE_NAME","iamapi.log")
    LOG_BACKUP_COUNT : int = int(os.getenv("LOG_BACKUP_COUNT", 3))
    LOG_MAX_SIZE_MB : int = int(os.getenv("LOG_MAX_SIZE_MB", 5))

    # mongo db settings
    MONGO_URL: str = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    MONGO_DB_NAME: str = os.getenv("MONGO_DB", "oncovista")
    MONGO_MAX_RETRIES: int = os.getenv("MONGO_MAX_RETRIES", 5)
    MONGO_RETRY_DELAY: int = os.getenv("MONGO_RETRY_DELAY", 3)

    APP_NAME: str = os.getenv("APP_NAME", "I AM API")
    APP_VERSION: str = os.getenv("APP_VERSION", 1.0)
    APP_PORT: int = int(os.getenv("APP_PORT", 8000 ) )
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0" )

    TOKEN_URL: str = os.getenv("TOKEN_URL", "/iam/auth/tokenlogin" )

    class Config:
        # Dynamically load env file based on ENV value
        env_file = (
            ".env.production"
            if os.getenv("ENV", "development").lower() == "production"
            else ".env"
        )
        case_sensitive = True

# Export instance to use across app
settings = Settings()

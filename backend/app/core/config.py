import os
from pathlib import Path
from typing import List
# pyrefly: ignore [missing-import]
from pydantic_settings import BaseSettings, SettingsConfigDict

# Caminho base do projeto
BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "Twitch Promoter API"
    DEBUG: bool = True
    PORT: int = 8000
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",  # Vite padrão
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://localhost:3000",
    ]

    # Twitch API Configuration
    TWITCH_CLIENT_ID: str
    TWITCH_CLIENT_SECRET: str
    TWITCH_ACCESS_TOKEN: str | None = None

    # Google Sheets Configuration
    SPREADSHEET_ID: str
    CREDENTIALS_FILE: str = str(BASE_DIR / "app" / "credentials.json")

    # Fake Auth (bypass Google Sheets for authentication)
    FAKE_AUTH: bool = False

    # JWT Authentication Config
    SECRET_KEY: str = "super-secret-key-for-jwt-twitch-promoter-bot-2026-xyz"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 horas

    # Configuração para carregar do arquivo .env se ele existir
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

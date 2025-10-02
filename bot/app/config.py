from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    MODEL: str = "gpt-4o-mini"
    TELEGRAM_BOT_TOKEN: str
    OPENAI_API_KEY: str
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"  # Для NeuroAPI или других прокси
    ADMIN_ID: int = 0  # ID администратора для уведомлений
    ENV: str = "dev"
    LOG_LEVEL: str = "INFO"

    # параметры контекста
    MODEL_CONTEXT_TOKENS: int = 128000
    MAX_OUTPUT_TOKENS: int = 512   
    HISTORY_CHAR_FALLBACK_LIMIT: int = 65536

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


CFG = Settings()

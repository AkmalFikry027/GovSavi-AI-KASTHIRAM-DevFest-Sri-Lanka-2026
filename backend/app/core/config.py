from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "GovSavi"
    app_env: str = "development"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-4-hydrogen"
    gemini_reasoning_fallback_model: str = "gemini-4-neon"
    gemini_tts_model: str = "gemini-3.8-flash-tts"
    gemini_tts_fallback_model: str = "gemini-3.8-flash-lite-tts"
    default_language: str = "si"
    enable_voice: bool = True
    enable_tts: bool = True
    max_audio_size_mb: int = Field(default=10, ge=1, le=20)
    max_audio_seconds: int = Field(default=30, ge=1, le=120)
    ai_request_timeout_seconds: int = Field(default=60, ge=5, le=120)
    ai_max_retries: int = Field(default=1, ge=0, le=2)
    ai_rate_limit_per_minute: int = Field(default=10, ge=1, le=120)
    demo_mode: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()

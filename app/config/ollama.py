from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

from app.config.base import settings_config


class OllamaSettings(BaseSettings):
    """Переменные OLLAMA_*."""

    model_config = settings_config("OLLAMA_")

    host: str = "http://localhost:11434"
    model: str = "qwen3.5:0.8b"
    timeout: float = Field(120.0, gt=0)
    think: bool = False  # режим размышлений для thinking-моделей (qwen3.5 и т.п.)

    @field_validator("host")
    @classmethod
    def add_scheme(cls, v: str) -> str:
        # OLLAMA_HOST в формате самой ollama (host:port) → http://host:port
        return v if "://" in v else f"http://{v}"

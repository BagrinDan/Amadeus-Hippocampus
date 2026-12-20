from pydantic import Field
from pydantic_settings import BaseSettings

from app.config.base import settings_config

class ApiSettings(BaseSettings):
    """Переменные HIPPO_API_*: сервер для SalieriW / SalieriD."""

    model_config = settings_config("HIPPO_API_")

    host: str = "127.0.0.1"  # для доступа по Tailscale — Tailscale IP этой машины
    port: int = Field(8000, gt=0, lt=65536)

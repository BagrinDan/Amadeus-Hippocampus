from pathlib import Path

from pydantic_settings import SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def settings_config(env_prefix: str) -> SettingsConfigDict:
    """Общие правила для всех групп: .env в корне проекта, чужие переменные игнорируются."""
    return SettingsConfigDict(
        env_prefix=env_prefix,
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

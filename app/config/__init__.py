"""Настройки запуска Hippocampus, по группам.

Каждая группа читает свои переменные окружения (и .env). Переменные шелла важнее .env.
Импортирует настройки только app/bootstrap.py (и тесты); ядро и сервисы о них не знают.
"""
from app.config.api import ApiSettings
from app.config.base import PROJECT_ROOT
from app.config.ollama import OllamaSettings
from app.config.paths import PathsSettings

__all__ = ["PROJECT_ROOT", "ApiSettings", "OllamaSettings", "PathsSettings"]

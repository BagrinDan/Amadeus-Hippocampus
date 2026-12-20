"""Сборка приложения (composition root).

Единственное место, которое знает настройки, пути к файлам и конкретные реализации.
Ядро и сервисы получают всё готовым через конструкторы.
"""
import logging
from pathlib import Path

from fastapi import FastAPI

from app.api.server import create_app
from app.config import ApiSettings, OllamaSettings, PathsSettings
from app.core.emotion_engine import EmotionEngine
from app.core.hippocampus import Hippocampus
from app.models.emotion import EmotionConfig
from app.services.appraisal_service_impl import AppraisalServiceImpl
from app.services.emotion_repository_impl import JsonEmotionRepository
from app.services.emotion_service_impl import EmotionServiceImpl
from app.services.interfaces.ollama_service import OllamaService
from app.services.ollama_service_impl import OllamaServiceImpl

log = logging.getLogger("hippocampus")


def build_llm(settings: OllamaSettings) -> OllamaService:
    params = settings.model_dump()
    log.info("LLM params (длина): %s", {k: len(str(v)) for k, v in params.items()})
    return OllamaServiceImpl(**params)


def load_prompt(file: Path) -> str:
    prompt = file.read_text(encoding="utf-8").strip()
    if not prompt:
        raise ValueError(f"Промпт пустой: {file}")
    log.info("Prompt: %s (%d символов)", file.name, len(prompt))
    return prompt


def load_emotion_config(paths: PathsSettings) -> EmotionConfig:
    file = paths.base_emotions_file
    config = EmotionConfig.model_validate_json(file.read_text(encoding="utf-8"))
    log.info("Emotions: %s", file.name)
    return config


def build_hippocampus() -> Hippocampus:
    ollama = OllamaSettings()
    paths = PathsSettings()
    emotion_config = load_emotion_config(paths)
    llm = build_llm(ollama)
    return Hippocampus(
        llm=llm,
        system_prompt=load_prompt(paths.system_prompt_file),
        emotions=EmotionEngine(
            emotions=EmotionServiceImpl(emotion_config),
            repo=JsonEmotionRepository(paths.current_emotions_file, emotion_config.baseline),
            appraisal=AppraisalServiceImpl(llm, load_prompt(paths.appraisal_prompt_file)),
        ),
    )


def build_api() -> tuple[FastAPI, ApiSettings]:
    """Hippocampus + WebSocket-сервер для Salieri. Возвращает приложение и где его слушать."""
    api = ApiSettings()
    log.info("API: %s:%d", api.host, api.port)
    return create_app(build_hippocampus()), api

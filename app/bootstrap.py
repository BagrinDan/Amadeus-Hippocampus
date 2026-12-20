"""Сборка приложения (composition root).

Единственное место, которое знает настройки, пути к файлам и конкретные реализации.
Ядро и сервисы получают всё готовым через конструкторы.
"""
import logging

from app.config import OllamaSettings, PathsSettings
from app.core.hippocampus import Hippocampus
from app.models.emotion import EmotionConfig
from app.services.emotion_repository_impl import JsonEmotionRepository
from app.services.emotion_service_impl import EmotionServiceImpl
from app.services.interfaces.ollama_service import OllamaService
from app.services.ollama_service_impl import OllamaServiceImpl

log = logging.getLogger("hippocampus")


def build_llm(settings: OllamaSettings) -> OllamaService:
    params = settings.model_dump()
    log.info("LLM params (длина): %s", {k: len(str(v)) for k, v in params.items()})
    return OllamaServiceImpl(**params)


def load_system_prompt(paths: PathsSettings) -> str:
    file = paths.system_prompt_file
    prompt = file.read_text(encoding="utf-8").strip()
    if not prompt:
        raise ValueError(f"Системный промпт пустой: {file}")
    log.info("System prompt: %s (%d символов)", file.name, len(prompt))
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
    return Hippocampus(
        llm=build_llm(ollama),
        system_prompt=load_system_prompt(paths),
        emotions=EmotionServiceImpl(emotion_config),
        emotion_repo=JsonEmotionRepository(paths.current_emotions_file, emotion_config.baseline),
    )

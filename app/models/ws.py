"""Протокол WebSocket между Hippocampus и клиентами (SalieriW, SalieriD).

Каждое сообщение — JSON с полем type.
"""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter


# --- клиент → сервер ---

class ChatIn(BaseModel):
    """Фраза пользователя."""

    type: Literal["chat"] = "chat"
    text: str = Field(min_length=1)


class CancelIn(BaseModel):
    """Прервать текущую генерацию."""

    type: Literal["cancel"] = "cancel"


class ResetIn(BaseModel):
    """Забыть историю диалога."""

    type: Literal["reset"] = "reset"


class EmotionsIn(BaseModel):
    """Запросить текущее состояние эмоций."""

    type: Literal["emotions"] = "emotions"


ClientMessage = Annotated[ChatIn | CancelIn | ResetIn | EmotionsIn, Field(discriminator="type")]
client_message = TypeAdapter(ClientMessage)


# --- сервер → клиент ---

class EmotionsOut(BaseModel):
    """Состояние эмоций. Приходит после оценки фразы и по запросу."""

    type: Literal["emotions"] = "emotions"
    mood: str | None  # самая заметная эмоция; None — спокойна
    state: dict[str, float]


class ChunkOut(BaseModel):
    """Кусок ответа Курису."""

    type: Literal["chunk"] = "chunk"
    text: str


class DoneOut(BaseModel):
    """Ответ закончен."""

    type: Literal["done"] = "done"
    cancelled: bool = False


class ResetOut(BaseModel):
    """История очищена."""

    type: Literal["reset"] = "reset"


class ErrorOut(BaseModel):
    type: Literal["error"] = "error"
    message: str

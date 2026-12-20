from abc import ABC, abstractmethod
from datetime import datetime

from app.models.emotion import EmotionDelta, EmotionState


class EmotionService(ABC):
    """Контракт для работы с эмоциями Курису."""

    @abstractmethod
    def decay(self, state: EmotionState, now: datetime | None = None) -> EmotionState:
        """Вернуть эмоции к baseline пропорционально времени с state.updated_at.

        Возвращает новое состояние с updated_at = now; исходное не меняется.
        """

    @abstractmethod
    def apply(self, state: EmotionState, delta: EmotionDelta) -> EmotionState:
        """Применить реакцию на фразу: v + delta × reactivity, в пределах bounds.

        Возвращает новое состояние; исходное не меняется.
        """

    @abstractmethod
    def dominant(self, state: EmotionState) -> str | None:
        """Эмоция, сильнее всех поднявшаяся над baseline. None — Курису спокойна."""

    @abstractmethod
    def describe(self, state: EmotionState) -> str:
        """Текст о состоянии для модели: подставляется перед сообщением пользователя."""

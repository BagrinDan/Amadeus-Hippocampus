from abc import ABC, abstractmethod

from app.models.emotion import EmotionState


class EmotionRepository(ABC):
    """Контракт для хранения текущего состояния эмоций."""

    @abstractmethod
    def load(self) -> EmotionState:
        """Прочитать сохранённое состояние. Если его нет — вернуть baseline на текущий момент."""

    @abstractmethod
    def save(self, state: EmotionState) -> None:
        """Сохранить состояние."""

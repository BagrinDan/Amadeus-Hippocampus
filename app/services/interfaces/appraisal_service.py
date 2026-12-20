from abc import ABC, abstractmethod

from app.models.emotion import EmotionDelta


class AppraisalService(ABC):
    """Контракт для оценки фразы: как она меняет эмоции Курису."""

    @abstractmethod
    def appraise(self, text: str, previous_reply: str | None = None) -> EmotionDelta:
        """Оценить фразу пользователя.

        previous_reply — прошлый ответ Курису, чтобы понять короткие фразы вроде «да» или «спасибо».
        Никогда не падает: при любой ошибке возвращает нулевые изменения.
        """

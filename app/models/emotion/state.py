from pydantic import AwareDatetime

from app.models.emotion.emotions import Emotions


class EmotionState(Emotions):
    """current_emotions.json — текущее настроение."""

    updated_at: AwareDatetime  # обязательно с часовым поясом, иначе Δt посчитается неверно

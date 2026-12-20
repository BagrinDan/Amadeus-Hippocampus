from pydantic import BaseModel, ConfigDict

from app.models.emotion.types import Level


class Emotions(BaseModel):
    """Набор эмоций. Добавляя эмоцию, добавь её и в EmotionRates."""

    model_config = ConfigDict(extra="forbid")

    happiness: Level
    irritation: Level
    curiosity: Level
    embarrassment: Level


EMOTION_NAMES: tuple[str, ...] = tuple(Emotions.model_fields)

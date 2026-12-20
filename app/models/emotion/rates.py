from pydantic import BaseModel, ConfigDict

from app.models.emotion.types import Rate


class EmotionRates(BaseModel):
    """Коэффициенты на каждую эмоцию (reactivity, decay_rate)."""

    model_config = ConfigDict(extra="forbid")

    happiness: Rate
    irritation: Rate
    curiosity: Rate
    embarrassment: Rate

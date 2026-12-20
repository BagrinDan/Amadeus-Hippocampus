from pydantic import BaseModel

from app.models.emotion.bounds import Bounds
from app.models.emotion.emotions import Emotions
from app.models.emotion.rates import EmotionRates


class EmotionConfig(BaseModel):
    """base_emotions.json — характер Курису, не меняется во время работы."""

    baseline: Emotions
    reactivity: EmotionRates
    decay_rate: EmotionRates  # доля отклонения от baseline, которая гаснет за минуту
    bounds: Bounds = Bounds()

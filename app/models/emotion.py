from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

Level = Annotated[float, Field(ge=0.0, le=1.0)]  # значение эмоции
Rate = Annotated[float, Field(ge=0.0)]           # множитель / скорость, не отрицательные


class Emotions(BaseModel):
    """Набор эмоций. Добавляя эмоцию, добавь её и в EmotionRates."""

    model_config = ConfigDict(extra="forbid")

    happiness: Level
    irritation: Level
    curiosity: Level
    embarrassment: Level


class EmotionRates(BaseModel):
    """Коэффициенты на каждую эмоцию (reactivity, decay_rate)."""

    model_config = ConfigDict(extra="forbid")

    happiness: Rate
    irritation: Rate
    curiosity: Rate
    embarrassment: Rate


class Bounds(BaseModel):
    min: Level = 0.0
    max: Level = 1.0


class EmotionConfig(BaseModel):
    """base_emotions.json — характер Курису, не меняется во время работы."""

    baseline: Emotions
    reactivity: EmotionRates
    decay_rate: EmotionRates  # доля отклонения от baseline, которая гаснет за минуту
    bounds: Bounds = Bounds()


class EmotionState(Emotions):
    """current_emotions.json — текущее настроение."""

    updated_at: AwareDatetime  # обязательно с часовым поясом, иначе Δt посчитается неверно


EMOTION_NAMES: tuple[str, ...] = tuple(Emotions.model_fields)

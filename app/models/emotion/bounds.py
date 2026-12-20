from pydantic import BaseModel

from app.models.emotion.types import Level


class Bounds(BaseModel):
    """Допустимый диапазон значений эмоций."""

    min: Level = 0.0
    max: Level = 1.0

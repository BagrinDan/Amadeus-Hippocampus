from typing import Annotated

from pydantic import Field

Level = Annotated[float, Field(ge=0.0, le=1.0)]  # значение эмоции
Rate = Annotated[float, Field(ge=0.0)]           # множитель / скорость, не отрицательные

from pydantic import BaseModel, Field
from app.schemas.meal import MealResponse


class RatingValue(BaseModel):
    ocena: int = Field(ge=1, le=5)


class RatedMeal(MealResponse):
    ocena: int | None = None  # None = danie jeszcze nieocenione

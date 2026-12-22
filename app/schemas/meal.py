from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field


class MealCategory(str, Enum):
    PASTA = "makaron"
    RICE = "ryz"
    GROATS = "kasze"
    SOUP = "zupa"
    SALAD = "salatka"
    SANDWICH = "kanapka"
    BREAKFAST = "sniadanie"
    MEAT_DISH = "danie_miesne"
    FISH_DISH = "danie_rybne"
    VEGE_DISH = "danie_vegetarianska"


class MealCost(str, Enum):
    LOW = "niski"
    MEDIUM = "sredni"
    HIGH = "wysoki"


class MealCreate(BaseModel):
    nazwa: str = Field(min_length=2, max_length=120)
    kategoria: MealCategory
    mieso: Literal[0, 1] = 0
    ryba: Literal[0, 1] = 0
    wege: Literal[0, 1] = 0
    ostre: Literal[0, 1] = 0
    czas_przygotowania: int = Field(gt=0, le=600)
    koszt: MealCost
    kalorie: int | None = Field(default=None, gt=0, le=5000)  # kcal na porcję


class UserMealAssign(MealCreate):
    user_id: int


class MealResponse(BaseModel):
    id: int
    nazwa: str
    kategoria: MealCategory
    mieso: int
    ryba: int
    wege: int
    ostre: int
    czas_przygotowania: int
    koszt: MealCost
    kalorie: int | None = None

    class Config:
        from_attributes = True
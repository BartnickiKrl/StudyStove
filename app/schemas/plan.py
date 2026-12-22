from pydantic import BaseModel, Field, model_validator
from enum import Enum
from datetime import time

class DayOfWeek(str, Enum):
    MON = "MON"
    TUE = "TUE"
    WED = "WED"
    THU = "THU"
    FRI = "FRI"
    SAT = "SAT"
    SUN = "SUN"

class ActivityType(str, Enum):
    COOKING = "gotowanie"
    SHOPPING = "zakupy"
    WORKOUT = "trening"
    EATING = "jedzenie"  # zjedzenie porcji dania (nie musi być w wolnym czasie)
    FREE = "wolny"  # wolny czas zaznaczony przez użytkownika, jeszcze bez aktywności


class ShoppingItem(BaseModel):
    nazwa: str = Field(min_length=1)
    ilosc: str = Field(min_length=1)
    cena: float = Field(gt=0)


class TimeSlotCreate(BaseModel):
    day_of_week: DayOfWeek
    start_time: time
    end_time: time
    activity_type: ActivityType

    meal_id: int | None = None
    recipe: str | None = None
    shopping_list: list[ShoppingItem] | None = None

    @model_validator(mode="after")
    def validate_slot_rules(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time musi być późniejsze niż start_time.")

        if self.activity_type == ActivityType.COOKING:
            if not self.recipe and self.meal_id is None:
                raise ValueError("Dla aktywności 'gotowanie' podaj recipe lub meal_id.")
            self.shopping_list = None

        elif self.activity_type == ActivityType.SHOPPING:
            if not self.shopping_list:
                raise ValueError("Dla aktywności 'zakupy' wymagana jest niepusta shopping_list.")
            self.meal_id = None
            self.recipe = None

        elif self.activity_type == ActivityType.EATING:
            if self.meal_id is None:
                raise ValueError("Dla aktywności 'jedzenie' wymagane jest meal_id.")
            self.recipe = None
            self.shopping_list = None

        else:#Trening/czas wolny
            self.meal_id = None
            self.recipe = None
            self.shopping_list = None

        return self

class TimeSlotResponse(BaseModel):
    id: int
    plan_id: int
    day_of_week: DayOfWeek
    start_time: time
    end_time: time
    activity_type: ActivityType
    meal_id: int | None = None
    recipe: str | None = None
    shopping_list: list[ShoppingItem] | None = None

    class Config:
        from_attributes = True


class PlanCreate(BaseModel):
    user_id: int
    time_slots: list[TimeSlotCreate] = []


class PlanResponse(BaseModel):
    id: int
    user_id: int
    time_slots: list[TimeSlotResponse] = []

    class Config:
        from_attributes = True
    
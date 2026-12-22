from pydantic import BaseModel, EmailStr, Field, field_validator
from enum import Enum

class TrainingGoal(str, Enum):
    GAIN = "zwiekszenie_wagi"
    MAINTAIN = "utrzymanie_wagi"
    LOSE = "zmniejszenie_wagi"

class DietType(str, Enum):
    STANDARD = "standardowa"
    VEGE = "wegetarianska"
    VEGAN = "weganska"
    KETO = "ketogeniczna"

class KitchenEquipment(str, Enum):
    OVEN = "piekarnik"
    AIRFRYER = "airfryer"
    BLENDER = "blender"
    STOVE = "kuchenka"
    MICROWAVE = "mikrofalowka"

class Allergens(str, Enum):
    GLUTEN = "gluten"
    SHELLFISH = "skorupiaki"
    EGGS = "jajka"
    FISH = "ryby"
    PEANUTS = "orzeszki_ziemne"
    SOY = "soja"
    LACTOSE = "laktoza"
    NUTS = "orzechy"
    SELERY = "seler"
    MUSTARD = "gorczyca"
    SESAME = "sezam"
    SULPHITES = "siarczyny"
    LUPINS = "lupiny"
    MOLLUSCS = "mięczaki"

class Gender(str, Enum):
    MALE = "mezczyzna"
    FEMALE = "kobieta"

#Informacje otrzymane od użytkownika przy rejestracji
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    email: EmailStr
    password: str = Field(min_length=8)
    
    weight: float = Field(gt=30, lt=300)
    height: float = Field(gt=100, lt=250)
    age: int = Field(gt=12, lt=120)
    budget: float = Field(ge=0)
    workouts_per_week: int = Field(ge=0, le=14)
    # Czas w planie liczymy w kratkach po 5 minut, więc obie wartości są wielokrotnością 5
    workout_commute: int = Field(default=0, ge=0, le=180, multiple_of=5)  # dojazd na trening w jedną stronę (min)
    workout_duration: int = Field(default=60, ge=15, le=300, multiple_of=5)  # czas samego treningu (min)

    gender: Gender
    training_goal: TrainingGoal
    diet_type: DietType
    allergies: list[Allergens] = []
    kitchen_equipment: list[KitchenEquipment] = []
    
    #Czyta "jajka, mleko" albo ["jajka", "mleko"]
    preferences: str | list[str] = []
    fridge_contents: str | list[str] = []

    @field_validator("preferences", "fridge_contents", mode="before")
    @classmethod
    def parse_comma_separated(cls, v):
        if isinstance(v, str):
            return [item.strip().lower() for item in v.split(",") if item.strip()]
        if isinstance(v, list):  # lista z pól formularza: bez pustych pozycji i zbędnych spacji
            return [str(item).strip() for item in v if str(item).strip()]
        return v

    # bcrypt obsługuje maks. 72 bajty – dłuższe hasło skończyłoby się błędem 500
    @field_validator("password")
    @classmethod
    def password_max_bytes(cls, v):
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Hasło jest za długie (maks. 72 bajty).")
        return v

class UserUpdate(BaseModel):
    weight: float | None = Field(default=None, gt=30, lt=300)
    height: float | None = Field(default=None, gt=100, lt=250)
    age: int | None = Field(default=None, gt=12, lt=120)
    gender: Gender | None = None
    budget: float | None = Field(default=None, ge=0)
    workouts_per_week: int | None = Field(default=None, ge=0, le=14)
    workout_commute: int | None = Field(default=None, ge=0, le=180, multiple_of=5)
    workout_duration: int | None = Field(default=None, ge=15, le=300, multiple_of=5)
    
    training_goal: TrainingGoal | None = None
    diet_type: DietType | None = None
    allergies: list[Allergens] | None = None
    kitchen_equipment: list[KitchenEquipment] | None = None
    
    preferences: str | list[str] | None = None
    fridge_contents: str | list[str] | None = None

    @field_validator("preferences", "fridge_contents", mode="before")
    @classmethod
    def parse_comma_separated(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            return [item.strip().lower() for item in v.split(",") if item.strip()]
        if isinstance(v, list):  # lista z pól formularza: bez pustych pozycji i zbędnych spacji
            return [str(item).strip() for item in v if str(item).strip()]
        return v

# Informacje zwracane użytkownikowi po zalogowaniu lub przy pobieraniu danych
class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    weight: float
    height: float
    age: int
    gender: str
    budget: float
    workouts_per_week: int
    workout_commute: int = 0
    workout_duration: int = 60
    training_goal: TrainingGoal
    diet_type: DietType
    allergies: list[str]
    preferences: list[str]
    kitchen_equipment: list[str]
    fridge_contents: list[str]
    plan_id: int | None = None

    class Config:
        from_attributes = True # Pozwala Pydanticowi czytać bezpośrednio z obiektu SQLAlchemy
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.meal import Meal, UserMeal
from app.schemas.meal import MealCreate, UserMealAssign
from app.services import user as user_service

DEFAULT_MEALS = [
    {
        "nazwa": "Jajecznica na maśle z pieczywem",
        "kategoria": "sniadanie",
        "mieso": 0,
        "ryba": 0,
        "wege": 1,
        "ostre": 0,
        "czas_przygotowania": 10,
        "koszt": "niski",
        "kalorie": 450,
    },
    {
        "nazwa": "Kurczak z ryżem i brokułami",
        "kategoria": "danie_miesne",
        "mieso": 1,
        "ryba": 0,
        "wege": 0,
        "ostre": 0,
        "czas_przygotowania": 25,
        "koszt": "niski",
        "kalorie": 600,
    },
    {
        "nazwa": "Makaron pełnoziarnisty z sosem pomidorowym i ciecierzycą",
        "kategoria": "makaron",
        "mieso": 0,
        "ryba": 0,
        "wege": 1,
        "ostre": 1,
        "czas_przygotowania": 20,
        "koszt": "niski",
        "kalorie": 550,
    },
    {
        "nazwa": "Pieczony łosoś z kaszą gryczaną i surówką",
        "kategoria": "danie_rybne",
        "mieso": 0,
        "ryba": 1,
        "wege": 0,
        "ostre": 0,
        "czas_przygotowania": 30,
        "koszt": "wysoki",
        "kalorie": 650,
    },
    {
        "nazwa": "Owsianka białkowa z bananem i masłem orzechowym",
        "kategoria": "sniadanie",
        "mieso": 0,
        "ryba": 0,
        "wege": 1,
        "ostre": 0,
        "czas_przygotowania": 10,
        "koszt": "niski",
        "kalorie": 500,
    },
]


def get_meal_by_id(db: Session, meal_id: int) -> Meal | None:
    return db.query(Meal).filter(Meal.id == meal_id).first()


def get_all_meals(db: Session) -> list[Meal]:
    return db.query(Meal).all()


def get_or_create_meal(db: Session, meal_dict: dict) -> Meal:
    clean_name = meal_dict["nazwa"].strip()
    existing = (
        db.query(Meal)
        .filter(func.lower(func.trim(Meal.nazwa)) == clean_name.lower())
        .first()
    )
    if existing:
        return existing

    data = {**meal_dict, "nazwa": clean_name}
    db_meal = Meal(**data)
    db.add(db_meal)
    db.flush()  # Nadaje db_meal.id w ramach bieżącej transakcji
    return db_meal


def assign_meal_to_user(db: Session, user_id: int, meal_id: int) -> UserMeal | None:
    existing_link = (
        db.query(UserMeal)
        .filter(UserMeal.user_id == user_id, UserMeal.meal_id == meal_id)
        .first()
    )
    if existing_link:
        return existing_link

    link = UserMeal(user_id=user_id, meal_id=meal_id)
    db.add(link)
    db.flush()
    return link


def seed_default_meals(db: Session, user_id: int) -> list[Meal]:
    for meal_data in DEFAULT_MEALS:
        meal = get_or_create_meal(db, meal_data)
        if meal.kalorie is None:
            meal.kalorie = meal_data.get("kalorie")
        assign_meal_to_user(db, user_id, meal.id)
    db.commit()
    return get_user_meals(db, user_id)


def create_and_assign_meal(db: Session, meal_in: UserMealAssign) -> Meal | None:
    user = user_service.get_user_by_id(db, meal_in.user_id)
    if not user:
        return None

    meal_dict = {
        "nazwa": meal_in.nazwa,
        "kategoria": meal_in.kategoria.value,
        "mieso": meal_in.mieso,
        "ryba": meal_in.ryba,
        "wege": meal_in.wege,
        "ostre": meal_in.ostre,
        "czas_przygotowania": meal_in.czas_przygotowania,
        "koszt": meal_in.koszt.value,
        "kalorie": meal_in.kalorie,
    }
    meal = get_or_create_meal(db, meal_dict)
    assign_meal_to_user(db, meal_in.user_id, meal.id)
    db.commit()
    db.refresh(meal)
    return meal


def get_user_meals(db: Session, user_id: int) -> list[Meal]:
    return (
        db.query(Meal)
        .join(UserMeal, UserMeal.meal_id == Meal.id)
        .filter(UserMeal.user_id == user_id)
        .all()
    )


def remove_meal_from_user(db: Session, user_id: int, meal_id: int) -> bool:
    link = (
        db.query(UserMeal)
        .filter(UserMeal.user_id == user_id, UserMeal.meal_id == meal_id)
        .first()
    )
    if not link:
        return False
    db.delete(link)
    db.commit()
    return True
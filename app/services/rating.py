"""Oceny dań (1–5) zapisywane w powiązaniu użytkownik–danie (user_meals.ocena)."""
from sqlalchemy.orm import Session
from app.models.meal import Meal, UserMeal
from app.models.user import User


def _links(db: Session, user: User) -> list[UserMeal]:
    return (
        db.query(UserMeal)
        .join(Meal, Meal.id == UserMeal.meal_id)
        .filter(UserMeal.user_id == user.id)
        .order_by(UserMeal.id)
        .all()
    )


def _rated_meal(link: UserMeal) -> dict:
    meal = link.meal
    return {
        "id": meal.id, "nazwa": meal.nazwa, "kategoria": meal.kategoria,
        "mieso": meal.mieso, "ryba": meal.ryba, "wege": meal.wege, "ostre": meal.ostre,
        "czas_przygotowania": meal.czas_przygotowania, "koszt": meal.koszt,
        "kalorie": meal.kalorie, "ocena": link.ocena,
    }


def list_rated_meals(db: Session, user: User) -> list[dict]:
    return [_rated_meal(link) for link in _links(db, user)]


def ratings_by_meal(db: Session, user: User) -> dict[int, int | None]:
    return {link.meal_id: link.ocena for link in _links(db, user)}


def unrated_meals(db: Session, user: User) -> list[str]:
    return [link.meal.nazwa for link in _links(db, user) if link.ocena is None]


def set_rating(db: Session, user: User, meal_id: int, ocena: int) -> dict | None:
    link = db.query(UserMeal).filter(UserMeal.user_id == user.id, UserMeal.meal_id == meal_id).first()
    if not link:
        return None
    link.ocena = ocena
    db.commit()
    db.refresh(link)
    return _rated_meal(link)

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.rating import RatedMeal, RatingValue
from app.services import rating as rating_service

# Oceny dań zalogowanego użytkownika (dotyczą tylko jego własnej listy dań)
router = APIRouter(prefix="/ratings", tags=["Ratings"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[RatedMeal])
def get_ratings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return rating_service.list_rated_meals(db, current_user)


@router.put("/{meal_id}", response_model=RatedMeal)
def rate_meal(
    meal_id: int,
    body: RatingValue,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rated = rating_service.set_rating(db, current_user, meal_id, body.ocena)
    if rated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nie masz takiego dania na swojej liście.")
    return rated

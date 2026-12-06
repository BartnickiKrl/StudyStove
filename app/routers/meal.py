from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.meal import UserMealAssign, MealResponse
from app.services import meal as meal_service

router = APIRouter(prefix="/meals", tags=["Meals"])


@router.get("/", response_model=list[MealResponse])
def get_all_meals(db: Session = Depends(get_db)):
    return meal_service.get_all_meals(db)


@router.post("/", response_model=MealResponse, status_code=status.HTTP_201_CREATED)
def add_meal_to_user(meal_in: UserMealAssign, db: Session = Depends(get_db)):
    db_meal = meal_service.create_and_assign_meal(db=db, meal_in=meal_in)
    if not db_meal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono użytkownika o podanym ID.",
        )
    return db_meal


@router.get("/user/{user_id}", response_model=list[MealResponse])
def get_user_meals(user_id: int, db: Session = Depends(get_db)):
    return meal_service.get_user_meals(db, user_id)


@router.get("/{meal_id}", response_model=MealResponse)
def get_meal(meal_id: int, db: Session = Depends(get_db)):
    db_meal = meal_service.get_meal_by_id(db, meal_id)
    if not db_meal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono dania.",
        )
    return db_meal


@router.delete("/user/{user_id}/{meal_id}")
def unassign_meal_from_user(user_id: int, meal_id: int, db: Session = Depends(get_db)):
    if not meal_service.remove_meal_from_user(db, user_id, meal_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="To danie nie jest przypisane do tego użytkownika.",
        )
    return {"message": "Danie zostało usunięte z listy użytkownika."}
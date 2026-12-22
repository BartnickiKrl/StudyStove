from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user, ensure_same_user
from app.models.user import User
from app.schemas.user import (
    UserCreate, UserUpdate, UserResponse,
    Gender, TrainingGoal, DietType, Allergens, KitchenEquipment,
)
from app.services import user as user_service

router = APIRouter(prefix="/users", tags=["Users"])

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    if user_service.get_user_by_username(db, user_in.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ta nazwa użytkownika jest już zajęta."
        )
    if user_service.get_user_by_email(db, user_in.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ten adres e-mail jest już zarejestrowany."
        )

    return user_service.create_user(db=db, user_data=user_in)

# Trasy /options i /me muszą być przed /{user_id}, inaczej "me" trafi do user_id
@router.get("/options")
def get_profile_options():
    """Wartości list wyboru do formularzy rejestracji i edycji profilu."""
    return {
        "gender": [g.value for g in Gender],
        "training_goal": [g.value for g in TrainingGoal],
        "diet_type": [d.value for d in DietType],
        "allergies": [a.value for a in Allergens],
        "kitchen_equipment": [k.value for k in KitchenEquipment],
    }

@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user

@router.patch("/me", response_model=UserResponse)
def edit_my_profile(
    user_in: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return user_service.update_user(db=db, db_user=current_user, user_update=user_in)

@router.get("/{user_id}", response_model=UserResponse)
def get_user_profile(user_id: int, current_user: User = Depends(get_current_user)):
    ensure_same_user(current_user, user_id)
    return current_user

@router.patch("/{user_id}", response_model=UserResponse)
def edit_user_profile(
    user_id: int,
    user_in: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_same_user(current_user, user_id)
    return user_service.update_user(db=db, db_user=current_user, user_update=user_in)

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user, ensure_same_user
from app.models.plan import Plan, TimeSlot
from app.models.user import User
from app.schemas.plan import PlanCreate, PlanResponse, TimeSlotCreate, TimeSlotResponse
from app.services import plan as plan_service

# Wszystkie endpointy planów wymagają zalogowania (dotyczy też nowo dodanych)
router = APIRouter(prefix="/plans", tags=["Plans"], dependencies=[Depends(get_current_user)])


# Cudzy plan/slot traktujemy jak nieistniejący (404), żeby nie zdradzać, że istnieje
def _get_own_plan(db: Session, plan_id: int, user: User) -> Plan:
    db_plan = plan_service.get_plan_by_id(db, plan_id)
    if not db_plan or db_plan.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono planu."
        )
    return db_plan

def _get_own_slot(db: Session, slot_id: int, user: User) -> TimeSlot:
    db_slot = plan_service.get_time_slot_by_id(db, slot_id)
    if not db_slot or db_slot.plan.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono slotu czasowego.",
        )
    return db_slot


@router.post("/", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(
    plan_in: PlanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_same_user(current_user, plan_in.user_id)
    db_plan = plan_service.create_plan(db=db, plan_data=plan_in)
    if not db_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie udało się utworzyć planu."
        )
    return db_plan


@router.post("/{plan_id}/slots", response_model=TimeSlotResponse, status_code=status.HTTP_201_CREATED)
def add_time_slot(
    plan_id: int,
    slot_in: TimeSlotCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_own_plan(db, plan_id, current_user)
    try:
        db_slot = plan_service.add_slot_to_plan(db=db, plan_id=plan_id, slot_data=slot_in)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    if not db_slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono planu.",
        )
    return db_slot


@router.put("/slots/{slot_id}", response_model=TimeSlotResponse)
def update_time_slot(
    slot_id: int,
    slot_in: TimeSlotCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_own_slot(db, slot_id, current_user)
    try:
        db_slot = plan_service.update_time_slot(db=db, slot_id=slot_id, slot_data=slot_in)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    if not db_slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono slotu czasowego.",
        )
    return db_slot

@router.get("/{plan_id}", response_model=PlanResponse)
def get_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_own_plan(db, plan_id, current_user)

@router.get("/user/{user_id}", response_model=list[PlanResponse])
def get_user_plans(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_same_user(current_user, user_id)
    return plan_service.get_user_plans(db, user_id)

@router.delete("/{plan_id}")
def delete_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_own_plan(db, plan_id, current_user)
    if not plan_service.delete_plan(db, plan_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono planu."
        )
    return {"message": "Plan został usunięty."}

@router.delete("/slots/{slot_id}")
def delete_time_slot(
    slot_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_own_slot(db, slot_id, current_user)
    if not plan_service.delete_time_slot(db, slot_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono slotu czasowego.",
        )
    return {"message": "Slot czasowy został usunięty."}

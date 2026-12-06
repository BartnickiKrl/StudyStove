from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.plan import PlanCreate, PlanResponse, TimeSlotCreate, TimeSlotResponse
from app.services import plan as plan_service

router = APIRouter(prefix="/plans", tags=["Plans"])

@router.post("/", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(plan_in: PlanCreate, db: Session = Depends(get_db)):
    db_plan = plan_service.create_plan(db=db, plan_data=plan_in)
    if not db_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie udało się utworzyć planu."
        )
    return db_plan

@router.post("/", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(plan_in: PlanCreate, db: Session = Depends(get_db)):
    try:
        return plan_service.create_plan(db=db, plan_data=plan_in)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/{plan_id}/slots", response_model=TimeSlotResponse, status_code=status.HTTP_201_CREATED)
def add_time_slot(plan_id: int, slot_in: TimeSlotCreate, db: Session = Depends(get_db)):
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
def update_time_slot(slot_id: int, slot_in: TimeSlotCreate, db: Session = Depends(get_db)):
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

@router.post("/{plan_id}/slots", response_model=TimeSlotResponse, status_code=status.HTTP_201_CREATED)
def add_time_slot(plan_id: int, slot_in: TimeSlotCreate, db: Session = Depends(get_db)):
    db_slot = plan_service.add_slot_to_plan(db=db, plan_id=plan_id, slot_data=slot_in)
    if not db_slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono planu.",
        )
    return db_slot

@router.get("/{plan_id}", response_model=PlanResponse)
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    db_plan = plan_service.get_plan_by_id(db, plan_id)
    if not db_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono planu."
        )
    return db_plan

@router.get("/user/{user_id}", response_model=list[PlanResponse])
def get_user_plans(user_id: int, db: Session = Depends(get_db)):
    return plan_service.get_user_plans(db, user_id)

@router.put("/slots/{slot_id}", response_model=TimeSlotResponse)
def update_time_slot(slot_id: int, slot_in: TimeSlotCreate, db: Session = Depends(get_db)):
    updated_slot = plan_service.update_time_slot(db=db, slot_id=slot_id, slot_data=slot_in)
    if not updated_slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono slotu czasowego.",
        )
    return updated_slot

@router.delete("/{plan_id}")
def delete_plan(plan_id: int, db: Session = Depends(get_db)):
    if not plan_service.delete_plan(db, plan_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono planu."
        )
    return {"message": "Plan został usunięty."}

@router.delete("/slots/{slot_id}")
def delete_time_slot(slot_id: int, db: Session = Depends(get_db)):
    if not plan_service.delete_time_slot(db, slot_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nie znaleziono slotu czasowego.",
        )
    return {"message": "Slot czasowy został usunięty."}



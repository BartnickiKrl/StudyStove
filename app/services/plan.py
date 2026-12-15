from sqlalchemy.orm import Session
from app.services import user as user_service
from app.models.plan import Plan, TimeSlot
from app.schemas.plan import PlanCreate, TimeSlotCreate

def _has_time_overlap(db: Session, plan_id: int, day_of_week: str, start_time, end_time, exclude_slot_id: int | None = None,) -> bool:
    query = db.query(TimeSlot).filter(
        TimeSlot.plan_id == plan_id,
        TimeSlot.day_of_week == day_of_week,
        TimeSlot.start_time < end_time,
        TimeSlot.end_time > start_time,
    )
    if exclude_slot_id is not None:
        query = query.filter(TimeSlot.id != exclude_slot_id)
    return query.first() is not None

def create_plan(db: Session, plan_data: PlanCreate) -> Plan | None:
    user = user_service.get_user_by_id(db, plan_data.user_id)
    if not user:
        return None
    
    db_plan = Plan(user_id=plan_data.user_id)

    for slot in plan_data.time_slots:
        db_slot = TimeSlot(
            day_of_week=slot.day_of_week.value,
            start_time=slot.start_time,
            end_time=slot.end_time,
            activity_type=slot.activity_type.value,
            meal_id=slot.meal_id,
            recipe=slot.recipe,
            shopping_list=(
                [item.model_dump() for item in slot.shopping_list]
                if slot.shopping_list is not None
                else None
            ),
        )
        db_plan.time_slots.append(db_slot)

    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)
    return db_plan

def get_plan_by_id(db: Session, plan_id: int) -> Plan | None:
    return db.query(Plan).filter(Plan.id == plan_id).first()

def get_user_plans(db: Session, user_id: int) -> list[Plan]:
    return db.query(Plan).filter(Plan.user_id == user_id).all()

def get_time_slot_by_id(db: Session, slot_id: int) ->    TimeSlot | None:
    return db.query(TimeSlot).filter(TimeSlot.id == slot_id).first()


def update_time_slot(db: Session, slot_id: int, slot_data: TimeSlotCreate) -> TimeSlot | None:
    db_slot = get_time_slot_by_id(db, slot_id)
    if not db_slot:
        return None

    if _has_time_overlap(db=db, plan_id=db_slot.plan_id, day_of_week=slot_data.day_of_week.value, 
                         start_time=slot_data.start_time, end_time=slot_data.end_time, exclude_slot_id=slot_id,):
        raise ValueError("W tym przedziale czasowym istnieje już inne wydarzenie.")

    db_slot.day_of_week = slot_data.day_of_week.value
    db_slot.start_time = slot_data.start_time
    db_slot.end_time = slot_data.end_time
    db_slot.activity_type = slot_data.activity_type.value
    db_slot.meal_id = slot_data.meal_id
    db_slot.recipe = slot_data.recipe
    db_slot.shopping_list = (
        [item.model_dump() for item in slot_data.shopping_list]
        if slot_data.shopping_list is not None
        else None
    )

    db.commit()
    db.refresh(db_slot)
    return db_slot

def add_slot_to_plan(db: Session, plan_id: int, slot_data: TimeSlotCreate) -> TimeSlot | None:
    db_plan = get_plan_by_id(db, plan_id)
    if not db_plan:
        return None

    if _has_time_overlap(
        db=db,
        plan_id=plan_id,
        day_of_week=slot_data.day_of_week.value,
        start_time=slot_data.start_time,
        end_time=slot_data.end_time,
    ):
        raise ValueError("W tym przedziale czasowym istnieje już inne wydarzenie.")

    db_slot = TimeSlot(
        plan_id=plan_id,
        day_of_week=slot_data.day_of_week.value,
        start_time=slot_data.start_time,
        end_time=slot_data.end_time,
        activity_type=slot_data.activity_type.value,
        meal_id=slot_data.meal_id,
        recipe=slot_data.recipe,
        shopping_list=(
            [item.model_dump() for item in slot_data.shopping_list]
            if slot_data.shopping_list is not None
            else None
        ),
    )
    db.add(db_slot)
    db.commit()
    db.refresh(db_slot)
    return db_slot


def delete_time_slot(db: Session, slot_id: int) -> bool:
    db_slot = get_time_slot_by_id(db, slot_id)
    if not db_slot:
        return False

    db.delete(db_slot)
    db.commit()
    return True

def delete_plan(db: Session, plan_id: int) -> bool:
    db_plan = get_plan_by_id(db, plan_id)
    if not db_plan:
        return False

    db.delete(db_plan)
    db.commit()
    return True
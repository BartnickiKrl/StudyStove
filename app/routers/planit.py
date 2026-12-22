from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user
from app.gemini_api import generate_text
from app.models.user import User
from app.schemas.plan import DayOfWeek
from app.services import rating as rating_service
from app.services import schedule as schedule_service
from app.services.planit import build_prompt

router = APIRouter(prefix="/planit", tags=["PlanIT"], dependencies=[Depends(get_current_user)])


class FreeInterval(BaseModel):
    day_of_week: DayOfWeek
    start_min: int = Field(ge=0, lt=1440, description="Minuty od północy")
    end_min: int = Field(gt=0, le=1440, description="Minuty od północy (1440 = koniec doby)")

    @model_validator(mode="after")
    def check_order(self):
        if self.end_min <= self.start_min:
            raise ValueError("end_min musi być większe niż start_min.")
        return self


class FreeTimeUpdate(BaseModel):
    intervals: list[FreeInterval]


def _intervals_response(free: schedule_service.Intervals) -> dict:
    return {"intervals": [
        {"day_of_week": day, "start_min": s, "end_min": e,
         "start": schedule_service.fmt(s), "end": schedule_service.fmt(e)}
        for day, ranges in free.items() for s, e in ranges
    ]}


# ---------- Wolny czas ----------
@router.get("/free-time")
def get_free_time(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _intervals_response(schedule_service.free_time(schedule_service.current_plan(db, current_user)))


@router.put("/free-time")
def update_free_time(
    body: FreeTimeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ranges = [(i.day_of_week.value, i.start_min, i.end_min) for i in body.intervals]
    plan = schedule_service.set_free_time(db, current_user, ranges)
    return _intervals_response(schedule_service.free_time(plan))


# ---------- Plan tygodnia ----------
@router.get("/plan")
def get_week_plan(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Sloty aktualnego planu (wolne + gotowanie/zakupy/trening) do wyświetlenia w siatce."""
    plan = schedule_service.current_plan(db, current_user)
    slots = schedule_service.plan_view(db, plan)
    return {
        "plan_id": plan.id if plan else None,
        # True, gdy Gemini już coś zaplanował (są sloty inne niż "wolny")
        "generated": any(s["activity_type"] != schedule_service.FREE for s in slots),
        "slots": slots,
    }


# ---------- Gemini ----------
@router.get("/prompt")
def get_prompt(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Prompt zbudowany z danych zalogowanego użytkownika (podgląd przed wysłaniem)."""
    return {"prompt": build_prompt(db, current_user)}


@router.post("/generate")
def generate_plan(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Wysyła prompt do Gemini, zapisuje dania i sloty w bazie i zwraca też surową odpowiedź."""
    free = schedule_service.free_time(schedule_service.current_plan(db, current_user))
    if not any(free.values()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Najpierw zaznacz swój wolny czas.",
        )
    # Przy każdym wysłaniu: wszystkie dania użytkownika muszą mieć ocenę (Gemini z nich korzysta)
    unrated = rating_service.unrated_meals(db, current_user)
    if unrated:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Najpierw oceń wszystkie swoje dania (Profil → Oceny dań). Nieocenione: {', '.join(unrated)}.",
        )

    prompt = build_prompt(db, current_user)
    try:
        response = generate_text(prompt)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Błąd zapytania do Gemini: {e}",
        )

    saved, warnings, error = None, [], None
    try:
        saved, warnings = schedule_service.apply_generated(db, current_user, schedule_service.parse_response(response))
        # Produkty z lodówki zostały wykorzystane w nowym planie – lodówka startuje od zera
        current_user.fridge_contents = []
        db.commit()
    except ValueError as e:  # także json.JSONDecodeError
        db.rollback()
        error = f"Nie udało się zapisać planu: {e}"

    plan = schedule_service.current_plan(db, current_user)
    return {
        "prompt": prompt,
        "response": response,
        "saved": saved,
        "warnings": warnings,
        "error": error,
        "slots": schedule_service.plan_view(db, plan),
    }

"""Wolny czas i tygodniowy plan użytkownika.

Zasada: sloty aktualnego planu zawsze dokładnie pokrywają wolny czas użytkownika.
- Na początku każdy przedział wolnego czasu to jeden slot "wolny".
- Plan z Gemini zamienia fragmenty wolnego czasu na gotowanie / zakupy / trening,
  a niewykorzystane resztki zostają slotami "wolny".
Dzięki temu wolny czas = suma slotów planu poza "jedzenie" (nic nie ginie przy ponownym generowaniu).
- Sloty "jedzenie" są niezależne od wolnego czasu: mogą leżeć poza nim (obiad w przerwie
  między zajęciami) i nie zużywają go, ale nie mogą nachodzić na inne aktywności.
"""
import json
from datetime import time
from pydantic import ValidationError
from sqlalchemy.orm import Session
from app.models.meal import Meal
from app.models.plan import Plan, TimeSlot
from app.models.user import User
from app.schemas.meal import MealCreate
from app.schemas.plan import ActivityType, DayOfWeek, ShoppingItem, TimeSlotCreate
from app.services import meal as meal_service
from app.services import plan as plan_service
from app.services import rating as rating_service

FREE = ActivityType.FREE.value
EATING = ActivityType.EATING.value
DAYS = [d.value for d in DayOfWeek]
DAY_MINUTES = 1440
END_OF_DAY = time(23, 59)  # Time nie ma 24:00 – koniec doby zapisujemy jako 23:59


# ---------- Minuty <-> czas ----------
def to_minutes(t: time, is_end: bool = False) -> int:
    minutes = t.hour * 60 + t.minute
    return DAY_MINUTES if is_end and t == END_OF_DAY else minutes

def from_minutes(minutes: int) -> time:
    return END_OF_DAY if minutes >= DAY_MINUTES else time(minutes // 60, minutes % 60)

def fmt(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"

def slot_range(slot: TimeSlot) -> tuple[str, int, int]:
    return slot.day_of_week, to_minutes(slot.start_time), to_minutes(slot.end_time, is_end=True)


# ---------- Przedziały ----------
Intervals = dict[str, list[tuple[int, int]]]

def merge(ranges: list[tuple[str, int, int]]) -> Intervals:
    """Scala nachodzące i stykające się przedziały w obrębie dnia."""
    result: Intervals = {day: [] for day in DAYS}
    for day in DAYS:
        for start, end in sorted((s, e) for d, s, e in ranges if d == day and s < e):
            if result[day] and start <= result[day][-1][1]:
                prev_start, prev_end = result[day][-1]
                result[day][-1] = (prev_start, max(prev_end, end))
            else:
                result[day].append((start, end))
    return result

def _inside(free: Intervals, day: str, start: int, end: int) -> bool:
    return any(fs <= start and end <= fe for fs, fe in free.get(day, []))


# ---------- Plan użytkownika ----------
def current_plan(db: Session, user: User, create: bool = False) -> Plan | None:
    plans = plan_service.get_user_plans(db, user.id)
    if plans:
        return max(plans, key=lambda p: p.id)
    if not create:
        return None
    plan = Plan(user_id=user.id)
    db.add(plan)
    db.flush()
    return plan

def free_time(plan: Plan | None) -> Intervals:
    return merge([slot_range(s) for s in plan.time_slots if s.activity_type != EATING] if plan else [])

def _free_slot(day: str, start: int, end: int) -> TimeSlot:
    return TimeSlot(day_of_week=day, start_time=from_minutes(start),
                    end_time=from_minutes(end), activity_type=FREE)

def _rebuild(plan: Plan, free: Intervals, activities: list[TimeSlot], eating: list[TimeSlot] = ()) -> None:
    """Układa sloty planu: aktywności + wolne resztki (razem dokładnie = wolny czas) + jedzenie."""
    new_slots = []
    for day in DAYS:
        for free_start, free_end in free[day]:
            inside = sorted(
                (a for a in activities
                 if a.day_of_week == day and _inside({day: [(free_start, free_end)]}, *slot_range(a))),
                key=lambda a: to_minutes(a.start_time),
            )
            cursor = free_start
            for act in inside:
                _, start, end = slot_range(act)
                if start > cursor:
                    new_slots.append(_free_slot(day, cursor, start))
                new_slots.append(act)
                cursor = end
            if cursor < free_end:
                new_slots.append(_free_slot(day, cursor, free_end))
    new_slots.extend(eating)
    plan.time_slots = new_slots  # usunięte sloty kasuje cascade="delete-orphan"


def set_free_time(db: Session, user: User, ranges: list[tuple[str, int, int]]) -> Plan:
    """Zapisuje wolny czas. Aktywności, które nadal mieszczą się w wolnym czasie, zostają."""
    plan = current_plan(db, user, create=True)
    free = merge(ranges)
    kept = [s for s in plan.time_slots
            if s.activity_type not in (FREE, EATING) and _inside(free, *slot_range(s))]
    eating = [s for s in plan.time_slots if s.activity_type == EATING]
    _rebuild(plan, free, kept, eating)
    db.commit()
    db.refresh(plan)
    return plan


def plan_view(db: Session, plan: Plan | None) -> list[dict]:
    if not plan:
        return []
    meal_ids = {s.meal_id for s in plan.time_slots if s.meal_id}
    meals = {m.id: m for m in db.query(Meal).filter(Meal.id.in_(meal_ids))} if meal_ids else {}
    ratings = rating_service.ratings_by_meal(db, plan.user) if meal_ids else {}
    slots = sorted(plan.time_slots, key=lambda s: (DAYS.index(s.day_of_week), s.start_time))
    result = []
    for s in slots:
        day, start, end = slot_range(s)
        meal = meals.get(s.meal_id)
        result.append({
            "id": s.id,
            "day_of_week": day,
            "start_min": start,
            "end_min": end,
            "start": fmt(start),
            "end": fmt(end),
            "activity_type": s.activity_type,
            "meal_id": meal.id if meal else None,
            "meal_nazwa": meal.nazwa if meal else None,
            "ocena": ratings.get(meal.id) if meal else None,
            "czas_przygotowania": meal.czas_przygotowania if meal else None,
            "kalorie": meal.kalorie if meal else None,
            "recipe": s.recipe,
            "shopping_list": s.shopping_list,
        })
    return result


# ---------- Zapis odpowiedzi Gemini ----------
def parse_response(text: str) -> dict:
    """Wyciąga obiekt JSON z odpowiedzi (Gemini czasem dokleja ```json ... ```)."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("w odpowiedzi nie ma obiektu JSON")
    data = json.loads(text[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("odpowiedź nie jest obiektem JSON")
    return data

def _short_error(e: ValidationError) -> str:
    err = e.errors()[0]
    field = ".".join(str(p) for p in err.get("loc", ())) or "dane"
    return f"{field}: {err.get('msg', '')}"


def apply_generated(db: Session, user: User, data: dict) -> tuple[dict, list[str]]:
    """Zapisuje dania (MEALS) i sloty (PLAN) z odpowiedzi Gemini. Zwraca (podsumowanie, ostrzeżenia)."""
    plan = current_plan(db, user)
    free = free_time(plan)
    if not plan or not any(free.values()):
        raise ValueError("Najpierw zaznacz swój wolny czas.")
    warnings: list[str] = []

    # 1. Dania -> Meal + przypisanie do użytkownika
    name_to_id = {m.nazwa.strip().lower(): m.id for m in meal_service.get_user_meals(db, user.id)}
    saved_meals = 0
    for raw in data.get("meals") or []:
        try:
            meal_in = MealCreate.model_validate(raw)
        except ValidationError as e:
            name = raw.get("nazwa") if isinstance(raw, dict) else raw
            warnings.append(f"Pominięto danie {name!r} ({_short_error(e)}).")
            continue
        meal = meal_service.get_or_create_meal(db, meal_in.model_dump(mode="json"))
        if meal.kalorie is None and meal_in.kalorie:
            meal.kalorie = meal_in.kalorie  # danie znane już wcześniej, ale bez kalorii
        meal_service.assign_meal_to_user(db, user.id, meal.id)
        name_to_id[meal.nazwa.strip().lower()] = meal.id
        saved_meals += 1

    # 2. Sloty -> TimeSlot (aktywności tylko w wolnym czasie, jedzenie gdziekolwiek; bez nakładania się)
    accepted: list[TimeSlot] = []
    raw_slots = (data.get("plan") or {}).get("time_slots") if isinstance(data.get("plan"), dict) else None
    for i, raw in enumerate(raw_slots or [], start=1):
        if not isinstance(raw, dict):
            continue
        raw = dict(raw)
        raw.pop("id", None)
        meal_name = raw.pop("meal_nazwa", None)
        if meal_name:
            raw["meal_id"] = name_to_id.get(str(meal_name).strip().lower())
        if isinstance(raw.get("shopping_list"), list):
            items = []
            for item in raw["shopping_list"]:
                try:
                    items.append(ShoppingItem.model_validate(item).model_dump())
                except ValidationError:
                    warnings.append(f"Slot {i}: pominięto pozycję zakupów {item!r}.")
            raw["shopping_list"] = items
        try:
            slot_in = TimeSlotCreate.model_validate(raw)
        except ValidationError as e:
            warnings.append(f"Pominięto slot {i} ({_short_error(e)}).")
            continue
        if slot_in.activity_type == ActivityType.FREE:
            continue

        day = slot_in.day_of_week.value
        start, end = to_minutes(slot_in.start_time), to_minutes(slot_in.end_time, is_end=True)
        label = f"{day} {fmt(start)}–{fmt(end)} {slot_in.activity_type.value}"
        if slot_in.activity_type != ActivityType.EATING and not _inside(free, day, start, end):
            warnings.append(f"Pominięto slot {label}: wychodzi poza wolny czas.")
            continue
        if any(a.day_of_week == day and start < slot_range(a)[2] and slot_range(a)[1] < end for a in accepted):
            warnings.append(f"Pominięto slot {label}: nachodzi na inny slot.")
            continue
        accepted.append(TimeSlot(
            day_of_week=day,
            start_time=slot_in.start_time,
            end_time=slot_in.end_time,
            activity_type=slot_in.activity_type.value,
            meal_id=slot_in.meal_id,
            recipe=slot_in.recipe,
            shopping_list=[item.model_dump() for item in slot_in.shopping_list] if slot_in.shopping_list else None,
        ))

    # Jedzenie powinno mieć wcześniejsze gotowanie tego dania (w tym tygodniu)
    def week_min(slot: TimeSlot, is_end: bool = False) -> int:
        day, start, end = slot_range(slot)
        return DAYS.index(day) * DAY_MINUTES + (end if is_end else start)

    meal_names = {v: k for k, v in name_to_id.items()}
    for eat in (a for a in accepted if a.activity_type == EATING):
        cooked = any(c.activity_type == ActivityType.COOKING.value and c.meal_id == eat.meal_id
                     and week_min(c, is_end=True) <= week_min(eat) for c in accepted)
        if not cooked:
            day, start, end = slot_range(eat)
            warnings.append(f"Jedzenie {day} {fmt(start)}–{fmt(end)} "
                            f"({meal_names.get(eat.meal_id, '?')}): brak wcześniejszego gotowania tego dania.")

    total = sum(item["cena"] for slot in accepted for item in (slot.shopping_list or []))
    if total > user.budget:
        warnings.append(f"Suma zakupów ({total:.2f} zł) przekracza budżet tygodniowy ({user.budget:.2f} zł).")

    activities = [a for a in accepted if a.activity_type != EATING]
    eating = [a for a in accepted if a.activity_type == EATING]
    _rebuild(plan, free, activities, eating)
    db.commit()
    return {"meals": saved_meals, "slots": len(accepted), "eating": len(eating), "shopping_total": round(total, 2)}, warnings

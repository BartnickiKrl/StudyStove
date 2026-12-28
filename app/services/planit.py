"""Budowanie prompta PlanIT: wszystkie dane użytkownika -> Gemini -> JSON z daniami i planem.

Format odpowiedzi odpowiada schematom MealCreate (app/schemas/meal.py)
oraz TimeSlotCreate (app/schemas/plan.py), żeby dało się go zapisać w bazie.
"""
import json
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.meal import MealCategory, MealCost
from app.schemas.plan import ActivityType, DayOfWeek
from app.services import meal as meal_service
from app.services import rating as rating_service
from app.services import schedule as schedule_service
from app.ml import przewidywanie as ml

DAY_NAMES = {
    "MON": "poniedziałek", "TUE": "wtorek", "WED": "środa", "THU": "czwartek",
    "FRI": "piątek", "SAT": "sobota", "SUN": "niedziela",
}

GENDER_LABELS = {"mezczyzna": "mężczyzna", "kobieta": "kobieta"}
GOAL_LABELS = {
    "zwiekszenie_wagi": "zwiększenie wagi",
    "utrzymanie_wagi": "utrzymanie wagi",
    "zmniejszenie_wagi": "zmniejszenie wagi",
}


def _join(items) -> str:
    items = [str(i) for i in (items or []) if str(i).strip()]
    return ", ".join(items) if items else "brak"


def _values(enum) -> str:
    return " | ".join(f'"{e.value}"' for e in enum)


def daily_calories(user: User) -> int:
    """Dzienne zapotrzebowanie: Mifflin-St Jeor × współczynnik aktywności, skorygowane o cel."""
    bmr = 10 * user.weight + 6.25 * user.height - 5 * user.age + (5 if user.gender == "mezczyzna" else -161)
    workouts = user.workouts_per_week or 0
    factor = 1.2 if workouts == 0 else 1.375 if workouts <= 2 else 1.55 if workouts <= 5 else 1.725
    goal = {"zmniejszenie_wagi": -400, "zwiekszenie_wagi": 300}.get(user.training_goal, 0)
    return int(round((bmr * factor + goal) / 50) * 50)


def _user_section(user: User) -> str:
    return "\n".join([
        f"- Płeć: {GENDER_LABELS.get(user.gender, user.gender)}",
        f"- Wiek: {user.age} lat",
        f"- Waga: {user.weight:g} kg",
        f"- Wzrost: {user.height:g} cm",
        f"- Treningi w tygodniu: {user.workouts_per_week}",
        f"- Czas jednego treningu: {user.workout_duration} min",
        f"- Dojazd na trening: {user.workout_commute} min w jedną stronę",
        f"- Cel: {GOAL_LABELS.get(user.training_goal, user.training_goal)}",
        f"- Dzienne zapotrzebowanie kaloryczne (szacunek pod cel): ok. {daily_calories(user)} kcal",
        f"- Rodzaj diety: {user.diet_type}",
        f"- Budżet tygodniowy na jedzenie: {user.budget:g} zł",
        f"- Alergie (tych składników NIE WOLNO użyć): {_join(user.allergies)}",
        f"- Dostępny sprzęt kuchenny (używaj tylko tego): {_join(user.kitchen_equipment)}",
        f"- Preferencje smakowe: {_join(user.preferences)}",
        f"- Zawartość lodówki (wykorzystaj w pierwszej kolejności): {_join(user.fridge_contents)}",
    ])


def _meals_section(db: Session, user: User) -> str:
    meals = meal_service.get_user_meals(db, user.id)
    ratings = rating_service.ratings_by_meal(db, user)
    if not meals:
        return "Użytkownik nie ma jeszcze zapisanych dań."
    lines = [
        f'- "{m.nazwa}" (kategoria: {m.kategoria}, czas: {m.czas_przygotowania} min, koszt: {m.koszt}'
        + (f', {m.kalorie} kcal/porcja' if m.kalorie else '')
        + (f', ocena użytkownika: {ratings[m.id]}/5' if ratings.get(m.id) else '') + ')'
        for m in meals
    ]
    return (
        "Dania, które użytkownik już zna (możesz je wykorzystać ponownie pod tą samą nazwą):\n" + "\n".join(lines)
        + "\nOceny 1–5 mówią, jak bardzo danie smakowało: dania z oceną 4–5 chętnie powtarzaj i proponuj podobne, "
        "dań z oceną 1–2 NIE używaj ponownie i unikaj podobnych, ocena 3 – używaj rzadko."
    )


def _ml_section(db: Session, user: User) -> str:
    try:
        rek = ml.rekomendacje(rating_service.list_rated_meals(db, user))
    except Exception:
        rek = None
    if not rek:
        return "Brak przewidywan modelu ML (za malo ocen)."
    linie = [f"- Najbardziej pasujace typy dan: {_join(rek['pasujace_kategorie'])}"]
    if rek["niepasujace_kategorie"]:
        linie.append(f"- Najmniej pasujace typy dan: {_join(rek['niepasujace_kategorie'])}")
    linie.append(f"- Przyklady dan, ktore prawdopodobnie posmakuja: {_join(rek['przyklady'])}")
    return (
        "Model ML na podstawie ocen uzytkownika przewiduje:\n" + "\n".join(linie)
        + "\nProponuj wiecej dan z pasujacych typow, a mniej z niepasujacych. "
        "Alergie, dieta i budzet maja zawsze pierwszenstwo."
    )


def workout_slot_minutes(user: User) -> int:
    """Slot treningu = dojazd + trening + powrót."""
    return user.workout_duration + 2 * user.workout_commute


def _workout_text(user: User) -> str:
    total = workout_slot_minutes(user)
    if not user.workout_commute:
        return f"każdy trwa dokładnie {total} min"
    return (f"każdy trwa dokładnie {total} min: {user.workout_commute} min dojazdu + "
            f"{user.workout_duration} min treningu + {user.workout_commute} min powrotu")


def _free_time_section(db: Session, user: User) -> str:
    free = schedule_service.free_time(schedule_service.current_plan(db, user))
    if not any(free.values()):
        return "Użytkownik nie zaznaczył jeszcze wolnego czasu."
    lines = []
    for day, ranges in free.items():
        if ranges:
            text = ", ".join(f"{schedule_service.fmt(s)}–{schedule_service.fmt(e)}" for s, e in ranges)
            lines.append(f"- {day} ({DAY_NAMES[day]}): {text}")
    return (
        "Użytkownik ma czas na treningi, zakupy i gotowanie TYLKO w tych przedziałach:\n"
        + "\n".join(lines) + "\n"
        "Każdy slot \"trening\", \"zakupy\" i \"gotowanie\" musi w całości mieścić się w jednym z tych "
        "przedziałów. Sloty \"jedzenie\" mogą być także poza nimi. Żadne sloty nie mogą na siebie "
        f"nachodzić. Zaplanuj dokładnie {user.workouts_per_week} slotów \"trening\" ({_workout_text(user)}, "
        "w miarę możliwości nie dzień po dniu). Nie musisz wykorzystać całego wolnego czasu."
    )


def _format_section(user: User) -> str:
    workout_end = min(18 * 60 + workout_slot_minutes(user), 23 * 60 + 59)
    example = {
        "meals": [{
            "nazwa": "Kurczak curry z ryżem",
            "kategoria": "danie_miesne",
            "mieso": 1, "ryba": 0, "wege": 0, "ostre": 1,
            "czas_przygotowania": 35,
            "koszt": "sredni",
            "kalorie": 650,
        }],
        "plan": {
            "time_slots": [
                {
                    "day_of_week": "SUN",
                    "start_time": "11:00",
                    "end_time": "12:00",
                    "activity_type": "zakupy",
                    "meal_nazwa": None,
                    "recipe": None,
                    "shopping_list": [{"nazwa": "Pierś z kurczaka", "ilosc": "500 g", "cena": 14.99}],
                },
                {
                    "day_of_week": "MON",
                    "start_time": "17:00",
                    "end_time": "18:00",
                    "activity_type": "gotowanie",
                    "meal_nazwa": "Kurczak curry z ryżem",
                    "recipe": "Porcje: 2 (pon. obiad, wt. obiad)\n1. Ugotuj 150 g ryżu.\n2. Pokrój kurczaka...\n3. ...",
                    "shopping_list": None,
                },
                {
                    "day_of_week": "MON",
                    "start_time": "18:00",
                    "end_time": "18:30",
                    "activity_type": "jedzenie",
                    "meal_nazwa": "Kurczak curry z ryżem",
                    "recipe": None,
                    "shopping_list": None,
                },
                {
                    "day_of_week": "TUE",
                    "start_time": "13:30",
                    "end_time": "14:00",
                    "activity_type": "jedzenie",
                    "meal_nazwa": "Kurczak curry z ryżem",
                    "recipe": None,
                    "shopping_list": None,
                },
                {
                    "day_of_week": "TUE",
                    "start_time": "18:00",
                    "end_time": schedule_service.fmt(workout_end),
                    "activity_type": "trening",
                    "meal_nazwa": None,
                    "recipe": None,
                    "shopping_list": None,
                },
            ]
        },
    }
    activities = (ActivityType.COOKING, ActivityType.SHOPPING, ActivityType.WORKOUT, ActivityType.EATING)
    return "\n".join([
        "Zwróć WYŁĄCZNIE poprawny JSON (bez markdown, bez ```, bez komentarzy) o strukturze jak w przykładzie:",
        json.dumps(example, ensure_ascii=False, indent=2),
        "",
        "Dozwolone wartości:",
        f"- meals[].kategoria: {_values(MealCategory)}",
        f"- meals[].koszt: {_values(MealCost)}",
        "- meals[].mieso / ryba / wege / ostre: 0 albo 1",
        "- meals[].czas_przygotowania: liczba całkowita minut (1–600)",
        "- meals[].kalorie: liczba całkowita kcal w JEDNEJ porcji (1–5000)",
        f"- time_slots[].day_of_week: {_values(DayOfWeek)}",
        "- time_slots[].activity_type: " + " | ".join(f'"{a.value}"' for a in activities),
        '- time_slots[].start_time / end_time: "HH:MM", end_time później niż start_time',
    ])


def build_prompt(db: Session, user: User) -> str:
    return "\n\n".join([
        "Jesteś dietetykiem i planerem posiłków dla studenta. Przygotuj plan posiłków, "
        "gotowania, zakupów i treningów na cały tydzień (poniedziałek–niedziela) dla poniższego użytkownika.",
        "DANE UŻYTKOWNIKA:\n" + _user_section(user),
        "DANIA:\n" + _meals_section(db, user),
        "PREFERENCJE (MODEL ML):\n" + _ml_section(db, user),
        "WOLNY CZAS:\n" + _free_time_section(db, user),
        "\n".join([
            "ZASADY:",
            "1. \"meals\" to spis WSZYSTKICH dań na ten tydzień (bez duplikatów nazw). Jedzenie ma wystarczyć "
            "na cały tydzień: każdego dnia śniadanie, obiad i kolacja (21 posiłków). Jedno gotowanie może dać "
            "kilka porcji na kolejne dni (maks. 3 dni, potem jedzenie się psuje) – przy szybkich posiłkach "
            "(śniadania, kanapki) porcje na kilka dni wolno zrobić w jednym slocie.",
            "2. Każdy slot \"gotowanie\" ma \"meal_nazwa\" (dokładnie nazwa z \"meals\") oraz \"recipe\". "
            "Przepis zaczyna się linią \"Porcje: N (na które posiłki)\", a potem kroki – każdy w osobnej "
            "linii (\\n), z ilościami składników na wszystkie porcje; \"shopping_list\" = null.",
            "3. Każdy slot \"zakupy\" ma \"shopping_list\" z produktami potrzebnymi do dań do kolejnych "
            "zakupów; \"meal_nazwa\" i \"recipe\" = null. Zakupy muszą być przed gotowaniem, które z nich "
            "korzysta. Świeże mięso, ryby i pieczywo kupuj najwyżej 2 dni przed użyciem – jeśli trzeba, "
            "zaplanuj 2 zakupy w tygodniu. Nie kupuj tego, co jest w lodówce, i kupuj rozsądne opakowania.",
            "4. Każde danie z \"meals\" musi być ugotowane w co najmniej jednym slocie \"gotowanie\".",
            "5. Suma cen ze wszystkich list zakupów nie może przekroczyć budżetu tygodniowego. Ceny w zł, realne ceny z polskich sklepów.",
            "6. Bezwzględnie pomiń alergeny, trzymaj się rodzaju diety i używaj tylko dostępnego sprzętu.",
            "7. Białko i makroskładniki dopasuj do celu, wagi, wzrostu, wieku, płci i liczby treningów.",
            "8. czas_przygotowania dania musi zmieścić się w długości slotu, w którym jest gotowane.",
            "9. Slot \"trening\": \"meal_nazwa\", \"recipe\" i \"shopping_list\" = null. Jeden slot obejmuje "
            "dojazd, trening i powrót (długość podana w sekcji WOLNY CZAS) – nie dziel go na kilka slotów.",
            "10. Każdy z 21 posiłków ma własny slot \"jedzenie\" (15–30 min, realne pory: śniadanie rano, "
            "obiad w środku dnia, kolacja wieczorem) z \"meal_nazwa\" dania, które zostało ugotowane WCZEŚNIEJ "
            "(slot \"gotowanie\" tego dania kończy się przed jedzeniem); \"recipe\" i \"shopping_list\" = null. "
            "Liczba slotów \"jedzenie\" danego dania = liczba porcji z linii \"Porcje: N\" jego gotowań. "
            "Jedzenie może być poza wolnym czasem (np. w przerwie na uczelni), ale nie może nachodzić na inne sloty; "
            "jeśli gotujesz tuż przed posiłkiem, jedzenie zaczyna się po końcu gotowania.",
            "11. Każde danie w \"meals\" ma \"kalorie\" (kcal na porcję). Suma kalorii posiłków z każdego dnia "
            "ma być zbliżona (±10%) do dziennego zapotrzebowania z danych użytkownika.",
        ]),
        "FORMAT ODPOWIEDZI:\n" + _format_section(user),
    ])

from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
from app.models import user as user_model, plan as plan_model, meal as meal_model, auth as auth_model
from app.routers import user as user_router, plan as plan_router, meal as meal_router, auth as auth_router, planit as planit_router, rating as rating_router
from .gemini_api import generate_text
import uvicorn

Base.metadata.create_all(bind=engine)


def _add_missing_columns():
    # create_all nie dodaje nowych kolumn do istniejących tabel, więc dopisujemy je
    # sami, żeby stare bazy (np. w Dockerze) działały bez kasowania danych.
    from sqlalchemy import inspect, text
    missing = {
        "meals": {"kalorie": "INTEGER"},
        "user_meals": {"ocena": "INTEGER"},
        "users": {"workout_commute": "INTEGER NOT NULL DEFAULT 0", "workout_duration": "INTEGER NOT NULL DEFAULT 60"},
    }
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table, columns in missing.items():
            existing = {c["name"] for c in inspector.get_columns(table)}
            for name, sql_type in columns.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"))


_add_missing_columns()

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI()
app.include_router(auth_router.router)
app.include_router(user_router.router)
app.include_router(plan_router.router)
app.include_router(meal_router.router)
app.include_router(planit_router.router)
app.include_router(rating_router.router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

PAGES = {"/", "/login", "/profile", "/plan"}

@app.middleware("http")
async def no_cache_for_pages(request: Request, call_next):
    # Przeglądarka zawsze sprawdza, czy strony i skrypty się zmieniły (inaczej po
    # aktualizacji potrafi wziąć stary .js z pamięci i strona działa "po staremu")
    response = await call_next(request)
    if request.url.path in PAGES or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response

# Ekrany (HTML + JS z app/static, rozmawiają z API przez fetch)
@app.get("/", include_in_schema=False)
def home_page():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/planit", include_in_schema=False)
def planit_page():
    # PlanIT jest teraz częścią „Mój plan” (stare linki nadal działają)
    return RedirectResponse("/plan")

@app.get("/plan", include_in_schema=False)
def plan_page():
    return FileResponse(STATIC_DIR / "plan.html")

@app.get("/login", include_in_schema=False)
def login_page():
    return FileResponse(STATIC_DIR / "login.html")

@app.get("/profile", include_in_schema=False)
def profile_page():
    return FileResponse(STATIC_DIR / "profile.html")

@app.post("/api/gemini")
def gemini(prompt: str):
    try:
        # Przekazujemy do API samego prompta
        result = generate_text(prompt)
        return {"response": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

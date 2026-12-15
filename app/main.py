from fastapi import FastAPI, HTTPException
from app.database import Base, engine
from app.models import user as user_model, plan as plan_model, meal as meal_model
from app.routers import user as user_router, plan as plan_router, meal as meal_router
from .gemini_api import generate_text 
import uvicorn

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.include_router(user_router.router)
app.include_router(plan_router.router)
app.include_router(meal_router.router)

@app.get("/")
def root():
    return {"text": "Hello World"}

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
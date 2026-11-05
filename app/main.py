from fastapi import FastAPI, HTTPException
from .gemini_api import generate_text 
import uvicorn

app = FastAPI()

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
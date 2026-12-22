import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# To ładuje zmienne z pliku .env do środowiska Pythona
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

# Pobranie klucza
API_KEY = os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY')

# Zabezpieczenie na wypadek, gdyby nadal był problem
if not API_KEY:
    raise ValueError("Nie znaleziono klucza API! Upewnij się, że masz plik .env z GEMINI_API_KEY.")

# Inicjalizacja klienta w nowym SDK
client = genai.Client(api_key=API_KEY)

def generate_text(prompt: str) -> str:
    """
    Prosta funkcja testowa wysyłająca tylko tekst do modelu Gemini.
    """
    generation_config = {
        'max_output_tokens': 65536,
        'thinking_level': 'medium',
    }

    # Wywołanie API Gemini
    interaction = client.interactions.create(
        model='models/gemini-3.6-flash',
        input=prompt,
        generation_config=generation_config,
    )

    # SDK skleja tekst odpowiedzi w output_text
    text = getattr(interaction, 'output_text', None)
    if text:
        return text

    # Zapasowo: teksty z kroków "model_output" (krok ma listę content z TextContent)
    parts = []
    for step in interaction.steps or []:
        if getattr(step, 'type', None) != 'model_output':
            continue
        for item in getattr(step, 'content', None) or []:
            if getattr(item, 'text', None):
                parts.append(item.text)
    if parts:
        return "".join(parts)

    raise ValueError("Gemini nie zwrócił tekstu odpowiedzi.")
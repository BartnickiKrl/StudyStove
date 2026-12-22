# StudyStove

Aplikacja webowa dla studentów, którzy nie mają czasu planować posiłków i treningów, a chcą to zrobić szybko i wygodnie.

Użytkownik podaje dane, ocenia dania i zaznacza wolne godziny w tygodniu. StudyStove (z pomocą Gemini) układa cały tydzień:

- **posiłki** dopasowane do celu, diety, alergii i budżetu, z kaloriami;
- **gotowanie** z przepisami, także na kilka dni naprzód;
- **zakupy** z listą produktów i cenami;
- **treningi** z uwzględnieniem dojazdu.

Plan jest umieszczony na siatce tygodnia, a po kliknięciu kafelka pokaże się przepis albo lista zakupów. Oceny dań i zawartość lodówki sprawiają, że każdy kolejny tydzień jest lepiej dopasowany.

## Uruchomienie

1. Utwórz plik `app/.env` z kluczem Gemini:
   ```
   GEMINI_API_KEY=twój_klucz
   ```
2. Uruchom:
   ```
   docker compose up --build
   ```
3. Otwórz http://localhost:8000 (dokumentacja API: http://localhost:8000/docs).

## Technologie

FastAPI · SQLAlchemy (SQLite) · Google Gemini · HTML + JavaScript (bez frameworka) · Docker

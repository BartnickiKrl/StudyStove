# StudyStove

Aplikacja webowa dla studentów, którzy nie mają czasu planować posiłków i treningów, a chcą mieć to z głowy szybko i wygodnie.

Podajesz swoje dane, oceniasz kilka dań i zaznaczasz, kiedy masz wolne. StudyStove (z pomocą Gemini) układa Ci cały tydzień:

- **posiłki** dopasowane do celu, diety, alergii i budżetu, z kaloriami;
- **gotowanie** z przepisami, także na kilka dni naprzód;
- **zakupy** z listą produktów i cenami;
- **treningi** z uwzględnieniem dojazdu.

Plan widzisz na siatce tygodnia, a po kliknięciu kafelka dostajesz przepis albo listę zakupów. Oceny dań i zawartość lodówki sprawiają, że każdy kolejny tydzień jest lepiej dopasowany.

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

Jak to działa w środku: [ARCHITEKTURA.md](ARCHITEKTURA.md).

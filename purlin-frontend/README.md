# Purlin Enterprise Frontend (Vite + React)

## Setup

```bash
npm install
cp .env .env
npm run dev
```

## Backend

Set API URL in `.env`:

```bash
VITE_API_URL=http://51.20.54.11:8000
```

Expected endpoints:
- GET `/profiles`
- GET `/sections/{family}`
- POST `/optimize`
- POST `/calculate`
- POST `/generate-report`

## Notes
- Loads in UI are **area loads (kN/m²)**. They are converted to line loads using `spacing (m)`.
- PDF export depends on backend returning a PDF payload. If not available, open HTML report and print to PDF.

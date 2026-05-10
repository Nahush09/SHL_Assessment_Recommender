# Conversational SHL Assessment Recommender

FastAPI service for the SHL AI Intern take-home assignment. It exposes:

- `GET /health`
- `POST /chat`

The agent is stateless. Each `/chat` request receives the full message history, decides whether to clarify, recommend, refine, compare, or refuse, and returns the exact required schema.

## Setup

```powershell
python -m pip install -r requirements.txt
python scripts\scrape_catalog.py
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

`data/catalog.json` is included. The normal scrape command reuses it; refresh from SHL only when needed:

```powershell
python scripts\scrape_catalog.py --force
```

## Quick Checks

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health

$body = @{ messages = @(@{ role = 'user'; content = 'I need an assessment' }) } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri http://127.0.0.1:8000/chat -Method Post -ContentType 'application/json' -Body $body

$body = @{ messages = @(@{ role = 'user'; content = 'Hiring a mid-level Java developer who works with stakeholders. Include personality.' }) } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri http://127.0.0.1:8000/chat -Method Post -ContentType 'application/json' -Body $body

$body = @{ messages = @(@{ role = 'user'; content = 'Hiring a mid-level Java developer' }, @{ role = 'assistant'; content = 'Here are assessments.' }, @{ role = 'user'; content = 'Actually add personality tests' }) } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri http://127.0.0.1:8000/chat -Method Post -ContentType 'application/json' -Body $body

$body = @{ messages = @(@{ role = 'user'; content = 'What is the difference between OPQ32r and Global Skills Development Report?' }) } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri http://127.0.0.1:8000/chat -Method Post -ContentType 'application/json' -Body $body
```

## Tests

```powershell
python -m unittest discover -s tests
```

If port `8000` is already in use, either stop the existing server or run on another port:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

## Deployment

The app is ready for Render/Railway-style hosting. Keep `data/catalog.json` in the repo so the deployed service does not need to scrape SHL at startup.

Render settings:

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Submission needs:

- Public API URL, for example `https://your-app.onrender.com`
- Health endpoint: `https://your-app.onrender.com/health`
- Chat endpoint: `https://your-app.onrender.com/chat`
- Approach document: `docs/approach.md`

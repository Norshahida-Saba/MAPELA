# Shelter Routing Demo API (Unacast + Capacity-aware Broadcast)

This project is a demo REST API for emergency routing:
- Ingest user location points (from Unacast pull or direct POST)
- Assign each user to the nearest shelter with available capacity
- Broadcast phone instructions (simulated by default, Twilio optional)

## 1) Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## 2) Configure `.env`

At minimum:
- `UNACAST_API_KEY`: your Unacast API key
- `UNACAST_LOCATIONS_PATH`: endpoint path returning location data
- `SMS_DRY_RUN=true` for simulation (default)

For real SMS via Twilio:
- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_FROM_PHONE`
- set `SMS_DRY_RUN=false`

## 3) Run

```powershell
uvicorn app.main:app --reload
```

Open Swagger UI:
- http://127.0.0.1:8000/docs

## 3.1) Run tests

```powershell
pytest -q
```

## 4) Typical demo flow

1. Create shelters via `POST /shelters`
2. Pull Unacast data via `POST /locations/pull-unacast` (or use `POST /locations/ingest`)
3. Run assignment via `POST /assignments/run`
4. Review assignments via `GET /assignments`
5. Broadcast via `POST /broadcast/run`

## 5) Expected Unacast payload mapping

The pull endpoint maps each item from `data` (or top-level array) with:
- `user_id`
- `latitude`
- `longitude`
- `phone_number` (optional)
- `timestamp` (optional, ISO format preferred)

If your Unacast response has different field names, update mapping in `app/services/unacast_client.py`.

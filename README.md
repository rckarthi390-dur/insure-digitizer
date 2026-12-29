# Insure Digitizer — Policy JSON Validator API

A FastAPI service using Pydantic v2 to validate, normalize, and check warnings on insurance policy JSON payloads. All sample payloads in `sample_data/` use synthetic placeholder data.

## Project Structure

```text
insure-digitizer/
├── app/
│   ├── __init__.py
│   ├── config.py        # Environment-based app settings
│   ├── errors.py        # Structured 422 and 500 error handlers
│   ├── main.py          # FastAPI app and HTTP endpoints
│   ├── middleware.py    # PII-safe request logging + X-Request-ID
│   ├── schemas.py       # Pydantic v2 models and cross-field rules
│   └── validators.py    # Pure warning logic (no FastAPI dependency)
├── sample_data/
│   ├── valid_policy.json
│   ├── invalid_dates.json
│   ├── invalid_nominees.json
│   └── invalid_amounts.json
├── tests/
│   └── test_policies.py # Automated pytest suite
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Setup

### 1. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment variables (optional)

Copy `.env.example` to `.env` locally if you want to customize settings (never commit `.env`):
- `APP_NAME` (default: `Insure Digitizer - Policy JSON Validator API`)
- `APP_VERSION` (default: `0.1.0`)
- `APP_ENV` (`dev` or `prod`, default: `dev`)
- `EXPIRY_WARNING_DAYS` (integer `>= 0`, default: `30`)

### 4. Run the server

```bash
uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000` (interactive OpenAPI docs at `http://127.0.0.1:8000/docs`).

## Running Automated Tests

```bash
pytest -v
```

All tests use synthetic data and deterministic date mocking, so they pass reliably on any date.

## Testing with `curl`

> **Windows PowerShell tip:** Use `curl.exe` instead of `curl` (PowerShell aliases `curl` to `Invoke-WebRequest`).

### Health check (`GET /health`)

```bash
curl http://127.0.0.1:8000/health
```

Expected response (`200 OK`):
```json
{"status":"ok","version":"0.1.0"}
```

### Validate a valid policy (`POST /api/v1/policies/validate`)

```bash
curl -X POST http://127.0.0.1:8000/api/v1/policies/validate \
  -H "Content-Type: application/json" \
  -d @sample_data/valid_policy.json
```

Expected response (`200 OK`): `valid: true`, trimmed/uppercased `normalized_policy`, and an expiry warning when `end_date` is within 30 days (or already past).

### Validate invalid sample payloads (expect `422 Unprocessable Content`)

```bash
# end_date before start_date
curl -X POST http://127.0.0.1:8000/api/v1/policies/validate \
  -H "Content-Type: application/json" \
  -d @sample_data/invalid_dates.json

# Nominee shares do not sum to 100
curl -X POST http://127.0.0.1:8000/api/v1/policies/validate \
  -H "Content-Type: application/json" \
  -d @sample_data/invalid_nominees.json

# premium_amount >= sum_insured
curl -X POST http://127.0.0.1:8000/api/v1/policies/validate \
  -H "Content-Type: application/json" \
  -d @sample_data/invalid_amounts.json
```

### Inline JSON example

```bash
curl -X POST http://127.0.0.1:8000/api/v1/policies/validate \
  -H "Content-Type: application/json" \
  -d '{
    "policy_number": "  pol-2026-0099 ",
    "insurer_name": "Demo Shield Insurance",
    "holder_name": "  Aarav   Test ",
    "policy_type": "HEALTH",
    "start_date": "2026-01-01",
    "end_date": "2027-06-01",
    "sum_insured": 500000,
    "premium_amount": 12000,
    "currency": "inr",
    "nominees": [
      {"name": "Maya Test", "relationship": "spouse", "share_percent": 100}
    ]
  }'
```

# Retinal Screening API

Production FastAPI backend for multi-label retinal disease classification.

## Stack

- Python 3.12, managed by [uv](https://docs.astral.sh/uv/)
- FastAPI 0.115 + Pydantic v2 + structlog
- PyTorch 2.5 + timm (`SceneGraphTransformer` model)
- Versioned API at `/api/v1`

## Setup

```bash
cd backend
uv sync                    # creates .venv and installs deps
cp .env.example .env       # adjust MODEL_PATH if needed
```

## Run (development)

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

Then open <http://localhost:8080/docs> for the OpenAPI explorer.

## Run (production)

```bash
APP_ENV=production \
ALLOW_DEMO_MODE=false \
API_KEY=replace-me \
uv run uvicorn app.main:app --host 0.0.0.0 --port 8080 --workers 1
```

## Endpoints

| Method | Path                    | Purpose                                |
|--------|-------------------------|----------------------------------------|
| GET    | `/api/v1/health`        | Operational status, model mode, device |
| GET    | `/api/v1/readyz`        | Live-readiness probe                   |
| GET    | `/api/v1/diseases`      | List all 45 detectable conditions      |
| POST   | `/api/v1/predict`       | Authenticated multipart upload → predictions |

## Demo mode

If `MODEL_PATH` does not point to a valid checkpoint, development can run in
**demo mode** and return deterministic stub probabilities derived from image
bytes. Production should set `ALLOW_DEMO_MODE=false` so startup fails closed.

## Production controls

- `API_KEY` and `REQUIRE_PREDICT_API_KEY` protect `/predict`.
- `PREDICTION_RATE_LIMIT_PER_MINUTE` rate-limits inference calls.
- `MINIMUM_FUNDUS_VERDICT=accept` makes the non-fundus gate stricter for production.
- `MODEL_SHA256` can pin a trusted artifact digest.
- `ALLOW_UNSAFE_MODEL_DESERIALIZATION` must stay `false` unless you intentionally load a trusted legacy checkpoint.

## Tests

```bash
uv run pytest
```

## Layout

```
backend/
├── app/
│   ├── main.py                 # FastAPI factory + middleware + handlers
│   ├── core/                   # Config, logging, lifespan
│   ├── api/v1/endpoints/       # health, diseases, predict
│   ├── schemas/                # Pydantic v2 contracts
│   ├── services/               # inference, preprocessing, disease_catalog
│   └── ml/                     # SceneGraphTransformer (vignn.py)
└── tests/
```

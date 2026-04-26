# Retinal Screening Platform

AI-assisted multi-label retinal image screening across **45 conditions**, powered
by a `SceneGraphTransformer` model exposed via a hardened FastAPI backend and
consumed through a Next.js server-side proxy.

```
retinal-screening/
├── backend/             # FastAPI + uv + Pydantic v2  (port 8080)
├── frontend/            # Next.js 16 + Bun + TanStack Query + Zustand  (port 3000)
├── models/              # Model checkpoints (mounted into the backend)
├── docs/                # Project documentation (this folder)
└── docker-compose.yml   # Orchestrates backend + frontend
```

## Quick start (development)

You need [`uv`](https://docs.astral.sh/uv/) and [`bun`](https://bun.sh/).

**Terminal 1 — backend**

```bash
cd backend
uv sync
cp .env.example .env
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

**Terminal 2 — frontend**

```bash
cd frontend
bun install
cp .env.example .env.local
bun run dev   # http://localhost:3000
```

Open <http://localhost:3000> — the Next.js dev server proxies `/api/backend/*`
to FastAPI on `:8080`.

## Quick start (Docker)

```bash
cp .env.example .env   # set API_KEY for docker / production-like runs
docker compose up --build
```

Then open <http://localhost:3000>.

## Demo mode

If `MODEL_PATH` does not point to a valid `.pth` checkpoint, development can
run in **demo mode** and return deterministic stubbed probabilities. Production
deployments are configured to fail closed instead of silently serving demo
results.

To run with real weights, place a checkpoint at the path referenced in
`backend/.env` (default `../models/best_model_mobile.pth`) and restart the
backend.

## API surface

All endpoints under `/api/v1/`:

| Method | Path                | Purpose                                            |
|--------|---------------------|----------------------------------------------------|
| GET    | `/health`           | Operational status + model mode                    |
| GET    | `/readyz`           | Readiness for live inference                       |
| GET    | `/diseases`         | List all 45 detectable conditions                  |
| POST   | `/predict`          | Authenticated multipart image upload → predictions |

Interactive OpenAPI explorer is available in development by default and
disabled in production unless explicitly enabled.

## Stack

**Backend** — Python 3.12, FastAPI 0.115, Pydantic v2, structlog, PyTorch 2.5,
timm, uv-managed venv, pytest + httpx for ASGI tests.

**Frontend** — Next.js 16.2.3 App Router, React 19, TypeScript strict, Bun
runtime, TanStack Query v5, Zustand v5, Tailwind CSS, shadcn/ui (new-york),
Recharts, Sonner, Lucide.

**Containers** — split Dockerfiles per service, `docker-compose.yml` orchestrates
both with healthchecks. Frontend depends on a healthy backend before booting.

## Architecture highlights

- **Self-contained backend** — model architecture (`SceneGraphTransformer`) is
  embedded in `backend/app/ml/`, no shared imports with the legacy Streamlit
  code.
- **Single source of truth** for the 45 disease classes lives in
  `backend/app/services/disease_catalog.py`; categories and referral priorities
  are derived from clinical conventions and surfaced in `/diseases`.
- **Typed contracts** — every endpoint has a Pydantic `response_model`; the
  frontend types in `frontend/lib/api/types.ts` mirror those exactly.
- **Fail-closed backend** — production startup requires a live model and a
  configured prediction API key; readiness stays red until both are in place.
- **Non-fundus safety gate** — uploads are checked for fundus-like colour,
  geometry, framing, and vignette before inference; non-eye images are blocked
  by default.
- **Server-side API proxy** — the browser calls same-origin `/api/backend/*`,
  while Next.js forwards requests to FastAPI with deployment credentials
  attached.

## Tests

```bash
# Backend
cd backend && uv run pytest

# Frontend type-check + build
cd frontend && bun run typecheck && bun run build
```

## Disclaimer

For research and clinical screening assistance only. Not a medical device. All
results require confirmation by a qualified ophthalmologist.

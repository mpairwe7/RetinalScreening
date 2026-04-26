---
title: Retinal Screening
emoji: 👁
colorFrom: blue
colorTo: green
sdk: docker
pinned: false
license: mit
short_description: AI-assisted retinal screening — FastAPI + Next.js
---

# Retinal Screening

AI-assisted multi-label retinal screening across **45 conditions** (FastAPI + Next.js).

📖 **Full documentation:** [`docs/README.md`](./docs/README.md)

## Quick start

```bash
# Backend
cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8080

# Frontend
cd frontend && bun install && bun run dev   # http://localhost:3000
```

Or with Docker: `docker compose up --build`.

> **For research and clinical screening assistance only. Not a medical device.**
> All results require confirmation by a qualified ophthalmologist.

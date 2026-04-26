# Retinal Screening — Frontend

Next.js 16 + React 19 + TypeScript front-end for the Retinal Screening platform.

## Stack

- **Next.js 16.2.3** (App Router, Turbopack dev)
- **Bun** as runtime and package manager
- **TanStack Query v5** for server state, **Zustand v5** for UI state
- **Tailwind CSS** + **shadcn/ui (new-york)** primitives, **Lucide** icons
- **Recharts** for visualizations, **Sonner** toasts, **react-dropzone** uploads

## Setup

```bash
cd frontend
bun install
cp .env.example .env.local
```

## Run (development)

```bash
bun run dev          # http://localhost:3000
```

The app serves a server-side route handler at `/api/backend/*`, which forwards
requests to the FastAPI backend at `API_INTERNAL_URL` and can attach
`API_PROXY_KEY` without exposing it to the browser.

## Run (production)

```bash
bun run build
bun run start
```

## Layout

```
frontend/
├── app/
│   ├── layout.tsx              # Root layout (header/footer, providers)
│   ├── providers.tsx           # QueryClientProvider, ThemeProvider, Toaster
│   ├── page.tsx                # Upload + analysis dashboard
│   ├── diseases/page.tsx       # Disease catalog with filters
│   └── about/page.tsx          # Platform information
├── components/
│   ├── ui/                     # shadcn primitives
│   ├── upload/                 # ImageUploader, SettingsPanel
│   ├── analysis/               # Dashboard, charts, recommendations
│   ├── layout/                 # Header, Footer
│   └── shared/                 # ApiStatus, ThemeToggle
└── lib/
    ├── api/                    # Typed client, types
    ├── hooks/                  # use-predict, use-health, use-diseases
    ├── stores/                 # analysis-store, settings-store
    └── utils/                  # cn, formatters
```

## Conventions

- Server components by default; mark interactive components `"use client"`.
- Use TanStack Query for anything that touches the network.
- Use Zustand for ephemeral UI state that crosses route boundaries.
- All API types live in `lib/api/types.ts` and mirror the backend Pydantic schemas.

# PhishGuard AI — Admin Console

Authenticated **Next.js 16** (App Router, TypeScript, Tailwind CSS) security administration console for PhishGuard AI.

## Features

- **Dashboard**: prediction overview and top flagged domains.
- **Prediction History**: browse stored origin-level verdicts and metadata.
- **Domain Policies**: manage allowlist and blocklist overrides.
- **Staff Reports**: review disputed predictions and submit verified labels (`0` = benign, `1` = phishing) for retraining.
- **Model Registry**: inspect versioned model metrics, thresholds, and active status.

## Environment Variables

Copy `.env.example` to `.env.local` for standalone local development:

- `BACKEND_URL` — FastAPI backend URL (default `http://api:8000` in Docker Compose).
- `ADMIN_API_KEY` — shared key sent by the Next.js server proxy as `X-Admin-Key`.
- `ADMIN_CONSOLE_PASSWORD` — password for the `admin` console user.

## Local Development

```bash
npm install
npm run dev
```

For full-stack setup (PostgreSQL, Redis, FastAPI, Admin Console), see the root [README.md](../README.md).

## Checks

```bash
npx tsc --noEmit
npm run lint
```

# MuryaHausa Deployment & Operations Guide

## Architecture Split
- **Frontend PWA (`apps/murya-collect`):** Hosted on **Vercel** (`Root Directory: apps/murya-collect`, configured via `apps/murya-collect/vercel.json`).
- **Backend API (`services/api`):** Hosted on **Render** (via `render.yaml`), Railway, Fly.io, or a VPS with **PostgreSQL** (`asyncpg`) and **Cloudflare R2 / S3** (`STORAGE_BACKEND=s3`).

---

## Division of Responsibilities

| Area | Automated / Agent-Handled | Human Owner Required (Aminu / Ahmed Idris) |
|---|---|---|
| **Code & CI Checks** | GitHub Actions ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) runs `ruff`, `pytest`, `alembic upgrade head`, `tsc`, `eslint`, `next build`, and `murya-eval` | Review & merge Pull Requests into `main` |
| **Frontend Deployment** | [`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml) or Vercel Git integration builds and deploys `apps/murya-collect` | Connect GitHub repo in Vercel (or supply `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` secrets), set `NEXT_PUBLIC_API_URL`, and approve custom domain |
| **Backend & Database** | [`render.yaml`](../render.yaml) builds `services/api/Dockerfile`, runs `alembic upgrade head` pre-deploy, and seeds prompts (`AUTO_SEED=true`) | Create Render/Cloudflare R2 accounts, approve hosting/billing tier, and set secret env vars (`S3_*`, `CORS_ORIGINS`, `RENDER_DEPLOY_HOOK_URL`) |
| **Security & Governance** | Enforces JWT auth, PBKDF2 hashing, presigned upload MIME/size checks, and `open_cc` vs `commercial_partner` isolation | Generate/rotate production `JWT_SECRET_KEY` and S3 API keys; authorize production releases |
| **ML Training & Eval** | Dataset export scripts, Whisper/Piper training runs, CTranslate2 quantization, and `ml/murya-eval` WER/CER benchmarks | Approve GPU compute budget and promote validated model weights to production |

---

## One-Time Secret Checklist (GitHub Repository Secrets)
If using GitHub Actions deployment ([`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml)), add these secrets under **GitHub -> Settings -> Secrets and variables -> Actions**:
- `VERCEL_TOKEN`
- `VERCEL_ORG_ID`
- `VERCEL_PROJECT_ID`
- `RENDER_DEPLOY_HOOK_URL` *(optional, if using Render auto-deploy trigger)*

### Note on Managed Postgres `DATABASE_URL` Drivers
Render, Railway, and Neon often provide `postgresql://` or `postgres://` connection strings. [`Settings.ensure_asyncpg_driver`](../services/api/app/core/config.py) automatically converts those schemes to `postgresql+asyncpg://` at startup.

# MuryaHausa — Product Requirements & Technical Architecture

## 1. Overview
**MuryaHausa** is an open-source Hausa Speech & NLP platform maintained by **Enovate Lab** (Kano, Nigeria). It enables low-bandwidth voice crowdsourcing, peer audio validation, and inference/benchmarking for Northern Nigerian Hausa dialects (`kano`, `sokoto`, `zaria`, `bauchi`) and **Engausa** (Hausa-English code-switching).

### Core Objectives
1. Collect consented, dialect-tagged Hausa and Engausa voice clips reliably on low-end Android devices and intermittent 3G networks.
2. Validate audio quality and prompt fidelity through peer consensus (`Tabbatar` mode) before dataset inclusion.
3. Provide a clean developer SDK (`murya`) and standardized WER/CER dialect evaluation harness (`ml/murya-eval`).
4. Support sustainable open-source governance under a dual-license model (`Apache-2.0` for software, `CC BY-NC-SA 4.0` for the base community dataset).

---

## 2. Repository Monorepo Structure
```text
muryahausa/
├── apps/
│   └── murya-collect/          # Next.js 15 (App Router) PWA for voice recording & peer validation
├── packages/
│   └── murya-sdk/              # Python & TypeScript client SDK for ASR/TTS inference
├── services/
│   └── api/                    # FastAPI backend (auth, prompt queue, S3/R2 audio upload, validation)
├── ml/
│   ├── murya-asr/              # Whisper fine-tuning & quantized ONNX/CTranslate2 inference scripts
│   ├── murya-tts/              # Piper / XTTS fine-tuning scripts
│   └── murya-eval/             # Standardized WER/CER benchmark runner across dialects
├── docs/
│   └── PRD.md                  # This specification
├── docker-compose.yml          # Local Postgres, MinIO (S3-compatible), FastAPI, Next.js
├── CONTRIBUTING.md             # Contributor guide & good-first-issue workflow
└── LICENSE                     # Apache-2.0 (Code) / CC BY-NC-SA 4.0 (Base Dataset)
```

---

## 3. Domain Model & Enums

### 3.1 Dialects (`Dialect`)
- `kano` — Kano Hausa
- `sokoto` — Sokoto / Sakkwatanci
- `zaria` — Zaria / Zazzaganci
- `bauchi` — Bauchi Hausa
- `engausa` — Hausa-English code-switching

### 3.2 Domains (`Domain`)
- `general` — Everyday conversational Hausa
- `fintech` — Mobile money, POS agents, banking, transfers
- `agri` — Farming, markets, weather, livestock
- `health` — Community health, clinics, maternal/child care

### 3.3 Consent Tiers (`ConsentTier`)
- `open_cc` — Open dataset contribution (`CC BY-NC-SA 4.0`)
- `research_only` — Academic & non-commercial research only
- `commercial_partner` — Eligible for Enovate Lab commercial dataset/API licensing

### 3.4 Clip Lifecycle (`ClipStatus`)
1. `pending_upload` — Presigned upload URL issued; awaiting client PUT + completion callback.
2. `pending_validation` — Audio uploaded; queued for peer validation.
3. `validated` — Reached 2 `approve` votes before 2 `reject` votes.
4. `rejected` — Reached 2 `reject` votes.

---

## 4. Database Schema (`services/api`)

| Table | Key Fields | Constraints / Notes |
|---|---|---|
| `users` | `id` (UUID PK), `handle`, `dialect`, `age_group`, `consent_tier`, `points`, `created_at` | `handle` optional/unique; lightweight onboarding for 3G mobile |
| `prompts` | `id` (UUID PK), `text`, `dialect`, `domain`, `is_active`, `created_at` | Seeded with 30 Hausa & Engausa prompts |
| `audio_clips` | `id` (UUID PK), `prompt_id` (FK), `user_id` (FK), `object_key`, `content_type`, `dialect`, `domain`, `consent_tier`, `duration_sec`, `status`, `approve_count`, `reject_count`, `created_at` | Server-generated `object_key`; max duration validated |
| `validation_votes` | `id` (UUID PK), `clip_id` (FK), `voter_id` (FK), `decision` (`approve` \| `reject`), `reason`, `created_at` | Unique `(clip_id, voter_id)`; self-validation forbidden |

### Consensus Logic
- A user **cannot** validate their own clip (`clip.user_id != voter_id`).
- A user **cannot** vote more than once on the same clip (HTTP `409 Conflict`).
- Only clips in `pending_validation` accept votes.
- Reaching `approve_count >= 2` transitions clip `status` to `validated` and awards contributor/validator points.
- Reaching `reject_count >= 2` transitions clip `status` to `rejected`.
- A `1-1` split remains `pending_validation` until a 3rd distinct voter breaks the tie.

---

## 5. REST API Specification (`/v1/*`)

| Method & Path | Purpose | Notes |
|---|---|---|
| `GET /v1/health` | Service readiness | Returns `{ status, database, storage }` |
| `POST /v1/users/onboard` | Contributor onboarding | Creates/returns `User` with `dialect`, `age_group`, `consent_tier` |
| `GET /v1/prompts/next` | Next recording prompt | Optional `domain`, `dialect`, `user_id` filters |
| `POST /v1/clips/presign` | Start clip upload | Validates MIME (`audio/webm`, `audio/ogg`, `audio/wav`) and creates `pending_upload` clip + presigned S3 PUT URL |
| `POST /v1/clips/{clip_id}/complete` | Finalize upload | Records `duration_sec`, moves status to `pending_validation` |
| `GET /v1/clips/validate/next` | Next clip to validate | Excludes clips authored or already voted on by `voter_id`; returns presigned GET URL |
| `POST /v1/clips/{clip_id}/vote` | Submit peer vote | Enforces 2-vote consensus & duplicate/self-vote checks |
| `GET /v1/leaderboard` | Community leaderboard | Top contributors ordered by `points` with clip & vote counts |
| `POST /v1/inference/transcribe` | Hosted ASR endpoint | Accepts audio upload/URI for `murya-sdk` hosted mode (optional stub/adapter) |
| `POST /v1/inference/synthesize` | Hosted TTS endpoint | Accepts Hausa text + dialect for `murya-sdk` hosted mode (optional stub/adapter) |

---

## 6. Low-Bandwidth PWA (`apps/murya-collect`)
- **Mobile-first UI** designed for 360px+ screens on low-end Android devices and 3G links.
- **Onboarding (`/onboard`):** Select Hausa dialect/Engausa, age group (`18-24`, `25-34`, `35-44`, `45+`), and consent tier.
- **Record Mode — *Yi Magana* (`/record`):**
  - Displays prompt text, dialect badge, and domain tag.
  - Captures low-bitrate Opus/WebM audio via `MediaRecorder` + lightweight Web Audio API `AnalyserNode` waveform canvas.
  - Queues recordings offline in **IndexedDB** when offline or on upload failure, with one-tap/automatic sync when connectivity returns.
- **Validate Mode — *Tabbatar* (`/validate`):**
  - Streams next pending clip, displays prompt text, and lets validator submit **Approve** (*Ya Dace*) or **Reject** (*Bai Dace Ba*).
- **Leaderboard (`/leaderboard`):** Community points, submitted clips, and validation counts.

---

## 7. SDK & Evaluation Harness
- **`packages/murya-sdk` (`murya` Python package):**
  - Unified `transcribe(audio, dialect=..., mode=...)` and `synthesize(text, dialect=..., mode=...)`.
  - Supports `mode="hosted"` (REST API via `httpx`) and `mode="local"` (Faster-Whisper / ONNX fallback).
- **`ml/murya-eval/evaluate.py`:**
  - Consumes a JSONL manifest (`dialect`, `reference`, `hypothesis` / audio input) and calculates **WER** and **CER** per dialect plus overall summary, outputting a clean Markdown table.

---

## 8. Licensing & Sustainability
- **Source code:** `Apache-2.0`
- **Base community dataset & prompts:** `CC BY-NC-SA 4.0`
- **Commercial licensing:** Enovate Lab offers commercial API access and commercial-tier datasets (`commercial_partner` consent tier) to fund continued open-source maintenance and contributor incentives.

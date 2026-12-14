# MuryaHausa

**Open Hausa Speech & NLP Infrastructure for Northern Nigeria and Beyond**

[![Code License: Apache-2.0](https://img.shields.io/badge/Code%20License-Apache%202.0-blue.svg)](LICENSE)
[![Dataset License: CC BY-NC-SA 4.0](https://img.shields.io/badge/Dataset%20License-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

Maintained by **Enovate Lab** (Kano, Nigeria) • *Made with Google Antigravity*

---

## Why MuryaHausa?

Most global speech models underperform on Northern Nigerian Hausa because they lack dialectal diversity, domain-specific vocabulary (mobile money, agriculture, community health), and natural **Engausa** (Hausa–English code-switching).

MuryaHausa provides open, low-bandwidth infrastructure to close that gap:
- **Dialect Coverage:** Built for **Kano**, **Sokoto (Sakkwatanci)**, **Zaria (Zazzaganci)**, **Bauchi**, and **Engausa** speakers.
- **3G-First Voice Crowdsourcing:** An installable offline-capable PWA ([apps/murya-collect](apps/murya-collect)) capturing 24 kbps Opus audio with IndexedDB offline queueing for intermittent mobile connections.
- **2-Vote Peer Validation:** Recordings pass through *Tabbatar* peer consensus in [services/api](services/api) before entering dataset releases, blocking self-votes and duplicate voters.
- **Developer & Benchmark Tooling:** Unified Python SDK ([packages/murya-sdk/python](packages/murya-sdk/python)) and standardized per-dialect WER/CER evaluator ([ml/murya-eval](ml/murya-eval)).

---

## Monorepo Architecture

| Path | Component | Purpose |
|---|---|---|
| [apps/murya-collect](apps/murya-collect) | Next.js 15 PWA | Mobile-first Astro-themed PWA for authentication, *Yi Magana* recording, *Tabbatar* validation, offline IndexedDB queue, and leaderboard |
| [services/api](services/api) | FastAPI Backend | Async SQLAlchemy + PostgreSQL/SQLite API (`/v1/*`), JWT auth, presigned S3/MinIO or local audio storage, 2-vote consensus, Alembic migrations |
| [packages/murya-sdk](packages/murya-sdk) | Client SDKs | Unified ASR/TTS client (`packages/murya-sdk/python` `murya` package supporting hosted REST & local Faster-Whisper/ONNX fallback) |
| [ml/murya-eval](ml/murya-eval) | Evaluation Harness | Per-dialect WER/CER benchmark runner (`evaluate.py`) outputting Markdown scorecards from JSONL manifests |
| [ml/murya-asr](ml/murya-asr) | ASR Training Scaffold | Reserved workspace for Whisper fine-tuning and quantized ONNX / CTranslate2 export scripts |
| [ml/murya-tts](ml/murya-tts) | TTS Training Scaffold | Reserved workspace for Piper / XTTS Hausa voice fine-tuning scripts |
| [docs/PRD.md](docs/PRD.md) | Product & Tech Spec | Core domain model, consent tiers, schema, and API specification |
| [docker-compose.yml](docker-compose.yml) | Local Stack | PostgreSQL 16, MinIO + bucket init, FastAPI API, and Next.js web services |
| [.github](.github) | Community Templates | Good-first-issue, bug report, pull request checklist, and funding configuration |

---

## 5-Minute Local Quickstart

### 1. Run the Full Stack with Docker Compose
```bash
cp .env.example .env
docker compose up --build
```
*(Or `docker-compose up --build` if using Compose v1.)*

Once running, open:
- **Voice Collection PWA:** `http://localhost:3000`
- **FastAPI Interactive Docs:** `http://localhost:8000/docs`
- **MinIO Console:** `http://localhost:9001`

### 2. Run Tests Without Docker
- **Backend (`services/api`):**
  ```bash
  cd services/api
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python -e ".[dev]"
  .venv/bin/pytest -v
  ```
- **Frontend (`apps/murya-collect`):**
  ```bash
  cd apps/murya-collect
  npm install
  npm run typecheck && npm run lint
  ```
- **Evaluation Harness (`ml/murya-eval`):**
  ```bash
  python3 ml/murya-eval/evaluate.py --manifest ml/murya-eval/sample_manifest.jsonl
  ```

### 3. Python SDK Snippet ([packages/murya-sdk/python](packages/murya-sdk/python))
```bash
cd packages/murya-sdk/python
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e .
```

```python
from murya import synthesize, transcribe

# Hosted REST inference against local or hosted API
asr = transcribe(
    "sample_kano.webm",
    dialect="kano",
    mode="hosted",
    base_url="http://localhost:8000",
)
print(asr.text, asr.confidence)

tts = synthesize(
    "Ina kwana, barka da aiki.",
    dialect="kano",
    mode="hosted",
    base_url="http://localhost:8000",
)
with open("output.wav", "wb") as f:
    f.write(tts.audio_bytes)
```

---

## Dialect Benchmark Template (`ml/murya-eval`)

Evaluate ASR outputs across all target dialects using [ml/murya-eval/evaluate.py](ml/murya-eval/evaluate.py):

```bash
python3 ml/murya-eval/evaluate.py --manifest ml/murya-eval/sample_manifest.jsonl
```

Baseline scorecard template *(replace `TBD` rows once full fine-tuned checkpoints are evaluated)*:

| Dialect | Domain Coverage | Samples | WER (%) | CER (%) |
|---|---|---:|---:|---:|
| `kano` | General, Fintech, Agri, Health | TBD | TBD | TBD |
| `sokoto` | General, Fintech, Agri, Health | TBD | TBD | TBD |
| `zaria` | General, Fintech, Agri, Health | TBD | TBD | TBD |
| `bauchi` | General, Fintech, Agri, Health | TBD | TBD | TBD |
| `engausa` | Code-Switched Fintech / Daily | TBD | TBD | TBD |
| **Overall** | All Dialects | TBD | TBD | TBD |

---

## Dual-Licensing & Commercial Partnerships

MuryaHausa separates **open software tooling** from **community vs. commercial data rights** (see [LICENSE](LICENSE)):

| Asset | License | Permitted Use |
|---|---|---|
| Platform Code ([apps/murya-collect](apps/murya-collect), [services/api](services/api), [packages/murya-sdk](packages/murya-sdk), [ml](ml)) | **Apache-2.0** | Open-source and commercial software integration |
| Base Prompts & `open_cc` Community Recordings | **CC BY-NC-SA 4.0** | Non-commercial, academic, and community Hausa AI research |
| `commercial_partner` Tier & Managed Inference | **Commercial License** | Enterprise voice products, fintech/IVR, agritech, and health systems |

### Partner With Enovate Lab
Enterprises, fintechs, and AI labs seeking **commercial dataset rights**, **custom Northern Nigerian dialect collection campaigns**, or **hosted low-latency Hausa/Engausa ASR & TTS APIs** can partner with **Enovate Lab** to fund ongoing open-source maintenance and contributor rewards:
- **Partnerships & Commercial Licensing:** `<partnerships@enovatelab.org.example>` *(replace with verified Enovate Lab contact before public launch)*
- **Managed Inference API Endpoint:** `https://api.muryahausa.example.org/v1` *(placeholder URL)*

---

## Contributors & Community

MuryaHausa is initiated and maintained by **Enovate Lab** (Kano, Nigeria) in collaboration with **Code Pyramid**.

- Read [CONTRIBUTING.md](CONTRIBUTING.md) to make your first contribution.
- Follow our [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) in all issues, reviews, and discussions.
- Browse starter tasks using [.github/ISSUE_TEMPLATE/good_first_issue.md](.github/ISSUE_TEMPLATE/good_first_issue.md).

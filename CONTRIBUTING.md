# Contributing to MuryaHausa

Barka da zuwa! Thank you for helping build open Hausa & Engausa speech infrastructure with **Enovate Lab** (Kano, Nigeria) and **Code Pyramid**.

Whether you are a **student or first-time open-source contributor** making your very first Pull Request, or an **experienced ML/backend engineer**, this guide explains how to contribute smoothly.

---

## Ways to Contribute

1. **Beginner-Friendly Tasks (`good first issue`):** UI polish in [apps/murya-collect](apps/murya-collect), documentation updates, unit tests, and Hausa/Engausa prompt curation.
2. **Backend & API (`services/api`):** FastAPI routes, SQLAlchemy queries, Alembic migrations, and `pytest` coverage.
3. **ML, SDK & Evaluation (`packages/murya-sdk/python`, `ml/murya-eval`, `ml/murya-asr`, `ml/murya-tts`):** Inference adapters, Whisper/Piper training recipes, and WER/CER benchmark tooling.

---

## How to Claim a `good-first-issue` (Avoid Duplicate Work)

1. Browse open issues tagged `good first issue` (created with [.github/ISSUE_TEMPLATE/good_first_issue.md](.github/ISSUE_TEMPLATE/good_first_issue.md)).
2. Check existing comments and linked PRs to confirm nobody else is already working on it.
3. Comment on the issue (e.g., *"I would like to work on this issue"*) and wait for a maintainer to assign you or acknowledge before opening a PR.
4. If you get stuck or need to step away after 3–5 days, leave a quick update so someone else can pick it up.

---

## Step-by-Step Git Workflow

1. **Fork the repository** on GitHub to your personal account, then clone your fork:
   ```bash
   git clone https://github.com/<your-username>/muryahausa.git
   cd muryahausa
   ```
2. **Add upstream** so you can stay synced with the main repository:
   ```bash
   git remote add upstream https://github.com/enovatelab/muryahausa.git
   git fetch upstream
   ```
3. **Create a dedicated branch** from `main` using `feat/...` or `fix/...` (never commit directly to `main`):
   ```bash
   git checkout -b feat/short-descriptive-name
   ```
4. **Make focused changes** and verify all relevant local tests pass before committing.
5. **Commit using Conventional Commits**, then push to your fork and open a Pull Request using [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md).

---

## Local Testing Commands

Run the checks relevant to the area you modified:

- **Backend ([services/api](services/api)):**
  ```bash
  cd services/api
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python -e ".[dev]"
  .venv/bin/ruff check app tests
  .venv/bin/pytest -v
  ```
- **Frontend PWA ([apps/murya-collect](apps/murya-collect)):**
  ```bash
  cd apps/murya-collect
  npm install
  npm run typecheck
  npm run lint
  npm run build
  ```
- **Python SDK ([packages/murya-sdk/python](packages/murya-sdk/python)):**
  ```bash
  cd packages/murya-sdk/python
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python -e ".[dev]"
  .venv/bin/pytest -v
  ```
- **Evaluation Harness ([ml/murya-eval](ml/murya-eval)):**
  ```bash
  cd ml/murya-eval
  ../../services/api/.venv/bin/pytest -v
  python3 evaluate.py --manifest sample_manifest.jsonl
  ```

---

## Code Style & Commit Conventions

### Code Style
- **Python (`services/api`, `packages/murya-sdk/python`, `ml/`):** Follow PEP 8 / `ruff` rules (100-char line length, type hints on functions, small single-purpose helpers).
- **TypeScript / React (`apps/murya-collect`):** Strict TypeScript (`tsc --noEmit`), ESLint (`npm run lint`), mobile-first responsive layouts, and lightweight 3G-safe dependencies.
- **Hausa & Engausa Prompts:** Keep prompts between **4 and 18 words**, avoid PII or sensitive real-world numbers, and preserve accurate Hausa orthography (`ɓ`, `ɗ`, `ƙ`, `'y`).

### Conventional Commits
Use clear commit prefixes so changelogs stay readable:
- `feat:` — New feature (e.g., `feat(pwa): add dialect filter pill on validate page`)
- `fix:` — Bug fix (e.g., `fix(api): exclude current prompt on skip`)
- `docs:` — Documentation updates (`README.md`, `CONTRIBUTING.md`, `docs/PRD.md`)
- `test:` — Adding or fixing tests
- `chore:` — Tooling, dependencies, or CI maintenance

---

## Licensing Reminder
- All code contributions are licensed under **Apache-2.0**.
- Open prompt and community dataset contributions are licensed under **CC BY-NC-SA 4.0**.
- Never export or commit `commercial_partner` or `research_only` audio/metadata into public open dataset releases (see [LICENSE](LICENSE) and [docs/PRD.md](docs/PRD.md)).

Thank you for building with us! Remember to read [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

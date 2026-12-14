## Summary
<!-- Briefly describe what this Pull Request changes and link the related issue (e.g., Closes #12). -->

## Type of Change
- [ ] `feat`: New feature
- [ ] `fix`: Bug fix
- [ ] `docs`: Documentation / prompt corpus update
- [ ] `test`: Tests / evaluation harness
- [ ] `chore`: Tooling or configuration

## Verification Checklist
- [ ] Relevant tests pass locally:
  - Backend (`services/api`): `.venv/bin/ruff check app tests && .venv/bin/pytest -v`
  - Frontend (`apps/murya-collect`): `npm run typecheck && npm run lint && npm run build`
  - SDK / Eval (`packages/murya-sdk/python`, `ml/murya-eval`): `pytest -v`
- [ ] **Licensing & Data Governance:** Confirmed that NO `commercial_partner` or `research_only` audio clips/metadata are leaked into open `open_cc` exports, fixtures, or commits.
- [ ] **Security:** Confirmed no `.env` files, API keys, JWT secrets, or user PII are included in the diff.
- [ ] **Evidence Attached:** Screenshots (for PWA UI changes) or terminal test logs are pasted below.

## Screenshots / Test Output
<!-- Paste terminal output or drag screenshots here. -->

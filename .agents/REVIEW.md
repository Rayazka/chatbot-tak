# Review and Verification Evidence

Last updated: 2026-12-17
Workspace: `C:\chatbot_TAK\chatbot-tak`
Branch at review: `issue/13-eval-dataset-accuracy`

## Environment checks

Tanggal: 2026-12-17
Perintah: `python --version; node --version; docker --version; test -n "$GROQ_API_KEY"; test -f data/store.json`
Exit code: 0 (Docker check failed inside the compound command)
Hasil: Python 3.12.9; Node v26.4.0; Docker not installed; `GROQ_API_KEY` not set; `data/store.json` not present.
Catatan: Live Groq checks, real ingestion, Docker Compose/HTTPS checks, and live load tests cannot run in this environment.

## Baseline before this build turn

Tanggal: 2026-12-17
Perintah: `python -m pytest -q -p no:cacheprovider` and `node --test tests/*.test.ts`
Exit code: 0 / 0
Hasil: 37 Python passed; 6 frontend tests passed.
Catatan: Code existed through commit #12; eval work for #13 was untracked. Part C still said Todo.

## Checks after implementation

Tanggal: 2026-12-17
Perintah: `python -m pytest -q -p no:cacheprovider`
Exit code: 0
Hasil: 59 passed, 1 warning (anyio deprecation warning).
Catatan: Includes new tests for security patterns, evaluation checks, durable storage, PDF/DOCX extraction, and document activation.

Tanggal: 2026-12-17
Perintah: `python -m eval.run_eval --mode offline`
Exit code: 0
Hasil: dataset 36; store chunks 66; context_recall 0.6667; faithfulness 0.6667; answer_accuracy 0.6667; hallucination_rate 0.0278; fallback_accuracy 0.8333; pii_violations 0.
Catatan: This is a keyword baseline only. It is not an embedding/LLM score and does not prove the 90% target. Live mode is blocked by missing `GROQ_API_KEY` and `data/store.json`.

Tanggal: 2026-12-17
Perintah: `node --test tests/*.test.ts`
Exit code: 0
Hasil: 6 passed.
Catatan: Includes admin activation client check.

Tanggal: 2026-12-17
Perintah: `cd frontend && npm run build`
Exit code: 0
Hasil: Next.js 16.5.2 production build succeeded; routes `/`, `/admin`, `/_not-found` generated; TypeScript passed.
Catatan: No browser or phone view was checked.

Tanggal: 2026-12-17
Perintah: Python YAML load of `docker-compose.yml`
Exit code: 0
Hasil: Services `backend`, `caddy`, `frontend`; volumes `caddy_config`, `caddy_data`, `tak_data`.
Catatan: YAML parses, but Docker is not installed. Compose startup, HTTPS, restart persistence in containers, and rollback were not run.

## Task status summary

| Task | Status | Evidence or blocker |
| --- | --- | --- |
| T-01 | Blocked | Needs user decision on hosting, channel, templates, and upload scope. |
| T-02 | Done | Settings constants and smoke tests pass. |
| T-03 | Blocked | Client code and unit tests pass; real Groq model-list check needs `GROQ_API_KEY`. |
| T-04 | Blocked | Chunker/store tests pass; real `python -m ingestion.build_store` needs `GROQ_API_KEY`. |
| T-05 | Done | Cosine Top-5 and score/active filter tests pass. |
| T-06 | Blocked | Prompt/fallback/stream tests pass; six real question checks need live store and key. |
| T-07 | Done | Two-turn memory, isolation, TTL, and rewrite tests pass. |
| T-08 | Done | SSE, citations, validation, injection rejection, and PII redaction API tests pass. |
| T-09 | Done | RBAC, upload, deactivate, activation, PDF/DOCX extraction, and retrieval filter tests pass. |
| T-10 | Done | Anonymous log analytics, failed questions, feedback summary, and PII tests pass. |
| T-11 | In Progress | Chat widget and production build pass; real browser desktop/phone checks are missing. |
| T-12 | In Progress | Admin UI, build, and client tests pass; real login-upload-deactivate-activate-log flow is missing. |
| T-13 | In Progress | Dataset, no-PII check, stronger live checks, and offline baseline exist; live accuracy blocked by missing key and store; targets not met. |
| T-14 | In Progress | Injection and PII tests pass; live red-team and 50-user load test are blocked by missing key/env. |
| T-15 | Blocked | Dockerfiles, Compose, Caddy, durable storage, and activate API are written; Docker is not installed, so startup/HTTPS/rollback checks are pending. |
| T-16 | In Progress | README, admin guide, operator runbook, and UAT checklist exist; real admin UAT and go-live are pending. |

## Next commands when the environment is ready

1. Set `GROQ_API_KEY`, run `python -m ingestion.build_store`, then run `python -m eval.run_eval --mode live` and record metrics.
2. Run six manual T-06 questions and T-11/T-12 browser flows on desktop and phone.
3. Start Docker Compose, check `https://DOMAIN/health`, run restart and rollback checks, then run `python -m eval.load_test --concurrency 50`.
4. Complete `docs/uat-checklist.md` with admin staff.

# Operator Runbook

## First-time setup

1. Copy `.env.example` to `.env`.
2. Fill `DOMAIN`, `GROQ_API_KEY`, `ADMIN_PASSWORD_HASH`, `AUTH_SECRET`, and `ALLOWED_ORIGINS`.
3. Set `GROQ_API_KEY` only in `.env` or the host environment. Never put it in git.
4. Build and start:

```bash
docker compose up -d --build
docker compose ps
```

## Health and logs

```bash
curl -fsS https://DOMAIN/health
curl -fsS https://DOMAIN/api/logs   # needs admin bearer token
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f caddy
```

For a local `DOMAIN=localhost` check, use `curl -k https://localhost/health`.

## Data and backup

The backend keeps these files in the `tak_data` volume under `/app/data`:

- `store.json` — chunks, metadata, and embeddings
- `sessions.json` — chat history with expiry
- `feedback.json` — anonymous thumbs up/down entries
- `query_logs.json` — anonymous question logs

Back up the volume before an upgrade:

```bash
docker compose stop backend
docker run --rm -v chatbot-tak_tak_data:/data -v "$PWD":/backup alpine \
  tar czf /backup/tak-data-$(date +%Y%m%d-%H%M%S).tar.gz -C /data .
docker compose start backend
```

Backup files contain no password hashes or API keys. Keep them private because they still contain anonymous student questions.

Restore a backup:

```bash
docker compose stop backend
docker run --rm -v chatbot-tak_tak_data:/data -v "$PWD":/backup alpine \
  sh -c "rm -rf /data/* && tar xzf /backup/tak-data-YYYYMMDD-HHMMSS.tar.gz -C /data"
docker compose start backend
```

## Rebuild the knowledge store

For CLI ingestion outside Docker:

```bash
export GROQ_API_KEY="..."
python -m ingestion.build_store
```

`build_store` writes `data/store.json` through a temporary file, so a failed write does not corrupt the old store. Restart the backend after a manual rebuild, or upload documents through the admin dashboard instead.

## Rotate secrets

1. Change `ADMIN_PASSWORD_HASH` or `AUTH_SECRET` in `.env`.
2. Run `docker compose up -d`.
3. Existing admin tokens become invalid after an `AUTH_SECRET` change. Sign in again.
4. If `GROQ_API_KEY` leaked, revoke it at Groq and create a new key.

## Upgrade and rollback

Upgrade:

```bash
docker compose build
docker compose up -d
docker compose ps
```

Tag the last known good images before an upgrade:

```bash
docker tag chatbot-tak-backend:latest chatbot-tak-backend:previous
docker tag chatbot-tak-frontend:latest chatbot-tak-frontend:previous
```

Rollback with an image tag:

```bash
IMAGE_TAG=previous docker compose up -d --no-build
```

If schema or app files changed, also check out the last good git revision and run `docker compose up -d --build`. Restore the data backup if the data format changed.

## Evaluation

Offline baseline only:

```bash
python -m eval.run_eval --mode offline
```

Live accuracy on Groq (needs `GROQ_API_KEY` and `data/store.json`):

```bash
python -m eval.run_eval --mode live
```

The live target is faithfulness and context recall at least 90%, hallucination below 2%, and zero PII. Record the result in `.agents/REVIEW.md`.

## Load test

Start the service, then run:

```bash
python -m eval.load_test --url https://DOMAIN/api/chat --concurrency 50 --requests 50
```

Targets: time to first token at most 2.5 seconds, at least 20 tokens per second, and no errors. Groq free-tier limits can block this target. If they do, record the measured limit and request a new decision before buying a paid tier.

## Maintenance window

Do maintenance between 00:00 and 04:00 WIB. Announce the window to admin staff before you stop the service.

# Photohunter

Local Job app: Scan a Source folder, pick Persons, review Matches, Execute Copy/Move/Skip/Undo.

## Run

```bash
make install
make dev-backend   # terminal 1 — http://127.0.0.1:8000
make dev-frontend  # terminal 2 — http://127.0.0.1:5173
```

Open http://127.0.0.1:5173

## Test

```bash
make test
```

## Data

Job DB, thumbnails, Face memory: `~/.photohunter/` (not in this repo).

## Stack

FastAPI + SQLite (async), React 19 + Vite + Tailwind v4. Faces: InsightFace. Clustering: cosine agglomerative 0.38.

Product language: `CONTEXT.md`.

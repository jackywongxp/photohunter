# Photohunter

Local Job app: Scan a Source folder, pick Persons, review Matches, Execute Copy/Move/Skip/Undo.

All processing runs on your machine. Photos and face data never leave your computer.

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

## Data & Privacy

| Location | Contents |
| -------- | -------- |
| `~/.photohunter/` | Job DB, thumbnails, face memory (user data — **not in this repo**) |
| Source folder | Your original photos (read-only during Scan; Copy/Move on Execute) |

Face memory improves across Jobs when you Execute named Matches. See `docs/adr/0001-face-memory-user-data.md`.

**Do not commit** real photos, face crops, embeddings, or personal paths to this repository.

## Stack

FastAPI + SQLite (async), React 19 + Vite + Tailwind v4. Faces: InsightFace. Clustering: cosine agglomerative 0.38.

Product language: `CONTEXT.md`. Technical spec: `SPEC.md`.

## License

MIT — see [LICENSE](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

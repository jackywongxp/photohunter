# Contributing

Thanks for your interest in Photohunter.

## Development Setup

```bash
make install
make dev-backend   # terminal 1 — http://127.0.0.1:8000
make dev-frontend  # terminal 2 — http://127.0.0.1:5173
```

## Tests and Lint

```bash
make test
make lint
```

## Pull Requests

1. Fork the repo and create a feature branch from `main`
2. Keep changes focused — one logical change per PR
3. Add or update tests for behavior changes
4. Run `make test` and `make lint` before opening the PR
5. Use product language from `CONTEXT.md` in UI copy and docs

## Privacy in Contributions

- Do **not** include real names, photo paths, face images, or embeddings in code, tests, or docs
- Use generic placeholders (e.g. `Alex`, `/home/user/photos/event-2026/`, fake byte content in tests)
- Face memory and job data belong in `~/.photohunter/`, not in git

## Architecture Notes

- Product spec and domain language: `CONTEXT.md`, `SPEC.md`
- ADRs: `docs/adr/`

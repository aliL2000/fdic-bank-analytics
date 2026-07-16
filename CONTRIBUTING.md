# Contributing

Thanks for taking a look. This is a personal analytics project, but the setup
is standard and contributions/forks are welcome.

## Development setup

```bash
pip install -r requirements-dev.txt   # runtime deps + pytest + ruff
cp .env.example .env                   # add your DATABASE_URL (and optional GITHUB_TOKEN)
```

## Before opening a PR

```bash
make lint    # ruff check .
make test    # pytest -q
```

Both run automatically in CI on every push and pull request (see
`.github/workflows/ci.yml`). Please keep new parsing/transform logic in
`src/transforms.py` so it stays unit-testable without a database.

## Conventions

- Python formatted to `ruff` defaults (line length 100).
- Pure functions in `transforms.py`; I/O and SQL in the ingest/metrics modules.
- Every new analytical question should land as a SQL view in `schema.sql`
  plus a query in `src/metrics.py`.

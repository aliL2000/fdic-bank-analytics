.PHONY: install install-dev lint test schema ingest metrics all

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements-dev.txt

lint:
	ruff check .

test:
	pytest -q

schema:
	psql $$DATABASE_URL -f schema.sql

ingest:
	python src/ingest_fdic_data.py

metrics:
	python src/metrics.py

all: lint test

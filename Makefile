.PHONY: install test up down pipeline report clean

install:
	uv sync --extra dev

test:
	uv run pytest -q

up:
	docker compose up -d neo4j

down:
	docker compose down

pipeline:
	docker compose run --rm app run-all

report:
	docker compose run --rm app report

clean:
	rm -f data/processed/sentiment/*.json results/aggregated/*.json \
	      results/figures/*.png results/rivalries/*.json

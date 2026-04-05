.PHONY: up seed

up:
	docker compose up --build

seed:
	docker compose run --rm app python scripts/seed.py

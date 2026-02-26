.PHONY: dev run test docker-up docker-down

dev:
	uvicorn app.main:app --reload

run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000

test:
	PYTHONPATH=. pytest tests/ -v

docker-up:
	docker compose up --build

docker-down:
	docker compose down

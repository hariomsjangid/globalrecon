.PHONY: up down seed test backend-test frontend-build
up:
	docker compose up --build

down:
	docker compose down

seed:
	docker compose exec backend python -m app.seed

backend-test:
	cd backend && pytest -q

frontend-build:
	cd frontend && npm install && npm run build

test: backend-test frontend-build

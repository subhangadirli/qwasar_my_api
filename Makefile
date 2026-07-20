.PHONY: install seed run test docker-up docker-down lint

install:
	pip install -r requirements.txt

seed:
	python -m scripts.seed

run:
	uvicorn app.main:app --reload

test:
	pytest -q

docker-up:
	docker compose up --build

docker-down:
	docker compose down

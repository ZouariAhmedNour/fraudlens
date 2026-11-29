.PHONY: install lint format test up down ps logs s3-ls

install:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff format .
	uv run ruff check . --fix

test:
	uv run pytest

up:
	docker compose up -d

down:
	docker compose down

ps:
	docker compose ps -a

logs:
	docker compose logs -f

s3-ls:
	docker compose run --rm aws s3 ls

bootstrap:
	docker compose run --rm aws s3api head-bucket --bucket tfstate || docker compose run --rm aws s3 mb s3://tfstate

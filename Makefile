-include .env
export

TF_DIR := infra/terraform
export AWS_ACCESS_KEY_ID = $(S3_ACCESS_KEY)
export AWS_SECRET_ACCESS_KEY = $(S3_SECRET_KEY)
export TF_VAR_pg_admin_user = $(POSTGRES_USER)
export TF_VAR_pg_admin_password = $(POSTGRES_PASSWORD)
export TF_VAR_pg_port = $(POSTGRES_PORT)
export TF_VAR_pg_database = $(POSTGRES_DB)

.PHONY: install lint format test up down ps logs s3-ls tf-init tf-plan tf-apply tf-fmt tf-output land ingest dbt-debug dbt-build dbt-freshness dbt-docs dbt-full-refresh dbt-deps edr-report elementary-init kafka-topics kafka-describe replay consume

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

tf-init:
	terraform -chdir=$(TF_DIR) init

tf-plan:
	terraform -chdir=$(TF_DIR) plan

tf-apply:
	terraform -chdir=$(TF_DIR) apply

tf-fmt:
	terraform fmt -recursive infra

tf-output:
	terraform -chdir=$(TF_DIR) output -json role_passwords

check-data:
	uv run python -m fraudlens.contracts data/raw/fraudTrain.csv
	uv run python -m fraudlens.contracts data/raw/fraudTest.csv

land:
	uv run fraudlens land --source data/raw/fraudTrain.csv

ingest:
	uv run fraudlens ingest --date $(DATE)

DBT := uv run dbt
DBT_ARGS := --project-dir dbt --profiles-dir dbt

dbt-debug:
	$(DBT) debug $(DBT_ARGS)

dbt-build:
	$(DBT) build $(DBT_ARGS)

dbt-freshness:
	$(DBT) source freshness $(DBT_ARGS)

dbt-docs:
	$(DBT) docs generate $(DBT_ARGS)
	$(DBT) docs serve $(DBT_ARGS)

dbt-full-refresh:
	$(DBT) build --full-refresh $(DBT_ARGS)

dbt-deps:
	$(DBT) deps $(DBT_ARGS)

edr-report:
	uvx --from "elementary-data[postgres]" edr report --project-dir dbt --profiles-dir dbt

elementary-init:
	$(DBT) run --select elementary $(DBT_ARGS)

KAFKA_BIN := docker exec fraudlens-kafka /opt/kafka/bin
KAFKA_SERVER := --bootstrap-server localhost:9092

kafka-topics:
	$(KAFKA_BIN)/kafka-topics.sh $(KAFKA_SERVER) --create --if-not-exists --topic transactions --partitions 3 --replication-factor 1
	$(KAFKA_BIN)/kafka-topics.sh $(KAFKA_SERVER) --create --if-not-exists --topic transactions.dlq --partitions 1 --replication-factor 1
	$(KAFKA_BIN)/kafka-topics.sh $(KAFKA_SERVER) --create --if-not-exists --topic alerts --partitions 3 --replication-factor 1

kafka-describe:
	$(KAFKA_BIN)/kafka-topics.sh $(KAFKA_SERVER) --describe

RATE ?= 50
LIMIT ?= 1000

replay:
	uv run fraudlens replay --source data/raw/fraudTest.csv --rate $(RATE) --limit $(LIMIT)

consume:
	uv run fraudlens consume

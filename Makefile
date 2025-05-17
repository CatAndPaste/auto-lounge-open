COMPOSE = docker compose

.PHONY: up reset restart stop build logs ps migrate-new migrate-up migrate-down

build:
	$(COMPOSE) build --parallel

up: build
	$(COMPOSE) up -d db
	$(COMPOSE) run --rm alembic
	$(COMPOSE) up -d bot admin db_backup

stop:
	$(COMPOSE) stop

reset:
	$(COMPOSE) down -v

restart:
	$(COMPOSE) restart bot admin

logs:
	$(COMPOSE) logs -f

ps:
	$(COMPOSE) ps

migrate-new:
	@if [ -z "$(m)" ]; then \
	    export m=$$(date +"auto_%Y%m%d%H%M%S"); \
	    echo "New migration with name '$$m'"; \
	fi && \
	$(COMPOSE) run --rm alembic alembic revision --autogenerate -m "$$m"

migrate-up:
	$(COMPOSE) run --rm alembic alembic upgrade head

migrate-down:
	@if [ -z "$(rev)" ]; then \
	    echo 'Use: make migrate-down rev=<revision|"-1">'; exit 1; \
	fi
	$(COMPOSE) run --rm alembic alembic downgrade $(rev)

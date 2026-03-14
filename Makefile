.PHONY: help setup makemigrations migrate superuser seed test run check

PYTHON := ./venv/bin/python
PIP := $(PYTHON) -m pip
MANAGE := $(PYTHON) manage.py

help:
	@echo "Available commands:"
	@echo "  make setup         - Install dependencies from requirements.txt"
	@echo "  make makemigrations- Create Django migrations"
	@echo "  make migrate       - Apply migrations"
	@echo "  make superuser     - Create Django admin user"
	@echo "  make seed          - Scrape/seed sample products"
	@echo "  make test          - Run unit tests"
	@echo "  make check         - Run Django system checks"
	@echo "  make run           - Start development server"

setup:
	$(PIP) install -r requirements.txt

makemigrations:
	$(MANAGE) makemigrations

migrate:
	$(MANAGE) migrate

superuser:
	$(MANAGE) createsuperuser

seed:
	$(MANAGE) seed_products --query "wireless earbuds" --sites amazon flipkart --limit-per-site 10

test:
	$(MANAGE) test users products budgets recommendations

check:
	$(MANAGE) check

run:
	$(MANAGE) runserver

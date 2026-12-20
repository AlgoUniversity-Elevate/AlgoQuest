.PHONY: help install install-backend install-frontend \
        dev backend frontend dev-backend dev-frontend \
        redis redis-stop migrate db-migrate db-seed seed \
        db-create typecheck test test-backend clean superuser

BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
NC := \033[0m

help:
	@echo "AlgoQuest - Development Commands"
	@echo ""
	@echo "Installation:"
	@echo "  make install          Install all dependencies"
	@echo "  make install-backend  Install Python dependencies"
	@echo "  make install-frontend Install Node dependencies"
	@echo ""
	@echo "Development:"
	@echo "  make dev              Show development server instructions"
	@echo "  make backend          Start Django server"
	@echo "  make frontend         Start React Router server"
	@echo ""
	@echo "Database:"
	@echo "  make migrate          Run Django migrations"
	@echo "  make seed             Seed application data"
	@echo ""
	@echo "Testing:"
	@echo "  make test             Run all tests"
	@echo "  make test-backend     Run backend tests"
	@echo "  make typecheck        Run frontend type checking"

# Installation
install: install-backend install-frontend

install-backend:
	@echo "$(BLUE)Installing backend dependencies...$(NC)"
	cd backend && python3.12 -m venv venv
	cd backend && . venv/bin/activate && \
		pip install --upgrade pip && \
		pip install -r requirements.txt -r requirements-test.txt

install-frontend:
	@echo "$(BLUE)Installing frontend dependencies...$(NC)"
	cd frontend && npm install

# Development servers
dev:
	@echo "$(BLUE)Start these in separate terminals:$(NC)"
	@echo "1. make backend"
	@echo "2. make frontend"

backend: dev-backend

frontend: dev-frontend

dev-backend:
	@echo "$(GREEN)Starting Django on http://localhost:8000$(NC)"
	cd backend && . venv/bin/activate && python manage.py runserver

dev-frontend:
	@echo "$(GREEN)Starting React Router on http://localhost:5173$(NC)"
	cd frontend && npm run dev

# Optional Redis service
redis:
	@echo "$(BLUE)Starting Redis...$(NC)"
	redis-server --daemonize yes

redis-stop:
	redis-cli shutdown || true

# Database
db-create:
	@echo "$(YELLOW)SQLite database is created automatically by Django migrations.$(NC)"

migrate: db-migrate

db-migrate:
	@echo "$(BLUE)Running migrations...$(NC)"
	cd backend && . venv/bin/activate && python manage.py migrate

seed: db-seed

db-seed:
	@echo "$(BLUE)Seeding application data...$(NC)"
	cd backend && . venv/bin/activate && \
	python manage.py seed_data && \
	python manage.py seed_landing_content

# Code quality
typecheck:
	@echo "$(BLUE)Running frontend type checks...$(NC)"
	cd frontend && npm run typecheck

# Testing
test: test-backend
	cd frontend && npm test

test-backend:
	@echo "$(BLUE)Running backend tests...$(NC)"
	cd backend && . venv/bin/activate && pytest

# Cleanup
clean:
	@echo "$(BLUE)Cleaning generated files...$(NC)"
	find . -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".cache" \) -exec rm -rf {} + 2>/dev/null || true
	rm -rf frontend/build

# Django superuser
superuser:
	cd backend && . venv/bin/activate && python manage.py createsuperuser

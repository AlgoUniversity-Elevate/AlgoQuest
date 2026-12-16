# AlgoQuest - Development Commands

.PHONY: help install install-backend install-frontend dev dev-backend dev-frontend redis redis-stop db-create db-migrate db-seed db-reset lint lint-fix typecheck test test-backend clean superuser

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
NC := \033[0m # No Color
PYTHON ?= python3

help: ## Show this help message
	@echo "$(BLUE)AlgoQuest LMS - Development Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(NC) %s\n", $$1, $$2}'

# Installation
install: install-backend install-frontend ## Install all dependencies

install-backend: ## Install Python dependencies
	@echo "$(BLUE)Installing backend dependencies...$(NC)"
	cd backend && $(PYTHON) -m venv venv && \
		. venv/bin/activate && \
		pip install --upgrade pip && \
		pip install -r requirements.txt -r requirements-test.txt

install-frontend: ## Install Node dependencies
	@echo "$(BLUE)Installing frontend dependencies...$(NC)"
	cd frontend && npm ci

# Development servers
dev: ## Run the backend and frontend development servers
	@$(MAKE) -j 2 dev-backend dev-frontend

dev-backend: ## Run the Django development server
	@echo "$(BLUE)Starting Django server on http://localhost:8000$(NC)"
	cd backend && venv/bin/python manage.py runserver

dev-frontend: ## Run the React Router development server
	@echo "$(BLUE)Starting React Router server on http://localhost:5173$(NC)"
	cd frontend && npm run dev

redis: ## Start optional Redis service (install separately)
	@echo "$(BLUE)Starting Redis...$(NC)"
	redis-server --daemonize yes
	@echo "$(GREEN)Redis running on localhost:6379$(NC)"

redis-stop: ## Stop Redis
	@echo "$(BLUE)Stopping Redis...$(NC)"
	redis-cli shutdown || true

# Database
db-create: ## Create the PostgreSQL database (optional for local SQLite development)
	@echo "$(BLUE)Creating database...$(NC)"
	createdb algoquest || echo "$(YELLOW)Database may already exist$(NC)"

db-migrate: ## Run Django migrations
	@echo "$(BLUE)Running migrations...$(NC)"
	cd backend && venv/bin/python manage.py migrate

db-seed: ## Seed database with sample data
	@echo "$(BLUE)Seeding database...$(NC)"
	cd backend && venv/bin/python manage.py seed_landing_content && venv/bin/python manage.py seed_data

db-reset: ## Reset the PostgreSQL database (optional for local SQLite development)
	@echo "$(YELLOW)Resetting database...$(NC)"
	dropdb algoquest || true
	createdb algoquest
	cd backend && venv/bin/python manage.py migrate

# Code quality
lint: ## Run linters
	@echo "$(BLUE)Running linters...$(NC)"
	cd backend && venv/bin/ruff check .
	cd frontend && npm run lint

lint-fix: ## Run linters with auto-fix
	@echo "$(BLUE)Running linters with auto-fix...$(NC)"
	cd backend && venv/bin/ruff check --fix .
	cd frontend && npm run lint -- --fix

typecheck: ## Run type checking
	@echo "$(BLUE)Running type checks...$(NC)"
	cd frontend && npm run typecheck

# Testing
test: ## Run all tests
	@echo "$(BLUE)Running tests...$(NC)"
	cd backend && venv/bin/pytest
	cd frontend && npm test

test-backend: ## Run backend tests only
	@echo "$(BLUE)Running backend tests...$(NC)"
	cd backend && venv/bin/pytest

# Cleanup
clean: ## Clean up generated files
	@echo "$(BLUE)Cleaning up...$(NC)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf backend/venv 2>/dev/null || true
	rm -rf frontend/build 2>/dev/null || true
	@echo "$(GREEN)Cleanup complete$(NC)"

# Superuser
superuser: ## Create Django superuser
	@echo "$(BLUE)Creating superuser...$(NC)"
	cd backend && venv/bin/python manage.py createsuperuser

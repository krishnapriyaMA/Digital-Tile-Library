.PHONY: help build up down restart logs clean test health backup

# Default target
help:
	@echo "Digital Tile Library - Docker Commands"
	@echo "======================================"
	@echo "make build        - Build Docker images"
	@echo "make up           - Start containers"
	@echo "make down         - Stop containers"
	@echo "make restart      - Restart containers"
	@echo "make logs         - View logs (follow mode)"
	@echo "make logs-tail    - View last 100 log lines"
	@echo "make clean        - Remove containers, volumes, and images"
	@echo "make health       - Check container health"
	@echo "make stats        - Show resource usage"
	@echo "make shell        - Open shell in container"
	@echo "make backup       - Backup data directory"
	@echo "make rebuild      - Clean rebuild (no cache)"

# Build Docker images
build:
	docker-compose build

# Start containers in detached mode
up:
	docker-compose up -d
	@echo "Application running at http://localhost:8501"

# Stop containers
down:
	docker-compose down

# Restart containers
restart:
	docker-compose restart

# View logs (follow mode)
logs:
	docker-compose logs -f

# View last 100 log lines
logs-tail:
	docker-compose logs --tail=100 -f

# Remove everything (containers, volumes, images)
clean:
	@echo "WARNING: This will remove all data including volumes!"
	@echo "Press Ctrl+C to cancel, or wait 5 seconds to continue..."
	@timeout /t 5
	docker-compose down -v --rmi all

# Check container health
health:
	@docker inspect tile-library --format='{{.State.Health.Status}}' 2>/dev/null || echo "Container not running"

# Show resource usage
stats:
	docker stats tile-library --no-stream

# Open shell in container
shell:
	docker-compose exec tile-library bash

# Backup data
backup:
	@echo "Creating backup..."
	@powershell -Command "Compress-Archive -Path data,uploads,tile_images -DestinationPath backup-$$(Get-Date -Format 'yyyyMMdd-HHmmss').zip"
	@echo "Backup created"

# Clean rebuild without cache
rebuild:
	docker-compose build --no-cache
	docker-compose up -d

# Quick setup for first-time users
setup:
	@if not exist .env (copy .env.example .env && echo .env created from template) else (echo .env already exists)
	@echo "Edit .env file with your configuration, then run 'make up'"

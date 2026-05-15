.PHONY: help install install-dev test test-cov lint format clean build validate-example

# Default target
help:
	@echo "🔧 APIContract-Forge - Available Commands"
	@echo ""
	@echo "  make install       - Install the package"
	@echo "  make install-dev   - Install with development dependencies"
	@echo "  make test          - Run tests"
	@echo "  make test-cov      - Run tests with coverage"
	@echo "  make lint          - Run linting"
	@echo "  make format        - Format code"
	@echo "  make clean         - Clean build artifacts"
	@echo "  make build         - Build distribution packages"
	@echo "  make validate-example - Validate example OpenAPI spec"
	@echo ""

# Installation
install:
	pip install .

install-dev:
	pip install -e .
	pip install pytest pytest-cov black flake8 mypy

# Testing
test:
	python -m pytest tests/ -v

test-cov:
	python -m pytest tests/ -v --cov=apicontract_forge --cov-report=html --cov-report=term

# Code quality
lint:
	flake8 apicontract_forge.py --max-line-length=120
	mypy apicontract_forge.py --ignore-missing-imports

format:
	black apicontract_forge.py --line-length=120

# Cleaning
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf __pycache__/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

# Building
build: clean
	python setup.py sdist bdist_wheel

# Validation examples
validate-example:
	python apicontract_forge.py validate examples/petstore.yaml

generate-tests-example:
	python apicontract_forge.py generate-tests examples/petstore.yaml --format python --output generated_tests/test_petstore.py

generate-docs-example:
	python apicontract_forge.py generate-docs examples/petstore.yaml --format markdown --output generated_docs/petstore_api.md

# Development workflow
dev-setup: install-dev
	@echo "✓ Development environment set up"

dev-test: lint test
	@echo "✓ All checks passed"

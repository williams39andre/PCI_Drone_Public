# Makefile for PCI Drone Project using Poetry

# Default target
.DEFAULT_GOAL := help

# ----------------------------
# Setup & Environment
# ----------------------------

.PHONY: help
help:
	@echo "Available commands:"
	@echo "  make install     - Install dependencies via Poetry"
	@echo "  make lint        - Run linter (flake8) via Poetry"
	@echo "  make format      - Auto-format code with black via Poetry"
	@echo "  make test        - Run all unittests via Poetry"
	@echo "  make test-vertex_ai_manager - Run Vertex AI Manager tests via Poetry"
	@echo "  make run-demo    - Run demo script via Poetry"
	@echo "  make frame-extraction - Run frame extraction script via Poetry"
	@echo "  make score-frames - Run frame scoring script via Poetry"
	@echo "  make run-single-image - Run single image processing via Poetry"
	@echo "  make score-single - Run single frame scoring test via Poetry"
	@echo "  make generate-report - Generate PDF report via Poetry"
	@echo "  make clean       - Remove temp files"
	@echo "  make reset-db    - Reset test DB (if applicable)"

install:
	poetry install

# ----------------------------
# Code Quality & Testing
# ----------------------------

lint:
	poetry run flake8 src/ tests/

format:
	poetry run black src/ tests/

test:
	poetry run python -m unittest discover -s tests -p "test_*.py"

test-vertex-ai-manager:
	poetry run python -m unittest tests/test_vertex_ai_manager.py

# ----------------------------
# Demo & CLI
# ----------------------------

run-demo:
	poetry run python -m src.batch_video_pipeline video_upload/droneVideo.mp4

frame-extraction:
	poetry run python -m src.frame_extraction

score-frames:
	poetry run python -m src.vertex_ai_manager

run-single-image:
	poetry run python -m src.single_image_pipeline frames/high_raveling_55_69.png

score-single:
	poetry run python -m tests.test_single frames/high_raveling_55_69.png

generate-report:
	poetry run python -m pdf_tools.pdf_report_generator
# ----------------------------
# Utilities
# ----------------------------

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -r {} +

reset-db:
	poetry run python scripts/reset_db.py

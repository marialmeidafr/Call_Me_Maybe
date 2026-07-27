SRC_DIR = src
ARGS = --functions_definition data/input/functions_definition.json --input data/input/function_calling_tests.json

all: install

install:
	@echo "📦 Installing dependencies with uv..."
	@uv sync

run:
	@echo "📞 Starting Call Me Maybe..."
	@uv run python -m src $(ARGS)

lint:
	@echo "🔍 Checking style (flake8)..."
	@uv run flake8 $(SRC_DIR)
	@echo "🧪 Checking types (mypy)..."
	@uv run mypy $(SRC_DIR) --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	@echo "🛡️ Running MyPy in STRICT mode..."
	@uv run mypy --strict $(SRC_DIR)

debug:
	@echo "🐞 Starting debugger (PDB)..."
	@uv run python -m pdb -m src $(ARGS)

clean:
	@echo "🧹 Cleaning Python and MyPy cache..."
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@rm -rf .mypy_cache .flake8_cache .pytest_cache
	@find . -type f -name "*.pyc" -delete

fclean: clean
	@echo "🗑️ Removing virtual environment..."
	@rm -rf .venv

re: fclean all

.PHONY: all install run debug clean fclean lint lint-strict
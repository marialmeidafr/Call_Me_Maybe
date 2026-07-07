VENV_DIR = venv
VENV_BIN = $(VENV_DIR)/bin
PYTHON = $(VENV_BIN)/python3
PIP = $(VENV_BIN)/pip

SRC_DIR = src
MAIN = $(SRC_DIR)/main.py
ARGS="--functions_definition data/input/functions_definition.json --input data/input/function_calling_tests.json"

all: install

$(VENV_BIN)/activate:
	@echo "🧪 Creating virtual environment..."
	@python3 -m venv $(VENV_DIR)

install: $(VENV_BIN)/activate
	@echo "📦 Installing dependencies (mypy, flake8)..."
	@$(PIP) install --upgrade pip >/dev/null 2>&1
	@$(PIP) install flake8 mypy >/dev/null 2>&1
	@echo "✅ Setup complete."

run:
	@echo "📞Starting Call Me Maybe..."
	@$(PYTHON) $(MAIN) $(ARGS)

lint:
	@echo "🔍 Checking style (flake8)..."
	@$(VENV_BIN)/flake8 $(SRC_DIR)
	@echo "🧪 Checking types (mypy)..."
	@$(VENV_BIN)/mypy $(SRC_DIR) --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	@echo "🛡️ Running MyPy in STRICT mode..."
	@$(VENV_BIN)/mypy --strict $(SRC_DIR)

debug:
	@echo "🐞 Starting debugger (PDB)..."
	@$(PYTHON) -m pdb $(MAIN) $(ARGS)

clean:
	@echo "🧹 Cleaning Python and MyPy cache..."
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@rm -rf .mypy_cache
	@find . -type f -name "*.pyc" -delete

fclean: clean
	@echo "🗑️ Removing virtual environment..."
	@rm -rf $(VENV_DIR)

re: fclean all

.PHONY: all install run debug clean fclean lint lint-strict
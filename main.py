import sys
from pathlib import Path

# Garante que a raiz do projeto esteja no path do Python
sys.path.insert(0, str(Path(__file__).parent))

from src.__main__ import main

if __name__ == "__main__":
    main()

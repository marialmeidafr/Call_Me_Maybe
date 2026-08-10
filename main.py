import sys
from pathlib import Path
from src.__main__ import main

sys.path.insert(0, str(Path(__file__).parent))


if __name__ == "__main__":
    main()

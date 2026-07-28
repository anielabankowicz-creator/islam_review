import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
SRC_FOLDER = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_FOLDER))

from pipeline import run_pipeline


if __name__ == "__main__":
    run_pipeline(limit=10)


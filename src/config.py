from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "data" / "input"
OUTPUT_DIR = BASE_DIR / "data" / "output"
PROMPT_FILE = BASE_DIR / "prompts" / "classification_prompt.txt"

# Change these after inspecting your Covidence export.
COLUMN_MAP = {
    "record_id": "Covidence #",
    "title": "Title",
    "abstract": "Abstract",
    "keywords": "Keywords",
    "authors": "Authors",
    "year": "Year",
    "doi": "DOI",
}

MAX_TEXT_CHARACTERS = 20_000

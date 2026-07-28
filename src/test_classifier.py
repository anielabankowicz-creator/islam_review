from pathlib import Path
import os

from dotenv import load_dotenv
from openai import OpenAI

from classifier import classify_record


PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
PROMPT_FILE = PROJECT_ROOT / "prompts" / "classification_prompt.txt"

load_dotenv(ENV_FILE, override=True)

api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("OPENAI_MODEL", "gpt-5-mini")

if not api_key:
    raise RuntimeError("OPENAI_API_KEY is missing from .env.")

instructions = PROMPT_FILE.read_text(encoding="utf-8")

client = OpenAI(
    api_key=api_key,
    timeout=60,
    max_retries=1,
)

print("Testing reusable classifier...")

result = classify_record(
    client=client,
    model=model,
    instructions=instructions,
    record_id="TEST-002",
    title="Muslim political participation in Germany",
    abstract=(
        "This study examines the political participation of Muslim "
        "citizens and migrant-origin communities in Germany using "
        "survey data."
    ),
    keywords="Muslims; Germany; political participation; survey",
)

print("\nClassification received:\n")
print(result.model_dump_json(indent=2))
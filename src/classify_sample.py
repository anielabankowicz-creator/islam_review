from pathlib import Path
import os
import json
import time

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from schema import Classification


PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
PROMPT_FILE = PROJECT_ROOT / "prompts" / "classification_prompt.txt"
INPUT_FOLDER = PROJECT_ROOT / "data" / "input"
OUTPUT_FOLDER = PROJECT_ROOT / "data" / "output"

load_dotenv(ENV_FILE, override=True)

api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("OPENAI_MODEL", "gpt-5-mini")

if not api_key:
    raise RuntimeError("OPENAI_API_KEY is missing from the .env file.")

if not PROMPT_FILE.exists():
    raise FileNotFoundError(f"Prompt file not found at: {PROMPT_FILE}")

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

csv_files = list(INPUT_FOLDER.glob("*.csv"))

if not csv_files:
    raise FileNotFoundError(
        f"No CSV file found in: {INPUT_FOLDER}"
    )

input_file = csv_files[0]

print(f"Reading file: {input_file.name}")

df = pd.read_csv(
    input_file,
    dtype=str,
    keep_default_na=False,
)

print(f"Records found: {len(df)}")
print("Columns found:")
print(list(df.columns))

required_columns = ["Title", "Abstract"]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

instructions = PROMPT_FILE.read_text(encoding="utf-8")

client = OpenAI(
    api_key=api_key,
    timeout=60,
    max_retries=1,
)

sample_size = min(10, len(df))
sample_df = df.head(sample_size).copy()

results = []

for index, row in sample_df.iterrows():
    record_id = (
        row.get("Covidence #")
        or row.get("Record ID")
        or row.get("ID")
        or f"ROW-{index + 1}"
    )

    title = row.get("Title", "")
    abstract = row.get("Abstract", "")
    keywords = row.get("Keywords", "")

    record_text = f"""
Record ID: {record_id}

Title:
{title}

Abstract:
{abstract}

Keywords:
{keywords}
"""

    print(
        f"\nClassifying record {index + 1} of {sample_size}: "
        f"{record_id}"
    )

    try:
        response = client.responses.parse(
            model=model,
            instructions=instructions,
            input=record_text,
            text_format=Classification,
        )

        classification = response.output_parsed

        if classification is None:
            raise RuntimeError(
                "The API did not return a parsed classification."
            )

        result = classification.model_dump()

        result["countries"] = " | ".join(result["countries"])
        result["regions"] = " | ".join(result["regions"])
        result["populations"] = " | ".join(result["populations"])

        results.append(result)

        print(
            f"Completed: {result['inclusion']} | "
            f"{result['primary_theme']} | "
            f"confidence {result['overall_confidence']}"
        )

    except Exception as error:
        print(f"Error for record {record_id}: {error}")

        results.append({
            "record_id": record_id,
            "error": str(error),
            "needs_human_review": True,
        })

    time.sleep(0.5)

results_df = pd.DataFrame(results)

output_file = OUTPUT_FOLDER / "classification_test_10.xlsx"

with pd.ExcelWriter(
    output_file,
    engine="openpyxl",
) as writer:
    results_df.to_excel(
        writer,
        sheet_name="AI classifications",
        index=False,
    )

    sample_df.to_excel(
        writer,
        sheet_name="Source records",
        index=False,
    )

print("\nClassification complete.")
print(f"Output saved to: {output_file}")
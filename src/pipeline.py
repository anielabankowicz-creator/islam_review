from pathlib import Path
import os
import time

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from classifier import classify_record
from exporter import export_results
from reader import create_record_id, find_input_csv, read_covidence_csv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
PROMPT_FILE = PROJECT_ROOT / "prompts" / "classification_prompt.txt"
INPUT_FOLDER = PROJECT_ROOT / "data" / "input"
OUTPUT_FOLDER = PROJECT_ROOT / "data" / "output"
CHECKPOINT_FOLDER = PROJECT_ROOT / "data" / "checkpoints"


def flatten_result(result: dict) -> dict:
    """Convert list fields into Excel-friendly text."""

    flattened = result.copy()

    list_fields = [
        "countries",
        "regions",
        "populations",
        "secondary_themes",
    ]

    for field in list_fields:
        value = flattened.get(field, [])

        if isinstance(value, list):
            flattened[field] = " | ".join(
                str(item)
                for item in value
            )

    return flattened


def clean_text(value: object) -> str:
    """Convert missing source values into safe text."""

    if pd.isna(value):
        return ""

    return str(value).strip()


def save_checkpoint(
    results: list[dict],
    checkpoint_file: Path,
) -> None:
    """Save current classification progress to CSV."""

    checkpoint_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    checkpoint_df = pd.DataFrame(results)

    checkpoint_df.to_csv(
        checkpoint_file,
        index=False,
        encoding="utf-8-sig",
    )


def load_checkpoint(
    checkpoint_file: Path,
) -> list[dict]:
    """Load an existing checkpoint if one is available."""

    if not checkpoint_file.exists():
        return []

    checkpoint_df = pd.read_csv(
        checkpoint_file,
        keep_default_na=False,
    )

    return checkpoint_df.to_dict(
        orient="records"
    )


def run_pipeline(
    limit: int | None = 10,
    checkpoint_every: int = 1,
    resume: bool = True,
) -> Path:
    """
    Run the classification pipeline and export the results.

    Parameters
    ----------
    limit:
        Maximum number of records to process. Use None for the full dataset.
    checkpoint_every:
        Save progress after this many newly processed records.
    resume:
        Continue from an existing checkpoint when available.
    """

    load_dotenv(
        dotenv_path=ENV_FILE,
        override=True,
    )

    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv(
        "OPENAI_MODEL",
        "gpt-5-mini",
    )

    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is missing from the .env file."
        )

    if not PROMPT_FILE.exists():
        raise FileNotFoundError(
            f"Prompt file not found at: {PROMPT_FILE}"
        )

    if limit is not None and limit <= 0:
        raise ValueError(
            "limit must be greater than zero or None."
        )

    if checkpoint_every <= 0:
        raise ValueError(
            "checkpoint_every must be greater than zero."
        )

    OUTPUT_FOLDER.mkdir(
        parents=True,
        exist_ok=True,
    )

    CHECKPOINT_FOLDER.mkdir(
        parents=True,
        exist_ok=True,
    )

    input_file = find_input_csv(INPUT_FOLDER)
    source_df = read_covidence_csv(input_file)

    if source_df.empty:
        raise ValueError(
            f"No records were found in {input_file.name}."
        )

    if limit is None:
        number_to_process = len(source_df)
    else:
        number_to_process = min(
            limit,
            len(source_df),
        )

    sample_df = source_df.head(
        number_to_process
    ).copy()

    run_name = f"classification_results_{number_to_process}"

    checkpoint_file = (
        CHECKPOINT_FOLDER
        / f"{run_name}_checkpoint.csv"
    )

    output_file = (
        OUTPUT_FOLDER
        / f"{run_name}.xlsx"
    )

    instructions = PROMPT_FILE.read_text(
        encoding="utf-8"
    )

    client = OpenAI(
        api_key=api_key,
        timeout=60,
        max_retries=1,
    )

    if resume:
        results = load_checkpoint(
            checkpoint_file
        )
    else:
        results = []

    completed_record_ids = {
        str(result.get("record_id", ""))
        for result in results
    }

    already_completed = len(results)

    print(f"Input file: {input_file.name}")
    print(f"Model: {model}")
    print(f"Total records available: {len(source_df)}")
    print(f"Records in this run: {number_to_process}")
    print(f"Previously completed: {already_completed}")
    print(f"Checkpoint file: {checkpoint_file}")

    start_time = time.time()
    newly_processed = 0

    for row_number, (_, row) in enumerate(
        sample_df.iterrows(),
        start=1,
    ):
        record_id = create_record_id(
            row,
            row_number,
        )

        if record_id in completed_record_ids:
            print(
                f"Skipping {row_number} of "
                f"{number_to_process}: {record_id}"
            )
            continue

        title = clean_text(
            row.get("Title", "")
        )
        abstract = clean_text(
            row.get("Abstract", "")
        )
        keywords = clean_text(
            row.get("Keywords", "")
        )

        print(
            f"\nClassifying {row_number} of "
            f"{number_to_process}: {record_id}"
        )

        try:
            classification = classify_record(
                client=client,
                model=model,
                instructions=instructions,
                record_id=record_id,
                title=title,
                abstract=abstract,
                keywords=keywords,
            )

            classification_result = flatten_result(
                classification.model_dump()
            )

            result = {
                "record_id": record_id,
                "title": title,
                "abstract": abstract,
                "keywords": keywords,
                **classification_result,
                "error": "",
            }

            result["needs_human_review"] = (
                "Yes"
                if result.get("needs_human_review")
                else "No"
            )

            results.append(result)

            print(
                f"Completed: "
                f"{result.get('inclusion', '')} | "
                f"{result.get('primary_theme', '')} | "
                f"confidence "
                f"{result.get('overall_confidence', '')}"
            )

        except Exception as error:
            print(
                f"Error for record {record_id}: {error}"
            )

            results.append({
                "record_id": record_id,
                "title": title,
                "abstract": abstract,
                "keywords": keywords,
                "inclusion": "",
                "countries": "",
                "regions": "",
                "populations": "",
                "primary_theme": "",
                "secondary_themes": "",
                "method": "",
                "evidence": "",
                "rationale": "",
                "overall_confidence": "",
                "needs_human_review": "Yes",
                "error": str(error),
            })

        completed_record_ids.add(record_id)
        newly_processed += 1

        if newly_processed % checkpoint_every == 0:
            save_checkpoint(
                results=results,
                checkpoint_file=checkpoint_file,
            )

            elapsed_seconds = (
                time.time() - start_time
            )

            total_completed = len(results)
            remaining = (
                number_to_process
                - total_completed
            )

            if newly_processed > 0:
                seconds_per_record = (
                    elapsed_seconds
                    / newly_processed
                )
                estimated_remaining = (
                    remaining
                    * seconds_per_record
                )
            else:
                estimated_remaining = 0

            print(
                f"Checkpoint saved: "
                f"{total_completed}/"
                f"{number_to_process}"
            )

            print(
                f"Elapsed: "
                f"{elapsed_seconds / 60:.1f} minutes"
            )

            print(
                f"Estimated remaining: "
                f"{estimated_remaining / 60:.1f} minutes"
            )

    save_checkpoint(
        results=results,
        checkpoint_file=checkpoint_file,
    )

    elapsed_seconds = time.time() - start_time

    results_df = pd.DataFrame(results)

    export_results(
        results_df=results_df,
        source_df=sample_df,
        output_file=output_file,
    )

    completed = int(
        results_df["error"]
        .fillna("")
        .eq("")
        .sum()
    )

    failed = len(results_df) - completed

    print("\nPipeline complete.")
    print(f"Completed successfully: {completed}")
    print(f"Failed: {failed}")
    print(
        f"Runtime this session: "
        f"{elapsed_seconds / 60:.2f} minutes"
    )
    print(f"Checkpoint saved to: {checkpoint_file}")
    print(f"Output saved to: {output_file}")

    return output_file
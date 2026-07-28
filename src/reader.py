from pathlib import Path

import pandas as pd


def find_input_csv(input_folder: Path) -> Path:
    """Return the only CSV file in the input folder."""

    csv_files = list(input_folder.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files found in: {input_folder}"
        )

    if len(csv_files) > 1:
        filenames = ", ".join(file.name for file in csv_files)

        raise ValueError(
            "More than one CSV file was found in the input folder. "
            f"Please keep only the file you want to process: {filenames}"
        )

    return csv_files[0]


def read_covidence_csv(input_file: Path) -> pd.DataFrame:
    """Read and validate a Covidence CSV export."""

    if not input_file.exists():
        raise FileNotFoundError(
            f"Input file does not exist: {input_file}"
        )

    df = pd.read_csv(
        input_file,
        dtype=str,
        keep_default_na=False,
    )

    required_columns = ["Title", "Abstract"]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}. "
            f"Available columns: {list(df.columns)}"
        )

    return df


def create_record_id(row: pd.Series, row_number: int) -> str:
    """Create a stable identifier for a record."""

    possible_id_columns = [
        "Covidence #",
        "Record ID",
        "ID",
    ]

    for column in possible_id_columns:
        value = str(row.get(column, "")).strip()

        if value:
            return value

    return f"ROW-{row_number}"
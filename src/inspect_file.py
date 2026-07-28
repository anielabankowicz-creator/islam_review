import argparse
from pathlib import Path

import pandas as pd


def read_table(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()

    if suffix == ".csv":
        return pd.read_csv(path, dtype=str, keep_default_na=False)

    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, dtype=str, keep_default_na=False)

    raise ValueError("Input must be a CSV, XLSX or XLS file.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    args = parser.parse_args()

    df = read_table(args.file)

    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")
    print("\nColumn names:")

    for column in df.columns:
        print(f"- {column}")

    print("\nFirst record:")
    for column in df.columns:
        value = str(df.iloc[0][column])
        print(f"\n{column}:\n{value[:500]}")


if __name__ == "__main__":
    main()


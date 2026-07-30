from pathlib import Path

import pandas as pd
import streamlit as st


def find_results_files(
    output_folder: Path,
) -> list[Path]:
    """Return available classification workbooks."""

    files = sorted(
        output_folder.glob(
            "classification_results_*.xlsx"
        ),
        key=lambda file: file.stat().st_mtime,
        reverse=True,
    )

    if not files:
        raise FileNotFoundError(
            "No classification workbooks were found "
            "in data/output."
        )

    return files


@st.cache_data
def load_review_data(
    results_file: Path,
) -> pd.DataFrame:
    """Load the Human review worksheet."""

    df = pd.read_excel(
        results_file,
        sheet_name="Human review",
    )

    return df.fillna("")

def find_results_files(output_folder: Path) -> list[Path]:
    """Return all available classification workbooks."""
    files = sorted(
        output_folder.glob("classification_results_*.xlsx"),
        key=lambda file: file.stat().st_mtime,
        reverse=True,
    )

    if not files:
        raise FileNotFoundError(
            "No classification workbooks were found in data/output."
        )

    return files


@st.cache_data
def load_review_data(results_file: Path) -> pd.DataFrame:
    """Load the Human review worksheet from the classification workbook."""
    df = pd.read_excel(
        results_file,
        sheet_name="Human review",
    )

    return df.fillna("")

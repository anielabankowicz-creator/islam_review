from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

def format_worksheet(
    worksheet,
    column_widths: dict[str, int],
    row_height: int = 90,
) -> None:
    """Format an Excel worksheet for easier human review."""

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="D9EAF7",
    )

    for cell in worksheet[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    header_positions = {
        cell.value: cell.column
        for cell in worksheet[1]
    }

    for column_name, width in column_widths.items():
        column_number = header_positions.get(column_name)

        if column_number:
            column_letter = get_column_letter(column_number)
            worksheet.column_dimensions[column_letter].width = width

    for row in worksheet.iter_rows(min_row=2):
        worksheet.row_dimensions[row[0].row].height = row_height

        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )


def export_results(
    results_df: pd.DataFrame,
    source_df: pd.DataFrame,
    output_file: Path,
) -> Path:
    """Export AI results and a human-review workbook."""

    human_review_columns = {
        "human_inclusion": "",
        "human_countries": "",
        "human_regions": "",
        "human_primary_theme": "",
        "human_secondary_themes": "",
        "human_method": "",
        "classification_agreement": "",
        "reviewer_notes": "",
        "review_status": "Not reviewed",
    }

    for column_name, default_value in human_review_columns.items():
        if column_name not in results_df.columns:
            results_df[column_name] = default_value

    review_columns = [
        "record_id",
        "title",
        "abstract",
        "keywords",
        "inclusion",
        "countries",
        "regions",
        "primary_theme",
        "secondary_themes",
        "method",
        "evidence",
        "rationale",
        "overall_confidence",
        "needs_human_review",
        "human_inclusion",
        "human_countries",
        "human_regions",
        "human_primary_theme",
        "human_secondary_themes",
        "human_method",
        "classification_agreement",
        "reviewer_notes",
        "review_status",
    ]

    available_review_columns = [
        column
        for column in review_columns
        if column in results_df.columns
    ]

    human_review_df = results_df[
        available_review_columns
    ].copy()

    common_widths = {
        "record_id": 20,
        "title": 45,
        "abstract": 100,
        "keywords": 45,
        "inclusion": 14,
        "countries": 25,
        "regions": 25,
        "primary_theme": 30,
        "secondary_themes": 35,
        "method": 22,
        "evidence": 55,
        "rationale": 55,
        "overall_confidence": 18,
        "needs_human_review": 20,
        "human_inclusion": 20,
        "human_countries": 25,
        "human_regions": 25,
        "human_primary_theme": 30,
        "human_secondary_themes": 35,
        "human_method": 25,
        "classification_agreement": 22,
        "reviewer_notes": 55,
        "review_status": 18,
        "error": 40,
    }

    source_widths = {
        "Title": 45,
        "Abstract": 100,
        "Keywords": 45,
    }

    with pd.ExcelWriter(
        output_file,
        engine="openpyxl",
    ) as writer:
        results_df.to_excel(
            writer,
            sheet_name="AI classifications",
            index=False,
        )

        human_review_df.to_excel(
            writer,
            sheet_name="Human review",
            index=False,
        )

        source_df.to_excel(
            writer,
            sheet_name="Source records",
            index=False,
        )

        format_worksheet(
            writer.sheets["AI classifications"],
            common_widths,
            row_height=100,
        )

        format_worksheet(
            writer.sheets["Human review"],
            common_widths,
            row_height=120,
        )

        format_worksheet(
            writer.sheets["Source records"],
            source_widths,
            row_height=100,
        )

    return output_file
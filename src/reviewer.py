import pandas as pd


HUMAN_COLUMNS = [
    "reviewer_name",
    "classification_agreement",
    "human_inclusion",
    "human_countries",
    "human_regions",
    "human_populations",
    "human_primary_theme",
    "human_secondary_theme",
    "human_research_method",
    "reviewer_notes",
    "review_status",
    "reviewed_at",
]


def merge_saved_reviews(
    review_df: pd.DataFrame,
    saved_df: pd.DataFrame,
) -> pd.DataFrame:
    """Merge saved human decisions into the source review data."""
    if saved_df.empty:
        return review_df.copy()

    saved_columns = [
        column
        for column in HUMAN_COLUMNS
        if column in saved_df.columns
    ]

    base_df = review_df.drop(
        columns=[
            column
            for column in saved_columns
            if column in review_df.columns
        ],
        errors="ignore",
    )

    merge_columns = [
        "record_id",
        *saved_columns,
    ]

    return base_df.merge(
        saved_df[merge_columns],
        on="record_id",
        how="left",
    ).fillna("")

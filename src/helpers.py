import pandas as pd
import streamlit as st


def safe_text(value: object) -> str:
    """Return clean display text."""
    if pd.isna(value):
        return ""

    return str(value).strip()


def split_options(value: object) -> list[str]:
    """Convert pipe-separated values into a clean list."""
    text = safe_text(value)

    if not text:
        return []

    return [
        item.strip()
        for item in text.split("|")
        if item.strip()
    ]


def first_option(value: object) -> str:
    """Return the first value from a pipe-separated field."""
    values = split_options(value)

    if values:
        return values[0]

    return safe_text(value)


def get_default_value(
    record: pd.Series,
    human_field: str,
    *ai_fields: str,
) -> str:
    """Use the saved human value, falling back to the AI value."""
    human_value = safe_text(record.get(human_field, ""))

    if human_value:
        return human_value

    for ai_field in ai_fields:
        ai_value = safe_text(record.get(ai_field, ""))

        if ai_value:
            return ai_value

    return ""


def ensure_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure all human-review fields exist."""
    required_columns = {
        "reviewer_name": "",
        "classification_agreement": "",
        "human_inclusion": "",
        "human_countries": "",
        "human_regions": "",
        "human_populations": "",
        "human_primary_theme": "",
        "human_secondary_theme": "",
        "human_research_method": "",
        "reviewer_notes": "",
        "review_status": "Not reviewed",
        "reviewed_at": "",
    }

    updated_df = df.copy()

    for column, default_value in required_columns.items():
        if column not in updated_df.columns:
            updated_df[column] = default_value

    return updated_df


def display_metric_card(label: str, value: object) -> None:
    """Display a compact AI-classification card."""
    display_value = safe_text(value) or "Not specified"

    st.markdown(
        f"""
        <div style="
            border: 1px solid #d9d9d9;
            border-radius: 10px;
            padding: 14px;
            min-height: 95px;
            margin-bottom: 8px;
        ">
            <div style="
                font-size: 0.82rem;
                color: #666666;
                margin-bottom: 8px;
            ">
                {label}
            </div>
            <div style="
                font-size: 1.05rem;
                font-weight: 600;
            ">
                {display_value}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

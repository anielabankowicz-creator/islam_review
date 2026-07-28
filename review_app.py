from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_FOLDER = PROJECT_ROOT / "data" / "output"
REVIEW_FOLDER = PROJECT_ROOT / "data" / "reviews"

REVIEW_FOLDER.mkdir(
    parents=True,
    exist_ok=True,
)

st.set_page_config(
    page_title="Evidence Review",
    page_icon="📚",
    layout="wide",
)


# ---------------------------------------------------------------------
# File loading
# ---------------------------------------------------------------------
def find_results_files() -> list[Path]:
    """Return all available classification workbooks."""

    files = sorted(
        OUTPUT_FOLDER.glob("classification_results_*.xlsx"),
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


def load_saved_reviews(review_file: Path) -> pd.DataFrame:
    """Load previously saved reviewer decisions."""

    if not review_file.exists():
        return pd.DataFrame()

    return pd.read_csv(
        review_file,
        keep_default_na=False,
    )


def merge_saved_reviews(
    review_df: pd.DataFrame,
    saved_df: pd.DataFrame,
) -> pd.DataFrame:
    """Merge saved human decisions into the source review data."""

    if saved_df.empty:
        return review_df.copy()

    human_columns = [
        "reviewer_name",
        "classification_agreement",
        "human_inclusion",
        "human_countries",
        "human_regions",
        "human_populations",
        "human_primary_theme",
        "human_secondary_themes",
        "human_method",
        "reviewer_notes",
        "review_status",
        "reviewed_at",
    ]

    saved_columns = [
        column
        for column in human_columns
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


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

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
    ai_field: str,
) -> str:
    """
    Use the saved human value when one exists.

    Otherwise, pre-populate the field with the AI value.
    """

    human_value = safe_text(
        record.get(human_field, "")
    )

    if human_value:
        return human_value

    return safe_text(
        record.get(ai_field, "")
    )


def ensure_columns(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Ensure all human-review fields exist."""

    required_columns = {
        "reviewer_name": "",
        "classification_agreement": "",
        "human_inclusion": "",
        "human_countries": "",
        "human_regions": "",
        "human_populations": "",
        "human_primary_theme": "",
        "human_secondary_themes": "",
        "human_method": "",
        "reviewer_notes": "",
        "review_status": "Not reviewed",
        "reviewed_at": "",
    }

    updated_df = df.copy()

    for column, default_value in required_columns.items():
        if column not in updated_df.columns:
            updated_df[column] = default_value

    return updated_df


def save_reviews(
    review_df: pd.DataFrame,
    review_file: Path,
) -> None:
    """
    Save source information, AI classifications and human decisions.

    This creates a complete audit trail in one CSV.
    """

    output_columns = [
        # Source record
        "record_id",
        "title",
        "abstract",
        "keywords",

        # AI classification
        "inclusion",
        "countries",
        "regions",
        "populations",
        "primary_theme",
        "secondary_theme",
        "research_method",
        "evidence",
        "rationale",
        "overall_confidence",
        "needs_human_review",
        "error",

        # Human review
        "reviewer_name",
        "classification_agreement",
        "human_inclusion",
        "human_countries",
        "human_regions",
        "human_populations",
        "human_primary_theme",
        "human_secondary_themes",
        "human_research_method",
        "reviewer_notes",
        "review_status",
        "reviewed_at",
    ]

    available_columns = [
        column
        for column in output_columns
        if column in review_df.columns
    ]

    review_df[
        available_columns
    ].to_csv(
        review_file,
        index=False,
        encoding="utf-8-sig",
    )


def display_metric_card(
    label: str,
    value: object,
) -> None:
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


# ---------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------

try:
    available_files = find_results_files()
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()

with st.sidebar:
    selected_file_name = st.selectbox(
        "Choose review dataset",
        options=[file.name for file in available_files],
    )

results_file = next(
    file
    for file in available_files
    if file.name == selected_file_name
)

review_file = (
    REVIEW_FOLDER
    / f"{results_file.stem}_reviews.csv"
)

review_df = load_review_data(results_file)
saved_df = load_saved_reviews(review_file)

review_df = merge_saved_reviews(
    review_df=review_df,
    saved_df=saved_df,
)

review_df = ensure_columns(review_df)

if "record_index" not in st.session_state:
    st.session_state.record_index = 0

# ---------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------

with st.sidebar:
    st.header("Review settings")

    reviewer_name = st.text_input(
        "Reviewer name",
        value=st.session_state.get(
            "reviewer_name",
            "",
        ),
        placeholder="Enter your name",
    )

    st.session_state.reviewer_name = reviewer_name

    st.divider()

    st.caption("Classification file")
    st.write(results_file.name)

    st.caption("Review file")
    st.write(review_file.name)

    st.divider()

    show_only_unreviewed = st.checkbox(
        "Show only unreviewed records",
        value=False,
    )


# ---------------------------------------------------------------------
# Filter records
# ---------------------------------------------------------------------

if show_only_unreviewed:
    display_df = review_df[
        review_df["review_status"]
        .astype(str)
        .ne("Complete")
    ].copy()
else:
    display_df = review_df.copy()

display_df = display_df.reset_index()

total_records = len(display_df)

completed_count = int(
    review_df["review_status"]
    .astype(str)
    .eq("Complete")
    .sum()
)

overall_total = len(review_df)

if total_records == 0:
    st.success("All available records have been reviewed.")
    st.stop()

st.session_state.record_index = min(
    st.session_state.record_index,
    total_records - 1,
)

record_index = st.session_state.record_index
source_index = int(
    display_df.iloc[record_index]["index"]
)

record = review_df.iloc[source_index].copy()


# ---------------------------------------------------------------------
# Header and progress
# ---------------------------------------------------------------------

st.title("Evidence Review")

progress_value = (
    completed_count / overall_total
    if overall_total
    else 0
)

st.progress(progress_value)

progress_left, progress_middle, progress_right = st.columns(3)

with progress_left:
    st.metric(
        "Reviewed",
        f"{completed_count} / {overall_total}",
    )

with progress_middle:
    st.metric(
        "Completion",
        f"{progress_value * 100:.1f}%",
    )

with progress_right:
    st.metric(
        "Remaining",
        overall_total - completed_count,
    )

st.divider()


# ---------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------

previous_column, position_column, next_column = st.columns(
    [1, 2, 1]
)

with previous_column:
    if st.button(
        "← Previous",
        disabled=record_index == 0,
        use_container_width=True,
    ):
        st.session_state.record_index -= 1
        st.rerun()

with position_column:
    selected_record = st.number_input(
        "Record",
        min_value=1,
        max_value=total_records,
        value=record_index + 1,
        step=1,
    )

    if selected_record - 1 != record_index:
        st.session_state.record_index = selected_record - 1
        st.rerun()

with next_column:
    if st.button(
        "Next →",
        disabled=record_index == total_records - 1,
        use_container_width=True,
    ):
        st.session_state.record_index += 1
        st.rerun()

st.caption(
    f"Record ID: {safe_text(record.get('record_id', ''))}"
)


# ---------------------------------------------------------------------
# Source record
# ---------------------------------------------------------------------

st.markdown("## Title")

title = safe_text(
    record.get("title", "")
)

st.markdown(
    f"### {title}"
    if title
    else "_No title available_"
)

st.markdown("## Abstract")

abstract = safe_text(
    record.get("abstract", "")
)

if abstract:
    st.markdown(
        f"""
        <div style="
            font-size: 1.05rem;
            line-height: 1.65;
            padding: 20px;
            border: 1px solid #dddddd;
            border-radius: 10px;
            background-color: rgba(128, 128, 128, 0.05);
        ">
            {abstract}
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.info("No abstract is available for this record.")

st.markdown("## Keywords")

keywords = safe_text(
    record.get("keywords", "")
)

if keywords:
    st.write(keywords)
else:
    st.caption(
        "No keywords were supplied in the source dataset."
    )

st.divider()


# ---------------------------------------------------------------------
# AI decision
# ---------------------------------------------------------------------

st.markdown("## AI decision")

card_1, card_2, card_3, card_4 = st.columns(4)

with card_1:
    display_metric_card(
        "Inclusion",
        record.get("inclusion", ""),
    )

with card_2:
    display_metric_card(
        "Primary theme",
        record.get("primary_theme", ""),
    )

with card_3:
    display_metric_card(
        "Method",
        record.get("method", ""),
    )

with card_4:
    display_metric_card(
        "Confidence",
        record.get("overall_confidence", ""),
    )

details_left, details_right = st.columns(2)

with details_left:
    st.markdown("**Countries**")
    st.write(
        safe_text(record.get("countries", ""))
        or "Not specified"
    )

    st.markdown("**Regions**")
    st.write(
        safe_text(record.get("regions", ""))
        or "Not specified"
    )

with details_right:
    st.markdown("**Populations**")
    st.write(
        safe_text(record.get("populations", ""))
        or "Not specified"
    )

    st.markdown("**Secondary themes**")
    st.write(
        safe_text(record.get("secondary_themes", ""))
        or "Not specified"
    )

needs_review = safe_text(
    record.get("needs_human_review", "")
)

if needs_review.lower() == "yes":
    st.warning("The AI flagged this record for human review.")

st.markdown("### Evidence")

st.write(
    safe_text(record.get("evidence", ""))
    or "_No supporting evidence was supplied._"
)

st.markdown("### Rationale")

st.write(
    safe_text(record.get("rationale", ""))
    or "_No rationale was supplied._"
)

error_message = safe_text(
    record.get("error", "")
)

if error_message:
    st.error(
        f"Classification error: {error_message}"
    )

st.divider()


# ---------------------------------------------------------------------
# Human decision
# ---------------------------------------------------------------------

st.markdown("## Human decision")

record_id = safe_text(
    record.get("record_id", "")
)

current_agreement = safe_text(
    record.get(
        "classification_agreement",
        "",
    )
)

agreement_options = [
    "Agree completely",
    "Amend",
    "Unsure",
]

if current_agreement not in agreement_options:
    current_agreement = "Agree completely"

agreement_choice = st.radio(
    "How do you assess the AI classification?",
    options=agreement_options,
    index=agreement_options.index(
        current_agreement
    ),
    horizontal=True,
    key=f"agreement_{record_id}",
)

show_corrections = agreement_choice in [
    "Amend",
    "Unsure",
]

with st.form(
    key=f"review_form_{record_id}",
):
    if show_corrections:
        st.markdown("### Corrected classification")

        inclusion_options = [
            "Yes",
            "No",
            "Uncertain",
        ]

        default_inclusion = first_option(
            get_default_value(
                record,
                "human_inclusion",
                "inclusion",
            )
        )

        if default_inclusion not in inclusion_options:
            inclusion_options.insert(
                0,
                default_inclusion,
            )

        human_inclusion = st.selectbox(
            "Human inclusion decision",
            options=inclusion_options,
            index=inclusion_options.index(
                default_inclusion
            ),
        )

        correction_left, correction_right = st.columns(2)

        with correction_left:
            human_countries = st.text_input(
                "Countries",
                value=get_default_value(
                    record,
                    "human_countries",
                    "countries",
                ),
            )

            human_regions = st.text_input(
                "Regions",
                value=get_default_value(
                    record,
                    "human_regions",
                    "regions",
                ),
            )

            human_populations = st.text_input(
                "Populations",
                value=get_default_value(
                    record,
                    "human_populations",
                    "populations",
                ),
            )

        with correction_right:
            human_primary_theme = st.text_input(
                "Primary theme",
                value=get_default_value(
                    record,
                    "human_primary_theme",
                    "primary_theme",
                ),
            )

            human_secondary_themes = st.text_input(
                "Secondary themes",
                value=get_default_value(
                    record,
                    "human_secondary_themes",
                    "secondary_themes",
                ),
            )

            human_method = st.text_input(
                "Method",
                value=get_default_value(
                    record,
                    "human_method",
                    "method",
                ),
            )

    else:
        human_inclusion = safe_text(
            record.get("inclusion", "")
        )
        human_countries = safe_text(
            record.get("countries", "")
        )
        human_regions = safe_text(
            record.get("regions", "")
        )
        human_populations = safe_text(
            record.get("populations", "")
        )
        human_primary_theme = safe_text(
            record.get("primary_theme", "")
        )
        human_secondary_themes = safe_text(
            record.get("secondary_themes", "")
        )
        human_method = safe_text(
            record.get("method", "")
        )

        st.success(
            "The human decision will be recorded as agreement "
            "with all AI classifications."
        )

    reviewer_notes = st.text_area(
        "Reviewer notes",
        value=safe_text(
            record.get("reviewer_notes", "")
        ),
        height=130,
        placeholder=(
            "Add an explanation for amendments, uncertainty "
            "or any other relevant observations."
        ),
    )

    save_column, save_next_column = st.columns(2)

    with save_column:
        save_only = st.form_submit_button(
            "Save",
            use_container_width=True,
        )

    with save_next_column:
        save_and_next = st.form_submit_button(
            "Save and next",
            use_container_width=True,
        )


# ---------------------------------------------------------------------
# Save review
# ---------------------------------------------------------------------

if save_only or save_and_next:
    if not reviewer_name.strip():
        st.error(
            "Please enter the reviewer name in the sidebar "
            "before saving."
        )
        st.stop()

    review_df.at[
        source_index,
        "reviewer_name",
    ] = reviewer_name.strip()

    review_df.at[
        source_index,
        "classification_agreement",
    ] = agreement_choice

    review_df.at[
        source_index,
        "human_inclusion",
    ] = human_inclusion

    review_df.at[
        source_index,
        "human_countries",
    ] = human_countries

    review_df.at[
        source_index,
        "human_regions",
    ] = human_regions

    review_df.at[
        source_index,
        "human_populations",
    ] = human_populations

    review_df.at[
        source_index,
        "human_primary_theme",
    ] = human_primary_theme

    review_df.at[
        source_index,
        "human_secondary_themes",
    ] = human_secondary_themes

    review_df.at[
        source_index,
        "human_method",
    ] = human_method

    review_df.at[
        source_index,
        "reviewer_notes",
    ] = reviewer_notes

    review_df.at[
        source_index,
        "review_status",
    ] = "Complete"

    review_df.at[
        source_index,
        "reviewed_at",
    ] = pd.Timestamp.now().isoformat(
        timespec="seconds"
    )

    save_reviews(
        review_df=review_df,
        review_file=review_file,
    )

    st.success("Review saved.")

    if (
        save_and_next
        and record_index < total_records - 1
    ):
        st.session_state.record_index += 1

    st.rerun()


# ---------------------------------------------------------------------
# Download reviewed results
# ---------------------------------------------------------------------

st.divider()

if review_file.exists():
    st.download_button(
        label="Download reviewed results CSV",
        data=review_file.read_bytes(),
        file_name=review_file.name,
        mime="text/csv",
        use_container_width=True,
    )
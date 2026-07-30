from pathlib import Path

import pandas as pd
import streamlit as st

from src.dashboard import (
    render_download_reviews,
    render_navigation,
    render_progress_dashboard,
)
from src.database import (
    download_reviews,
    load_assignments,
    load_saved_reviews,
    save_review,
)
from src.helpers import ensure_columns, safe_text
from src.review_form import (
    render_ai_decision,
    render_review_form,
    render_source_record,
)
from src.review_loader import (
    find_results_files,
    load_review_data,
)
from src.reviewer import merge_saved_reviews
from src.sidebar import (
    apply_record_filters,
    render_assignment_manager,
    render_sidebar,
)


PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_FOLDER = PROJECT_ROOT / "data" / "output"


st.set_page_config(
    page_title="Evidence Review",
    page_icon="📚",
    layout="wide",
)


# ---------------------------------------------------------------------
# Select dataset and reviewer settings
# ---------------------------------------------------------------------

try:
    available_files = find_results_files(
        OUTPUT_FOLDER
    )
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()


settings = render_sidebar(
    available_files
)

results_file = next(
    file
    for file in available_files
    if file.name == settings.selected_file_name
)

project_id = results_file.stem


# ---------------------------------------------------------------------
# Load source records and this reviewer's saved decisions
# ---------------------------------------------------------------------

review_df = load_review_data(
    results_file
)

if settings.reviewer_name:
    try:
        saved_df = load_saved_reviews(
            project_id=project_id,
            reviewer_name=settings.reviewer_name,
        )
    except Exception as error:
        st.error(
            "The app could not load saved reviews "
            f"from Supabase: {error}"
        )
        st.stop()
else:
    saved_df = pd.DataFrame()


review_df = merge_saved_reviews(
    review_df=review_df,
    saved_df=saved_df,
)

review_df = ensure_columns(
    review_df
)


# ---------------------------------------------------------------------
# Assignment management
# ---------------------------------------------------------------------

render_assignment_manager(
    project_id=project_id,
    review_df=review_df,
    access_level=settings.access_level,
)


assigned_record_ids: set[str] = set()

if settings.reviewer_name:
    try:
        assigned_record_ids = load_assignments(
            project_id=project_id,
            reviewer_name=settings.reviewer_name,
        )
    except Exception as error:
        st.error(
            f"Assignments could not be loaded: {error}"
        )
        st.stop()


# ---------------------------------------------------------------------
# Apply reviewer access and QA filters
# ---------------------------------------------------------------------

display_df = apply_record_filters(
    review_df=review_df,
    review_mode=settings.review_mode,
    show_only_unreviewed=(
        settings.show_only_unreviewed
    ),
    assigned_record_ids=assigned_record_ids,
    qa_mode=settings.qa_mode,
)

display_df = display_df.reset_index()


# ---------------------------------------------------------------------
# Select current record
# ---------------------------------------------------------------------

if "record_index" not in st.session_state:
    st.session_state.record_index = 0


total_records = len(display_df)

completed_count = int(
    review_df["review_status"]
    .astype(str)
    .eq("Complete")
    .sum()
)

overall_total = len(review_df)


if total_records == 0:
    st.info(
        "There are no records in the selected review queue."
    )
    st.stop()


st.session_state.record_index = min(
    st.session_state.record_index,
    total_records - 1,
)

record_index = st.session_state.record_index

source_index = int(
    display_df.iloc[record_index]["index"]
)

record = review_df.iloc[
    source_index
].copy()


# ---------------------------------------------------------------------
# Page content
# ---------------------------------------------------------------------

st.title("Evidence Review")

render_progress_dashboard(
    completed_count=completed_count,
    overall_total=overall_total,
)

st.divider()

render_navigation(
    record_index=record_index,
    total_records=total_records,
)

st.caption(
    f"Record ID: "
    f"{safe_text(record.get('record_id', ''))}"
)

render_source_record(
    record
)

st.divider()

render_ai_decision(
    record
)

st.divider()

submission = render_review_form(
    record
)


# ---------------------------------------------------------------------
# Save review
# ---------------------------------------------------------------------

if submission.save_only or submission.save_and_next:
    if not settings.reviewer_name.strip():
        st.error(
            "Please select a reviewer before saving."
        )
        st.stop()

    try:
        save_review(
            project_id=project_id,
            record_id=submission.record_id,
            title=safe_text(
                record.get("title", "")
            ),
            ai_inclusion=safe_text(
                record.get("inclusion", "")
            ),
            ai_primary_theme=safe_text(
                record.get("primary_theme", "")
            ),
            reviewer_name=(
                settings.reviewer_name.strip()
            ),
            classification_agreement=(
                submission.agreement_choice
            ),
            human_inclusion=(
                submission.human_inclusion
            ),
            human_countries=(
                submission.human_countries
            ),
            human_regions=(
                submission.human_regions
            ),
            human_populations=(
                submission.human_populations
            ),
            human_primary_theme=(
                submission.human_primary_theme
            ),
            human_secondary_theme=(
                submission.human_secondary_theme
            ),
            human_research_method=(
                submission.human_research_method
            ),
            reviewer_notes=(
                submission.reviewer_notes
            ),
        )
    except Exception as error:
        st.error(
            f"The review could not be saved: {error}"
        )
        st.stop()

    if (
        submission.save_and_next
        and record_index < total_records - 1
    ):
        st.session_state.record_index += 1

    st.success("Review saved.")
    st.rerun()


# ---------------------------------------------------------------------
# Download reviewed results
# ---------------------------------------------------------------------

st.divider()

render_download_reviews(
    project_id=project_id,
    download_reviews=download_reviews,
)
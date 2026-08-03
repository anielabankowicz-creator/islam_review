from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import streamlit as st

from .database import (
    assign_records,
    load_all_assignments,
    load_reviewer,
)


REVIEWER_OPTIONS = [
    "",
    "Junior researcher",
    "Kat",
    "Masooda",
    "Aniela",
]

QA_OPTIONS = [
    "All records",
    "AI–human disagreements",
    "Reviewer unsure",
    "Low AI confidence",
    "Needs human review",
]


@dataclass
class ReviewSettings:
    selected_file_name: str
    reviewer_name: str
    show_only_unreviewed: bool
    access_level: str
    review_mode: str
    qa_mode: str


def render_sidebar(available_files: list[Path]) -> ReviewSettings:
    """Render review settings and return the selected values."""

    with st.sidebar:
        st.header("Review queue")

        selected_file_name = st.selectbox(
            "Choose review dataset",
            options=[file.name for file in available_files],
        )

        reviewer_name = st.selectbox(
            "Reviewer",
            options=REVIEWER_OPTIONS,
            index=0,
        )

        st.session_state.reviewer_name = reviewer_name

        show_only_unreviewed = st.checkbox(
            "Show only unreviewed records",
            value=True,
        )

        st.divider()

    reviewer_profile = _load_reviewer_profile(
        reviewer_name
    )

    access_level = reviewer_profile.get(
        "access_level",
        "",
    )

    if reviewer_profile:
        with st.sidebar:
            st.caption("Access level")
            st.write(access_level)

    review_mode = _select_review_mode(
        reviewer_name=reviewer_name,
        access_level=access_level,
    )

    with st.sidebar.expander("Advanced filters", expanded=False):
        qa_mode = st.selectbox(
            "Focus queue",
            options=QA_OPTIONS,
            help=(
                "Use these only when checking specific quality-assurance "
                "groups. Leave as All records for normal reviewing."
            ),
        )

        st.divider()

        st.caption("Classification file")
        st.write(selected_file_name)

        project_id = Path(
            selected_file_name
        ).stem

        st.caption("Project ID")
        st.write(project_id)

    return ReviewSettings(
        selected_file_name=selected_file_name,
        reviewer_name=reviewer_name,
        show_only_unreviewed=show_only_unreviewed,
        access_level=access_level,
        review_mode=review_mode,
        qa_mode=qa_mode,
    )


def render_assignment_manager(
    project_id: str,
    review_df: pd.DataFrame,
    access_level: str,
) -> None:
    """Render assignment controls for full-access reviewers."""

    if access_level != "full":
        return

    with st.sidebar.expander(
        "Manage assignments",
        expanded=False,
    ):
        assignment_reviewer = st.selectbox(
            "Assign records to",
            options=REVIEWER_OPTIONS[1:],
            key="assignment_reviewer",
        )

        assignment_method = st.radio(
            "Assignment method",
            options=[
                "Record range",
                "Specific records",
            ],
            key="assignment_method",
        )

        selected_record_ids = _select_assignment_records(
            review_df=review_df,
            assignment_method=assignment_method,
        )

        st.caption(
            f"{len(selected_record_ids)} records selected"
        )

        if st.button(
            "Assign selected records",
            use_container_width=True,
        ):
            try:
                assign_records(
                    project_id=project_id,
                    record_ids=selected_record_ids,
                    reviewer_name=assignment_reviewer,
                )
            except Exception as error:
                st.error(
                    f"Assignments could not be saved: {error}"
                )
            else:
                st.success(
                    f"Assigned {len(selected_record_ids)} "
                    f"records to {assignment_reviewer}."
                )

    with st.sidebar.expander(
        "Current assignments",
        expanded=False,
    ):
        try:
            assignments_df = load_all_assignments(
                project_id
            )
        except Exception as error:
            st.error(
                f"Assignments could not be loaded: {error}"
            )
            assignments_df = pd.DataFrame()

        if assignments_df.empty:
            st.caption(
                "No records have been assigned yet."
            )
        else:
            assignment_summary = (
                assignments_df
                .groupby("reviewer_name")
                .size()
                .reset_index(
                    name="assigned_records"
                )
            )

            st.dataframe(
                assignment_summary,
                hide_index=True,
                use_container_width=True,
            )


def apply_record_filters(
    review_df: pd.DataFrame,
    review_mode: str,
    show_only_unreviewed: bool,
    assigned_record_ids: set[str],
    qa_mode: str,
) -> pd.DataFrame:
    """Apply access, review-status and QA filters."""

    display_df = _apply_access_filter(
        review_df=review_df,
        review_mode=review_mode,
        assigned_record_ids=assigned_record_ids,
    )

    if show_only_unreviewed:
        display_df = display_df[
            display_df["review_status"]
            .astype(str)
            .ne("Complete")
        ].copy()

    display_df = _apply_qa_filter(
        display_df=display_df,
        qa_mode=qa_mode,
    )

    return display_df


def _apply_access_filter(
    review_df: pd.DataFrame,
    review_mode: str,
    assigned_record_ids: set[str],
) -> pd.DataFrame:
    """Apply reviewer access rules."""

    if review_mode == "My assigned papers":
        return review_df[
            review_df["record_id"]
            .astype(str)
            .isin(assigned_record_ids)
        ].copy()

    if review_mode == "Shared unreviewed pool":
        return review_df[
            review_df["review_status"]
            .astype(str)
            .ne("Complete")
        ].copy()

    if review_mode == "All papers":
        return review_df.copy()

    return review_df.iloc[0:0].copy()


def _apply_qa_filter(
    display_df: pd.DataFrame,
    qa_mode: str,
) -> pd.DataFrame:
    """Apply the selected quality-assurance queue."""

    if qa_mode == "All records":
        return display_df

    if qa_mode == "AI–human disagreements":
        return display_df[
            display_df["review_status"]
            .astype(str)
            .eq("Complete")
            &
            display_df["classification_agreement"]
            .astype(str)
            .eq("Amend")
        ].copy()

    if qa_mode == "Reviewer unsure":
        return display_df[
            display_df["classification_agreement"]
            .astype(str)
            .eq("Unsure")
        ].copy()

    if qa_mode == "Low AI confidence":
        confidence = pd.to_numeric(
            display_df["overall_confidence"],
            errors="coerce",
        )

        return display_df[
            confidence.lt(70)
        ].copy()

    if qa_mode == "Needs human review":
        needs_review = (
            display_df["needs_human_review"]
            .astype(str)
            .str.strip()
            .str.lower()
        )

        return display_df[
            needs_review.isin(
                ["yes", "true", "1"]
            )
        ].copy()

    return display_df


def _load_reviewer_profile(
    reviewer_name: str,
) -> dict:
    """Load one reviewer profile."""

    if not reviewer_name:
        return {}

    try:
        return load_reviewer(
            reviewer_name
        )
    except Exception as error:
        st.error(
            "The reviewer profile could not be loaded: "
            f"{error}"
        )
        st.stop()


def _select_review_mode(
    reviewer_name: str,
    access_level: str,
) -> str:
    """Select the records available to the reviewer."""

    if not reviewer_name:
        return "No access"

    with st.sidebar:
        if access_level == "assigned_only":
            st.write(
                "Mode: My assigned papers"
            )
            return "My assigned papers"

        if access_level == "assigned_and_pool":
            return st.radio(
                "Review mode",
                options=[
                    "My assigned papers",
                    "Shared unreviewed pool",
                ],
            )

        if access_level == "full":
            return st.radio(
                "Review mode",
                options=[
                    "All papers",
                    "My assigned papers",
                    "Shared unreviewed pool",
                ],
            )

    return "No access"


def _select_assignment_records(
    review_df: pd.DataFrame,
    assignment_method: str,
) -> list[str]:
    """Select records for assignment."""

    if review_df.empty:
        st.caption(
            "No records are available for assignment."
        )
        return []

    if assignment_method == "Record range":
        total_source_records = len(
            review_df
        )

        start_record = st.number_input(
            "Start record",
            min_value=1,
            max_value=total_source_records,
            value=1,
            step=1,
        )

        end_record = st.number_input(
            "End record",
            min_value=1,
            max_value=total_source_records,
            value=min(
                100,
                total_source_records,
            ),
            step=1,
        )

        if start_record <= end_record:
            return (
                review_df.iloc[
                    start_record - 1:end_record
                ]["record_id"]
                .astype(str)
                .tolist()
            )

        st.warning(
            "The start record must come before "
            "the end record."
        )
        return []

    return st.multiselect(
        "Select record IDs",
        options=(
            review_df["record_id"]
            .astype(str)
            .tolist()
        ),
    )

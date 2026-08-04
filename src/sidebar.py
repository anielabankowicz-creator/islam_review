from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import streamlit as st

from .database import (
    assign_records,
    load_all_assignments,
    load_reviewer,
    remove_assignments,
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

    _render_assignment_editor(
        project_id=project_id,
        review_df=review_df,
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
        if access_level in {
            "assigned_only",
            "assigned_and_pool",
        }:
            st.caption(
                "Reviews are not locked into stages. Use assigned papers "
                "or the shared pool as needed."
            )
            return st.radio(
                "Review mode",
                options=[
                    "My assigned papers",
                    "Shared unreviewed pool",
                ],
                index=0,
            )

        if access_level == "full":
            st.caption(
                "Reviews are not locked into stages. You can review all "
                "papers, your assignments, or the shared pool."
            )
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


def _render_assignment_editor(
    project_id: str,
    review_df: pd.DataFrame,
) -> None:
    """Render controls for removing or moving assignments."""

    with st.sidebar.expander(
        "Edit assignments",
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
            return

        if assignments_df.empty:
            st.caption(
                "No assignments are available to edit."
            )
            return

        assignment_reviewers = (
            assignments_df["reviewer_name"]
            .astype(str)
            .sort_values()
            .unique()
            .tolist()
        )

        source_reviewer = st.selectbox(
            "Edit assignments for",
            options=assignment_reviewers,
            key="edit_assignment_reviewer",
        )

        reviewer_assignments = assignments_df[
            assignments_df["reviewer_name"]
            .astype(str)
            .eq(source_reviewer)
        ].copy()

        assigned_record_ids = _sort_record_ids_by_source_order(
            review_df=review_df,
            record_ids=(
                reviewer_assignments["record_id"]
                .astype(str)
                .tolist()
            ),
        )

        selection_method = st.radio(
            "Which assignments?",
            options=[
                "All assigned records",
                "Record range",
                "Specific records",
            ],
            key="edit_assignment_selection_method",
        )

        selected_record_ids = _select_assigned_records_for_edit(
            review_df=review_df,
            assigned_record_ids=assigned_record_ids,
            selection_method=selection_method,
        )

        edit_action = st.radio(
            "Action",
            options=[
                "Remove assignment",
                "Move to another reviewer",
            ],
            key="edit_assignment_action",
        )

        target_reviewer = ""

        if edit_action == "Move to another reviewer":
            target_options = [
                reviewer
                for reviewer in REVIEWER_OPTIONS[1:]
                if reviewer != source_reviewer
            ]

            target_reviewer = st.selectbox(
                "Move selected records to",
                options=target_options,
                key="edit_assignment_target",
            )

        st.caption(
            f"{len(selected_record_ids)} assigned records selected"
        )

        if st.button(
            "Apply assignment change",
            use_container_width=True,
            disabled=not selected_record_ids,
        ):
            try:
                remove_assignments(
                    project_id=project_id,
                    record_ids=selected_record_ids,
                    reviewer_name=source_reviewer,
                )

                if edit_action == "Move to another reviewer":
                    assign_records(
                        project_id=project_id,
                        record_ids=selected_record_ids,
                        reviewer_name=target_reviewer,
                    )
            except Exception as error:
                st.error(
                    f"Assignment change could not be saved: {error}"
                )
            else:
                if edit_action == "Move to another reviewer":
                    st.success(
                        f"Moved {len(selected_record_ids)} records "
                        f"from {source_reviewer} to {target_reviewer}."
                    )
                else:
                    st.success(
                        f"Removed {len(selected_record_ids)} assignments "
                        f"from {source_reviewer}."
                    )

                st.rerun()


def _build_assignment_record_labels(
    review_df: pd.DataFrame,
    record_ids: list[str],
) -> dict[str, str]:
    """Build readable labels for assignment record choices."""

    if review_df.empty:
        return {
            record_id: record_id
            for record_id in record_ids
        }

    title_by_record_id = (
        review_df
        .assign(
            record_id_text=(
                review_df["record_id"]
                .astype(str)
            )
        )
        .set_index("record_id_text")["title"]
        .astype(str)
        .to_dict()
        if "title" in review_df.columns
        else {}
    )

    labels: dict[str, str] = {}

    for record_id in record_ids:
        title = title_by_record_id.get(
            record_id,
            "",
        ).strip()

        if title:
            title_preview = (
                title[:70] + "..."
                if len(title) > 70
                else title
            )
            label = f"{record_id} - {title_preview}"
        else:
            label = record_id

        labels[label] = record_id

    return labels


def _select_assigned_records_for_edit(
    review_df: pd.DataFrame,
    assigned_record_ids: list[str],
    selection_method: str,
) -> list[str]:
    """Select assigned records for a bulk assignment edit."""

    if not assigned_record_ids:
        st.caption(
            "This reviewer has no assigned records."
        )
        return []

    if selection_method == "All assigned records":
        return assigned_record_ids

    if selection_method == "Record range":
        assigned_positions = _assigned_record_positions(
            review_df=review_df,
            assigned_record_ids=assigned_record_ids,
        )

        if assigned_positions.empty:
            return []

        min_position = int(
            assigned_positions["position"].min()
        )
        max_position = int(
            assigned_positions["position"].max()
        )

        start_record = st.number_input(
            "Start record number",
            min_value=min_position,
            max_value=max_position,
            value=min_position,
            step=1,
            key="edit_assignment_start_record",
        )

        end_record = st.number_input(
            "End record number",
            min_value=min_position,
            max_value=max_position,
            value=max_position,
            step=1,
            key="edit_assignment_end_record",
        )

        if start_record > end_record:
            st.warning(
                "The start record must come before the end record."
            )
            return []

        selected_positions = assigned_positions[
            assigned_positions["position"]
            .between(
                start_record,
                end_record,
            )
        ]

        return (
            selected_positions["record_id"]
            .astype(str)
            .tolist()
        )

    record_labels = _build_assignment_record_labels(
        review_df=review_df,
        record_ids=assigned_record_ids,
    )

    selected_labels = st.multiselect(
        "Select assigned records",
        options=list(record_labels.keys()),
        key="edit_assignment_records",
    )

    return [
        record_labels[label]
        for label in selected_labels
    ]


def _assigned_record_positions(
    review_df: pd.DataFrame,
    assigned_record_ids: list[str],
) -> pd.DataFrame:
    """Return assigned record IDs with their source-file row positions."""

    if review_df.empty or "record_id" not in review_df.columns:
        return pd.DataFrame(
            {
                "record_id": assigned_record_ids,
                "position": range(
                    1,
                    len(assigned_record_ids) + 1,
                ),
            }
        )

    assigned_ids = {
        str(record_id)
        for record_id in assigned_record_ids
    }

    positions_df = (
        review_df
        .assign(
            record_id_text=(
                review_df["record_id"]
                .astype(str)
            ),
            position=range(
                1,
                len(review_df) + 1,
            ),
        )
        .loc[
            lambda df: (
                df["record_id_text"]
                .isin(assigned_ids)
            ),
            [
                "record_id_text",
                "position",
            ],
        ]
        .rename(
            columns={
                "record_id_text": "record_id",
            }
        )
        .sort_values("position")
    )

    missing_ids = [
        record_id
        for record_id in assigned_record_ids
        if record_id not in set(
            positions_df["record_id"].astype(str)
        )
    ]

    if missing_ids:
        fallback_df = pd.DataFrame(
            {
                "record_id": missing_ids,
                "position": range(
                    len(review_df) + 1,
                    len(review_df) + len(missing_ids) + 1,
                ),
            }
        )
        positions_df = pd.concat(
            [
                positions_df,
                fallback_df,
            ],
            ignore_index=True,
        )

    return positions_df


def _sort_record_ids_by_source_order(
    review_df: pd.DataFrame,
    record_ids: list[str],
) -> list[str]:
    """Sort record IDs by their row order in the source data."""

    positions_df = _assigned_record_positions(
        review_df=review_df,
        assigned_record_ids=record_ids,
    )

    if positions_df.empty:
        return record_ids

    return (
        positions_df
        .sort_values("position")["record_id"]
        .astype(str)
        .tolist()
    )

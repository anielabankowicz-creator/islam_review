from collections.abc import Callable

import pandas as pd
import streamlit as st


ADMIN_REVIEWERS = {
    "Masooda",
    "Aniela",
}


def render_progress_dashboard(
    completed_count: int,
    overall_total: int,
) -> None:
    """Render top-level progress metrics."""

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
            max(overall_total - completed_count, 0),
        )


def render_admin_dashboard(
    reviewer_name: str,
    source_df: pd.DataFrame,
    all_reviews_df: pd.DataFrame,
) -> None:
    """Render project-level statistics for administrators."""

    if reviewer_name not in ADMIN_REVIEWERS:
        return

    with st.expander(
        "Project dashboard",
        expanded=False,
    ):
        st.markdown("### Overall review progress")

        total_records = len(source_df)

        if all_reviews_df.empty:
            reviewed_records = 0
            total_review_rows = 0
            agreement_rate = 0.0
            amendments = 0
            unsure = 0
            adjudication_count = 0
        else:
            completed_reviews = all_reviews_df[
                all_reviews_df["review_status"]
                .astype(str)
                .eq("Complete")
            ].copy()

            reviewed_records = (
                completed_reviews["record_id"]
                .astype(str)
                .nunique()
            )

            total_review_rows = len(completed_reviews)

            agreement_values = (
                completed_reviews[
                    "classification_agreement"
                ]
                .astype(str)
                .str.strip()
            )

            agreements = int(
                agreement_values
                .eq("Agree completely")
                .sum()
            )

            agreement_rate = (
                agreements / total_review_rows
                if total_review_rows
                else 0.0
            )

            amendments = int(
                agreement_values.eq("Amend").sum()
            )

            unsure = int(
                agreement_values.eq("Unsure").sum()
            )

            adjudication_record_ids = _find_adjudication_records(
                completed_reviews
            )

            adjudication_count = len(
                adjudication_record_ids
            )

        completion_rate = (
            reviewed_records / total_records
            if total_records
            else 0.0
        )

        row_1 = st.columns(4)

        row_1[0].metric(
            "Records reviewed",
            f"{reviewed_records} / {total_records}",
        )

        row_1[1].metric(
            "Completion",
            f"{completion_rate * 100:.1f}%",
        )

        row_1[2].metric(
            "AI agreement",
            f"{agreement_rate * 100:.1f}%",
        )

        row_1[3].metric(
            "Needs adjudication",
            adjudication_count,
        )

        row_2 = st.columns(4)

        row_2[0].metric(
            "Review submissions",
            total_review_rows,
        )

        row_2[1].metric(
            "Amendments",
            amendments,
        )

        row_2[2].metric(
            "Unsure decisions",
            unsure,
        )

        row_2[3].metric(
            "Remaining records",
            max(total_records - reviewed_records, 0),
        )

        st.markdown("### Progress by reviewer")

        if all_reviews_df.empty:
            st.caption(
                "No completed reviews are available yet."
            )
        else:
            reviewer_summary = _build_reviewer_summary(
                all_reviews_df
            )

            st.dataframe(
                reviewer_summary,
                hide_index=True,
                use_container_width=True,
            )

        st.markdown("### AI quality indicators")

        quality_summary = _build_quality_summary(
            source_df
        )

        st.dataframe(
            quality_summary,
            hide_index=True,
            use_container_width=True,
        )


def _build_reviewer_summary(
    all_reviews_df: pd.DataFrame,
) -> pd.DataFrame:
    """Summarise progress and decisions by reviewer."""

    completed = all_reviews_df[
        all_reviews_df["review_status"]
        .astype(str)
        .eq("Complete")
    ].copy()

    if completed.empty:
        return pd.DataFrame(
            columns=[
                "Reviewer",
                "Reviews completed",
                "Agree completely",
                "Amend",
                "Unsure",
            ]
        )

    agreement = (
        completed["classification_agreement"]
        .astype(str)
        .str.strip()
    )

    completed = completed.assign(
        agree=agreement.eq("Agree completely"),
        amend=agreement.eq("Amend"),
        unsure=agreement.eq("Unsure"),
    )

    summary = (
        completed
        .groupby(
            "reviewer_name",
            dropna=False,
        )
        .agg(
            reviews_completed=("record_id", "count"),
            agree=("agree", "sum"),
            amend=("amend", "sum"),
            unsure=("unsure", "sum"),
        )
        .reset_index()
        .rename(
            columns={
                "reviewer_name": "Reviewer",
                "reviews_completed": "Reviews completed",
                "agree": "Agree completely",
                "amend": "Amend",
                "unsure": "Unsure",
            }
        )
    )

    return summary


def _build_quality_summary(
    source_df: pd.DataFrame,
) -> pd.DataFrame:
    """Summarise AI confidence and review flags."""

    confidence = pd.to_numeric(
        source_df.get(
            "overall_confidence",
            pd.Series(
                index=source_df.index,
                dtype=float,
            ),
        ),
        errors="coerce",
    )

    needs_review = (
        source_df.get(
            "needs_human_review",
            pd.Series(
                index=source_df.index,
                dtype=str,
            ),
        )
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(
            {
                "yes",
                "true",
                "1",
            }
        )
    )

    inclusion = (
        source_df.get(
            "inclusion",
            pd.Series(
                index=source_df.index,
                dtype=str,
            ),
        )
        .astype(str)
        .str.strip()
    )

    return pd.DataFrame(
        {
            "Indicator": [
                "AI confidence below 70",
                "Flagged for human review",
                "AI inclusion uncertain",
                "Classification errors",
            ],
            "Records": [
                int(confidence.lt(70).sum()),
                int(needs_review.sum()),
                int(inclusion.eq("Uncertain").sum()),
                int(
                    source_df.get(
                        "error",
                        pd.Series(
                            index=source_df.index,
                            dtype=str,
                        ),
                    )
                    .astype(str)
                    .str.strip()
                    .ne("")
                    .sum()
                ),
            ],
        }
    )


def _find_adjudication_records(
    completed_reviews: pd.DataFrame,
) -> set[str]:
    """
    Identify records requiring senior review.

    Records are flagged when:
    - a reviewer selected Amend;
    - a reviewer selected Unsure; or
    - multiple reviewers recorded conflicting inclusion decisions.
    """

    agreement = (
        completed_reviews[
            "classification_agreement"
        ]
        .astype(str)
        .str.strip()
    )

    flagged_ids = set(
        completed_reviews.loc[
            agreement.isin(
                {
                    "Amend",
                    "Unsure",
                }
            ),
            "record_id",
        ]
        .astype(str)
        .tolist()
    )

    if "human_inclusion" in completed_reviews.columns:
        inclusion_counts = (
            completed_reviews
            .assign(
                human_inclusion_clean=(
                    completed_reviews[
                        "human_inclusion"
                    ]
                    .astype(str)
                    .str.strip()
                )
            )
            .loc[
                lambda df: (
                    df["human_inclusion_clean"]
                    .ne("")
                )
            ]
            .groupby("record_id")[
                "human_inclusion_clean"
            ]
            .nunique()
        )

        conflicting_ids = (
            inclusion_counts[
                inclusion_counts.gt(1)
            ]
            .index
            .astype(str)
            .tolist()
        )

        flagged_ids.update(
            conflicting_ids
        )

    return flagged_ids


def render_navigation(
    record_index: int,
    total_records: int,
) -> None:
    """Render previous/next navigation controls."""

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
        st.metric(
            "Current queue",
            f"{record_index + 1} of {total_records}",
        )

        selected_record = st.number_input(
            "Jump to record in this queue",
            min_value=1,
            max_value=total_records,
            value=record_index + 1,
            step=1,
        )

        if selected_record - 1 != record_index:
            st.session_state.record_index = (
                selected_record - 1
            )
            st.rerun()

    with next_column:
        if st.button(
            "Next →",
            disabled=(
                record_index == total_records - 1
            ),
            use_container_width=True,
        ):
            st.session_state.record_index += 1
            st.rerun()


def render_download_reviews(
    project_id: str,
    download_reviews: Callable[[str], bytes],
) -> None:
    """Render the saved-review download area."""

    try:
        review_download = download_reviews(
            project_id
        )
    except Exception as error:
        review_download = b""

        st.warning(
            "The review export could not be prepared: "
            f"{error}"
        )

    if review_download:
        st.download_button(
            label="Download saved reviews",
            data=review_download,
            file_name=f"{project_id}_reviews.csv",
            mime="text/csv",
            use_container_width=True,
            key=f"download_reviews_{project_id}",
        )
    else:
        st.caption(
            "No reviews have been saved for this "
            "dataset yet."
        )

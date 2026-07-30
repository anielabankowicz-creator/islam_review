from collections.abc import Callable

import streamlit as st


def render_progress_dashboard(
    completed_count: int,
    overall_total: int,
) -> None:
    """Render top-level progress metrics."""
    progress_value = completed_count / overall_total if overall_total else 0

    st.progress(progress_value)

    progress_left, progress_middle, progress_right = st.columns(3)

    with progress_left:
        st.metric("Reviewed", f"{completed_count} / {overall_total}")

    with progress_middle:
        st.metric("Completion", f"{progress_value * 100:.1f}%")

    with progress_right:
        st.metric("Remaining", overall_total - completed_count)


def render_navigation(record_index: int, total_records: int) -> None:
    """Render previous/next navigation controls."""
    previous_column, position_column, next_column = st.columns([1, 2, 1])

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


def render_download_reviews(
    project_id: str,
    download_reviews: Callable[[str], bytes],
) -> None:
    """Render the saved-review download area."""
    try:
        review_download = download_reviews(project_id)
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
        )
    else:
        st.caption("No reviews have been saved for this dataset yet.")

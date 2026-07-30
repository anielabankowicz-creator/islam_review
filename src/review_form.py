from dataclasses import dataclass

import pandas as pd
import streamlit as st

from .helpers import (
    display_metric_card,
    first_option,
    get_default_value,
    safe_text,
)

@dataclass
class ReviewSubmission:
    record_id: str
    agreement_choice: str
    human_inclusion: str
    human_countries: str
    human_regions: str
    human_populations: str
    human_primary_theme: str
    human_secondary_theme: str
    human_research_method: str
    reviewer_notes: str
    save_only: bool
    save_and_next: bool


def render_source_record(record: pd.Series) -> None:
    """Render the source title and abstract."""
    st.markdown("## Title")

    title = safe_text(record.get("title", ""))
    st.markdown(f"### {title}" if title else "_No title available_")

    st.markdown("## Abstract")

    abstract = safe_text(record.get("abstract", ""))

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


def render_ai_decision(record: pd.Series) -> None:
    """Display the AI classification for one record."""

    st.markdown("## AI decision")

    card_1, card_2, card_3, card_4 = st.columns(4)

    with card_1:
        st.metric(
            "Inclusion",
            safe_text(record.get("inclusion", "")) or "Not specified",
        )

    with card_2:
        st.metric(
            "Primary theme",
            safe_text(record.get("primary_theme", "")) or "Not specified",
        )

    with card_3:
        st.metric(
            "Method",
            safe_text(record.get("research_method", "")) or "Not specified",
        )

    with card_4:
        st.metric(
            "Confidence",
            safe_text(record.get("overall_confidence", "")) or "Not specified",
        )

    left_column, right_column = st.columns(2)

    with left_column:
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

    with right_column:
        st.markdown("**Populations**")
        st.write(
            safe_text(record.get("populations", ""))
            or "Not specified"
        )

        st.markdown("**Secondary theme**")
        st.write(
            safe_text(record.get("secondary_theme", ""))
            or "Not specified"
        )

    needs_review = safe_text(
        record.get("needs_human_review", "")
    ).lower()

    if needs_review in {"yes", "true", "1"}:
        st.warning(
            "The AI flagged this record for human review."
        )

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


def render_review_form(record: pd.Series) -> ReviewSubmission:
    """Render the human review form and return its current submission state."""
    st.markdown("## Human decision")

    record_id = safe_text(record.get("record_id", ""))
    agreement_choice = _render_agreement_choice(record, record_id)
    show_corrections = agreement_choice in ["Amend", "Unsure"]

    with st.form(key=f"review_form_{record_id}"):
        if show_corrections:
            values = _render_correction_fields(record)
        else:
            values = _agreement_values(record)
            st.success(
                "The human decision will be recorded as agreement "
                "with all AI classifications."
            )

        reviewer_notes = st.text_area(
            "Reviewer notes",
            value=safe_text(record.get("reviewer_notes", "")),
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

    return ReviewSubmission(
        record_id=record_id,
        agreement_choice=agreement_choice,
        reviewer_notes=reviewer_notes,
        save_only=save_only,
        save_and_next=save_and_next,
        **values,
    )


def _render_agreement_choice(record: pd.Series, record_id: str) -> str:
    current_agreement = safe_text(
        record.get("classification_agreement", "")
    )
    agreement_options = [
        "Agree completely",
        "Amend",
        "Unsure",
    ]

    if current_agreement not in agreement_options:
        current_agreement = "Agree completely"

    return st.radio(
        "How do you assess the AI classification?",
        options=agreement_options,
        index=agreement_options.index(current_agreement),
        horizontal=True,
        key=f"agreement_{record_id}",
    )


def _render_correction_fields(record: pd.Series) -> dict[str, str]:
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
        inclusion_options.insert(0, default_inclusion)

    human_inclusion = st.selectbox(
        "Human inclusion decision",
        options=inclusion_options,
        index=inclusion_options.index(default_inclusion),
    )

    correction_left, correction_right = st.columns(2)

    with correction_left:
        human_countries = st.text_input(
            "Countries",
            value=get_default_value(record, "human_countries", "countries"),
        )

        human_regions = st.text_input(
            "Regions",
            value=get_default_value(record, "human_regions", "regions"),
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

        human_secondary_theme = st.text_input(
            "Secondary theme",
            value=get_default_value(
                record,
                "human_secondary_theme",
                "secondary_theme",
            ),
        )

        human_research_method = st.text_input(
            "Method",
            value=get_default_value(
                record,
                "human_research_method",
                "method",
            ),
        )

    return {
        "human_inclusion": human_inclusion,
        "human_countries": human_countries,
        "human_regions": human_regions,
        "human_populations": human_populations,
        "human_primary_theme": human_primary_theme,
        "human_secondary_theme": human_secondary_theme,
        "human_research_method": human_research_method,
    }


def _agreement_values(record: pd.Series) -> dict[str, str]:
    return {
        "human_inclusion": safe_text(record.get("inclusion", "")),
        "human_countries": safe_text(record.get("countries", "")),
        "human_regions": safe_text(record.get("regions", "")),
        "human_populations": safe_text(record.get("populations", "")),
        "human_primary_theme": safe_text(record.get("primary_theme", "")),
        "human_secondary_theme": safe_text(record.get("secondary_theme", "")),
        "human_research_method": safe_text(record.get("research_method", "")),
    }

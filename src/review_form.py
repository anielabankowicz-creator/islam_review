from dataclasses import dataclass
from html import escape
from typing import get_args

import pandas as pd
import streamlit as st

from .helpers import (
    first_option,
    get_default_value,
    safe_text,
    split_options,
)
from .schema import (
    InclusionValue,
    MethodValue,
    PopulationValue,
    RegionValue,
    SecondaryThemeValue,
    ThemeValue,
)


INCLUSION_OPTIONS = list(get_args(InclusionValue))
REGION_OPTIONS = list(get_args(RegionValue))
THEME_OPTIONS = list(get_args(ThemeValue))
SECONDARY_THEME_OPTIONS = list(get_args(SecondaryThemeValue))
METHOD_OPTIONS = list(get_args(MethodValue))
POPULATION_OPTIONS = list(get_args(PopulationValue))
COUNTRY_OPTIONS = [
    "Not specified",
    "Albania",
    "Austria",
    "Belgium",
    "Bosnia and Herzegovina",
    "Bulgaria",
    "Croatia",
    "Cyprus",
    "Czechia",
    "Denmark",
    "England",
    "Estonia",
    "Finland",
    "France",
    "Germany",
    "Greece",
    "Hungary",
    "Ireland",
    "Italy",
    "Kosovo",
    "Netherlands",
    "Norway",
    "Poland",
    "Portugal",
    "Russia",
    "Serbia",
    "Spain",
    "Sweden",
    "Switzerland",
    "Türkiye",
    "Turkey",
    "Ukraine",
    "United Kingdom",
    "Other",
]
VALUE_SEPARATOR = " | "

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


def render_workflow_guide() -> None:
    """Render practical instructions for reviewers."""
    with st.expander("Reviewer instructions", expanded=False):
        st.info(
            "For V1, your job is to check whether the AI classification is "
            "good enough to keep, correct, or send for senior review. The "
            "workflow is flexible: Kat or Aniela can review records directly "
            "without waiting for a junior review first."
        )

        agree_column, amend_column, unsure_column = st.columns(3)

        with agree_column:
            st.markdown("**Agree completely**")
            st.caption(
                "Use this when the inclusion decision, themes, method, "
                "countries, regions and populations all look right."
            )

        with amend_column:
            st.markdown("**Amend**")
            st.caption(
                "Use this when the record is reviewable but one or more AI "
                "fields need correction."
            )

        with unsure_column:
            st.markdown("**Unsure**")
            st.caption(
                "Use this when the abstract is unclear, the AI evidence is "
                "weak, or a senior reviewer should decide."
            )

        st.markdown("**Workflow**")
        st.markdown(
            """
            1. Read the source record.
            2. Compare the AI decision with the evidence and rationale.
            3. Check the themes, method, geography and population fields.
            4. Pick Agree, Amend, or Unsure.
            5. Add a note for every Amend or Unsure decision.
            6. Save and continue.
            """
        )

        st.warning(
            "If the AI says it flagged the record for human review, slow down "
            "and check it carefully. The flag does not mean exclude it."
        )


def render_source_record(record: pd.Series) -> None:
    """Render the source title and abstract."""
    st.markdown("## Source record")

    title = safe_text(record.get("title", ""))
    st.markdown(f"### {title}" if title else "_No title available_")

    abstract = safe_text(record.get("abstract", ""))

    if abstract:
        _render_text_panel("Abstract", abstract, height=180)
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
            _record_value(
                record,
                "research_method",
                "method",
            ) or "Not specified",
        )

    with card_4:
        st.metric(
            "Confidence",
            safe_text(record.get("overall_confidence", "")) or "Not specified",
        )

    st.markdown("### Classification details")

    left_column, right_column, theme_column = st.columns(3)

    with left_column:
        _render_value_list("Countries", record.get("countries", ""))
        _render_value_list("Regions", record.get("regions", ""))

    with right_column:
        _render_value_list("Populations", record.get("populations", ""))
        _render_value_list(
            "Secondary theme",
            _record_value(
                record,
                "secondary_theme",
                "secondary_themes",
            ),
        )

    with theme_column:
        _render_theme_flag(
            "Intergenerational change",
            record.get("intergenerational_change", ""),
            record.get("intergenerational_confidence", ""),
        )
        _render_theme_flag(
            "Institutional adaptation",
            record.get("institutional_adaptation", ""),
            record.get("institutional_adaptation_confidence", ""),
        )

    needs_review = safe_text(
        record.get("needs_human_review", "")
    ).lower()

    if needs_review in {"yes", "true", "1"}:
        st.warning(
            "The AI flagged this record for human review."
        )
        st.caption(
            "Use this as a prompt to check the rationale carefully, then "
            "record Agree, Amend, or Unsure as normal."
        )

    evidence = (
        safe_text(record.get("evidence", ""))
        or "No supporting evidence was supplied."
    )

    rationale = (
        safe_text(record.get("rationale", ""))
        or "No rationale was supplied."
    )

    evidence_column, rationale_column = st.columns(2)

    with evidence_column:
        _render_text_panel("Evidence", evidence, height=180)

    with rationale_column:
        _render_text_panel("Rationale", rationale, height=180)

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

    if agreement_choice == "Unsure":
        st.warning(
            "Needs senior review. Add a short note explaining what is unclear."
        )

    with st.form(key=f"review_form_{record_id}"):
        if show_corrections:
            values = _render_correction_fields(
                record,
                record_id,
            )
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


def _render_correction_fields(
    record: pd.Series,
    record_id: str,
) -> dict[str, str]:
    st.markdown("### Corrected classification")

    default_inclusion = first_option(
        get_default_value(
            record,
            "human_inclusion",
            "inclusion",
        )
    )

    human_inclusion = _select_one(
        "Human inclusion decision",
        INCLUSION_OPTIONS,
        default_inclusion,
        key=f"human_inclusion_{record_id}",
    )

    st.markdown("#### Geography and populations")

    geo_left, geo_right = st.columns(2)

    with geo_left:
        selected_countries = _select_many(
            "Countries",
            COUNTRY_OPTIONS,
            get_default_value(record, "human_countries", "countries"),
            key=f"human_countries_{record_id}",
        )

        custom_countries = st.text_input(
            "Additional country/countries",
            value="",
            placeholder="Only use if not listed above",
            key=f"human_countries_custom_{record_id}",
        )

        human_countries = _join_values(
            [
                value
                for value in selected_countries
                if value not in {"Other"}
            ]
            + _split_custom_values(custom_countries)
        )

    with geo_right:
        human_regions = _join_values(
            _select_many(
                "Regions",
                REGION_OPTIONS,
                get_default_value(record, "human_regions", "regions"),
                key=f"human_regions_{record_id}",
            )
        )

        human_populations = _join_values(
            _select_many(
                "Populations",
                POPULATION_OPTIONS,
                get_default_value(
                    record,
                    "human_populations",
                    "populations",
                ),
                key=f"human_populations_{record_id}",
            )
        )

    st.markdown("#### Classification")

    theme_left, theme_right = st.columns(2)

    with theme_left:
        human_primary_theme = _select_one(
            "Primary theme",
            THEME_OPTIONS,
            value=get_default_value(
                record,
                "human_primary_theme",
                "primary_theme",
            ),
            key=f"human_primary_theme_{record_id}",
        )

        human_secondary_theme = _select_one(
            "Secondary theme",
            SECONDARY_THEME_OPTIONS,
            value=get_default_value(
                record,
                "human_secondary_theme",
                "secondary_theme",
                "secondary_themes",
            ),
            key=f"human_secondary_theme_{record_id}",
        )

    with theme_right:
        human_research_method = _select_one(
            "Method",
            METHOD_OPTIONS,
            value=get_default_value(
                record,
                "human_research_method",
                "research_method",
                "method",
            ),
            key=f"human_research_method_{record_id}",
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
        "human_secondary_theme": _record_value(
            record,
            "secondary_theme",
            "secondary_themes",
        ),
        "human_research_method": _record_value(
            record,
            "research_method",
            "method",
        ),
    }


def _record_value(
    record: pd.Series,
    *fields: str,
) -> str:
    for field in fields:
        value = safe_text(record.get(field, ""))

        if value:
            return value

    return ""


def _select_one(
    label: str,
    options: list[str],
    value: str,
    key: str,
) -> str:
    default_value = first_option(value)
    choices = _options_with_existing_value(
        options,
        [default_value],
    )

    if not default_value:
        default_value = choices[0]

    return st.selectbox(
        label,
        options=choices,
        index=choices.index(default_value),
        key=key,
    )


def _select_many(
    label: str,
    options: list[str],
    value: str,
    key: str,
) -> list[str]:
    defaults = split_options(value)
    choices = _options_with_existing_value(
        options,
        defaults,
    )

    return st.multiselect(
        label,
        options=choices,
        default=[
            default
            for default in defaults
            if default in choices
        ],
        key=key,
    )


def _options_with_existing_value(
    options: list[str],
    values: list[str],
) -> list[str]:
    choices = list(options)

    for value in values:
        if value and value not in choices:
            choices.insert(0, value)

    return choices


def _split_custom_values(value: str) -> list[str]:
    text = safe_text(value)

    if not text:
        return []

    normalized = text.replace(",", "|")

    return split_options(normalized)


def _join_values(values: list[str]) -> str:
    cleaned_values = []

    for value in values:
        cleaned_value = safe_text(value)

        if cleaned_value and cleaned_value not in cleaned_values:
            cleaned_values.append(cleaned_value)

    return VALUE_SEPARATOR.join(cleaned_values)


def _render_value_list(label: str, value: object) -> None:
    display_value = safe_text(value) or "Not specified"
    st.markdown(f"**{label}**")
    st.markdown(
        f"""
        <div style="
            min-height: 54px;
            padding: 10px 12px;
            border: 1px solid rgba(120, 120, 120, 0.28);
            border-radius: 8px;
            line-height: 1.45;
            overflow-wrap: anywhere;
            background: rgba(120, 120, 120, 0.05);
        ">{escape(display_value)}</div>
        """,
        unsafe_allow_html=True,
    )


def _render_theme_flag(
    label: str,
    value: object,
    confidence: object,
) -> None:
    display_value = safe_text(value) or "Not specified"
    confidence_text = safe_text(confidence)
    suffix = f" ({confidence_text}%)" if confidence_text else ""

    _render_value_list(label, f"{display_value}{suffix}")


def _render_text_panel(
    label: str,
    text: str,
    height: int,
) -> None:
    st.markdown(f"**{label}**")
    st.markdown(
        f"""
        <div style="
            min-height: {height}px;
            max-height: {max(height + 140, height)}px;
            overflow-y: auto;
            padding: 14px 16px;
            border: 1px solid rgba(40, 40, 40, 0.22);
            border-radius: 8px;
            color: #111111;
            background: #ffffff;
            font-size: 1rem;
            line-height: 1.55;
            white-space: pre-wrap;
            overflow-wrap: anywhere;
        ">{escape(text)}</div>
        """,
        unsafe_allow_html=True,
    )

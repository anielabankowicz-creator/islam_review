from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st
from supabase import Client, create_client


@st.cache_resource
def get_supabase_client() -> Client:
    """Create and cache the Supabase client."""

    try:
        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_SERVICE_KEY"]
    except KeyError as error:
        raise RuntimeError(
            f"Missing Streamlit secret: {error}"
        ) from error

    return create_client(
        supabase_url,
        supabase_key,
    )


def load_saved_reviews(
    project_id: str,
    reviewer_name: str | None = None,
) -> pd.DataFrame:
    """Load saved reviews for one project, optionally for one reviewer."""

    supabase = get_supabase_client()

    rows: list[dict[str, Any]] = []
    page_size = 1000
    start = 0

    while True:
        query = (
            supabase
            .table("reviews")
            .select("*")
            .eq("project_id", project_id)
        )

        if reviewer_name:
            query = query.eq(
                "reviewer_name",
                reviewer_name,
            )

        response = (
            query
            .range(
                start,
                start + page_size - 1,
            )
            .execute()
        )

        page = response.data or []
        rows.extend(page)

        if len(page) < page_size:
            break

        start += page_size

    if not rows:
        return pd.DataFrame()

    return pd.DataFrame(rows).fillna("")


def save_review(
    project_id: str,
    record_id: str,
    title: str,
    ai_inclusion: str,
    ai_primary_theme: str,
    reviewer_name: str,
    classification_agreement: str,
    human_inclusion: str,
    human_countries: str,
    human_regions: str,
    human_populations: str,
    human_primary_theme: str,
    human_secondary_theme: str,
    human_research_method: str,
    reviewer_notes: str,
) -> None:
    """Insert or update one review in Supabase."""

    supabase = get_supabase_client()

    timestamp = pd.Timestamp.now(
        tz="UTC"
    ).isoformat()

    review_record = {
        "project_id": project_id,
        "record_id": record_id,
        "title": title,
        "ai_inclusion": ai_inclusion,
        "ai_primary_theme": ai_primary_theme,
        "reviewer_name": reviewer_name,
        "classification_agreement": classification_agreement,
        "human_inclusion": human_inclusion,
        "human_countries": human_countries,
        "human_regions": human_regions,
        "human_populations": human_populations,
        "human_primary_theme": human_primary_theme,
        "human_secondary_theme": human_secondary_theme,
        "human_research_method": human_research_method,
        "reviewer_notes": reviewer_notes,
        "review_status": "Complete",
        "reviewed_at": timestamp,
        "updated_at": timestamp,
    }

    (
        supabase
        .table("reviews")
        .upsert(
            review_record,
            on_conflict=(
                "project_id,"
                "record_id,"
                "reviewer_name"
            ),
        )
        .execute()
    )


def download_reviews(
    project_id: str,
) -> bytes:
    """Return all reviews for one project as CSV bytes."""

    reviews_df = load_saved_reviews(
        project_id
    )

    if reviews_df.empty:
        return b""

    return reviews_df.to_csv(
        index=False,
    ).encode("utf-8-sig")

def load_reviewer(
    reviewer_name: str,
) -> dict:
    """Load one reviewer and their access level."""

    supabase = get_supabase_client()

    response = (
        supabase
        .table("reviewers")
        .select("*")
        .eq("reviewer_name", reviewer_name)
        .limit(1)
        .execute()
    )

    rows = response.data or []

    if not rows:
        return {}

    return rows[0]


def load_assignments(
    project_id: str,
    reviewer_name: str,
) -> set[str]:
    """Return record IDs assigned to one reviewer."""

    supabase = get_supabase_client()

    response = (
        supabase
        .table("assignments")
        .select("record_id")
        .eq("project_id", project_id)
        .eq("reviewer_name", reviewer_name)
        .execute()
    )

    return {
        str(row["record_id"])
        for row in (response.data or [])
    }


def load_all_assignments(
    project_id: str,
) -> pd.DataFrame:
    """Load all assignments for one project."""

    supabase = get_supabase_client()

    response = (
        supabase
        .table("assignments")
        .select("*")
        .eq("project_id", project_id)
        .order("assigned_at")
        .execute()
    )

    rows = response.data or []

    if not rows:
        return pd.DataFrame()

    return pd.DataFrame(rows).fillna("")


def assign_records(
    project_id: str,
    record_ids: list[str],
    reviewer_name: str,
) -> None:
    """Assign multiple records to one reviewer."""

    if not record_ids:
        return

    supabase = get_supabase_client()

    assignment_rows = [
        {
            "project_id": project_id,
            "record_id": str(record_id),
            "reviewer_name": reviewer_name,
        }
        for record_id in record_ids
    ]

    (
        supabase
        .table("assignments")
        .upsert(
            assignment_rows,
            on_conflict=(
                "project_id,"
                "record_id,"
                "reviewer_name"
            ),
        )
        .execute()
    )


def remove_assignments(
    project_id: str,
    record_ids: list[str],
    reviewer_name: str,
) -> None:
    """Remove selected assignments from one reviewer."""

    if not record_ids:
        return

    supabase = get_supabase_client()

    (
        supabase
        .table("assignments")
        .delete()
        .eq("project_id", project_id)
        .eq("reviewer_name", reviewer_name)
        .in_("record_id", record_ids)
        .execute()
    )
# islam-review-classifier

Streamlit app for reviewing AI-classified evidence records.

## Launch V1 review app

Use `app.py` as the Streamlit entry point:

```bash
streamlit run app.py
```

`review_app.py` is only a compatibility wrapper for older launch commands.

## Deployment checklist

1. Install the dependencies in `requirements.txt`.
2. Set the Streamlit secrets:
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_KEY`
3. Confirm the selected classification file is in `data/output/`.
4. Start the app with `streamlit run app.py`.
5. Choose a reviewer in the sidebar.
6. Review one record, save it, refresh the page, and confirm the saved decision remains visible.
7. Download saved reviews once to confirm export works.

## Required classification columns

The V1 review page expects these AI output fields when available:

- `record_id`
- `title`
- `abstract`
- `inclusion`
- `countries`
- `regions`
- `primary_theme`
- `secondary_theme`
- `research_method`
- `populations`
- `intergenerational_change`
- `intergenerational_confidence`
- `institutional_adaptation`
- `institutional_adaptation_confidence`
- `overall_confidence`
- `evidence`
- `rationale`
- `needs_human_review`
- `error`

## Reviewer workflow

Reviewers should read the source record, compare the AI decision with the
evidence and rationale, then choose:

- `Agree completely` when all AI fields are acceptable.
- `Amend` when one or more fields need correction.
- `Unsure` when the record needs senior review.

When the Junior researcher selects `Unsure`, the app automatically assigns the
record to Masooda and Kat for senior review.

The review process is not locked into a rigid sequence. Kat and Aniela can use
the shared pool or full-paper view to review records directly, even if a junior
review has not happened yet.

## Assignment management

Full-access reviewers can manage assignments in the sidebar:

- Use `Manage assignments` to assign record ranges or selected records.
- Use `Current assignments` to view assignment counts by reviewer.
- Use `Edit assignments` to remove or move assignments in bulk:
  - all assigned records for a reviewer
  - a record-number range
  - specific selected records

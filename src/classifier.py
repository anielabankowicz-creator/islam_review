from openai import OpenAI

from schema import Classification


def build_record_text(
    record_id: str,
    title: str,
    abstract: str,
    keywords: str = "",
) -> str:
    """Format one review record for the classifier."""

    return f"""
Record ID: {record_id}

Title:
{title}

Abstract:
{abstract}

Keywords:
{keywords}
""".strip()


def classify_record(
    client: OpenAI,
    model: str,
    instructions: str,
    record_id: str,
    title: str,
    abstract: str,
    keywords: str = "",
) -> Classification:
    """Classify one record and return validated structured output."""

    record_text = build_record_text(
        record_id=record_id,
        title=title,
        abstract=abstract,
        keywords=keywords,
    )

    response = client.responses.parse(
        model=model,
        instructions=instructions,
        input=record_text,
        text_format=Classification,
    )

    classification = response.output_parsed

    if classification is None:
        raise RuntimeError(
            f"No parsed classification returned for record {record_id}."
        )

    return classification
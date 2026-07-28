from typing import Literal

from pydantic import BaseModel, Field


InclusionValue = Literal["Yes", "No", "Uncertain"]

RegionValue = Literal[
    "Western Europe",
    "Northern Europe",
    "Southern Europe",
    "Central Europe",
    "Eastern Europe",
    "Balkans",
    "Pan-European",
    "Unknown",
]

ThemeValue = Literal[
    "Politics, Governance and Citizenship",
    "Identity, Integration and Social Relations",
    "Muslim Institutions, Religious Authority and Organisational Life",
    "Family, Education and Social and Human Development",
    "Security, Conflict and State Responses",
]

SecondaryThemeValue = Literal[
    "Politics, Governance and Citizenship",
    "Identity, Integration and Social Relations",
    "Muslim Institutions, Religious Authority and Organisational Life",
    "Family, Education and Social and Human Development",
    "Security, Conflict and State Responses",
    "None",
]

MethodValue = Literal[
    "Qualitative",
    "Quantitative",
    "Mixed Methods",
    "Historical/Archival",
    "Conceptual/Theoretical",
    "Policy/Legal Analysis",
    "Literature Review",
    "Systematic Review",
    "Scoping Review",
    "Evidence Map",
    "Meta-analysis",
    "Other",
    "Unknown",
]

PopulationValue = Literal[
    "Youth",
    "Women",
    "Religious leaders",
    "Muslim organisations",
    "General Muslim population",
    "Converts",
    "Refugees/Migrants",
    "Other",
    "Unknown",
]

CrossCuttingValue = Literal["Yes", "Possible", "No"]


class Classification(BaseModel):
    record_id: str

    inclusion: InclusionValue

    countries: list[str] = Field(min_length=1)
    regions: list[RegionValue] = Field(min_length=1)

    primary_theme: ThemeValue
    secondary_theme: SecondaryThemeValue

    research_method: MethodValue
    populations: list[PopulationValue] = Field(min_length=1)

    intergenerational_change: CrossCuttingValue
    intergenerational_confidence: int = Field(ge=0, le=100)

    institutional_adaptation: CrossCuttingValue
    institutional_adaptation_confidence: int = Field(ge=0, le=100)

    overall_confidence: int = Field(ge=0, le=100)

    evidence: str = Field(max_length=500)
    rationale: str = Field(max_length=500)

    needs_human_review: bool

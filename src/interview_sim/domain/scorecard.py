"""The assessment of a finished interview, returned by the model as checked JSON (ADR 0005)."""

from pydantic import BaseModel, ConfigDict, Field

# As with InterviewerTurn, the docstring and the field descriptions go into the JSON schema, so they
# are written for the model. Notes for developers go in comments.


class Scorecard(BaseModel):
    """Your assessment of the candidate's interview."""

    model_config = ConfigDict(extra="forbid")  # strict mode needs "additionalProperties": false

    # ge and le become "minimum" and "maximum" in the schema. Pydantic checks them either way.
    score: int = Field(
        ge=1, le=10, description="Overall score from 1 (very weak) to 10 (excellent)."
    )
    verdict: str = Field(description="One sentence: would you hire this candidate, and why.")
    # The number of items is asked for in the descriptions only. minItems and maxItems would make
    # the schema stricter, but not every provider may accept them, and a 4th strength is harmless.
    strengths: list[str] = Field(
        description="2 to 3 strengths, each tied to something the candidate said."
    )
    improvements: list[str] = Field(
        description="2 to 3 concrete things the candidate should do better next time."
    )

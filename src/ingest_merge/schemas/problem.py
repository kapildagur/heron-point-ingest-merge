"""The error response model."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from ingest_merge.schemas.examples import PROBLEM_EXAMPLES

__all__ = ["Problem", "ProblemError"]


class ProblemError(BaseModel):
    """One problem found while validating a request. It never repeats the input."""

    loc: list[str] = Field(
        description="Where the problem is: `body`, `query` or `path`, then names."
    )
    msg: str = Field(description="What is wrong.")
    type: str = Field(description="A short code for the kind of problem.")


class Problem(BaseModel):
    """An RFC 9457 problem document, returned with `application/problem+json`."""

    model_config = ConfigDict(json_schema_extra={"examples": [PROBLEM_EXAMPLES[404]]})

    type: str = Field(default="about:blank", description="Always `about:blank`.")
    title: str = Field(description="A short, fixed summary of the kind of problem.")
    status: int = Field(description="The HTTP status code.")
    detail: str | None = Field(default=None, description="What went wrong, with no member data.")
    errors: list[ProblemError] | None = Field(
        default=None, description="For `422`: each problem found in the request."
    )

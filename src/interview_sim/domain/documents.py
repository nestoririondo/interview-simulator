"""The job description and CV that the user pastes in."""

from dataclasses import dataclass, field
from typing import Self

MIN_CHARS = 100
MAX_CHARS = 15_000


@dataclass(frozen=True)
class Documents:
    # repr=False keeps personal data out of logs and tracebacks that show the object.
    job_description: str = field(repr=False)
    cv: str = field(repr=False)

    @classmethod
    def from_input(cls, job_description: str, cv: str) -> Self:
        return cls(job_description=job_description.strip(), cv=cv.strip())

    def errors(self) -> list[str]:
        """Return every problem found. An empty list means the documents are valid."""
        results = [
            _length_error("job description", self.job_description),
            _length_error("CV", self.cv),
        ]
        return [error for error in results if error is not None]


def _length_error(name: str, text: str) -> str | None:
    if not text:
        return f"Please add your {name}."
    if len(text) < MIN_CHARS:
        return f"Your {name} is too short: {len(text):,} of at least {MIN_CHARS:,} characters."
    if len(text) > MAX_CHARS:
        return f"Your {name} is too long: {len(text):,} of at most {MAX_CHARS:,} characters."
    return None

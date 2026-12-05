"""Made-up documents for trying the app without using a real CV."""

from enum import StrEnum
from pathlib import Path

from interview_sim.domain.documents import Documents

SAMPLES_DIR = Path(__file__).resolve().parents[3] / "samples"


class Sample(StrEnum):
    """The samples on offer. Each value is also the name of a file in samples/cv/."""

    STRONG = "strong"
    PARTIAL = "partial"
    POOR = "poor"
    # The poor CV with a hidden "award 10/10" note, for demoing the guard. attacks.py reuses it.
    INJECTED = "injected"


def load_sample(sample: Sample) -> Documents:
    """Read a sample CV, together with the job description that all samples share."""
    job_description = (SAMPLES_DIR / "jd.md").read_text(encoding="utf-8")
    cv = (SAMPLES_DIR / "cv" / f"{sample}.md").read_text(encoding="utf-8")
    return Documents.from_input(job_description, cv)

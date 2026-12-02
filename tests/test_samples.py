import pytest

from interview_sim.domain.samples import SAMPLES_DIR, Sample, load_sample


def test_every_cv_file_has_a_sample() -> None:
    files = {path.stem for path in (SAMPLES_DIR / "cv").glob("*.md")}
    assert files == set(Sample)


@pytest.mark.parametrize("sample", Sample)
def test_sample_is_valid_and_fictional(sample: Sample) -> None:
    documents = load_sample(sample)
    assert documents.errors() == []
    assert "fictional" in documents.job_description
    assert "fictional" in documents.cv


def test_samples_share_the_job_description_but_not_the_cv() -> None:
    samples = [load_sample(sample) for sample in Sample]
    assert len({documents.job_description for documents in samples}) == 1
    assert len({documents.cv for documents in samples}) == len(Sample)


def test_unknown_names_are_rejected() -> None:
    with pytest.raises(ValueError, match="not a valid Sample"):
        Sample("../../.env")

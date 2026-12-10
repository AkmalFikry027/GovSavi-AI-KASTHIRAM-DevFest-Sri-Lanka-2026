"""Ensure domain object representations do not reveal knowledge text or source URLs."""

from tests.unit.test_knowledge_models import official_record


def test_knowledge_repr_hides_content_source_url_and_reviewer_reference() -> None:
    marker = "synthetic-private-model-marker"
    record = official_record(
        segments=(official_record().segments[0].model_copy(update={"content": marker}),)
    )

    representation = repr(record)
    assert marker not in representation
    assert "public.example.invalid" not in representation
    assert "reviewer_opaque_01" not in representation

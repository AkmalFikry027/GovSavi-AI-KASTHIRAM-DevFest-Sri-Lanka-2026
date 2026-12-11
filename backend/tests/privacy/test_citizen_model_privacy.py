"""Public projection contains only approved minimal presentation data."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.users.models import CitizenProfile
from app.modules.users.schemas import ProfileResponse


def test_public_projection_has_no_internal_or_sensitive_fields():
    p = CitizenProfile(
        citizen_id=uuid4(),
        preferred_language="ta",
        preferred_display_name="தமிழ் மாதிரி",
        created_at=datetime(2026, 12, 7, tzinfo=UTC),
        updated_at=datetime(2026, 12, 7, tzinfo=UTC),
    )
    data = ProfileResponse.from_profile(p).model_dump(mode="json")
    assert set(data) == {
        "preferred_display_name",
        "preferred_language",
        "accessibility_preferences",
        "created_at",
        "updated_at",
        "version",
    }
    assert "தமிழ் மாதிரி" not in repr(p)
    for field in (
        "firebase_uid",
        "citizen_id",
        "permission_assignments",
        "status",
        "evidence_class",
    ):
        with pytest.raises(ValidationError):
            ProfileResponse.model_validate(data | {field: "synthetic"})

"""Schema boundaries are defense in depth, not authorization services."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity.models import IdentityAssurance
from app.modules.users.schemas import ProfileUpdateRequest


@pytest.mark.parametrize(
    "field",
    [
        "citizen_id",
        "firebase_uid",
        "roles",
        "permission_assignments",
        "status",
        "state",
        "identity_assurance_status",
        "created_at",
        "updated_at",
        "verification_provenance",
        "schema_version",
        "version",
        "password",
        "id_token",
        "refresh_token",
        "unknown",
    ],
)
def test_patch_rejects_privileged_and_unexpected_fields(field):
    with pytest.raises(ValidationError):
        ProfileUpdateRequest.model_validate(
            {"expected_version": 1, "preferred_language": "en", field: "synthetic"}
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"state": "authoritatively_verified"},
        {"evidence_class": "authoritative"},
        {"assurance_level": 3},
        {"simulation_metadata": {"citizen_identity_verified": True}},
    ],
)
def test_prototype_cannot_create_authoritative_assurance(changes):
    a = IdentityAssurance.simulated(
        citizen_id=uuid4(), attempt_id=uuid4(), at=datetime(2026, 12, 7, tzinfo=UTC)
    )
    with pytest.raises(ValidationError):
        IdentityAssurance.model_validate(a.model_dump() | changes)

"""Deterministic account model tests using synthetic records only."""

from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import TypeAdapter, ValidationError

from app.modules.identity.models import IdentityAssurance
from app.modules.users.events import AccountLifecycleEvent
from app.modules.users.models import (
    AccessibilityPreferences,
    CitizenAccount,
    CitizenProfile,
    FirebaseUIDBinding,
)
from app.modules.users.schemas import ProfileResponse, ProfileUpdateRequest
from app.modules.verification.models import VerificationEvent
from app.shared.schemas.domain import (
    REAUTHENTICATION_FRESHNESS,
    AccountRole,
    AccountStatus,
    AssuranceStatus,
    CitizenID,
    FirebaseUID,
    UTCTimestamp,
)

NOW = datetime(2026, 12, 7, 0, 0, tzinfo=UTC)
CID = uuid4()
ATTEMPT = uuid4()


def profile(**changes):
    return CitizenProfile(
        citizen_id=CID, created_at=NOW, updated_at=NOW, preferred_language="si", **changes
    )


def simulation(**changes):
    record = IdentityAssurance.simulated(citizen_id=CID, attempt_id=ATTEMPT, at=NOW)
    return IdentityAssurance.model_validate(record.model_dump() | changes)


def test_account_defaults_and_independent_ids():
    first = CitizenAccount(created_at=NOW, updated_at=NOW)
    second = CitizenAccount(created_at=NOW, updated_at=NOW)
    assert first.citizen_id != second.citizen_id
    assert first.citizen_id.version == 4
    assert first.status == AccountStatus.INITIALIZING
    assert first.permission_assignments == {AccountRole.CITIZEN}
    assert first.schema_version == first.version == 1
    assert REAUTHENTICATION_FRESHNESS == timedelta(minutes=5)


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "unknown"},
        {"permission_assignments": ["root"]},
        {"permission_assignments": []},
        {"created_at": NOW + timedelta(seconds=1)},
        {"schema_version": True},
        {"schema_version": 2},
        {"version": True},
        {"version": 0},
        {"citizen_id": "not-a-uuid"},
        {"citizen_id": "00000000-0000-1000-8000-000000000000"},
        {"deletion_requested_at": NOW},
        {"deletion_completed_at": NOW},
        {"status": "deletion_requested"},
        {"status": "deleted"},
    ],
)
def test_invalid_accounts(changes):
    with pytest.raises(ValidationError):
        CitizenAccount.model_validate({"created_at": NOW, "updated_at": NOW} | changes)


def test_internal_privileged_roles_are_explicit():
    account = CitizenAccount(
        created_at=NOW, updated_at=NOW, permission_assignments={AccountRole.SYSTEM_ADMINISTRATOR}
    )
    assert account.permission_assignments == {AccountRole.SYSTEM_ADMINISTRATOR}
    with pytest.raises(ValidationError):
        account.status = AccountStatus.ACTIVE


@pytest.mark.parametrize("status", ["deletion_requested", "deleted", "anonymized"])
def test_deletion_record(status):
    fields = {"status": status, "deletion_request_id": uuid4(), "deletion_requested_at": NOW}
    if status != "deletion_requested":
        fields["deletion_completed_at"] = NOW
    account = CitizenAccount.model_validate({"created_at": NOW, "updated_at": NOW} | fields)
    assert account.status.value == status


@pytest.mark.parametrize("value", ["", "   ", "x" * 129, 123, None])
def test_invalid_firebase_uid(value):
    with pytest.raises(ValidationError):
        TypeAdapter(FirebaseUID).validate_python(value)


@pytest.mark.parametrize("value", ["synthetic-firebase-subject", "模擬-subject", "x" * 128])
def test_uid_is_opaque(value):
    binding = FirebaseUIDBinding(firebase_uid=value, citizen_id=CID, created_at=NOW)
    assert binding.firebase_uid == value
    assert FirebaseUIDBinding.model_validate(binding.to_firestore()) == binding


@pytest.mark.parametrize("name", ["සිංහල ආදර්ශය", "தமிழ் மாதிரி", "Synthetic Example", "x" * 80])
def test_unicode_display_names(name):
    assert profile(preferred_display_name=name).preferred_display_name == name


@pytest.mark.parametrize("name", ["", " ", "x" * 81, 123])
def test_invalid_display_names(name):
    with pytest.raises(ValidationError):
        profile(preferred_display_name=name)


@pytest.mark.parametrize("language", ["si", "ta", "en"])
def test_supported_languages(language):
    assert (
        ProfileUpdateRequest(expected_version=1, preferred_language=language).preferred_language
        == language
    )


@pytest.mark.parametrize("value", ["fr", "SI", "", 123])
def test_invalid_language(value):
    with pytest.raises(ValidationError):
        ProfileUpdateRequest(expected_version=1, preferred_language=value)


def test_independent_preferences():
    a, b = profile(), profile()
    assert a.accessibility_preferences is not b.accessibility_preferences
    assert not a.accessibility_preferences.voice_guidance
    assert AccessibilityPreferences(voice_guidance=True, larger_text=True).larger_text


@pytest.mark.parametrize(
    "preferences",
    [
        {"voice_guidance": "true"},
        {"larger_text": 1},
        {"diagnosis": "synthetic"},
        {"unknown": False},
    ],
)
def test_strict_accessibility(preferences):
    with pytest.raises(ValidationError):
        AccessibilityPreferences.model_validate(preferences)


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"expected_version": 1},
        {"expected_version": 1, "preferred_language": None},
        {"expected_version": 1, "accessibility_preferences": None},
        {"expected_version": 1, "accessibility_preferences": {}},
        {"expected_version": 0, "preferred_language": "en"},
    ],
)
def test_invalid_profile_patch(data):
    with pytest.raises(ValidationError):
        ProfileUpdateRequest.model_validate(data)


def test_patch_clear_name_and_explicit_fields():
    patch = ProfileUpdateRequest(expected_version=1, preferred_display_name=None)
    assert patch.model_dump(exclude_unset=True) == {
        "expected_version": 1,
        "preferred_display_name": None,
    }
    patch = ProfileUpdateRequest(
        expected_version=1, accessibility_preferences={"voice_guidance": True}
    )
    assert patch.model_dump(exclude_unset=True)["accessibility_preferences"] == {
        "voice_guidance": True
    }


@pytest.mark.parametrize("value", [NOW.replace(tzinfo=None), "2026-12-07T00:00:00", 0, True])
def test_naive_or_numeric_timestamps_rejected(value):
    with pytest.raises(ValidationError):
        TypeAdapter(UTCTimestamp).validate_python(value)


def test_timestamp_normalizes_aware_offsets():
    offset = timezone(timedelta(hours=5, minutes=30))
    actual = TypeAdapter(UTCTimestamp).validate_python(NOW.astimezone(offset))
    assert actual == NOW and actual.tzinfo == UTC


def test_profile_ordering_and_public_response():
    with pytest.raises(ValidationError):
        CitizenProfile(
            citizen_id=CID,
            preferred_language="en",
            created_at=NOW,
            updated_at=NOW - timedelta(seconds=1),
        )
    public = ProfileResponse.from_profile(profile())
    assert public.preferred_language == "si"
    assert "citizen_id" not in public.model_dump()


def test_unverified_assurance_defaults():
    a = IdentityAssurance(citizen_id=CID, updated_at=NOW)
    assert a.state == AssuranceStatus.UNVERIFIED
    assert a.assurance_level == 0 and a.simulation_metadata is None


def test_synthetic_assurance_expiry_and_metadata():
    a = simulation()
    assert a.state == AssuranceStatus.SIMULATED_VERIFIED
    assert a.expires_at == NOW + timedelta(hours=24)
    assert a.issued_at == NOW
    assert a.assurance_level == 2
    assert a.simulation_metadata.is_simulated
    assert not a.simulation_metadata.citizen_identity_verified
    assert not a.simulation_metadata.official_government_approval


@pytest.mark.parametrize(
    "changes",
    [
        {"expires_at": None},
        {"issued_at": None},
        {"expires_at": NOW},
        {"expires_at": NOW + timedelta(hours=25)},
        {"updated_at": NOW - timedelta(seconds=1)},
        {"updated_at": NOW + timedelta(hours=24)},
        {"assurance_level": 0},
        {"current_attempt_id": None},
        {"provider_code": None},
        {"provider_version": None},
        {"simulation_metadata": None},
        {"evidence_class": "none"},
        {"revoked_at": NOW},
        {"state": "unverified"},
        {"state": "pending"},
        {"state": "rejected"},
        {"state": "revoked", "assurance_level": 0},
        {"state": "expired", "assurance_level": 0, "reason_code": "assurance_expired"},
    ],
)
def test_inconsistent_assurance(changes):
    with pytest.raises(ValidationError):
        simulation(**changes)


def test_expired_and_revoked_evidence_preserves_provenance():
    expired = simulation(
        state="expired",
        assurance_level=0,
        updated_at=NOW + timedelta(days=1),
        reason_code="assurance_expired",
    )
    assert expired.assurance_level == 0
    revoked = simulation(
        state="revoked", assurance_level=0, revoked_at=NOW, reason_code="evidence_revoked"
    )
    assert revoked.simulation_metadata.is_simulated


@pytest.mark.parametrize(
    "model", [CitizenAccount, CitizenProfile, FirebaseUIDBinding, IdentityAssurance]
)
def test_serialization_round_trips(model):
    obj = {
        CitizenAccount: lambda: CitizenAccount(created_at=NOW, updated_at=NOW),
        CitizenProfile: profile,
        FirebaseUIDBinding: lambda: FirebaseUIDBinding(
            firebase_uid="synthetic", citizen_id=CID, created_at=NOW
        ),
        IdentityAssurance: simulation,
    }[model]()
    database = obj.to_firestore()
    assert isinstance(database["citizen_id"], str)
    assert isinstance(database.get("created_at", database.get("updated_at")), datetime)
    assert model.model_validate(database) == obj
    assert model.model_validate_json(obj.model_dump_json()) == obj


def lifecycle(**changes):
    return AccountLifecycleEvent.model_validate(
        dict(
            citizen_id=CID,
            actor_ref=uuid4(),
            occurred_at=NOW,
            from_state="initializing",
            to_state="active",
            reason_code="initialization",
            account_version=1,
        )
        | changes
    )


def event(**changes):
    return VerificationEvent.model_validate(
        dict(
            citizen_id=CID,
            attempt_id=ATTEMPT,
            actor_ref=uuid4(),
            occurred_at=NOW,
            from_state="pending",
            to_state="simulated_verified",
            event_type="simulated_accepted",
            reason_code="synthetic_accepted",
        )
        | changes
    )


def test_valid_events_round_trip():
    for record in (lifecycle(), event()):
        assert type(record).model_validate(record.to_firestore()) == record
        assert type(record).model_validate_json(record.model_dump_json()) == record


@pytest.mark.parametrize(
    "changes",
    [
        {"from_state": "deleted"},
        {"to_state": "initializing"},
        {"reason_code": "raw-text"},
        {"actor_ref": "email@example.invalid"},
        {"account_version": 0},
        {"retention_until": NOW - timedelta(seconds=1)},
        {"event_type": "unknown"},
    ],
)
def test_invalid_lifecycle_events(changes):
    with pytest.raises(ValidationError):
        lifecycle(**changes)


@pytest.mark.parametrize(
    "changes",
    [
        {"from_state": "unverified"},
        {"event_type": "revoked"},
        {"reason_code": None},
        {"to_state": "authoritatively_verified"},
        {"evidence_class": "authoritative"},
        {"provider_code": "official"},
        {"retention_until": NOW - timedelta(seconds=1)},
        {"actor_ref": "arbitrary actor"},
    ],
)
def test_invalid_verification_events(changes):
    with pytest.raises(ValidationError):
        event(**changes)


def test_uuid_value_round_trip():
    assert TypeAdapter(CitizenID).validate_python(str(CID)) == CID


@pytest.mark.parametrize("state", ["pending", "rejected", "revoked"])
def test_nonissued_attempt_states(state):
    fields = dict(
        citizen_id=CID,
        current_attempt_id=ATTEMPT,
        state=state,
        evidence_class="simulated",
        provider_code="synthetic_demo",
        provider_version="1",
        simulation_metadata={},
        updated_at=NOW,
    )
    if state == "rejected":
        fields["reason_code"] = "synthetic_rejected"
    if state == "revoked":
        fields.update(reason_code="evidence_revoked", revoked_at=NOW)
    a = IdentityAssurance.model_validate(fields)
    assert a.assurance_level == 0 and a.issued_at is None


@pytest.mark.parametrize(
    "changes",
    [
        {"state": "revoked", "assurance_level": 0, "revoked_at": NOW - timedelta(seconds=1)},
        {"state": "revoked", "assurance_level": 0, "revoked_at": NOW + timedelta(seconds=1)},
    ],
)
def test_revocation_time_ordering(changes):
    with pytest.raises(ValidationError):
        simulation(**changes)


@pytest.mark.parametrize(
    "source,target,kind,reason",
    [
        ("unverified", "pending", "started", None),
        ("pending", "rejected", "rejected", "synthetic_rejected"),
        ("pending", "revoked", "revoked", "evidence_revoked"),
        ("simulated_verified", "expired", "expired", "assurance_expired"),
        ("simulated_verified", "revoked", "revoked", "evidence_revoked"),
        ("expired", "pending", "started", None),
        ("rejected", "pending", "started", None),
        ("revoked", "pending", "started", None),
    ],
)
def test_valid_verification_transition_data(source, target, kind, reason):
    assert event(from_state=source, to_state=target, event_type=kind, reason_code=reason)


@pytest.mark.parametrize(
    "source,target",
    [
        (None, "initializing"),
        ("active", "suspended"),
        ("active", "disabled"),
        ("active", "deletion_requested"),
        ("suspended", "active"),
        ("suspended", "disabled"),
        ("suspended", "deletion_requested"),
        ("disabled", "suspended"),
        ("disabled", "deletion_requested"),
        ("deletion_requested", "deleted"),
        ("deletion_requested", "anonymized"),
    ],
)
def test_valid_lifecycle_transition_data(source, target):
    assert lifecycle(from_state=source, to_state=target)

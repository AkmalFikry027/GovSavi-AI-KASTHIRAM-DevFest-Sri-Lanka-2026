"""Authorization context representations do not reveal internal security state."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.core.security.authorization import AuthorizationContext
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.identity.models import IdentityAssurance
from app.modules.users.models import CitizenAccount, CitizenProfile, FirebaseUIDBinding
from app.modules.users.repository import AccountRecords
from app.shared.schemas.domain import AccountRole, AccountStatus, SupportedLanguage

NOW = datetime(2026, 12, 7, tzinfo=UTC)


def test_context_repr_omits_uid_internal_account_id_and_roles():
    uid = "synthetic-private-firebase-uid-marker"
    citizen_id = uuid4()
    principal = AuthenticatedPrincipal(
        firebase_uid=uid,
        issued_at=NOW,
        auth_time=NOW,
        expires_at=NOW + timedelta(hours=1),
        sign_in_provider="password",
    )
    account = CitizenAccount(
        citizen_id=citizen_id,
        status=AccountStatus.ACTIVE,
        permission_assignments=frozenset({AccountRole.CITIZEN}),
        created_at=NOW,
        updated_at=NOW,
    )
    profile = CitizenProfile(
        citizen_id=citizen_id,
        preferred_language=SupportedLanguage.ENGLISH,
        created_at=NOW,
        updated_at=NOW,
    )
    binding = FirebaseUIDBinding(firebase_uid=uid, citizen_id=citizen_id, created_at=NOW)
    assurance = IdentityAssurance(citizen_id=citizen_id, updated_at=NOW)
    context = AuthorizationContext.from_account_records(
        principal, AccountRecords(binding, account, profile, assurance)
    )
    rendered = repr(context)
    assert uid not in rendered
    assert str(citizen_id) not in rendered
    assert "AccountRole" not in rendered
    assert (
        rendered == "AuthorizationContext(actor_type=<AuthorizationActorType.CITIZEN: 'citizen'>)"
    )

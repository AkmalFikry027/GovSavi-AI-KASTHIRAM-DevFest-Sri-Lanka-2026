"""Fixed-collection Firestore adapter. Low-level reads are internal, not authorization."""

from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from hashlib import sha256
from typing import Any, Protocol, cast

from google.api_core import exceptions as db_errors
from google.auth.exceptions import GoogleAuthError
from google.cloud.firestore_v1.transaction import transactional
from pydantic import TypeAdapter, ValidationError

from app.core.exceptions import (
    PermissionDeniedError,
    ResourceConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.db.firestore import FirestoreClientProvider
from app.modules.auth.service import Clock, utc_now
from app.modules.identity.models import IdentityAssurance
from app.modules.users.events import AccountLifecycleEvent
from app.modules.users.models import (
    AccessibilityPreferences,
    CitizenAccount,
    CitizenProfile,
    FirebaseUIDBinding,
)
from app.modules.users.repository import AccountRecords
from app.modules.users.schemas import ProfileUpdateRequest
from app.shared.schemas.domain import (
    AccountStatus,
    CitizenID,
    DomainModel,
    FirebaseUID,
    ReasonCode,
    SupportedLanguage,
    UTCTimestamp,
)


class Collection(StrEnum):
    ACCOUNTS = "citizen_accounts"
    BINDINGS = "firebase_uid_bindings"
    PROFILES = "citizen_profiles"
    ASSURANCE = "identity_assurance"
    LIFECYCLE = "account_lifecycle_events"
    VERIFICATION_EVENTS = "verification_events"
    VERIFICATION_OPERATIONS = "verification_operations"


def uid_document_id(uid: FirebaseUID) -> str:
    validated = TypeAdapter(FirebaseUID).validate_python(uid)
    return "v1_" + sha256(validated.encode("utf-8")).hexdigest()


class Snapshot(Protocol):
    exists: bool

    def to_dict(self) -> dict[str, Any] | None: ...


class Document(Protocol):
    def get(self, *, transaction: "Transaction | None" = None) -> Snapshot: ...


class Transaction(Protocol):
    def create(self, reference: Document, document_data: dict[str, Any]) -> None: ...
    def set(self, reference: Document, document_data: dict[str, Any]) -> None: ...


class DocumentCollection(Protocol):
    def document(self, document_id: str) -> Document: ...


class Client(Protocol):
    def collection(self, collection_id: str) -> DocumentCollection: ...
    def transaction(self) -> Transaction: ...


Result = AccountRecords | None
Runner = Callable[[Client, Callable[[Transaction], Result]], Result]


def run_transaction(client: Client, callback: Callable[[Transaction], Result]) -> Result:
    try:
        return cast(
            Result,
            transactional(cast(Any, callback))(cast(Any, client.transaction())),
        )
    except ValueError as error:
        # Installed SDK raises ValueError chained from Aborted on retry exhaustion.
        if isinstance(error.__cause__, db_errors.Aborted):
            raise ServiceUnavailableError() from None
        raise


def _safe_database_call[T: DomainModel](callback: Callable[[], T | None]) -> T | None:
    try:
        return callback()
    except db_errors.AlreadyExists:
        raise ResourceConflictError() from None
    except db_errors.NotFound:
        raise ResourceNotFoundError() from None
    except (db_errors.GoogleAPICallError, db_errors.RetryError, GoogleAuthError):
        raise ServiceUnavailableError() from None


def require_active(records: AccountRecords) -> None:
    if records.account.status != AccountStatus.ACTIVE:
        raise PermissionDeniedError()


class FirestoreCitizenRepository:
    def __init__(
        self,
        provider: FirestoreClientProvider,
        *,
        runner: Runner = run_transaction,
        clock: Clock = utc_now,
    ) -> None:
        self._provider = provider
        self._runner = runner
        self._clock = clock

    def _client(self) -> Client:
        return cast(Client, self._provider.get_client())

    @staticmethod
    def _ref(client: Client, collection: Collection, identifier: CitizenID | str) -> Document:
        if collection == Collection.BINDINGS:
            key = uid_document_id(str(identifier))
        else:
            key = str(TypeAdapter(CitizenID).validate_python(identifier))
        return client.collection(collection.value).document(key)

    def _load[T: DomainModel](
        self,
        client: Client,
        collection: Collection,
        identifier: CitizenID | str,
        model: type[T],
        transaction: Transaction | None = None,
    ) -> T | None:
        snapshot = self._ref(client, collection, identifier).get(transaction=transaction)
        if not snapshot.exists:
            return None
        data = snapshot.to_dict()
        # Stored records must be complete, not repaired by Pydantic defaults.
        if not isinstance(data, dict) or not set(model.model_fields).issubset(data):
            raise ServiceUnavailableError()
        try:
            record = model.model_validate(data)
        except ValidationError:
            raise ServiceUnavailableError() from None
        if collection == Collection.BINDINGS:
            if not isinstance(record, FirebaseUIDBinding) or record.firebase_uid != identifier:
                raise ServiceUnavailableError()
        elif getattr(record, "citizen_id", None) != identifier:
            raise ServiceUnavailableError()
        return record

    def get_binding(self, uid: FirebaseUID) -> FirebaseUIDBinding | None:
        return _safe_database_call(
            lambda: self._load(self._client(), Collection.BINDINGS, uid, FirebaseUIDBinding)
        )

    def get_account(self, citizen_id: CitizenID) -> CitizenAccount | None:
        return _safe_database_call(
            lambda: self._load(self._client(), Collection.ACCOUNTS, citizen_id, CitizenAccount)
        )

    def get_profile(self, citizen_id: CitizenID) -> CitizenProfile | None:
        return _safe_database_call(
            lambda: self._load(self._client(), Collection.PROFILES, citizen_id, CitizenProfile)
        )

    def get_assurance(self, citizen_id: CitizenID) -> IdentityAssurance | None:
        return _safe_database_call(
            lambda: self._load(self._client(), Collection.ASSURANCE, citizen_id, IdentityAssurance)
        )

    def _records(self, client: Client, transaction: Transaction, uid: FirebaseUID) -> Result:
        binding = self._load(client, Collection.BINDINGS, uid, FirebaseUIDBinding, transaction)
        if binding is None:
            return None
        cid = binding.citizen_id
        account = self._load(client, Collection.ACCOUNTS, cid, CitizenAccount, transaction)
        profile = self._load(client, Collection.PROFILES, cid, CitizenProfile, transaction)
        assurance = self._load(client, Collection.ASSURANCE, cid, IdentityAssurance, transaction)
        if account is None or profile is None or assurance is None:
            raise ServiceUnavailableError()
        if (
            binding.created_at != account.created_at
            or profile.created_at != account.created_at
            or assurance.updated_at < account.created_at
        ):
            raise ServiceUnavailableError()
        return AccountRecords(binding, account, profile, assurance)

    def _atomic(self, callback: Callable[[Client, Transaction], Result]) -> Result:
        def execute() -> Result:
            client = self._client()
            return self._runner(client, lambda tx: callback(client, tx))

        # Keep SDK failures sanitized while preserving programming errors.
        try:
            return execute()
        except db_errors.AlreadyExists:
            raise ResourceConflictError() from None
        except db_errors.NotFound:
            raise ResourceNotFoundError() from None
        except (db_errors.GoogleAPICallError, db_errors.RetryError, GoogleAuthError):
            raise ServiceUnavailableError() from None

    def get_self(self, uid: FirebaseUID) -> Result:
        return self._atomic(lambda client, tx: self._records(client, tx, uid))

    def initialize(
        self,
        uid: FirebaseUID,
        *,
        citizen_id: CitizenID,
        event_ids: tuple[CitizenID, CitizenID],
        language: SupportedLanguage,
        at: datetime,
        preferred_display_name: str | None = None,
        accessibility_preferences: AccessibilityPreferences | None = None,
    ) -> AccountRecords:
        at = TypeAdapter(UTCTimestamp).validate_python(at)
        account = CitizenAccount(
            citizen_id=citizen_id,
            status=AccountStatus.ACTIVE,
            created_at=at,
            updated_at=at,
            version=2,
        )
        binding = FirebaseUIDBinding(firebase_uid=uid, citizen_id=citizen_id, created_at=at)
        profile = CitizenProfile(
            citizen_id=citizen_id,
            preferred_display_name=preferred_display_name,
            preferred_language=language,
            accessibility_preferences=accessibility_preferences or AccessibilityPreferences(),
            created_at=at,
            updated_at=at,
        )
        assurance = IdentityAssurance(citizen_id=citizen_id, updated_at=at)
        records = AccountRecords(binding, account, profile, assurance)
        events = [
            AccountLifecycleEvent(
                event_id=event_ids[i],
                citizen_id=citizen_id,
                actor_ref=citizen_id,
                occurred_at=at,
                from_state=source,
                to_state=target,
                reason_code=ReasonCode.INITIALIZATION,
                account_version=i + 1,
            )
            for i, (source, target) in enumerate(
                [
                    (None, AccountStatus.INITIALIZING),
                    (AccountStatus.INITIALIZING, AccountStatus.ACTIVE),
                ]
            )
        ]

        def callback(client: Client, tx: Transaction) -> Result:
            existing = self._records(client, tx, uid)
            if existing is not None:
                require_active(existing)
                return existing
            for collection, key, record in [
                (Collection.ACCOUNTS, citizen_id, account),
                (Collection.BINDINGS, uid, binding),
                (Collection.PROFILES, citizen_id, profile),
                (Collection.ASSURANCE, citizen_id, assurance),
                *[(Collection.LIFECYCLE, e.event_id, e) for e in events],
            ]:
                tx.create(
                    self._ref(client, collection, cast(CitizenID | str, key)),
                    record.to_firestore(),
                )
            return records

        result = self._atomic(callback)
        if result is None:
            raise ServiceUnavailableError()
        return result

    def request_deletion(
        self,
        uid: FirebaseUID,
        *,
        deletion_request_id: CitizenID,
        event_id: CitizenID,
        at: datetime,
        authorization_check: Callable[[AccountRecords, datetime], None],
    ) -> AccountRecords:
        at = TypeAdapter(UTCTimestamp).validate_python(at)
        # Stable event/request IDs and creation time are outside the retryable callback.

        def callback(client: Client, tx: Transaction) -> Result:
            records = self._records(client, tx, uid)
            if records is None:
                raise ResourceNotFoundError()
            authorization_check(records, TypeAdapter(UTCTimestamp).validate_python(self._clock()))
            current = records.account
            if current.status is AccountStatus.DELETION_REQUESTED:
                if current.deletion_request_id is None or current.deletion_requested_at is None:
                    raise ServiceUnavailableError()
                return records
            if current.status not in {AccountStatus.ACTIVE, AccountStatus.SUSPENDED}:
                raise PermissionDeniedError()
            updated_at = max(at, current.updated_at)
            updated_account = CitizenAccount.model_validate(
                current.model_dump()
                | {
                    "status": AccountStatus.DELETION_REQUESTED,
                    "updated_at": updated_at,
                    "version": current.version + 1,
                    "deletion_request_id": deletion_request_id,
                    "deletion_requested_at": at,
                }
            )
            event = AccountLifecycleEvent(
                event_id=event_id,
                citizen_id=current.citizen_id,
                actor_ref=current.citizen_id,
                occurred_at=at,
                from_state=current.status,
                to_state=AccountStatus.DELETION_REQUESTED,
                reason_code=ReasonCode.OWNER_DELETION_REQUEST,
                account_version=updated_account.version,
                request_id=deletion_request_id,
            )
            tx.set(
                self._ref(client, Collection.ACCOUNTS, current.citizen_id),
                updated_account.to_firestore(),
            )
            tx.create(self._ref(client, Collection.LIFECYCLE, event.event_id), event.to_firestore())
            return AccountRecords(
                records.binding, updated_account, records.profile, records.assurance
            )

        result = self._atomic(callback)
        if result is None:
            raise ServiceUnavailableError()
        return result

    def update_profile(
        self, uid: FirebaseUID, patch: ProfileUpdateRequest, *, at: datetime
    ) -> AccountRecords:
        at = TypeAdapter(UTCTimestamp).validate_python(at)
        patch = ProfileUpdateRequest.model_validate(patch.model_dump(exclude_unset=True))

        def callback(client: Client, tx: Transaction) -> Result:
            records = self._records(client, tx, uid)
            if records is None:
                raise ResourceNotFoundError()
            require_active(records)
            old = records.profile
            if old.version != patch.expected_version:
                raise ResourceConflictError()
            changes = patch.model_dump(exclude_unset=True, exclude={"expected_version"})
            preferences = changes.pop("accessibility_preferences", {})
            merged = old.model_dump() | changes
            merged["accessibility_preferences"] = (
                old.accessibility_preferences.model_dump() | preferences
            )
            merged.update(updated_at=max(at, old.updated_at), version=old.version + 1)
            updated = CitizenProfile.model_validate(merged)
            tx.set(
                self._ref(client, Collection.PROFILES, records.account.citizen_id),
                updated.to_firestore(),
            )
            return AccountRecords(records.binding, records.account, updated, records.assurance)

        result = self._atomic(callback)
        if result is None:
            raise ServiceUnavailableError()
        return result

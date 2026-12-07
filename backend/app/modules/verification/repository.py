"""Atomic assurance, event and operation-result persistence for verification."""

from collections.abc import Callable
from datetime import datetime, timedelta
from hashlib import sha256
from typing import Any, Protocol, cast
from uuid import UUID

from google.api_core import exceptions as db_errors
from google.auth.exceptions import GoogleAuthError
from pydantic import TypeAdapter, ValidationError

from app.core.exceptions import (
    PermissionDeniedError,
    ResourceConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.core.security.safety_policy import SIMULATION_METADATA
from app.db.firestore import FirestoreClientProvider
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import Clock, utc_now
from app.modules.identity.models import IdentityAssurance
from app.modules.users.firestore_repository import (
    Client,
    Collection,
    Document,
    FirestoreCitizenRepository,
    Transaction,
    require_active,
)
from app.modules.users.repository import AccountRecords
from app.modules.verification.models import VerificationEvent, VerificationEventType
from app.modules.verification.provider import SyntheticOutcome
from app.modules.verification.schemas import ScenarioID
from app.shared.schemas.domain import (
    AssuranceStatus,
    CitizenID,
    ReasonCode,
    UTCTimestamp,
    VerificationProvenance,
)


class OperationResult(VerificationEvent):
    """Restricted idempotency record; it is not a public API representation."""

    operation_id: UUID
    scenario_id: ScenarioID
    outcome: SyntheticOutcome
    issued_at: datetime | None = None
    expires_at: datetime | None = None


class VerificationStore(Protocol):
    def get_assurance(self, citizen_id: CitizenID) -> IdentityAssurance | None: ...

    def get_operation_result(
        self, citizen_id: CitizenID, operation_id: UUID
    ) -> OperationResult | None: ...

    def persist(
        self,
        principal: AuthenticatedPrincipal,
        *,
        operation_id: UUID,
        scenario_id: ScenarioID,
        outcome: SyntheticOutcome,
        attempt_id: CitizenID,
        event_ids: tuple[CitizenID, CitizenID, CitizenID],
        at: datetime,
        authorization_check: Callable[[AccountRecords, datetime], None],
    ) -> tuple[IdentityAssurance, OperationResult, bool]: ...


class TransactionRunner(Protocol):
    def __call__(
        self,
        client: Client,
        callback: Callable[[Transaction], tuple[IdentityAssurance, OperationResult, bool]],
    ) -> tuple[IdentityAssurance, OperationResult, bool]: ...


def _operation_document_id(citizen_id: CitizenID, operation_id: UUID) -> str:
    return "v1_" + sha256(f"{citizen_id}:{operation_id}".encode("ascii")).hexdigest()


class FirestoreVerificationRepository:
    """Uses the app-scoped lazy provider and a transaction testable without cloud access."""

    def __init__(
        self,
        provider: FirestoreClientProvider,
        *,
        runner: Callable[..., Any] | None = None,
        clock: Clock = utc_now,
        event_retention_period: timedelta | None = None,
        idempotency_retention_period: timedelta | None = None,
        app_env: str | None = None,
        demo_mode: bool = False,
    ) -> None:
        self._provider = provider
        self._clock = clock
        self._event_retention_period = event_retention_period
        self._idempotency_retention_period = idempotency_retention_period
        self._app_env = app_env
        self._demo_mode = demo_mode
        # Reuse exactly the application's transaction runner and fixed collection references.
        from app.modules.users.firestore_repository import run_transaction

        self._runner = cast(TransactionRunner, runner or run_transaction)

    @property
    def event_retention_period(self) -> timedelta | None:
        return self._event_retention_period

    @property
    def idempotency_retention_period(self) -> timedelta | None:
        return self._idempotency_retention_period

    def _client(self) -> Client:
        return cast(Client, self._provider.get_client())

    def get_assurance(self, citizen_id: CitizenID) -> IdentityAssurance | None:
        try:
            record = self._load(
                self._ref(self._client(), Collection.ASSURANCE.value, str(citizen_id)),
                IdentityAssurance,
                None,
            )
            if record is not None and record.citizen_id != citizen_id:
                raise ServiceUnavailableError()
            return record
        except db_errors.NotFound:
            raise ResourceNotFoundError() from None
        except (db_errors.GoogleAPICallError, db_errors.RetryError, GoogleAuthError):
            raise ServiceUnavailableError() from None

    def get_operation_result(
        self, citizen_id: CitizenID, operation_id: UUID
    ) -> OperationResult | None:
        client = self._client()
        reference = self._ref(
            client,
            Collection.VERIFICATION_OPERATIONS.value,
            _operation_document_id(citizen_id, operation_id),
        )
        try:
            snapshot = reference.get()
            if not snapshot.exists:
                return None
            data = snapshot.to_dict()
            if not isinstance(data, dict) or not set(OperationResult.model_fields).issubset(data):
                raise ServiceUnavailableError()
            try:
                result = OperationResult.model_validate(data)
            except ValidationError:
                raise ServiceUnavailableError() from None
            if result.citizen_id != citizen_id or result.operation_id != operation_id:
                raise ServiceUnavailableError()
            now = TypeAdapter(UTCTimestamp).validate_python(self._clock())
            if result.retention_until is None:
                raise ServiceUnavailableError()
            if result.retention_until <= now:
                raise ResourceConflictError()
            return result
        except db_errors.NotFound:
            raise ResourceNotFoundError() from None
        except (db_errors.GoogleAPICallError, db_errors.RetryError, GoogleAuthError):
            raise ServiceUnavailableError() from None

    @staticmethod
    def _ref(client: Client, collection: str, key: str) -> Document:
        return client.collection(collection).document(key)

    @staticmethod
    def _load(
        reference: Document, model: type[Any], transaction: Transaction | None = None
    ) -> Any | None:
        snapshot = reference.get(transaction=transaction)
        if not snapshot.exists:
            return None
        data = snapshot.to_dict()
        if not isinstance(data, dict) or not set(model.model_fields).issubset(data):
            raise ServiceUnavailableError()
        try:
            return model.model_validate(data)
        except ValidationError:
            raise ServiceUnavailableError() from None

    def persist(
        self,
        principal: AuthenticatedPrincipal,
        *,
        operation_id: UUID,
        scenario_id: ScenarioID,
        outcome: SyntheticOutcome,
        attempt_id: CitizenID,
        event_ids: tuple[CitizenID, CitizenID, CitizenID],
        at: datetime,
        authorization_check: Callable[[AccountRecords, datetime], None],
    ) -> tuple[IdentityAssurance, OperationResult, bool]:
        if (
            self._app_env not in {"development", "testing"}
            or not self._demo_mode
            or self._event_retention_period != timedelta(days=30)
            or self._idempotency_retention_period != timedelta(days=30)
        ):
            # Only the approved prototype configuration may create these records.
            # Production, missing configuration, and disabled demo mode fail closed.
            raise ServiceUnavailableError()
        at = TypeAdapter(UTCTimestamp).validate_python(at)
        event_retention_until = at + self._event_retention_period
        idempotency_retention_until = at + self._idempotency_retention_period
        client = self._client()

        def callback(transaction: Transaction) -> tuple[IdentityAssurance, OperationResult, bool]:
            citizen_repository = FirestoreCitizenRepository(self._provider)
            records = citizen_repository._records(client, transaction, principal.firebase_uid)
            if records is None:
                raise ResourceNotFoundError()
            if (
                records.binding.firebase_uid != principal.firebase_uid
                or len(
                    {
                        records.binding.citizen_id,
                        records.account.citizen_id,
                        records.profile.citizen_id,
                        records.assurance.citizen_id,
                    }
                )
                != 1
            ):
                raise ServiceUnavailableError()
            transaction_now = TypeAdapter(UTCTimestamp).validate_python(self._clock())
            authorization_check(records, transaction_now)
            require_active(records)

            operation_ref = self._ref(
                client,
                Collection.VERIFICATION_OPERATIONS.value,
                _operation_document_id(records.account.citizen_id, operation_id),
            )
            existing = self._load(operation_ref, OperationResult, transaction)
            if existing is not None:
                if (
                    existing.citizen_id != records.account.citizen_id
                    or existing.operation_id != operation_id
                    or existing.scenario_id != scenario_id
                    or existing.outcome != outcome
                ):
                    raise ResourceConflictError()
                if existing.retention_until is None or existing.retention_until <= transaction_now:
                    # The key is no longer replayable after its logical TTL. While the
                    # document remains physically present, require a fresh operation ID.
                    raise ResourceConflictError()
                return records.assurance, existing, True

            assurance = records.assurance
            now = at
            source = assurance.state
            expiration_event: VerificationEvent | None = None
            if source is AssuranceStatus.SIMULATED_VERIFIED:
                if assurance.expires_at is None or assurance.expires_at > now:
                    # The approved model has no verified -> pending transition.
                    raise ResourceConflictError()
                expired = IdentityAssurance.model_validate(
                    assurance.model_dump()
                    | {
                        "state": AssuranceStatus.EXPIRED,
                        "assurance_level": 0,
                        "updated_at": now,
                        "reason_code": ReasonCode.ASSURANCE_EXPIRED,
                        "version": assurance.version + 1,
                    }
                )
                expiration_event = VerificationEvent(
                    event_id=event_ids[0],
                    citizen_id=records.account.citizen_id,
                    attempt_id=cast(CitizenID, assurance.current_attempt_id),
                    event_type=VerificationEventType.EXPIRED,
                    actor_ref=records.account.citizen_id,
                    occurred_at=now,
                    from_state=AssuranceStatus.SIMULATED_VERIFIED,
                    to_state=AssuranceStatus.EXPIRED,
                    reason_code=ReasonCode.ASSURANCE_EXPIRED,
                    request_id=operation_id,
                    retention_until=event_retention_until,
                )
                source = AssuranceStatus.EXPIRED
                assurance = expired
            elif source not in {
                AssuranceStatus.UNVERIFIED,
                AssuranceStatus.REJECTED,
                AssuranceStatus.EXPIRED,
                AssuranceStatus.REVOKED,
            }:
                raise ResourceConflictError()

            # The pending transition is represented in the append-only event log. The
            # outcome and final assurance are committed in the same transaction.
            start_event_id = event_ids[1] if expiration_event is not None else event_ids[0]
            result_event_id = event_ids[-1] if expiration_event is not None else event_ids[1]
            start = VerificationEvent(
                event_id=start_event_id,
                citizen_id=records.account.citizen_id,
                attempt_id=attempt_id,
                event_type=VerificationEventType.STARTED,
                actor_ref=records.account.citizen_id,
                occurred_at=now,
                from_state=source,
                to_state=AssuranceStatus.PENDING,
                request_id=operation_id,
                retention_until=event_retention_until,
            )
            accepted = outcome is SyntheticOutcome.ACCEPTED
            if accepted:
                issued = IdentityAssurance.simulated(
                    citizen_id=records.account.citizen_id, attempt_id=attempt_id, at=now
                )
                final = IdentityAssurance.model_validate(
                    issued.model_dump() | {"version": assurance.version + 1}
                )
                event_type = VerificationEventType.SIMULATED_ACCEPTED
                reason = ReasonCode.SYNTHETIC_ACCEPTED
            else:
                final = IdentityAssurance(
                    citizen_id=records.account.citizen_id,
                    state=AssuranceStatus.REJECTED,
                    evidence_class=VerificationProvenance.SIMULATED,
                    assurance_level=0,
                    current_attempt_id=attempt_id,
                    provider_code="synthetic_demo",
                    provider_version="1",
                    policy_version="1",
                    reason_code=ReasonCode.SYNTHETIC_REJECTED,
                    simulation_metadata=SIMULATION_METADATA,
                    updated_at=now,
                    version=assurance.version + 1,
                )
                event_type = VerificationEventType.REJECTED
                reason = ReasonCode.SYNTHETIC_REJECTED
            finish = VerificationEvent(
                event_id=result_event_id,
                citizen_id=records.account.citizen_id,
                attempt_id=attempt_id,
                event_type=event_type,
                actor_ref=records.account.citizen_id,
                occurred_at=now,
                from_state=AssuranceStatus.PENDING,
                to_state=final.state,
                reason_code=reason,
                request_id=operation_id,
                retention_until=event_retention_until,
            )
            result = OperationResult(
                event_id=result_event_id,
                citizen_id=records.account.citizen_id,
                attempt_id=attempt_id,
                event_type=event_type,
                actor_ref=records.account.citizen_id,
                occurred_at=now,
                from_state=AssuranceStatus.PENDING,
                to_state=final.state,
                reason_code=reason,
                operation_id=operation_id,
                scenario_id=scenario_id,
                outcome=outcome,
                issued_at=final.issued_at,
                expires_at=final.expires_at,
                request_id=operation_id,
                retention_until=idempotency_retention_until,
            )
            assurance_ref = self._ref(
                client, Collection.ASSURANCE.value, str(records.account.citizen_id)
            )
            # All reads above precede writes. A verified result, two events and its
            # idempotency record commit or roll back together.
            transaction.set(assurance_ref, final.to_firestore())
            events = ([expiration_event] if expiration_event is not None else []) + [start, finish]
            for event in events:
                transaction.create(
                    self._ref(client, Collection.VERIFICATION_EVENTS.value, str(event.event_id)),
                    event.to_firestore(),
                )
            transaction.create(operation_ref, result.to_firestore())
            return final, result, False

        try:
            return self._runner(client, callback)
        except (
            ResourceConflictError,
            PermissionDeniedError,
            ResourceNotFoundError,
            ServiceUnavailableError,
        ):
            raise
        except db_errors.AlreadyExists:
            raise ResourceConflictError() from None
        except db_errors.NotFound:
            raise ResourceNotFoundError() from None
        except (db_errors.GoogleAPICallError, db_errors.RetryError, GoogleAuthError):
            raise ServiceUnavailableError() from None

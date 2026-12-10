"""Owner-scoped demonstration wallet projections over existing application data."""

from datetime import UTC, datetime
from typing import Literal

from app.core.exceptions import PermissionDeniedError, ResourceNotFoundError
from app.modules.applications.models import ApplicationDraft
from app.modules.applications.repository import ApplicationDraftRepository
from app.modules.documents.models import DocumentChecklistStatus, DocumentReferenceKind
from app.modules.forms.service import FormService
from app.modules.identity.models import IdentityAssurance
from app.modules.submission.service import (
    SimulatedReceiptResponse,
)
from app.shared.schemas.domain import (
    AssuranceStatus,
    CitizenID,
    DomainModel,
    PositiveVersion,
    SupportedLanguage,
    UTCTimestamp,
    VerificationProvenance,
)


class WalletAssuranceSummary(DomainModel):
    state: AssuranceStatus
    evidence_class: VerificationProvenance
    assurance_level: int
    expires_at: UTCTimestamp | None
    is_current_synthetic: bool
    disclaimer: str


class WalletDocumentItem(DomainModel):
    draft_id: str
    service_id: str
    document_id: str
    reference_id: str
    kind: Literal[DocumentReferenceKind.SYNTHETIC_SAMPLE]
    created_at: UTCTimestamp
    expires_at: UTCTimestamp | None
    is_expired: bool


class DemonstrationWalletResponse(DomainModel):
    is_demo: Literal[True] = True
    label: Literal["DEMONSTRATION WALLET — NOT AN OFFICIAL DIGITAL IDENTITY"] = (
        "DEMONSTRATION WALLET — NOT AN OFFICIAL DIGITAL IDENTITY"
    )
    assurance: WalletAssuranceSummary
    receipts: tuple[SimulatedReceiptResponse, ...]
    documents: tuple[WalletDocumentItem, ...]
    disclaimer: str


class WalletDocumentRemovalRequest(DomainModel):
    expected_version: PositiveVersion


class WalletDocumentRemovalResponse(DomainModel):
    draft_id: str
    draft_version: PositiveVersion
    removed_reference_id: str
    disclaimer: str


_WALLET_DISCLAIMER = {
    "en": (
        "Demonstration wallet only. It is not an official identity wallet, and its "
        "receipts and document references are synthetic."
    ),
    "si": "නිරූපණ මුදල් පසුම්බියක් පමණි. මෙය නිල අනන්‍යතා මුදල් පසුම්බියක් නොවේ; ලදුපත් සහ ලේඛන යොමු කෘත්‍රිම වේ.",
    "ta": (
        "விளக்கப் பணப்பை மட்டுமே. இது அதிகாரப்பூர்வ அடையாளப் பணப்பை அல்ல; "
        "ரசீதுகளும் ஆவணக் குறிப்புகளும் செயற்கையானவை."
    ),
}
_ASSURANCE_DISCLAIMER = {
    "en": "This is synthetic identity assurance, not government identity verification.",
    "si": "මෙය කෘත්‍රිම අනන්‍යතා සහතික කිරීමකි; රජයේ අනන්‍යතා තහවුරු කිරීමක් නොවේ.",
    "ta": "இது செயற்கை அடையாள உறுதிப்பாடு; அரசாங்க அடையாளச் சரிபார்ப்பு அல்ல.",
}


class DemonstrationWalletService:
    def __init__(self, repository: ApplicationDraftRepository, forms: FormService) -> None:
        self._repository = repository
        self._forms = forms

    def get(
        self,
        owner_id: CitizenID,
        assurance: IdentityAssurance,
        language: SupportedLanguage,
    ) -> DemonstrationWalletResponse:
        if assurance.citizen_id != owner_id:
            raise PermissionDeniedError()
        now = datetime.now(UTC)
        receipt_items = self._repository.list_submissions(owner_id)
        draft_items = self._repository.list(owner_id)[:100]
        documents: list[WalletDocumentItem] = []
        for draft in draft_items:
            service_id = self._forms.get_template(
                draft.template_id, draft.template_version
            ).service_id
            for progress in draft.document_progress:
                reference = progress.reference
                if (
                    reference is None
                    or reference.kind is not DocumentReferenceKind.SYNTHETIC_SAMPLE
                ):
                    continue
                documents.append(
                    WalletDocumentItem(
                        draft_id=draft.draft_id,
                        service_id=service_id,
                        document_id=reference.document_id,
                        reference_id=reference.reference_id,
                        kind=DocumentReferenceKind.SYNTHETIC_SAMPLE,
                        created_at=reference.created_at,
                        expires_at=reference.expires_at,
                        is_expired=reference.expires_at is not None and reference.expires_at <= now,
                    )
                )
        documents.sort(key=lambda item: item.created_at, reverse=True)
        language_code = language.value
        assurance_current = bool(
            assurance.state is AssuranceStatus.SIMULATED_VERIFIED
            and assurance.evidence_class is VerificationProvenance.SIMULATED
            and assurance.assurance_level == 2
            and assurance.expires_at is not None
            and assurance.expires_at > now
            and assurance.revoked_at is None
        )
        return DemonstrationWalletResponse(
            assurance=WalletAssuranceSummary(
                state=assurance.state,
                evidence_class=assurance.evidence_class,
                assurance_level=assurance.assurance_level,
                expires_at=assurance.expires_at,
                is_current_synthetic=assurance_current,
                disclaimer=_ASSURANCE_DISCLAIMER[language_code],
            ),
            receipts=tuple(
                SimulatedReceiptResponse.from_domain(receipt) for receipt in receipt_items
            ),
            documents=tuple(documents),
            disclaimer=_WALLET_DISCLAIMER[language_code],
        )

    def remove_document_reference(
        self,
        owner_id: CitizenID,
        draft_id: str,
        document_id: str,
        reference_id: str,
        *,
        expected_version: int,
    ) -> ApplicationDraft:
        draft = self._repository.get(owner_id, draft_id)
        if draft is None:
            raise ResourceNotFoundError()
        current = next(
            (item for item in draft.document_progress if item.document_id == document_id), None
        )
        if (
            current is None
            or current.reference is None
            or current.reference.kind is not DocumentReferenceKind.SYNTHETIC_SAMPLE
            or current.reference.reference_id != reference_id
        ):
            raise ResourceNotFoundError()
        replacement = current.model_copy(
            update={
                "status": DocumentChecklistStatus.MISSING,
                "reference": None,
                "sample_extraction": None,
            }
        )
        progress = {item.document_id: item for item in draft.document_progress if item.document_id}
        progress[document_id] = replacement
        updated = self._repository.update_document_progress(
            owner_id,
            draft_id,
            expected_version=expected_version,
            document_progress=tuple(progress[key] for key in sorted(progress)),
        )
        return updated

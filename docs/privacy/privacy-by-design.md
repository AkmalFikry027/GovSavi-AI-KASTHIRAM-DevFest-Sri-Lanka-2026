# Privacy by Design

> **Implementation Status:** **Proposed Privacy Architecture (Not Yet Implemented).** This document defines mandatory privacy-by-design controls for future GovSavi implementation under the `privacy` module and supporting layers.

## 1. Core Privacy Philosophy

GovSavi serves citizens who may have limited digital literacy or depend on assisted workflows. Privacy controls must be **protective by default**, **minimal in collection**, **transparent in Sinhala, Tamil, and English**, and **enforced server-side**.

## 2. Data Minimization and Identifier Hygiene

- **Collect only what is necessary:** Public service discovery (`catalog`, `knowledge`, `journeys`) must function without requiring citizen identity verification or unnecessary personal attributes.
- **Random internal identifiers:** Citizen records must use randomly generated internal identifiers (`citizen_id` / opaque UUIDs).
- **Never expose NIC numbers as public identifiers:** National Identity Card (NIC) numbers must never be used as Firestore document IDs, URL path parameters, public API identifiers, or log fields.
- **Application-level protection for sensitive fields:** Sensitive identity and contact attributes require appropriate application-level protection (e.g., field-level encryption/tokenization or strict compartmentalization) before persistence.
- **Separate raw documents from Firestore:** Raw identity document images and uploaded files must never be stored in Cloud Firestore; they belong in access-controlled object storage via `integrations/storage/` with short-lived access patterns and strict lifecycle rules.

## 3. Purpose Limitation and Consent Management

Managed through `backend/app/modules/privacy/`:

- **Explicit processing purposes:** Every personal data collection or external service sharing action must be tied to a declared, documented processing purpose.
- **Granular consent tracking:** Consent records must track purpose, versioned notice text, language (`si`/`ta`/`en`), timestamp, and actor (citizen or authorized delegate where permitted).
- **Personal data sharing permissions:** Personal information must not be shared across external services or downstream agencies without explicit citizen authorization and applicable verification checks.
- **Accessible consent UX:** Consent prompts must use plain, culturally appropriate language with voice/TTS support so elderly and low-literacy users understand what they are approving.

## 4. Citizen Data Rights and Lifecycle Governance

- **Data access requests:** Citizens must be able to request and receive a clear summary/export of their stored personal data through authenticated `privacy` endpoints.
- **Retention policies:** Data categories (conversation transcripts, draft forms, verification artifacts, notifications, audit logs) must have defined retention periods enforced by controlled background workers (`backend/app/workers/`).
- **Eligible deletion requests:** Citizens must be able to request deletion of eligible personal data, balanced cleanly with mandatory legal/security `audit` integrity requirements (where audit entries retain pseudonymous/minimal references rather than raw PII).
- **Revocable assisted delegation (`delegation`):** When a trusted representative assists a citizen, permissions must be purpose-scoped, time-limited, and immediately revocable by the citizen.

## 5. AI and Notification Privacy Controls

- **AI data minimization:** Sensitive citizen identifiers and unnecessary personal fields must be stripped or protected before sending prompts to Google Gemini (`integrations/gemini/`).
- **Privacy-preserving notifications (`notifications`):** External push payloads must contain generic, non-sensitive prompts (e.g., "You have an update in GovSavi") rather than personal details, NIC data, or sensitive application outcomes.
- **Log and telemetry redaction:** Logs (`core/logging/`), error responses (`core/exceptions/`), and monitoring (`infrastructure/monitoring/`) must scrub PII, tokens, and document payloads.

## 6. Prototype and Testing Rules

- **Synthetic data only:** During prototype development and evaluation, only clearly labelled synthetic citizen profiles (`data/demo/citizens/`) may be used. Real NICs, real citizen documents, and biometric records are strictly prohibited.
- **Automated privacy testing:** Future implementation must include automated verification in `backend/tests/privacy/` covering consent enforcement, data minimization in AI/notification payloads, retention enforcement, and deletion workflows.

# Security Principles

> **Implementation Status:** **Security Requirements and Partial Policy Foundation.** A centralized prototype safety policy exists to gate operation categories and label simulated results. Authentication, authorization, identity verification, data protection integrations, and the other controls described here remain unimplemented.

## 1. Access Control and Backend Enforcement

- **No direct client access to sensitive records:** The Flutter mobile application (`apps/mobile/`) must never directly read or write sensitive citizen records in Cloud Firestore.
- **Authorized API gateway:** All sensitive citizen operations must pass through authorized FastAPI endpoints (`backend/app/api/v1/`).
- **Independent server-side authorization:** Because the Firebase Admin SDK bypasses Firestore Security Rules, every backend endpoint must independently verify authentication (`auth`), permissions/delegation (`delegation`), and resource ownership.
- **High-risk reauthentication:** High-risk operations (such as changing verified identity details, revoking/granting delegation, exporting personal data, deleting data, or finalizing official submissions) must require recent reauthentication.
- **Least-privilege IAM:** Backend services on Google Cloud Run and supporting workers must use least-privilege Google Cloud IAM service accounts. Service-account credentials must never be distributed to the mobile client.

## 2. Citizen Identity and Fraud Prevention Principles

The following rules govern the `auth`, `identity`, `verification`, and `fraud` modules:

1. **No official submission without appropriate identity verification:** Citizens may browse public guidance (`catalog`, `knowledge`) without legal verification, but official submissions (`submission`) require an appropriate verified identity assurance level.
2. **Authentication and legal identity verification are separate processes:** Signing in via Firebase Authentication proves control of an application account; it does not establish legal citizen identity.
3. **OTP verification alone does not establish legal identity:** Phone or email OTP verifies channel possession only.
4. **NIC format validation alone does not establish identity authenticity:** Syntactic validation prevents typos but does not prove ownership or authenticity of a National Identity Card.
5. **Authoritative evidence required:** Official identity verification requires authorized authoritative evidence from sanctioned providers (`integrations/identity_providers/`).
6. **Atomic duplicate identity prevention:** Duplicate verified identities must be prevented through atomic backend controls (Cloud Firestore transactions and a protected uniqueness registry).
7. **No AI override of verification failures:** Identity verification failures or mismatches must never be automatically overridden by AI.
8. **High-risk reauthentication:** Sensitive identity and submission actions require fresh authentication checks.
9. **Manual review for suspicious cases:** Flagged fraud risks, conflicting evidence, or anomalous activity must be routed for manual review coordination rather than silent automated approval.
10. **Accessible alternative verification methods:** Citizens who face barriers (elderly citizens, rural communities, limited digital literacy, or disability) must have accessible, assisted, or alternative verification pathways (including scoped `delegation`).
11. **Official authorization for real integrations:** Real government APIs and registries must not be integrated without formal legal/institutional authorization.
12. **Simulated prototype verification:** During prototype development, verification must use clearly labelled simulated providers and **synthetic identities only**.
13. **Zero collection of real citizen identity artifacts in prototype:** Never collect real identity documents, real NIC records, or biometric information during prototype development or testing.

## 3. Responsible AI Security Principles

The following rules govern `assistant`, `safety`, `knowledge`, `documents`, and `integrations/gemini/`:

1. **No unrestricted database access:** Google Gemini must never receive direct or unrestricted access to Cloud Firestore or citizen collections.
2. **Data minimization before AI calls:** AI requests must include only the minimum context required to fulfill the citizen's current request.
3. **Protection of sensitive citizen data:** Sensitive personal and identity attributes must be redacted, masked, or excluded prior to external AI processing wherever not strictly required.
4. **Output validation before state changes:** All AI outputs (including Gemini function calls and extracted form fields) must be strictly validated against typed schemas and deterministic business rules before affecting application state.
5. **No autonomous verification approval:** AI cannot independently approve citizen identity verification.
6. **No autonomous government submission:** AI cannot independently authorize or submit official government applications; explicit citizen confirmation and server-side verification checks are mandatory.
7. **Untrusted input boundary:** Uploaded documents, OCR/multimodal extractions, and retrieved external content must be treated as untrusted input susceptible to prompt injection or malformed content.
8. **Source-backed, versioned knowledge:** Government service guidance must come from curated, reviewed, source-backed, and versioned knowledge (`data/knowledge/`).
9. **Clear disclaimer of guidance vs. official decision:** AI-generated explanations must never be presented as official government confirmations, legal determinations, or binding approvals.
10. **Controlled backend AI interfaces:** External AI providers may only be invoked via controlled backend adapters (`backend/app/integrations/gemini/`), never directly with secrets from the mobile client.

## 4. Logging, Notifications, and Security Verification

- **PII-safe logging & monitoring:** Application logs (`core/logging/`), `audit` records, and `infrastructure/monitoring/` telemetry must never record secrets, bearer tokens, NIC numbers, or raw document contents.
- **Privacy-preserving notifications:** Push notifications (`notifications`) must avoid exposing sensitive personal details or legal statuses in lock-screen/banner payloads.
- **Security test coverage:** Automated security tests in `backend/tests/security/` must verify authentication enforcement, authorization/IDOR protection, delegation boundaries, duplicate-identity atomicity, and AI boundary controls once implementation begins.

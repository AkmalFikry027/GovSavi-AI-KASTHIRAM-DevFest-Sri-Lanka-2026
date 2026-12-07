# Security Policy

## Scope and Current Status

GovSavi is a multilingual, voice-first, AI-powered platform helping Sri Lankan citizens discover, understand, and access government services. Because the platform is designed to handle sensitive citizen workflows, security and privacy are foundational requirements.

> **Current State:** The FastAPI foundation, public liveness endpoint, typed runtime settings, centralized prototype safety policy, secure API error handling, privacy-safe request logging, and lazy Firebase/Firestore/Gemini providers are implemented. Firebase ID-token verification, typed citizen models, Firestore repository/services, deny-by-default authorization, and local prototype account/profile/simulated-assurance/deletion-request/session-revocation APIs are also implemented. These routes have mocked integration coverage; real Firebase/Firestore emulator behavior and production deployment remain unverified. Real identity verification, government transactions, Gemini requests, and Flutter authentication remain unimplemented.

## Core Security Principles

1. **Authentication vs. Legal Identity Verification:**
   - Firebase Authentication (`auth` module) verifies account login state only.
   - Verified legal citizen identity (`identity` and `verification` modules) is separate and requires authorized authoritative evidence (or clearly labelled simulated providers during prototype development).
   - OTP verification or NIC format validation alone never establishes legal identity.

2. **Server-Side Enforcement and Least Privilege:**
   - The mobile application must never directly access sensitive citizen records in Cloud Firestore.
   - Sensitive operations must pass through authorized FastAPI endpoints (`backend/app/api/v1/`).
   - Because the Firebase Admin SDK bypasses Firestore Security Rules, backend services must independently enforce authentication, authorization, resource ownership, and reauthentication for high-risk operations.
   - Backend services deployed on Google Cloud Run must operate under least-privilege Google Cloud IAM permissions.

3. **Citizen Data & Identifier Protection:**
   - Use randomly generated internal citizen identifiers; never expose NIC numbers as public document IDs or API identifiers.
   - Prevent duplicate verified identities atomically using Cloud Firestore transactions and a protected uniqueness registry (`fraud` and `identity` modules).
   - Never store raw identity document images or biometric files inside Cloud Firestore.
   - Never collect or commit real citizen PII, real NIC records, or biometric data during prototype development.

4. **Responsible AI Security:**
   - Google Gemini must never receive unrestricted database access.
   - Minimize and protect sensitive citizen data before sending context to external AI providers.
   - Treat uploaded documents and retrieved external content as untrusted input.
   - Validate AI output before it affects application state.
   - AI must never independently approve identity verification or authorize official government submissions.

5. **Secrets and Credential Hygiene:**
   - Never commit `.env` files, API keys, service-account JSON files, signing keys, or credentials.
   - Never embed service-account credentials in the Flutter mobile application.
   - Never log credentials, session tokens, or sensitive citizen data.

## Detailed Architecture References

- [Security Principles](docs/security/security-principles.md)
- [Demo Mode and Runtime Safety](docs/security/demo-mode-safety.md)
- [API Error Contract](docs/development/api-error-contract.md)
- [Cloud Integrations](docs/development/cloud-integrations.md)
- [Privacy by Design](docs/privacy/privacy-by-design.md)
- [Firestore Design Principles](docs/database/firestore-design-principles.md)
- [Backend Foundation](docs/architecture/backend-foundation.md)

## Reporting a Vulnerability or Secret Exposure

If you discover a security vulnerability, misconfiguration, or accidental secret/PII exposure in this repository:

1. **Do not** open a public GitHub issue containing exploit details, credentials, or sensitive citizen data.
2. Report the issue privately to the repository maintainers with:
   - Affected file paths or components
   - A concise description of the risk and potential impact
   - Steps to reproduce using synthetic data only
3. If credentials or API keys were accidentally exposed locally or in a commit, rotate/revoke them immediately before proceeding.

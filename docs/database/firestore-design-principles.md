# Firestore Design Principles

> **Implementation Status:** **Proposed Database Architecture (Not Yet Implemented).** No Firestore collections, security rules, or migration scripts have been implemented yet. This document defines mandatory architectural rules for `backend/app/db/` and `infrastructure/firebase/`.

## 1. Platform Role and Access Model

1. **Primary database:** **Cloud Firestore** is the confirmed primary application database for GovSavi. Alternative relational or external database engines (such as Neon PostgreSQL, SQLAlchemy, or Alembic) must not be introduced.
2. **Authentication vs. legal identity:** Firebase Authentication provides account authentication (`auth`) only—never legal citizen identity verification (`identity`, `verification`).
3. **No direct mobile access to sensitive records:** The Flutter mobile application (`apps/mobile/`) must not directly read or write sensitive citizen records in Firestore.
4. **Authorized FastAPI gateway:** All sensitive read/write operations must pass through authorized FastAPI endpoints (`backend/app/api/v1/`).
5. **Least-privilege Google Cloud IAM:** Backend services accessing Firestore (Cloud Run services and workers) must use least-privilege Google Cloud IAM roles scoped strictly to required operations.
6. **Independent backend authorization:** Because the **Firebase Admin SDK bypasses Firestore Security Rules**, backend endpoints and module services must independently enforce authentication, resource ownership, delegation scope, and reauthentication checks on every request.
7. **Restrictive Firestore Security Rules:** Firestore Security Rules (`infrastructure/firebase/`) must restrict unauthorized client access (default-deny for sensitive collections, permitting at most strictly scoped non-sensitive client reads if explicitly required).

## 2. Environments, Emulators, and Prototype Data

8. **Environment isolation:** Maintain strictly separate Google Cloud / Firebase projects and configurations for **development**, **testing**, and **production** environments.
9. **Local development with Firebase Emulator Suite:** Use the Firebase Emulator Suite for local development and automated integration/security/privacy testing (`backend/tests/`), avoiding connections to shared or production cloud databases during local work.
10. **Synthetic data only:** Use synthetic citizen data (`data/demo/`) exclusively during prototype development and testing. Never store real citizen PII, real NIC numbers, or biometric records in development/test Firestore instances.

## 3. Identifiers, Field Protection, and Uniqueness

11. **Random internal citizen identifiers:** Identify citizen records using randomly generated, opaque internal identifiers (e.g., random UUIDs).
12. **Never expose NIC numbers as identifiers:** National Identity Card (NIC) numbers must **never** be used as Firestore document IDs, collection keys, or public API path/query identifiers.
13. **Application-level protection for sensitive fields:** Sensitive citizen and identity attributes require appropriate application-level protection (such as encryption, keyed hashing for protected lookup registries, and strict field compartmentalization) prior to persistence.
14. **Atomic duplicate identity prevention:** Preventing duplicate verified citizen identities must use **atomic Firestore transactions** combined with a **protected uniqueness registry** (coordinated by `identity` and `fraud`) so concurrent verification attempts cannot create duplicate verified identity records.

## 4. Schema Governance and Storage Boundaries

15. **Versioned and documented schemas:** Every Firestore collection and document schema must include explicit schema versioning (e.g., `schema_version`) and be documented before implementation.
16. **Controlled, versioned migrations:** Future schema updates must be executed through controlled, idempotent, versioned migration scripts (`backend/scripts/` and `backend/app/db/`), never ad-hoc manual edits in production.
17. **No raw documents or biometrics in Firestore:** Firestore is **not** a storage location for raw identity document images, PDFs, audio recordings, or biometric files. Binary document artifacts must reside in access-controlled object storage (`integrations/storage/`), with Firestore holding only minimized, protected metadata references.

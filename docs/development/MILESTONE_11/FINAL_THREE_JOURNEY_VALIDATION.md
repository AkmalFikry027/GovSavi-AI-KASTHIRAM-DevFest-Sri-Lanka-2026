# Final Three Journey Validation

TestClient catalogue, Life Navigator detection and Journey Preview requests were exercised in both backend copies. All returned HTTP 200 using synthetic/demo fixtures.

| Scenario | Catalogue / Life Navigator | Journey Preview | Safety result |
|---|---|---|---|
| Birth certificate copy (`srv_birth_certificate_copy`) | Catalogue 200; birth recommendation returned | 200; 4 steps, 0 documents, `required_documents` missing, `persistent=false` | No document requirement invented; demo disclaimer/provenance retained |
| Ordinary passport (`srv_passport_ordinary`) | Catalogue 200; travel detection returned passport and NIC IDs | 200; 4 steps, 3 fixture documents, `persistent=false` | Demo fixture only. GovAI has no authoritative linked knowledge and remains fail-closed for critical application questions |
| Civil-service retirement pension (`srv_senior_pension`) | Catalogue 200; retirement matching returned pension ID | 200; 4 steps, 0 documents, `required_documents` missing, `persistent=false` | Fixture is `unverified` and demo; no age-based eligibility inferred |

Validation levels: backend TestClient API integration passed in root and primary. Backend unit/API full suites passed (root **843 passed, 10 skipped**; primary **897 passed, 10 skipped**). Mobile repository/model tests exist in source but Flutter automated tests have not run pending hosted workflow. Mobile source reviewed. No real device/emulator walkthrough occurred.

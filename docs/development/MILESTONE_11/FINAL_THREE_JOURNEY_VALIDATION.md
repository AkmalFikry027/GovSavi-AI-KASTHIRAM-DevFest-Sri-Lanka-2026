# Final Three Journey Validation

The API scenarios were exercised through TestClient in both backend copies with synthetic/demo data. The Flutter feature repositories/models/widgets were tested under hosted Flutter CI, but no mobile client was connected to a running backend and no physical device/emulator walkthrough was performed.

| Scenario | Backend API integration (both copies) | Journey result | Safety outcome |
|---|---|---|---|
| Birth certificate copy (`srv_birth_certificate_copy`) | Catalogue and Life Navigator request returned 200; Journey Preview returned 200 | Four demo steps, zero documents, `required_documents` identified as missing; `persistent=false` | No document requirements invented; demo disclaimer/provenance retained |
| Ordinary passport (`srv_passport_ordinary`) | Catalogue and Life Navigator request returned 200; Journey Preview returned 200 | Four demo steps, three fixture documents; provenance retained; `persistent=false` | GovAI stays fail-closed because no reviewed passport knowledge record is linked to the canonical catalogue ID |
| Civil-service retirement pension (`srv_senior_pension`) | Catalogue and Life Navigator request returned 200; Journey Preview returned 200 | Four demo steps, zero documents, `required_documents` missing; `persistent=false` | `unverified`/demo status retained; no age-based eligibility inferred |

Validation levels:

- Backend unit and API integration: both complete suites passed (embedded/root **843 passed, 10 skipped**; primary **897 passed, 10 skipped**). Three journey API scenarios passed through TestClient in both copies.
- Mobile source/model/repository/widget automated tests: hosted Flutter CI passed **78 tests**.
- Mobile/backend live end-to-end and real device/emulator checks: not run. The default app stays mock-first with live integration flags disabled.

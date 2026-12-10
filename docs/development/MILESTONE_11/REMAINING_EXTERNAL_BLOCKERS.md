# Remaining External Blockers

- Flutter SDK commands depend on hosted CI; local Flutter/Dart are unavailable. CI automation does not replace device/emulator walkthrough.
- Human review of Sinhala/Tamil translations and accessibility behavior (screen readers, scaling, contrast, assistive alternatives) remains needed.
- No authoritative reviewed passport knowledge document/reference exists; GovAI must stay fail-closed until evidence is supplied.
- Firebase/Auth/Firestore emulator scenarios were skipped; production Firebase, Firestore, Gemini and Cloud Run behavior was not tested.
- Root scaffold validator retains the existing ignored Gradle `9.9.3/expanded` placeholder failure. It was not modified.
- Catalogue entries are demo fixtures and do not represent government approval or live official procedures.
- Receiving teammate must review feature branch and integrate it into team target branch through their process.

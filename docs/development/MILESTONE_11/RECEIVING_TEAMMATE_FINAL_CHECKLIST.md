# Receiving Teammate Final Checklist

- Review `feature/govai-assistant-api` through the final Milestone 11 documentation commit and `feature/milestone02-journey-planner` at `0f1488c57a126b305734b7d051acb82ca84063e3`; confirm each remote branch hash before integrating.
- Review embedded Journey Preview at `/api/v1/journeys/preview`, its catalogue projection, guest access, non-persistence, metadata and safe errors.
- Confirm final hosted CI run [48473602791](https://github.com/AkmalFikry027/GovSavi-AI-KASTHIRAM-DevFest-Sri-Lanka-2026/actions/runs/48473602791) is green; its 78 Flutter tests and APK build are not a device walkthrough.
- On a device/emulator, exercise birth certificate copy, ordinary passport and pension flows in demo/mock mode; review loading, empty/error states, language display, screen-reader/scaling behavior and navigation.
- Keep GovAI passport answers fail-closed until a reviewed, version-bound authoritative source record with a canonical catalogue reference and supported language segments is supplied.
- Keep production integrations disabled until Firebase/Firestore/Gemini/Cloud Run behavior is explicitly approved and validated.
- Obtain human Sinhala/Tamil translation and accessibility review.
- Integrate branches into `dev`/`main` only through the team's review process. Exclude the pre-existing root README/master-handover edits and untracked Milestone 06–09/progress docs unless separately authorized.

# Final Teammate Handover

## Repository layout

The repository is `/Users/kajanthinivijayakumar/Documents/Projects/GovSavi`.
`apps/mobile/` is Flutter. The embedded `backend/` is used by root Compose and
CI. `/Users/kajanthinivijayakumar/Documents/Projects/GovSavi-milestone02` is a
linked worktree on `feature/milestone02-journey-planner` and is the primary
backend development copy. The branches are divergent and dirty; preserve both.

## APIs and important behavior

See `FINAL_API_CONTRACT_VERIFICATION.md`. Primary backend includes the catalogue,
assistant, Life Navigator, and Journey Preview endpoints. Embedded backend has
catalogue, assistant and Life Navigator but no Journey Preview. The mobile
repositories are source-aligned to primary; all three live feature flags default
false. Do not enable them until root backend reconciliation and Flutter runtime
checks are complete.

## Validation commands

Backend from `backend/`: `./.venv/bin/python -m pytest -p no:cacheprovider -q`,
`./.venv/bin/python -m ruff check app tests`,
`./.venv/bin/python -m ruff format --check app tests`, and
`./.venv/bin/python -m mypy --cache-dir=/tmp/govsavi-mypy-cache app`.
Run scaffold validation and `git diff --check` from the corresponding repo root.

Flutter from `apps/mobile/`: resolve dependencies, run Dart format, `flutter
analyze`, `flutter test`, and `flutter build apk --debug` in an SDK-enabled
environment. These were not run locally.

## Next actions

1. Review commits and feature-branch pushes without merging to `dev`/`main`.
2. Obtain separate approval for file-by-file reconciliation of embedded and
   primary backend implementations, then add and test Journey Preview in the
   root backend if accepted.
3. Run the exact reviewed Flutter snapshot in SDK-enabled CI and exercise the
   three user flows on a device/emulator.
4. Review Sinhala/Tamil translations and accessibility with human/runtime
   checks.
5. Keep Firebase, Firestore, Gemini and Cloud Run production behavior labeled
   unverified until authorized environment testing occurs.

No production credentials or real citizen data should be used for handover
testing. No production deployment or branch merge has been performed.

# Flutter CI Validation Report

The root `.github/workflows/ci.yml` defines `flutter-mobile` on `ubuntu-latest`, uses `subosito/flutter-action@v2` on stable, and runs pub resolution, Dart formatting, `flutter analyze`, `flutter test`, and debug APK build from `apps/mobile`. The selected stable runner was Flutter 3.50.2. The job uses no production secrets. Its stable channel is not pinned to an exact release.

Local `flutter`/`dart` executables are absent. Hosted run [48453764571](https://github.com/AkmalFikry027/GovSavi-AI-KASTHIRAM-DevFest-Sri-Lanka-2026/actions/runs/48453764571) passed backend container/security and scaffold jobs, but Flutter dependency solving failed because Flutter localizations required `intl ^0.20.3` while the app requested `^0.19.0`. Commit `c273840` raised the existing constraint to `^0.20.3`.

Run [48454149604](https://github.com/AkmalFikry027/GovSavi-AI-KASTHIRAM-DevFest-Sri-Lanka-2026/actions/runs/48454149604) then resolved dependencies and failed the formatter check. The runner reported 30 Dart files needing formatting. A temporary artifact-export job in run [48454621177](https://github.com/AkmalFikry027/GovSavi-AI-KASTHIRAM-DevFest-Sri-Lanka-2026/actions/runs/48454621177) passed and produced the official Dart formatter patch; the patch was applied to those 30 Dart files. The temporary CI job/workflow is being removed from the final tree. The standard Flutter analyze, tests, and APK build have not yet passed on the formatted snapshot; a final CI run is required.

Even a green hosted Flutter job proves automated SDK checks/build only; it does not prove device/emulator journeys or production backend connectivity.

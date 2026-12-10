"""Exercise generated-directory pruning and required-source detection."""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = REPOSITORY_ROOT / "scripts" / "validate_scaffold.sh"


def _bash_executable() -> str:
    if os.name == "nt":
        candidates = (
            Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
            / "Git"
            / "bin"
            / "bash.exe",
            Path(r"C:\Program Files (x86)\Git\bin\bash.exe"),
        )
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
    executable = shutil.which("bash")
    if executable is None:
        raise RuntimeError("Bash is required for scaffold validator regression tests")
    return executable


def _required_directories(script: str) -> set[str]:
    paths = {
        path
        for block in re.findall(r"required_dirs(?:\+)?=\((.*?)\)", script, re.DOTALL)
        for path in re.findall(r'"([^"$]+)"', block)
        if path and not path.startswith("./")
    }
    for array_name, prefix in (
        ("features", "apps/mobile/lib/features"),
        ("modules", "backend/app/modules"),
    ):
        match = re.search(rf"{array_name}=\(\s*(.*?)\s*\)", script, re.DOTALL)
        assert match is not None
        values = re.sub(r"#.*", "", match.group(1)).split()
        paths.update(f"{prefix}/{value}" for value in values)
    for service in ("immigration", "inland_revenue", "registrar_general", "pensions"):
        for language in ("en", "si", "ta"):
            paths.add(f"data/knowledge/{service}/{language}")
    return paths


def _run_validator(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_bash_executable(), str(VALIDATOR), str(root)],
        capture_output=True,
        check=False,
        text=True,
    )


def _create_scaffold_fixture(root: Path) -> None:
    script = VALIDATOR.read_text(encoding="utf-8")
    for directory in _required_directories(script):
        (root / directory).mkdir(parents=True, exist_ok=True)
    (root / ".gitignore").write_text("", encoding="utf-8")
    (root / "README.md").write_text("fixture", encoding="utf-8")
    all_directories = sorted(
        (path for path in root.rglob("*") if path.is_dir()),
        key=lambda path: len(path.parts),
        reverse=True,
    )
    for directory in all_directories:
        if not any(child.is_dir() for child in directory.iterdir()):
            (directory / ".gitkeep").write_bytes(b"")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="govsavi-scaffold-") as temporary:
        root = Path(temporary)
        _create_scaffold_fixture(root)
        for generated in (
            "apps/mobile/.pub-cache/hosted/pkg/example/api",
            "apps/mobile/.dart_tool/flutter_build/generated",
            "apps/mobile/android/.gradle/caches/9.5/expanded",
            "apps/mobile/android/.kotlin/sessions/generated",
            "apps/mobile/windows/flutter/ephemeral/.plugin_symlinks/example",
            "apps/mobile/ios/Flutter/ephemeral/.symlinks/plugins/example",
            "apps/mobile/build/app/outputs",
            "backend/app/__pycache__/nested",
        ):
            (root / generated).mkdir(parents=True, exist_ok=True)

        valid = _run_validator(root)
        if valid.returncode != 0:
            raise SystemExit(f"Generated-cache fixture unexpectedly failed:\n{valid.stderr}")

        shutil.rmtree(root / "apps/mobile/lib/core/network")
        invalid = _run_validator(root)
        expected = "Missing required directory: apps/mobile/lib/core/network"
        if invalid.returncode == 0 or expected not in invalid.stderr:
            raise SystemExit(
                "Validator did not reject a missing required source directory; "
                f"exit={invalid.returncode}, stderr={invalid.stderr!r}"
            )
    print("Scaffold validator generated-cache and required-source regression checks passed.")


if __name__ == "__main__":
    main()

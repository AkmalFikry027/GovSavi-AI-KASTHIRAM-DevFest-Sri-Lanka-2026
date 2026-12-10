#!/usr/bin/env python3
"""Synthetic Trivy JSON fixtures for the GovSavi security gate."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

GATE = Path(__file__).with_name("trivy_security_gate.py")


def report_with(vulnerabilities: list[dict[str, object]]) -> dict[str, object]:
    return {
        "SchemaVersion": 2,
        "ArtifactType": "container_image",
        "Results": [
            {
                "Target": "fixture",
                "Class": "os-pkgs",
                "Type": "debian",
                "Vulnerabilities": vulnerabilities,
            }
        ],
    }


def vulnerability(
    severity: str, vulnerability_id: str, fixed_version: str | None = None
) -> dict[str, object]:
    return {
        "VulnerabilityID": vulnerability_id,
        "PkgName": "fixture-package",
        "InstalledVersion": "1.0.0",
        "FixedVersion": fixed_version,
        "Severity": severity,
        "Status": "affected" if fixed_version is None else "fixed",
    }


class TrivySecurityGateTests(unittest.TestCase):
    def run_gate(self, fixture: object) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(GATE), "-"],
            capture_output=True,
            check=False,
            input=json.dumps(fixture),
            text=True,
        )

    def run_gate_text(self, report_text: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(GATE), "-"],
            capture_output=True,
            check=False,
            input=report_text,
            text=True,
        )

    def test_clean_report_passes(self) -> None:
        result = self.run_gate(report_with([]))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Security gate passed", result.stdout)

    def test_critical_finding_fails(self) -> None:
        result = self.run_gate(report_with([vulnerability("CRITICAL", "CVE-2099-0001")]))

        self.assertEqual(result.returncode, 1)
        self.assertIn("CRITICAL findings", result.stdout)

    def test_fixable_high_finding_fails(self) -> None:
        result = self.run_gate(report_with([vulnerability("HIGH", "CVE-2099-0002", "2.0.0")]))

        self.assertEqual(result.returncode, 1)
        self.assertIn("Fixable HIGH findings", result.stdout)
        self.assertIn("-> 2.0.0", result.stdout)

    def test_unfixed_high_is_reported_for_owner_review(self) -> None:
        result = self.run_gate(report_with([vulnerability("HIGH", "CVE-2099-0003")]))

        self.assertEqual(result.returncode, 0)
        self.assertIn("Unfixed HIGH findings require owner risk review", result.stdout)
        self.assertIn("CVE-2099-0003", result.stdout)

    def test_malformed_report_fails_closed(self) -> None:
        result = self.run_gate({"SchemaVersion": 2, "Results": "not-an-array"})

        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid Trivy report", result.stderr)

    def test_invalid_json_fails_closed(self) -> None:
        result = self.run_gate_text("{not valid JSON")

        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid Trivy report", result.stderr)


if __name__ == "__main__":
    unittest.main()

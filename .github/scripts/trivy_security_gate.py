#!/usr/bin/env python3
"""Apply the GovSavi Trivy vulnerability policy to a Trivy JSON report."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any


class ReportFormatError(ValueError):
    """Raised when a Trivy report does not match the expected JSON shape."""


def load_findings(report_path: Path) -> list[dict[str, Any]]:
    try:
        report_text = (
            sys.stdin.read() if str(report_path) == "-" else report_path.read_text(encoding="utf-8")
        )
        report = json.loads(report_text)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ReportFormatError(f"cannot read valid JSON report: {error}") from error

    if not isinstance(report, dict) or report.get("SchemaVersion") != 2:
        raise ReportFormatError("expected a Trivy JSON object with SchemaVersion 2")

    results = report.get("Results")
    if not isinstance(results, list):
        raise ReportFormatError("expected Results to be an array")

    findings: list[dict[str, Any]] = []
    for result_index, result in enumerate(results):
        if not isinstance(result, dict):
            raise ReportFormatError(f"Results[{result_index}] must be an object")

        vulnerabilities = result.get("Vulnerabilities")
        if vulnerabilities is None:
            continue
        if not isinstance(vulnerabilities, list):
            raise ReportFormatError(
                f"Results[{result_index}].Vulnerabilities must be an array or null"
            )

        for finding_index, finding in enumerate(vulnerabilities):
            location = f"Results[{result_index}].Vulnerabilities[{finding_index}]"
            if not isinstance(finding, dict):
                raise ReportFormatError(f"{location} must be an object")
            if (
                not isinstance(finding.get("VulnerabilityID"), str)
                or not finding["VulnerabilityID"].strip()
            ):
                raise ReportFormatError(f"{location}.VulnerabilityID must be a non-empty string")
            severity = finding.get("Severity")
            if not isinstance(severity, str) or severity not in {
                "UNKNOWN",
                "LOW",
                "MEDIUM",
                "HIGH",
                "CRITICAL",
            }:
                raise ReportFormatError(f"{location}.Severity is missing or invalid")
            fixed_version = finding.get("FixedVersion")
            if fixed_version is not None and not isinstance(fixed_version, str):
                raise ReportFormatError(f"{location}.FixedVersion must be a string or null")

            findings.append(finding)

    return findings


def _describe(finding: dict[str, Any]) -> str:
    package = finding.get("PkgName") or "<unknown package>"
    installed = finding.get("InstalledVersion") or "<unknown version>"
    fixed = finding.get("FixedVersion")
    suffix = f" -> {fixed}" if isinstance(fixed, str) and fixed.strip() else " -> no fix listed"
    return f"{finding['VulnerabilityID']} {package} {installed}{suffix}"


def _has_fixed_version(finding: dict[str, Any]) -> bool:
    fixed_version = finding.get("FixedVersion")
    return isinstance(fixed_version, str) and bool(fixed_version.strip())


def evaluate(findings: list[dict[str, Any]]) -> int:
    counts = Counter(finding["Severity"] for finding in findings)
    print(
        "Vulnerability counts:",
        ", ".join(f"{key}={counts[key]}" for key in sorted(counts)) or "none",
    )

    critical = [finding for finding in findings if finding["Severity"] == "CRITICAL"]
    high = [finding for finding in findings if finding["Severity"] == "HIGH"]
    fixable_high = [finding for finding in high if _has_fixed_version(finding)]
    unfixed_high = [finding for finding in high if not _has_fixed_version(finding)]

    if critical:
        print("CRITICAL findings:")
        for finding in critical:
            print(f"  {_describe(finding)}")
    if fixable_high:
        print("Fixable HIGH findings:")
        for finding in fixable_high:
            print(f"  {_describe(finding)}")
    if unfixed_high:
        print("Unfixed HIGH findings require owner risk review:")
        for finding in unfixed_high:
            print(f"  {_describe(finding)}")

    if critical or fixable_high:
        print(
            "Security gate failed: CRITICAL findings and HIGH findings with a listed "
            "FixedVersion require remediation or explicit owner disposition."
        )
        return 1

    print("Security gate passed; any unfixed HIGH findings remain for owner risk review.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(f"Usage: {Path(sys.argv[0]).name} TRIVY_REPORT.json|-", file=sys.stderr)
        return 2

    try:
        findings = load_findings(Path(args[0]))
    except ReportFormatError as error:
        print(f"ERROR: invalid Trivy report: {error}", file=sys.stderr)
        return 2

    return evaluate(findings)


if __name__ == "__main__":
    raise SystemExit(main())

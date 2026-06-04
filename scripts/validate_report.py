#!/usr/bin/env python3
"""Validate review-deep-strict report.json."""
from __future__ import annotations

import argparse, json, sys
from pathlib import Path

VALID_STATUS = {"PASS", "FAIL_FINDINGS", "FAIL_COVERAGE", "BLOCKED"}
VALID_SEV = {"P0", "P1", "P2", "P3"}
VALID_CLASS = {"NEW", "PRE_EXISTING", "UNKNOWN"}


def required_scope_files(scope: dict) -> set[str]:
    return {f.get("path") for f in scope.get("files", []) if f.get("path")}


def reviewer_has_complete_coverage(reviewer: dict, required: set[str]) -> bool:
    if reviewer.get("status") != "complete":
        return False
    if reviewer.get("limitations"):
        return False
    reviewed = set(reviewer.get("files_reviewed") or [])
    return required.issubset(reviewed)


def expected_status(scope: dict, reviewers: list[dict], findings: list[dict]) -> str:
    if scope.get("status") == "blocked":
        return "BLOCKED"
    required = required_scope_files(scope)
    if not reviewers or any(not reviewer_has_complete_coverage(r, required) for r in reviewers):
        return "FAIL_COVERAGE"
    if any(f.get("severity") in {"P0", "P1"} for f in findings):
        return "FAIL_FINDINGS"
    return "PASS"


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    if data.get("schema_version") != "review-deep-strict.v1":
        errors.append("schema_version must be review-deep-strict.v1")
    if data.get("tool") != "review-deep-strict":
        errors.append("tool must be review-deep-strict")
    if data.get("status") not in VALID_STATUS:
        errors.append("status must be one of " + ", ".join(sorted(VALID_STATUS)))
    scope = data.get("scope")
    if not isinstance(scope, dict):
        errors.append("scope must be object")
        scope = {}
    reviewers = data.get("reviewers")
    if not isinstance(reviewers, list):
        errors.append("reviewers must be list")
        reviewers = []
    for i, r in enumerate(reviewers):
        if not isinstance(r.get("name"), str) or not r.get("name"):
            errors.append(f"reviewer[{i}] missing name")
        if r.get("status") not in {"complete", "pending", "missing", "invalid", "failed", "timeout"}:
            errors.append(f"reviewer[{i}] invalid status: {r.get('status')}")
        for key in ["files_reviewed", "commands_run", "limitations"]:
            if not isinstance(r.get(key), list):
                errors.append(f"reviewer[{i}] {key} must be list")
        if r.get("status") == "complete":
            required = required_scope_files(scope)
            reviewed = set(r.get("files_reviewed") or [])
            missing = sorted(required - reviewed)
            if missing:
                errors.append(f"reviewer[{i}] complete but missing scoped files: {missing[:5]}")
            if r.get("limitations"):
                errors.append(f"reviewer[{i}] complete but has limitations")
    findings = data.get("findings")
    if not isinstance(findings, list):
        errors.append("findings must be list")
        findings = []
    seen_ids: set[str] = set()
    for i, f in enumerate(findings):
        prefix = f"finding[{i}]"
        fid = f.get("id")
        if not isinstance(fid, str) or not fid:
            errors.append(f"{prefix} missing id")
        elif fid in seen_ids:
            errors.append(f"{prefix} duplicate id {fid}")
        else:
            seen_ids.add(fid)
        if f.get("reviewer") not in {r.get("name") for r in reviewers}:
            errors.append(f"{prefix} reviewer not declared")
        if f.get("severity") not in VALID_SEV:
            errors.append(f"{prefix} invalid severity")
        if f.get("classification") not in VALID_CLASS:
            errors.append(f"{prefix} invalid classification")
        if not isinstance(f.get("file"), str) or not f.get("file"):
            errors.append(f"{prefix} missing file")
        if not isinstance(f.get("line"), int) or f.get("line") < 1:
            errors.append(f"{prefix} line must be positive int")
        conf = f.get("confidence")
        if not isinstance(conf, (int, float)) or not (0 <= conf <= 1):
            errors.append(f"{prefix} confidence must be 0..1")
        if f.get("severity") in {"P0", "P1"}:
            for k in ["evidence", "failure_mode", "recommendation"]:
                if not isinstance(f.get(k), str) or not f.get(k).strip():
                    errors.append(f"{prefix} P0/P1 missing {k}")
    exp = expected_status(scope, reviewers, findings)
    if data.get("status") != exp:
        errors.append(f"status {data.get('status')} inconsistent; expected {exp}")
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    args = ap.parse_args(argv)
    data = json.loads(Path(args.report).read_text())
    errors = validate(data)
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print("PASS: report schema valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

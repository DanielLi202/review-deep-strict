#!/usr/bin/env python3
"""Strict-deep-review runner producing schema-backed artifacts.

This runner is intentionally fail-closed: it performs deterministic scope discovery
and creates reviewer packets, but it does not claim PASS until reviewer outputs are
provided and validated. Human/subagent orchestration can fill reviewer JSON files
under the output directory and then re-run validation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from scope_engine import discover

DEFAULT_REVIEWERS = [
    "correctness", "architecture", "tests", "docs-consistency", "security",
    "error-handling", "performance", "maintainability", "agent-instructions", "repo-governance",
]


def reviewer_status(name: str, scope: dict, status: str = "pending") -> dict:
    return {
        "name": name,
        "status": status,
        "files_reviewed": [] if status != "complete" else [f["path"] for f in scope.get("files", [])],
        "commands_run": [],
        "limitations": ["reviewer output not collected"] if status != "complete" else [],
    }


def load_reviewer_outputs(reviewers_dir: Path, expected: list[str]) -> tuple[list[dict], list[dict]]:
    reviewers: list[dict] = []
    findings: list[dict] = []
    for name in expected:
        path = reviewers_dir / f"{name}.json"
        if not path.exists():
            reviewers.append({"name": name, "status": "missing", "files_reviewed": [], "commands_run": [], "limitations": [f"missing {path.name}"]})
            continue
        try:
            data = json.loads(path.read_text())
        except Exception as e:
            reviewers.append({"name": name, "status": "invalid", "files_reviewed": [], "commands_run": [], "limitations": [f"invalid json: {e}"]})
            continue
        cov = data.get("coverage", {}) if isinstance(data, dict) else {}
        status = cov.get("status", "invalid")
        reviewers.append({
            "name": name,
            "status": status,
            "files_reviewed": cov.get("files_reviewed", []),
            "commands_run": cov.get("commands_run", []),
            "limitations": cov.get("limitations", []),
        })
        for f in data.get("findings", []):
            findings.append(f)
    return reviewers, findings


def required_scope_files(scope: dict) -> set[str]:
    return {f.get("path") for f in scope.get("files", []) if f.get("path")}


def reviewer_has_complete_coverage(reviewer: dict, required: set[str]) -> bool:
    if reviewer.get("status") != "complete":
        return False
    if reviewer.get("limitations"):
        return False
    reviewed = set(reviewer.get("files_reviewed") or [])
    return required.issubset(reviewed)


def derive_status(scope: dict, reviewers: list[dict], findings: list[dict]) -> str:
    if scope.get("status") == "blocked":
        return "BLOCKED"
    required = required_scope_files(scope)
    if not reviewers or any(not reviewer_has_complete_coverage(r, required) for r in reviewers):
        return "FAIL_COVERAGE"
    if any(f.get("severity") in {"P0", "P1"} for f in findings):
        return "FAIL_FINDINGS"
    return "PASS"


def markdown(report: dict) -> str:
    lines = ["# Review Deep Strict", "", f"Status: `{report['status']}`", "", f"Repo: `{report['repo']}`", f"Scope: `{report['scope']['scope_type']}`", "", "## Findings"]
    if not report["findings"]:
        lines.append("No findings recorded.")
    for f in report["findings"]:
        lines.append(f"- **{f.get('severity')}** `{f.get('file')}:{f.get('line')}` {f.get('failure_mode')}")
    lines += ["", "## Coverage", ""]
    for r in report["reviewers"]:
        suffix = "" if not r.get("limitations") else " — " + "; ".join(map(str, r.get("limitations", [])))
        lines.append(f"- {r['name']}: {r['status']} ({len(r.get('files_reviewed', []))} files){suffix}")
    return "\n".join(lines) + "\n"


def write_packets(out_dir: Path, reviewers: list[str], scope: dict) -> None:
    packets = out_dir / "review-packets"
    packets.mkdir(exist_ok=True)
    for name in reviewers:
        packet = {
            "reviewer": name,
            "scope": scope,
            "output_schema": {
                "reviewer": name,
                "coverage": {"status": "complete", "files_reviewed": [], "commands_run": [], "limitations": []},
                "findings": [],
            },
        }
        (packets / f"{name}.packet.json").write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--scope", choices=["pr", "changes", "path", "all"], required=True)
    ap.add_argument("--base")
    ap.add_argument("--path", action="append", default=[])
    ap.add_argument("--out-dir")
    ap.add_argument("--collect-reviewers", help="Directory containing reviewer JSON outputs named <reviewer>.json")
    args = ap.parse_args(argv)
    repo = Path(args.repo).resolve()
    out_dir = Path(args.out_dir) if args.out_dir else repo / ".strict-review"
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        scope = discover(repo, args.scope, args.base, args.path)
    except Exception as e:
        scope = {"schema_version": "review-deep-strict.scope.v1", "repo": str(repo), "scope_type": args.scope, "base": args.base, "head": None, "files": [], "status": "blocked", "error": str(e)}
    reviewers_expected = DEFAULT_REVIEWERS
    write_packets(out_dir, reviewers_expected, scope)
    if args.collect_reviewers:
        reviewers, findings = load_reviewer_outputs(Path(args.collect_reviewers), reviewers_expected)
    else:
        reviewers = [reviewer_status(r, scope, "pending") for r in reviewers_expected]
        findings = []
    status = derive_status(scope, reviewers, findings)
    report = {"schema_version": "review-deep-strict.v1", "tool": "review-deep-strict", "repo": str(repo), "scope": scope, "reviewers": reviewers, "findings": findings, "status": status}
    (out_dir / "scope.json").write_text(json.dumps(scope, indent=2, ensure_ascii=False) + "\n")
    (out_dir / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    (out_dir / "report.md").write_text(markdown(report))
    print(out_dir / "report.json")
    return 0 if status == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())

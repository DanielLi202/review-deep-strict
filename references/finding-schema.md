# Finding and Report Schema

The canonical machine-readable artifact is `report.json`. Markdown is a derived human summary only.

## Report shape

```json
{
  "schema_version": "review-deep-strict.v1",
  "tool": "review-deep-strict",
  "repo": "/absolute/path",
  "scope": {"scope_type": "pr", "base": "...", "head": "...", "files": []},
  "reviewers": [
    {"name": "correctness", "status": "complete", "files_reviewed": [], "commands_run": [], "limitations": []}
  ],
  "findings": [],
  "status": "PASS"
}
```

## Finding shape

```json
{
  "id": "COR-001",
  "reviewer": "correctness",
  "severity": "P1",
  "classification": "NEW",
  "file": "src/foo.ts",
  "line": 42,
  "evidence": "repo-derived evidence",
  "failure_mode": "what breaks, for whom, under what condition",
  "recommendation": "minimal fix",
  "confidence": 0.91
}
```

## Required constraints

- `severity`: `P0`, `P1`, `P2`, `P3`.
- Gate-relevant severities are `P0` and `P1`.
- `classification`: `NEW`, `PRE_EXISTING`, or `UNKNOWN`.
- `file` must be repo-relative unless the finding is repo-global; repo-global findings use `file: "<repo>"` and `line: 1`.
- `line` must be a positive integer.
- `confidence` must be between `0.0` and `1.0`.
- P0/P1 must have non-empty `evidence`, `failure_mode`, and `recommendation`.
- `UNKNOWN` classification is allowed only when scope has no diff semantics, such as `--scope all`; it is invalid for `pr` and `changes` scopes when a file is in the scope map.

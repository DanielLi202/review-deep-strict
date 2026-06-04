#!/usr/bin/env python3
"""Deterministic scope discovery for review-deep-strict."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


class ScopeError(RuntimeError):
    pass


@dataclass
class FileScope:
    path: str
    status: str
    changed_ranges: list[list[int]]
    review_surface: list[str]
    diff_backed: bool


def run_git(repo: Path, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=repo, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=check)


def git_ok(repo: Path, args: list[str]) -> bool:
    return run_git(repo, args, check=False).returncode == 0


def require_repo(repo: Path) -> None:
    if not repo.exists():
        raise ScopeError(f"repo does not exist: {repo}")
    if not git_ok(repo, ["rev-parse", "--is-inside-work-tree"]):
        raise ScopeError(f"not a git repository: {repo}")


def git_head(repo: Path) -> str:
    return run_git(repo, ["rev-parse", "HEAD"]).stdout.strip()


def resolve_base(repo: Path, explicit: str | None) -> str:
    candidates = [explicit] if explicit else ["origin/main", "origin/master", "main", "master"]
    for ref in candidates:
        if not ref:
            continue
        cp = run_git(repo, ["merge-base", "HEAD", ref], check=False)
        if cp.returncode == 0 and cp.stdout.strip():
            return cp.stdout.strip()
    raise ScopeError("could not resolve base ref; provide --base (refusing root-commit fallback)")


def parse_name_status(text: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        if status.startswith("R") or status.startswith("C"):
            path = parts[-1]
        else:
            path = parts[-1]
        rows.append((status, path))
    return rows


def changed_ranges_from_diff(diff: str) -> dict[str, list[list[int]]]:
    ranges: dict[str, list[list[int]]] = {}
    current: str | None = None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            # Prefer b/ path; /dev/null handled by following hunks if any.
            parts = line.split()
            current = parts[-1][2:] if len(parts) >= 4 and parts[-1].startswith("b/") else None
        elif line.startswith("@@") and current:
            # @@ -a,b +c,d @@
            marker = line.split("@@", 2)[1].strip().split()
            plus = next((m for m in marker if m.startswith("+")), None)
            if not plus:
                continue
            plus = plus[1:]
            if "," in plus:
                start_s, count_s = plus.split(",", 1)
                start, count = int(start_s), int(count_s)
            else:
                start, count = int(plus), 1
            end = start if count == 0 else start + count - 1
            ranges.setdefault(current, []).append([start, end])
    return ranges


def untracked_files(repo: Path, paths: list[str] | None = None) -> list[str]:
    args = ["ls-files", "--others", "--exclude-standard"]
    if paths:
        args += ["--", *paths]
    return [x for x in run_git(repo, args).stdout.splitlines() if x]


def tracked_files(repo: Path, paths: list[str] | None = None) -> list[str]:
    args = ["ls-files"]
    if paths:
        args += ["--", *paths]
    return [x for x in run_git(repo, args).stdout.splitlines() if x]


def build_pr_scope(repo: Path, base_ref: str | None) -> tuple[str, list[FileScope]]:
    base = resolve_base(repo, base_ref)
    ns = parse_name_status(run_git(repo, ["diff", "--name-status", f"{base}...HEAD"]).stdout)
    diff = run_git(repo, ["diff", "--unified=0", f"{base}...HEAD"]).stdout
    ranges = changed_ranges_from_diff(diff)
    files = [FileScope(path=p, status=s, changed_ranges=ranges.get(p, []), review_surface=["direct"], diff_backed=True) for s, p in ns]
    return base, files


def build_changes_scope(repo: Path) -> tuple[None, list[FileScope]]:
    rows: dict[str, str] = {}
    for args in (["diff", "--name-status"], ["diff", "--cached", "--name-status"]):
        for status, path in parse_name_status(run_git(repo, list(args)).stdout):
            rows[path] = status
    diff = run_git(repo, ["diff", "--unified=0"]).stdout + "\n" + run_git(repo, ["diff", "--cached", "--unified=0"]).stdout
    ranges = changed_ranges_from_diff(diff)
    for path in untracked_files(repo):
        rows[path] = "A?"
        try:
            n = len((repo / path).read_text(errors="ignore").splitlines())
        except OSError:
            n = 1
        ranges[path] = [[1, max(1, n)]]
    return None, [FileScope(path=p, status=s, changed_ranges=ranges.get(p, []), review_surface=["direct"], diff_backed=True) for p, s in sorted(rows.items())]


def build_path_scope(repo: Path, paths: list[str], base_ref: str | None) -> tuple[str | None, list[FileScope]]:
    if not paths:
        raise ScopeError("--scope path requires --path")
    base = resolve_base(repo, base_ref) if base_ref else None
    if base:
        ns = parse_name_status(run_git(repo, ["diff", "--name-status", f"{base}...HEAD", "--", *paths]).stdout)
        diff = run_git(repo, ["diff", "--unified=0", f"{base}...HEAD", "--", *paths]).stdout
        ranges = changed_ranges_from_diff(diff)
        rows = {p: s for s, p in ns}
    else:
        rows = {p: "T" for p in tracked_files(repo, paths)}
        ranges = {}
    for p in untracked_files(repo, paths):
        rows[p] = "A?"
        ranges[p] = [[1, max(1, len((repo / p).read_text(errors="ignore").splitlines()))]]
    return base, [FileScope(path=p, status=s, changed_ranges=ranges.get(p, []), review_surface=["direct"], diff_backed=bool(base) or s == "A?") for p, s in sorted(rows.items())]


def build_all_scope(repo: Path) -> tuple[None, list[FileScope]]:
    rows = {p: "T" for p in tracked_files(repo)}
    for p in untracked_files(repo):
        rows[p] = "A?"
    return None, [FileScope(path=p, status=s, changed_ranges=[], review_surface=["direct"], diff_backed=False) for p, s in sorted(rows.items())]


def discover(repo: Path, scope: str, base: str | None = None, paths: list[str] | None = None) -> dict:
    require_repo(repo)
    repo = repo.resolve()
    if scope == "pr":
        base_sha, files = build_pr_scope(repo, base)
    elif scope == "changes":
        base_sha, files = build_changes_scope(repo)
    elif scope == "path":
        base_sha, files = build_path_scope(repo, paths or [], base)
    elif scope == "all":
        base_sha, files = build_all_scope(repo)
    else:
        raise ScopeError(f"unsupported scope: {scope}")
    return {
        "schema_version": "review-deep-strict.scope.v1",
        "repo": str(repo),
        "scope_type": scope,
        "base": base_sha,
        "head": git_head(repo),
        "files": [asdict(f) for f in files],
        "status": "ok",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--scope", choices=["pr", "changes", "path", "all"], required=True)
    ap.add_argument("--base")
    ap.add_argument("--path", action="append", default=[])
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    try:
        result = discover(Path(args.repo), args.scope, args.base, args.path)
    except Exception as e:
        result = {"schema_version": "review-deep-strict.scope.v1", "repo": str(Path(args.repo).resolve()), "scope_type": args.scope, "status": "blocked", "error": str(e)}
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 2
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

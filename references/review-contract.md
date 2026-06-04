# Review Deep Strict Contract

## Objective

Discover as many real, objective, currently visible issues as possible in the first review round. Prefer breadth and evidence over incremental review. Do not stop at the changed lines; follow direct dependencies, runtime contracts, docs, tests, and configuration relevant to the reviewed surface.

## Evidence bar

A finding is reportable only if it has:

1. A concrete location or repo-global contract.
2. A falsifiable failure mode.
3. Evidence from current repo state, command output, source code, tests, docs, dependency contract, or live GitHub data.
4. A minimal fix or mitigation path.

## Fail-closed coverage

A review cannot PASS when:

- Scope discovery failed.
- Any required reviewer failed, timed out, or produced invalid JSON.
- Any P0/P1 lacks evidence or failure mode.
- The report JSON fails validation.
- Required commands were skipped without a non-blocking reason.

## Pre-existing issues

Pre-existing issues inside the reviewed surface are still real findings. Classify them as `PRE_EXISTING`; do not suppress them merely because they predate the current PR.

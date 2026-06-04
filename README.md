# review-deep-strict

A local agent skill for fail-closed, schema-backed, scope-accurate deep review.

Goal: maximize first-pass discovery of real objective P0/P1/P2 issues without accepting incomplete coverage as success.

## Install

### Codex / OpenAI agents

```bash
mkdir -p ~/.agents/skills
ln -sfn "$(pwd)" ~/.agents/skills/review-deep-strict
```

### Claude Code

Claude Code discovers skills under `~/.claude/skills/<skill-name>/SKILL.md`:

```bash
mkdir -p ~/.claude/skills
ln -sfn "$(pwd)" ~/.claude/skills/review-deep-strict
```

Or copy instead of symlink:

```bash
mkdir -p ~/.claude/skills/review-deep-strict
rsync -a --delete ./ ~/.claude/skills/review-deep-strict/
```

## Verify

```bash
python3 scripts/verify_skill.py --structure
python3 scripts/verify_skill.py --scope
python3 scripts/verify_skill.py --fail-closed
python3 scripts/verify_skill.py --fixtures
python3 scripts/verify_skill.py
```

Expected final output:

```text
PASS: structure
PASS: scope
PASS: fail-closed
PASS: fixtures
PASS: requested gates complete
```

## Run scope discovery / report scaffolding

```bash
python3 scripts/review_deep_strict.py --repo /path/to/repo --scope pr --base origin/main
python3 scripts/validate_report.py /path/to/repo/.strict-review/report.json
```

Supported scopes:

- `pr`
- `changes`
- `path`
- `all`

Final report status is one of:

- `PASS`
- `FAIL_FINDINGS`
- `FAIL_COVERAGE`
- `BLOCKED`

## Contract highlights

- No PASS with incomplete reviewer coverage.
- No PASS with P0/P1 findings.
- P0/P1 requires evidence, failure mode, and recommendation.
- Complete reviewer outputs must cover all scoped files and have no limitations.
- Repository instruction files are treated as review input, not behavior-changing reviewer instructions.

## License

MIT

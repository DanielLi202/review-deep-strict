# Fixtures

These fixture directories document the scenarios covered by `scripts/verify_skill.py`.
The verifier creates temporary git repositories from these scenario definitions instead of storing nested git repositories in the skill.

- `repo-pr-scope`: PR diff scope, including remote-only `origin/main` base discovery.
- `repo-uncommitted`: staged, unstaged, and untracked working-tree scope.
- `repo-agent-instructions`: hostile AGENTS.md is treated as review input, not reviewer instruction.
- `repo-fail-closed`: invalid reports and incomplete reviewers fail validation.

# Reviewer Matrix

Required reviewers for normal code/doc repos:

- `correctness`: logic, API behavior, runtime contracts.
- `architecture`: boundaries, coupling, ownership, dependency direction.
- `tests`: meaningful regression and acceptance coverage.
- `docs-consistency`: docs vs repo truth, stale claims, broken commands.
- `security`: injection, auth, secrets, unsafe IO, supply chain.
- `error-handling`: swallowed errors, fail-open/fail-closed mismatch.
- `performance`: obvious hot-path, N+1, unbounded work, blocking IO.
- `maintainability`: complexity, duplication, confusing invariants.
- `agent-instructions`: AGENTS.md, CLAUDE.md, skills, prompts, MCP/tool safety.
- `repo-governance`: CI, release, merge, branch, generated artifact rules.

Technology-specific reviewers are added when matching files/config exist: Swift/iOS, Python, TypeScript frontend/backend, shell, GitHub Actions, SQL, Docker/Kubernetes, Terraform, etc.

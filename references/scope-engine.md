# Scope Engine

The scope engine is deterministic and implemented by `scripts/scope_engine.py`.

Supported scopes:

- `pr`: diff against an explicit or discovered base ref.
- `changes`: staged, unstaged, and untracked working-tree changes.
- `path`: selected path(s), with optional diff context when base is supplied.
- `all`: all tracked files plus untracked non-ignored files.

Base discovery order for PR scope:

1. Explicit `--base`.
2. `origin/main`.
3. `origin/master`.
4. local `main`.
5. local `master`.
6. fail with `BLOCKED`; do not silently use root commit.

Output includes file status, changed ranges, and whether classification is diff-backed.

# Verifier Contract

Independent verifier output must use:

```json
{
  "verdict": "PASS|PASS_WITH_CAVEATS|FAIL|BLOCKED",
  "checked": [],
  "findings": [],
  "commands": [],
  "coverage_gaps": []
}
```

Verdict rules:

- `PASS`: all requested checks ran and no blocking issue remains.
- `PASS_WITH_CAVEATS`: only non-blocking caveats remain; caveats must be explicit.
- `FAIL`: implementation or verification evidence does not satisfy the contract.
- `BLOCKED`: required external input/capability is unavailable.

Any malformed verifier output is treated as `FAIL`.

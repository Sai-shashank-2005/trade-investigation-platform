---
name: security-review
description: >-
  Use when auditing security controls, validating RBAC and input sanitization,
  or running an independent code review before creating a milestone checkpoint.
---

# Security Auditing & Independent Code Review

## Steps
1. Verify no secrets, tokens, or `.state/` files appear in tracked files or `git diff`.
2. Audit auth/RBAC enforcement, password hashing, JWT expiry/signing, CORS, upload limits, CSV formula-injection neutralization, and SQL parameterization.
3. Run `codex exec review` (or delegate to a fresh independent review subagent) against the milestone diff.
4. Require explicit resolution of all high/critical findings before advancing or committing a checkpoint.

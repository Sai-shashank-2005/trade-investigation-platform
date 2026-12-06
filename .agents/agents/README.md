# Specialist Agent Roles & Orchestration Contracts

AGY (`agy` 1.5.22) is the central orchestrator. Because the host has 16 GB RAM, run at most 1–2 concurrent subagents and prefer sequential milestone execution.

## Delegation & Escalation Protocol
1. **Task Contract**: Every delegated task specifies scope, input files/paths, acceptance criteria, and required test commands.
2. **Handoff**: Output must include changed file paths, test results observed, and open risks.
3. **Failure Escalation**: On 2 failed repair attempts, stop and escalate to the orchestrator (`AGY`) with reproduction logs and root-cause hypothesis.
4. **Independent Review**: Changes to auth, AI scoring, DB migrations, or release configs must be reviewed by `code-reviewer` (via `codex exec review` or a fresh AGY subagent that did not author the patch).

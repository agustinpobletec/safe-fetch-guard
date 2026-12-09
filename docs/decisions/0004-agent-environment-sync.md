# 0004 Keep Copilot customizations derived from Codex sources

Status: accepted, 2026-12-08. Decision owner: project maintainer.

## Decision

Keep `.agents/skills/` as the canonical skill source and `.codex/agents/` as the canonical agent-role source. Generate Copilot-native copies and adaptations under `.github/`: full skill-directory copies under `.github/skills/`, workspace custom agents under `.github/agents/`, repository-wide instructions in `.github/copilot-instructions.md`, and scoped instructions in `.github/instructions/`.

The `scripts/sync-agent-env` command checks generated files without writing by default. `--write` explicitly updates missing or changed generated files and does not delete extra files. `scripts/check-context` invokes the check mode so drift and malformed or missing referenced customizations fail context validation. Agent handoffs report evidence and a dated state entry for the coordinator to integrate; the coordinator remains responsible for project phase transitions and `docs/ai/STATE.md`.

## Alternatives considered

- Maintain independent Codex and Copilot copies manually. Rejected because instructions and skills would drift silently.
- Move the canonical skills and roles into Copilot-specific locations. Rejected because it would disrupt the existing Codex environment and does not satisfy the requirement to preserve it.
- Use only root instructions and omit Copilot-native skill/agent locations. Rejected because VS Code documents distinct supported project locations for Copilot skills and custom agents.

## Rationale

VS Code's current documentation lists `.github/skills/` for Copilot project skills, `.github/agents/` for custom agents, `.github/copilot-instructions.md` for repository instructions, and `.github/instructions/*.instructions.md` for file-pattern instructions. It lists `.agents/skills/` as the Codex project skill location. Keeping the repository's existing sources canonical preserves Codex compatibility while generating copies in locations Copilot documents.

The security-reviewer conversion uses only Copilot's `read` and `search` tools. Other role tool selections are generated from the role's intended activities; path restrictions and handoff requirements remain explicit in their instructions.

## Consequences

- Canonical skill and role changes must be followed by `python scripts/sync-agent-env --write`.
- Generated copies must be committed with the canonical change when they are intended for Copilot users.
- `python scripts/check-context` detects missing, changed, extra, or invalid generated customizations.
- VS Code documentation supports discovery, but this workspace's live Copilot extension and runtime behavior still require verification in the VS Code UI.

## Verification

Verified 2026-12-08: `python scripts/sync-agent-env` reported 26 generated files synchronized; `python scripts/check-context` passed (36 context files); `python scripts/check-all` passed context validation and skipped lint, tests, and build because their Phase 2 commands remain TBD. In VS Code, still select the Copilot harness and confirm the files in **Chat: Open Customizations**; test a new session to confirm runtime inclusion.

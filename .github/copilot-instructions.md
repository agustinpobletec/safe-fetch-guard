# safe-fetch-guard: Copilot instructions

This repository builds a defensive SSRF protection library: TypeScript first, Python parity later.

- Defensive work only. Use public documented vectors in isolated offline tests; do not build scanners or probe live targets.
- Keep runtime dependencies at zero. Never fabricate stars, downloads, forks, issues, pull requests, or dependents.
- Write code, comments, fixtures, and documentation in English; communicate with the owner in Spanish.
- Do not claim security or compatibility guarantees without tests or cited evidence. Ask about material ambiguities.
- Work only on the explicitly authorized phase. Read [AGENTS.md](../AGENTS.md), the applicable nested `AGENTS.md`, and the relevant `docs/ai/` sources before acting.
- Treat `docs/ai/STATE.md` and `docs/ai/ROADMAP.md` as the phase authority. Update state with completed work, checks, risks, and the next owner; do not advance phases without the owner's confirmation.
- Record significant design decisions as numbered ADRs under `docs/decisions/`, after checking for a free number.
- Keep handoffs bounded and report changed paths, evidence, checks actually run, unresolved risks, and next action. The coordinator integrates handoffs and records them in `docs/ai/STATE.md`.
- The existing `AGENTS.md`, `docs/ai/`, `.agents/skills/`, and `.codex/agents/` are the source context. Copilot customizations link to those sources rather than restating them.
- Use the matching skill in `.github/skills/` for specialized workflows; its canonical source is `.agents/skills/`.
- Obtain explicit authorization before pushing, publishing, or contacting external contributors.

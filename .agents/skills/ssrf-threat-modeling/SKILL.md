---
name: ssrf-threat-modeling
description: "Maintain the defensive SSRF threat model and map risks to offline checks. Skip for implementation or live probing."
---

# Threat modeling

1. Read PROJECT_BRIEF.md and THREAT_MODEL.md. Trace trust boundaries from raw user input to parser, resolver, connector and response stream.
2. For each boundary, identify the protected asset, attacker-controlled field, policy decision, control owner and residual risk. Cover address representation, name resolution, redirect transitions and credentials.
3. State the invariant as a test assertion. Exercise resolver changes with a fake resolver and capture the connector address with a local double. Use public references for documented behaviors.
4. Update THREAT_MODEL.md and identify missing checks by stable fixture or proposed test ID. Route design choices to an ADR and hand off test work.

## Exit criteria

Every changed risk maps to a planned or verified control, evidence and an explicitly bounded residual risk.

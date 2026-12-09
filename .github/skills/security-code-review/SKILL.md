---
name: security-code-review
description: "Independently review a proposed diff for SSRF and security regressions. Skip for authoring fixes or external target testing."
---

# Independent security review

1. Read the base/head diff, applicable ADRs, THREAT_MODEL.md, API_SPEC.md and relevant tests. Review without modifying files.
2. Trace alternate IP normalization, mixed DNS answers, NAT64 and mapped address decisions. Confirm the approved address and port actually reach the connector and certificate checks retain the original hostname.
3. Review redirects, scheme and port policy, credential stripping, cancellation, decompressed body limits, pooled connections, proxies and redacted errors. Identify untested code paths.
4. Return findings ordered by severity, each with file and line, affected invariant, prerequisites, impact, evidence, proposed mitigation and an offline regression assertion. Mark uncertainty and remaining test gaps.

## Exit criteria

The handoff lists reviewed scope and tests, actionable findings or an explicit empty finding set, and residual coverage gaps.

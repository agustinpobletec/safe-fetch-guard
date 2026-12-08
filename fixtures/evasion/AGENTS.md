# Shared defensive fixtures

Use evasion-corpus-builder and read docs/ai/TESTING_STRATEGY.md. Store language-neutral JSON with stable unique case identifiers, source attribution, category and expected policy outcome according to the skill's fixture contract.

- Cite an existing public source for each regression case. Capture only the minimum information required to test the defense.
- Use offline parsing or injected resolver and transport doubles. Test runners must never connect to a destination supplied by a fixture.
- Setup and corpus-test commands are TBD until the Phase 2 harness is defined. Run both language runners when available and compare outcomes by ID. Record pending parity explicitly when a runner is unavailable.
- Change expected outcomes only alongside a reviewed policy decision. Keep executable probes, scanners, real credentials, live metadata requests and production code out of this directory.

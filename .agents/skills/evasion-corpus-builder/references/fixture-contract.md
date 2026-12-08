# Proposed fixture contract

Confirm these fields in Phase 1 before the first fixture lands. Store neutral UTF-8 JSON with one immutable case ID per observation. The harness selects the policy by its named preset.

| Field | Contract |
| --- | --- |
| id | Unique lowercase category and slug, stable across runtimes |
| category | Policy dimension, such as scheme, port, credentials, literal-address, mapped-address, NAT64, DNS or redirect |
| source | Public reference URL and section documenting the behavior |
| input | Synthetic URL string, preserved exactly as interpreted by the JSON decoder |
| policy | Named preset agreed in the API specification |
| stage | Pure validation or offline transport simulation |
| expected | Decision allow or deny, stable error code for denial, canonical components only when part of the approved contract |
| scenario | For transport simulations only, ordered fake resolver answers and synthetic response events |

Both runners must enumerate the same IDs and report mismatches with case ID, decision and stable code. Keep real DNS and network access disabled in fixture runners. A case may pass pure validation and still require rejection by the transport.

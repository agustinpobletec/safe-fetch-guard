# Security findings register

Findings from the Phase 6 reviews and from the work after the Phase 6 closure. Severity is the one assigned by the verifier of each finding. Regression tests are searched by name in `packages/ts/test` and `packages/py/tests`.

The abbreviated commit IDs below identify the pre-anonymization history. That history is retained in the owner's private backup; the public branch has rewritten IDs. Current release status and post-rewrite evidence are in [STATE.md](STATE.md#phase-7-privacy-and-release-preflight-2026-12-12).

| Source | What it was | Next round |
| --- | --- | --- |
| R1 | First review: four lenses with a refutation pass (28 findings) | R2 |
| R2 | Second review of the R1 fixes (7 findings) | R3 |
| X | Comparison with the parallel `phase-6-integration` branch (7 findings) | R3 |
| R3 | Third review of `62143bf^..880e8fa` (8 findings) | R4 |
| R4 | Focused review of the R3 fixes (3 findings) | R5, limited to the head inspection |
| R5 | Last pass on `e622575` (2 findings) | None: these two fixes have regression tests but no independent review |
| CI | Run 26 on `d8502de` and its investigation and its review (8 findings) | CI run 27 |
| CL | Phase 6 closure review of `25a80eb` (14 findings) | Independent review of the new tests, whose own fixes were checked only by fault injection |
| PC | Work after the closure, while preparing Phase 7 (2 findings) | One agent review of `84141fb..53d7a94`; its fixes were checked only by fault injection |

## R1

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1-01 | medium | Python returned 1xx responses as the final result | Skip interim responses; refuse 101 | 36b3213 | `test_interim_responses_are_skipped` | — | Fixed | R2 |
| R1-02 | medium | Cancellation was not observed during connect, TLS, send or reads | Non-blocking sockets with sliced waits | 36b3213 | `test_tls_handshake` | — | Fixed | R2 |
| R1-03 | medium | Header lines with bare CR or LF, obs-fold or NUL were accepted | Strict header grammar | 36b3213 | `test_strict_field_lines` | — | Fixed | R2 |
| R1-04 | medium | The httpx adapter raised foreign errors after the request was sent | Only SafeFetchError | 85959ca | `test_construction_failures_are_stable_errors` | — | Fixed | R2 |
| R1-05 | medium | Trailing whitespace in values rejected valid responses | Trim optional whitespace | 36b3213 | `test_optional_whitespace_is_not_part_of_a_value` | — | Fixed | R2 |
| R1-06 | medium | The requests adapter dropped repeated headers | Combine them | 85959ca | `test_repeated_headers_are_combined` | — | Fixed | R2 |
| R1-07 | low | Statuses above 599 were returned as success | Accept 100-599 only | 36b3213 | `test_strict_status_line` | — | Fixed | R2 |
| R1-08 | low | Unexpected internal exceptions escaped safe_fetch | Report them as CONNECTION | 1449847 | `test_unexpected_failures_are_wrapped` | — | Fixed | R2 |
| R1-09 | low | TypeScript accepted a numeric host with two trailing dots | Refuse with HOST | c1e2f73 | `rejects hosts that still end in a dot` | — | Fixed | R2 |
| R1-10 | medium | Python refuses xn-- hosts that TypeScript accepts | Rejection kept (ADR 0012) | fbe3c62 | `test_other_scripts_are_rejected` | — | Accepted divergence | R2, R3 (decision, no fix) |
| R1-11 | low | U+0085 was refused by Python and accepted by TypeScript | Refuse in both | c1e2f73 | `rejects U+0085 and lone surrogates` | — | Fixed | R2 |
| R1-12 | low | Lone surrogates were treated differently | Refuse in both | c1e2f73 | `rejects U+0085 and lone surrogates` | — | Fixed | R2 |
| R1-13 | low | Different error code for an unparseable host or port | INVALID_URL | c44d3c6 | `test_unparseable_hosts_and_ports_precede_name_checks` | — | Fixed | R2 |
| R1-14 | high | safeFetch could drop caller allow and deny rules (fail-open) | Copy the policy keeping every rule | f5a02ac | `safeFetch keeps non-enumerable CIDR rules` | — | Fixed | R2 |
| R1-15 | medium | A cut compressed body hung until the deadline | Immediate RESPONSE_PROTOCOL | 7136814 | `is a protocol error, not a timeout` | — | Fixed | R2 |
| R1-16 | medium | Node silently dropped headers past 2000 | No count cap | 7136814 | `headers beyond Node's default count cap are not dropped` | — | Fixed | R2 |
| R1-17 | low | A hostile signal leaked errors and left the timer armed | Platform methods; refuse look-alikes | 2e74380 | `overridden signal members cannot leak errors` | — | Fixed | R2 |
| R1-18 | low | validateUrl let Proxy policy errors escape | INVALID_POLICY | f5a02ac | `revoked proxy` | — | Fixed | R2 |
| R1-19 | low | An invalid status line was reported as CONNECTION | RESPONSE_PROTOCOL | 7136814 | `is a protocol error` | — | Fixed | R2 |
| R1-20 | low | Surplus bytes after a deflate or br stream were accepted | RESPONSE_ENCODING | 7136814 | `surplus bytes after the stream are rejected` | — | Fixed | R2 |
| R1-21 | high | Python returned truncated or mis-framed responses as success | Own HTTP/1.1 parser | 36b3213 | `test_truncated_or_surplus_bodies` | — | Fixed | R2 |
| R1-22 | medium | httpx raised UnicodeEncodeError carrying server text | Only SafeFetchError | 85959ca | `test_obs_text_headers` | R1-04 | Fixed | R2 |
| R1-23 | medium | Cancellation was ignored while the transport was blocked | Non-blocking sockets | 36b3213 | `test_response_read` | R1-02 | Fixed | R2 |
| R1-24 | medium | A 1xx was returned as the final response | Skip interim responses | 36b3213 | `test_interim_responses_are_skipped` | R1-01 | Fixed | R2 |
| R1-25 | medium | Header and status syntax was not validated | Strict grammar | 36b3213 | `test_strict_field_lines` | R1-03 | Fixed | R2 |
| R1-26 | medium | The chunked decoder accepted invalid framing | Strict grammar and trailer limit | 36b3213 | `test_strict_chunks` | — | Fixed | R2 |
| R1-27 | medium | Codes and decisions differed from TypeScript for bad bodies | Align precedence | 0b4166a | `broken framing outranks a bad coding` | — | Fixed | R2 |
| R1-28 | low | Python refused valid responses and sent a different target | Align; do not send an empty query | 4fdbd17 | `test_empty_query_is_not_sent` | — | Fixed | R2 |

## R2

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R2-01 | medium | HEAD, 204 and 304 with surplus bytes were accepted | Refuse surplus | 62143bf | `test_surplus_after_a_bodiless_response` | — | Fixed | R3 |
| R2-02 | low | Surplus was missed on the 16384-byte boundary | Non-waiting read | 62143bf | `test_surplus_on_the_read_boundary` | — | Fixed | R3 |
| R2-03 | medium | Malformed chunk extensions were accepted | Node's grammar | 62143bf | `test_chunk_extensions` | — | Fixed | R3 |
| R2-04 | low | A chunk size of 2^64 or more gave RESPONSE_LIMIT | RESPONSE_PROTOCOL | 62143bf | `test_oversized_chunk_size_and_trailer_length` | — | Fixed | R3 |
| R2-05 | low | Content-Length in trailers was accepted | RESPONSE_PROTOCOL | 62143bf | `test_oversized_chunk_size_and_trailer_length` | — | Fixed | R3 |
| R2-06 | low | An empty line before the status line was refused | Accept it like TypeScript | 62143bf | `test_blank_lines_before_a_status_line` | — | Fixed | R3 |
| R2-07 | low | A caller abort could be lost behind stopImmediatePropagation | Own derived signal | 62143bf | `an earlier listener cannot hide a caller abort` | — | Fixed | R3 |

## X

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| X-01 | low | SafeFetchError could not be pickled or copied | Add __reduce__ | 3dbc8e3 | `test_errors_survive_pickle_and_copy` | — | Fixed | R3 |
| X-02 | low | IPv4-mapped addresses depended on CPython formatting | Own serialization | 3dbc8e3 | `test_addresses_are_written_without_the_dotted_mapped_form` | — | Fixed (3.13+ simulated) | R3 |
| X-03 | low | A malformed redirect target gave REDIRECT | Check syntax before the downgrade rule | 3dbc8e3 | `test_a_malformed_redirect_target_is_reported_before_the_downgrade` | — | Fixed | R3 |
| X-04 | medium | Python public errors kept the original exception and internal frames | Raise a fresh error | 791a93a | `test_raw_causes_from_the_exchange_are_dropped` | — | Fixed | R3 |
| X-05 | medium | Python accepted 1xx responses that TypeScript refuses | Same connection reuse rules | 791a93a | `test_interim_responses_follow_the_reference_connection_rules` | — | Fixed | R3 |
| X-06 | low | Hosts ending in two dots gave another code | HOST | 791a93a | `test_two_trailing_dots_are_a_host_error_before_url_syntax` | — | Fixed | R3 |
| X-07 | low | An over-long zero-padded address gave another code | HOST | 791a93a | `test_a_padded_address_beyond_the_length_limit_is_a_host_error` | — | Fixed | R3 |

## R3

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R3-01 | low | TypeScript returned chunk framing as body and accepted truncation after chunked plus tab or 0xA0 | Exact comparison and raw head inspection | 15fc394 | `a transfer coding the parser does not read as chunked` | — | Fixed | R4 |
| R3-02 | low | A Location of only 0xA0 gave another code in Python | Same trimming as the reference | 18afa2c | `test_response_whitespace_matches_the_reference` | — | Fixed | R4 |
| R3-03 | low | Reason and one hop-by-hop header differed on whitespace | Same trimming as the reference | 18afa2c | `test_response_whitespace_matches_the_reference` | — | Fixed | R4 |
| R3-04 | low | The caller URL stayed reachable through traceback frames | Delete arguments before raising | 18afa2c | `test_public_entry_points` | X-04 | Fixed | R4 |
| R3-05 | medium | Redaction tests could not detect removal of @redacted | Keep the traceback; checked by mutation | 18afa2c | `test_public_entry_points` | — | Fixed | Not independently reviewed |
| R3-06 | low | The documentation gate skipped some Python fences | Use the shared fence parser | ee2447c | — | — | Fixed (checked by mutation, no suite test) | Not independently reviewed |
| R3-07 | low | ADR 0012 claimed more than parity checked | Check divergences and shared rejections | ee2447c | — | — | Fixed (checked by check-parity) | Not independently reviewed |
| R3-08 | low | STATE.md described imported work as missing | Update STATE.md | — | — | — | Fixed | Not independently reviewed |

## R4

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R4-01 | high | An RTSP or ICE interim response bypassed the head inspection | Refuse any non-HTTP status line | e622575 | `only HTTP status lines are accepted` | R3-01 | Fixed | R5 |
| R4-02 | medium | The inspection buffered header padding without limit | Fail-closed bound on the raw head | e622575 | `a head padded with whitespace past the raw limit` | — | Fixed | R5 (bound later raised, not reviewed) |
| R4-03 | low | A TypeError from misuse left the URL in the traceback | Delete arguments for other exceptions too | e622575 | `test_misuse_errors_hold_no_input_either` | R3-04 | Fixed | Not independently reviewed |

## R5

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R5-01 | medium | With --insecure-http-parser the inspection was bypassed (conditional) | Force the strict parser per request | b5aa6c5 | `a lenient parser enabled for the process` | R4-01 | Fixed | Not independently reviewed |
| R5-02 | low | Thousands of tiny headers within Node's limit were refused | Raw bound of 128 KiB | b5aa6c5 | `many tiny headers within the parser` | — | Fixed | Not independently reviewed |

## CI

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CI-01 | medium | Reset tests sent a normal close on Linux | Native `linger` layout, armed state asserted | 5ee401a | `test_reset_is_a_protocol_error` | — | Fixed (CI run 27) | CI review |
| CI-02 | low | The pinned `typing_extensions` cannot be imported on CPython 3.15 | Pin 4.16.0 | 586c14e | — | — | Fixed (CI run 27) | CI review |
| CI-03 | low | Reference outcomes differ by `ada` major and parity named no URL | Assert per major and print every mismatch | 8f1f2be | `check-parity` | — | Accepted divergence (CI run 27) | CI review |
| CI-04 | medium | On Node 22 a hostile signal member broke the request or lost a later abort | Poll the platform state | 2f9a7a8 | `AbortSignal.any reads caller members` | — | Fixed (CI run 27) | CI review |
| CI-05 | low | A send failure test passed without the injected failure | Valid peer response and call assertion | ef69ac7 | `test_send_failure_is_a_protocol_error` | — | Fixed | CI review |
| CI-06 | low | Some Python tests and the loopback fixture can hide a missing behaviour (listed in PHASE_6_CLOSURE.md) | Fixed the listed TLS, wire, loopback, adapter and URL assertions; only the simulated OS-blocked connect/send cases remain | `fd485f9` plus prior local fixes | `test_identity_and_trust_fail_closed`, `test_refused_heads_are_not_just_skipped`, `test_client_networking_is_not_used`, `test_ambiguous_trailing_numeric_dots` | — | Open: owner acceptance needed for the remaining low test limitation | Local suite and coverage; hosted CI pending |
| CI-07 | medium | The new cancellation test passed without the polling backstop | Abort with the request in flight; checked by removing the poll | d5a2267 | `AbortSignal.any reads caller members` | — | Fixed | Not independently reviewed |
| CI-08 | low | The reworked parity loop would ignore missing reference outcomes | Strict zip | d5a2267 | `check-parity` | — | Fixed | Not independently reviewed |
| CI-09 | low | Local TLS server-error assertions were skipped when the expected client TLS error propagated | Run the server-error assertions in `finally` after joining the server thread | `b6137aa` | `test_dns_identity_and_literal_san`, `test_ip_identity_and_dns_san`, `test_rejects_wrong_identity_and_untrusted_root` | — | Fixed; CI #62 passed on exact evidence descendant `f9b1b3f` | Astra Light implementation; independent Astra Light review found no additional issue |

## CL

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CL-01 | medium | No test took an adapter to the transport, and dropped options passed | Entry point tests over the real transport | af8dc82 | `test_caller_options_reach_the_transport` | — | Fixed (local) | CL review |
| CL-02 | medium | Per-hop policy and DNS revalidation could be removed unnoticed in Python | Redirect tests | af8dc82 | `test_every_redirect_hop_is_revalidated` | — | Fixed (local) | CL review |
| CL-03 | low | TLS mismatch for an IP literal was untested | Add the case | af8dc82 | `test_identity_and_trust_hold_through_every_entry_point` | — | Fixed (local) | CL review |
| CL-04 | low | Ignoring proxy variables was untested in Python | Add the case | af8dc82 | `test_proxy_variables_are_ignored` | — | Fixed (local) | CL review |
| CL-05 | low | Only empty headers options were tested | Non-empty cases | af8dc82 | `test_non_empty_headers_are_rejected_before_any_lookup` | — | Fixed (local) | CL review |
| CL-06 | low | A dial after the DNS deadline could not fail a test | Record dials | af8dc82 | `test_nothing_is_dialed_after_the_deadline_expires_in_dns` | — | Fixed (local) | CL review |
| CL-07 | low | Refused heads (101, Transfer-Encoding with Content-Length) passed when skipped | Follow each with a valid response | af8dc82 | `test_refused_heads_are_not_just_skipped` | — | Fixed (local) | CL review |
| CL-08 | low | Most hop-by-hop headers were not asserted | Assert all | af8dc82 | `test_hop_by_hop_headers_are_removed` | — | Fixed (local) | CL review |
| CL-09 | low | A missing adapter client leaves the URL in traceback frames | Clear the input before re-raising `ModuleNotFoundError` | acc092e | `test_a_missing_client_library_leaves_no_input_in_frames` covers `requests` and `httpx`. See [local regression evidence](PHASE_6_CLOSURE.md#cl-09-local-verification) | — | Fixed (local) | Agent review of the diff |
| CL-10 | low | Undocumented differences and statements claiming a single difference | Document them | 59abd4f | `check-docs` | — | Fixed (local) | Not independently reviewed |
| CL-11 | medium | A caller rule or address check could lapse after the first redirect unnoticed | Three-hop cases | 454b64a | `test_every_redirect_hop_is_revalidated` | — | Fixed (local) | Not independently reviewed |
| CL-12 | low | An honoured `HTTPS_PROXY` and a wrong HTTPS dial passed the new tests | Assert dials in the TLS test | 454b64a | `test_identity_and_trust_hold_through_every_entry_point` | — | Fixed (local) | Not independently reviewed |
| CL-13 | low | An exposed `Transfer-Encoding` passed | Chunked case | 454b64a | `test_hop_by_hop_headers_are_removed` | — | Fixed (local) | Not independently reviewed |
| CL-14 | low | A regression could make the new tests connect off loopback | Refuse other connects | 454b64a | `test_every_redirect_hop_is_revalidated` | — | Fixed (local) | Not independently reviewed |

## PC

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State | Fix reviewed by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PC-01 | high | The `release.yml` publish step passed `release-assets/<name>.tgz`, which npm reads as a GitHub repository instead of the built tarball | Pass the tarball as a `./` path | Pre-anonymization fix is present in the tree at `62a999b` | `check-docs` | — | Fixed on `main`; release workflow not yet run | Agent review of original fix |
| PC-02 | low | An exception outside `Exception`, such as `KeyboardInterrupt`, raised during a Python fetch can keep the input in traceback frames | Clear package frame locals for the original exception and its cause/context while preserving their identities | `fd485f9` | `test_base_exceptions_keep_their_type_without_package_url_frames` | — | Fixed; updated code passed CI #62 on `f9b1b3f` | Independent Astra Light read-only review; no additional finding |
| PC-03 | medium | The redaction wrapper unconditionally held its own frame, which referenced the caller frame and could retain caller locals on successful calls until cyclic GC | Get the active frame only on the `BaseException` error path | `b6137aa` | `test_success_releases_caller_locals_without_cyclic_gc` | — | Fixed; CI #62 passed on evidence descendant `f9b1b3f` | Astra Light implementation; independent Astra Light review found no additional issue |

PC-01 was reproduced offline with the npm 11.21.3 argument parser: the bare path is a GitHub repository and the `./` path is a file. The workflow has never run. `check-docs` also requires the `./` path in the workflow text. PC-02 was reproduced offline with a `KeyboardInterrupt` during the exchange: the frames of `safe_fetch`, `run_fetch` and `_follow` held the URL. The regression checks that the same exception and cause/context instances remain linked and contain no package frame locals with the input.

CI-06 remains open only for `test_connect` and `test_send` in `test_cancellation.py`: the tests simulate a pending non-blocking operation and a selector that never reports readiness. A real stalled TCP connect/send cannot be produced deterministically in an isolated loopback test. The tests assert that the simulated stage was entered and that cancellation is returned. The owner must explicitly accept this limited test-coverage finding before release.

PC-03 and CI-09 were found during the post-CI #59 review and fixed in `b6137aa`. Their fixes pass the Python suite, Ruff and mypy, and the updated wheel and sdist passed fresh offline installation checks. CI #62 passed all 11 jobs on exact evidence descendant `f9b1b3f`, which includes the corrected source. CI-09 is a test-control-flow issue; it does not change distributed package contents. Any later documentation-only descendant selected for integration still needs exact CI verification.

## Totals

81 entries, of which 8 are marked as duplicates, leaving 73 distinct problems. R1-10 and CI-03 are accepted, fail-closed divergences. CI-06 remains open for owner acceptance; PC-02, PC-03 and CI-09 are fixed and passed CI #62 on `f9b1b3f`.

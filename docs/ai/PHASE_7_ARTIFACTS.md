# Phase 7 artifact evidence

The initial artifacts were built and checked on 2026-12-10 from commit `667c281` on Windows with CPython 3.12.10, Node 26.14.0 and npm 11.21.3. The [0.1.0 candidate evidence](STATE.md#phase-7-local-release-candidate-010-2026-12-11) records the newer local artifacts. The hosted workflows still need to build and verify the reviewed release commit.

## Artifacts

| Artifact | Bytes | SHA-256 |
| --- | --- | --- |
| `agustinpobletec-safe-fetch-guard-0.1.0.tgz` (58 files) | 32423 | `b5f8d2851f44a374a04fde7161b46520e96fa2e5890f3fd74d4911886532b2d6` |
| `safe_fetch_guard-0.1.0-py3-none-any.whl` (16 files) | 26391 | `aff777d6ac8e679a7ec115546b90d898b2dc4049e4506c51994a9e888f6d5c91` |
| `safe_fetch_guard-0.1.0.tar.gz` (16 files) | 24091 | `bcaf9defca28a4d495b41603344dc92e1a01070baad36097a8c9626d82512060` |
| npm SBOM `agustinpobletec-safe-fetch-guard-0.1.0.cdx.json` | 1676 | `4ac98b985eb965cbe5ab6dc9a6d191cb5d80a6ec8d81235b2459484713d4a89b` |
| Python SBOM `safe_fetch_guard-0.1.0.cdx.json` | 2265 | `378922903bf570831a2b0aa94326c96815ff9d1021e6a47b197ff9438c1f4a28` |

- Two builds from separate copies gave the same npm tarball. The wheel and sdist were identical only with `SOURCE_DATE_EPOCH` set to the commit time, which `release-python.yml` now does, so their hashes belong to `667c281`. The npm SBOM differs between runs in `serialNumber` and `metadata` only.
- Each SBOM digest equals the SHA-256 of its file and both `SHA256SUMS.txt` files pass `sha256sum --check --strict`. The npm SBOM has no components; the Python SBOM lists only the optional `requests` and `httpx`.
- The publish-job verification scripts of both release workflows accepted these assets and rejected a tampered one. `git`, the runner variables and the artifact layout were simulated.
- No test, key, cache, user path or token was found in the three archives. The wheel and sdist carry the declared author name. The npm source maps point at nine `src/*.ts` files that are not shipped.

## Installation checks

The Python runs used `--no-index --require-hashes`, then `pip check`, and imported the package from `site-packages`.

| Install | requests | httpx | Result |
| --- | --- | --- | --- |
| Wheel, no extras: core tests, adapters raise `ModuleNotFoundError` | — | — | 105 passed |
| Wheel, `[requests]` | 2.31.0 / 2.34.2 | — | 6 adapter tests passed at each |
| Wheel, `[httpx]` | — | 0.27.0 / 0.29.0 | 7 adapter tests passed at each |
| Wheel, both extras | 2.31.0 / 2.34.2 | 0.27.0 / 0.29.0 | 135 passed at each |
| Sdist, both extras | 2.34.2 | 0.29.0 | 135 passed |
| npm tarball, ESM and CJS consumers | — | — | `verify:pack` passed; a loopback URL is refused with `ADDRESS` without DNS or sockets |

Transitive dependencies of the minimum versions were recent releases (urllib3 2.8.0, httpcore 1.0.9, anyio 4.16.0). Not run: CPython 3.11 and 3.13 to 3.15, Node 22 and 24, Linux and macOS.

## Python 0.1.0 preflight candidate (2026-12-12)

This historical artifact record used the Python package tree before PC-03 and CI-09 were fixed. The PC-03 fix changes distributed Python code, so the wheel and sdist digests below are superseded and must not be published. The npm archive remains usable because the TypeScript package tree is unchanged.

Commit `fd485f9` fixes PC-02 by clearing package locals from `BaseException` traceback frames while preserving the original exception instance. Commit `78231db` updates the Python README and API spec to describe the behavior. On Windows with CPython 3.12.10, Ruff, strict mypy and the 136-test Python suite passed. Coverage was 99.20% of lines and 98.47% of branches. Parity passed for 42 fixtures, 7 options and 17 errors.

The full `python scripts/check-all` gate also passed on this candidate with Node 26.14.0 and npm 11.21.3: context, TypeScript lint/build, both 191-test coverage runs, `npm run verify:pack`, parity and documentation. The TypeScript package tree is unchanged from `62a999b`. A fresh `npm pack` produced the exact saved candidate tarball bytes; its SHA-256 matches the existing verified artifact below. Its CycloneDX SBOM and checksum file were reused and all digests rechecked.

| Reused npm artifact | SHA-256 |
| --- | --- |
| `agustinpobletec-safe-fetch-guard-0.1.0.tgz` | `1be2625ceceb36caef9f50e202d2fbdc20b95e31ec7b3a824af15187295a44bd` |
| `agustinpobletec-safe-fetch-guard-0.1.0.cdx.json` | `2abe4ad43e07f1d506a7e3d80b4b4ea258f05943afd4696bc6bd4d9b4238eff1` |

`scripts/verify-python-pack` built the wheel and sdist with `SOURCE_DATE_EPOCH=1797066406`, checked distribution members against source, and installed each archive offline in a separate clean virtual environment. The isolated checks imported the core API, validated a URL and found both optional adapter modules. Outputs are under `dist/candidate-78231db/python/`.

| Artifact | SHA-256 |
| --- | --- |
| `safe_fetch_guard-0.1.0-py3-none-any.whl` | `885e6f02ec5ca0ceeba02d293e9f526fe41a4303bd4df3b5b7b943369fc1ee92` |
| `safe_fetch_guard-0.1.0.tar.gz` | `f2431bd61c017f457d23e1e4be1ac34bc1d851c97220947e7fb9b8d6f4e2d5c4` |
| `safe_fetch_guard-0.1.0.cdx.json` | `ca2b464e6af47cc9aac1fa225c79528a149922f0bc9107a86994ce59a65fcdf8` |
| `SHA256SUMS.txt` | `6608270067d50059ba293bac2de74ec3a2653bca88761c365b1767dec437e4dd` |

The manifest contains the wheel, sdist and SBOM digests and all three were rechecked locally. The release workflow will build from the authorized tag commit and its `SOURCE_DATE_EPOCH`; record the resulting published hashes and attestations after that workflow runs. No Python or npm registry install has occurred yet.

The corrected candidate's local test and artifact evidence is recorded in the following section.

## Corrected Python 0.1.0 candidate (`b6137aa`)

The package source is commit `b6137aa870f2d02ee33030e789cf54c0726cdb5a`. The archives were built with `SOURCE_DATE_EPOCH=1797102109` on Windows with CPython 3.12.10. `scripts/verify-python-pack` checked the archive members against source, installed the wheel and sdist offline in separate fresh virtual environments, and imported `safe_fetch`, `validate_url`, and `SafeFetchError`; it also checked the typing marker, extras metadata, and both optional adapter modules. The manifest below lists the three artifact digests and each entry was rechecked.

| Python artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `safe_fetch_guard-0.1.0-py3-none-any.whl` | 26728 | `b534c8121248113f89157f32917d9fe9b42563381eb949aa42157f92d6ebbb65` |
| `safe_fetch_guard-0.1.0.tar.gz` | 24332 | `c8ba3731887e4f23220144b772b8eed9aaeeb7ef4c9ab8c2194027509274a8bd` |
| `safe_fetch_guard-0.1.0.cdx.json` | 2265 | `1d3a7f0eb37f92a8db5dff8c38bf98f7a9af43f05bf9cb57bdb2511bcc17bb06` |
| `SHA256SUMS.txt` | 313 | `ab0ab799f0a742521110c15fd34201d7ddf325e578fe2668deb3e12ee5079289` |

The CycloneDX SBOM contains the exact wheel and sdist hashes and lists only the optional `requests` and `httpx` dependencies. The distribution has no mandatory runtime dependencies.

A fresh npm pack on the same candidate produced the exact saved TypeScript archive: 32387 bytes with SHA-256 `1be2625ceceb36caef9f50e202d2fbdc20b95e31ec7b3a824af15187295a44bd`. The TypeScript package tree is unchanged, so its previously verified CycloneDX SBOM was reused after rechecking its two-entry checksum manifest.

| npm artifact | SHA-256 |
| --- | --- |
| `agustinpobletec-safe-fetch-guard-0.1.0.tgz` | `1be2625ceceb36caef9f50e202d2fbdc20b95e31ec7b3a824af15187295a44bd` |
| `agustinpobletec-safe-fetch-guard-0.1.0.cdx.json` | `2abe4ad43e07f1d506a7e3d80b4b4ea258f05943afd4696bc6bd4d9b4238eff1` |
| `SHA256SUMS.txt` | `a2097aa6364b892fe670968d22190273ccc01417cc637841ddd57fe7b612297b` |

These local hashes identify the `b6137aa` source build. The release workflow will build from the eventual approved release tag commit and record its uploaded hashes; its `SOURCE_DATE_EPOCH` may produce different archive hashes if that commit has a different timestamp. Registry installs and hosted release artifacts remain pending.

## Phase 7 criteria

| Criterion ([acceptance](PHASE_7_8_ACCEPTANCE.md)) | State |
| --- | --- |
| Phase 6 is on `main` | `main` remains at sanitized `62a999b`; Python source commit `b6137aa` is included in evidence candidates `02da915`, `c62ea53` and `f9b1b3f`, which passed CI #60, #61 and #62 respectively. Owner approval is required for integration |
| Python workflow results are real | Hosted runs #43 and #45 passed at exact `62a999b`; CI #60, #61 and #62 passed all 11 jobs on exact evidence descendants `02da915`, `c62ea53` and `f9b1b3f`, including Python 3.12 pack verification. Verify any later descendant's exact SHA before integration |
| Repository is public and protected | Pending, owner |
| Private vulnerability reporting works | Pending, owner |
| Conduct reporting contact exists | Pending, owner |
| Package names are usable | Pending, owner |
| npm first publication has an approved procedure | Pending, owner; options in the [checklist](PHASE_7_OWNER_CHECKLIST.md#5-npm) |
| Versions and changelog agree | Local `0.1.0` check passed. Tag verification awaits the authorized release |
| Artifacts are verified | The npm archive is byte-identical to its previously verified candidate; the corrected Python wheel and sdist for `b6137aa` passed fresh offline clean-environment installs. Hosted tag verification remains pending |
| Release evidence exists | Pending publication |
| Registry installation works | Pending publication |
| Announcement and issues are approved | Drafts re-checked against the tree; approval pending, owner |

Phase 7 stays open.

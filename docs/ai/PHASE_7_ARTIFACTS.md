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

## Phase 7 criteria

| Criterion ([acceptance](PHASE_7_8_ACCEPTANCE.md)) | State |
| --- | --- |
| Phase 6 is on `main` | On `main` at `4327070` by fast-forward; the criterion asks for a merge commit. The CI run on `main` was not observed |
| Python workflow results are real | Hosted runs recorded for `4327070`; pending for later commits |
| Repository is public and protected | Pending, owner |
| Private vulnerability reporting works | Pending, owner |
| Conduct reporting contact exists | Pending, owner |
| Package names are usable | Pending, owner |
| npm first publication has an approved procedure | Pending, owner; options in the [checklist](PHASE_7_OWNER_CHECKLIST.md#5-npm) |
| Versions and changelog agree | Local `0.1.0` check passed. Tag verification awaits the authorized release |
| Artifacts are verified | The local candidate uses the verified archives from `ce9e2a7`. Hosted verification remains pending |
| Release evidence exists | Pending publication |
| Registry installation works | Pending publication |
| Announcement and issues are approved | Drafts re-checked against the tree; approval pending, owner |

Phase 7 stays open.

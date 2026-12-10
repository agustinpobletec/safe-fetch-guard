# Changelog

All notable changes to this project will be documented here. This changelog follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- User, integration, and contributor documentation for the TypeScript package.
- Unpublished Python 3.11+ standard-library port with shared-fixture parity and optional `requests` and `httpx` adapters.
- CycloneDX SBOM generation and a manual PyPI trusted-publishing workflow, not yet run.
- Parity check on every Python CI interpreter, and CodeQL analysis for Python, which has not run because it is enabled only for public repositories.

### Changed

- Development toolchain moves to TypeScript 7. A local comparison at upgrade time found emitted JavaScript and declarations unchanged.

### Fixed

- On Node 22 a caller signal with overridden members could break a request or lose a later cancellation.
- A process started with `--insecure-http-parser` no longer relaxes response parsing in the library.
- `RTSP` and `ICE` status lines are refused, and a response head padded with whitespace can no longer grow without bound.
- A `Transfer-Encoding` of `chunked` followed by a tab or a non-breaking space returned undecoded chunk framing as the body and reported truncated responses as successful.
- Python error tracebacks could still hold the caller's URL and options.
- Python public errors could keep the original exception and internal frames reachable.
- Python accepted some interim responses that TypeScript rejects, and returned a different code for some malformed hosts and redirect targets.
- `SafeFetchError` could not be pickled or copied in Python, and IPv4-mapped addresses depended on the interpreter's formatting.
- A caller abort could be lost behind another listener, and surplus or malformed chunk framing could be accepted by the Python transport.
- `safeFetch` could drop caller allow and deny rules held in prototypes or non-enumerable properties.
- Truncated, reset or mis-framed responses could be returned as successful or hang until the deadline.
- Header and status-line validation, interim responses, status range, content-coding errors, cancellation and adapter header handling. See [ADR 0011](docs/decisions/0011-parity-tightening-after-review.md).

## [0.1.0] - Unreleased

> This version has not been published to npm.

### Added

- TypeScript ESM and CommonJS builds with declarations and no runtime dependencies.
- Pure URL validation and guarded GET/HEAD fetching with destination policy, pinned connections, redirect checks, deadlines, and bounded response buffering.
- Offline public-vector fixtures, deterministic parser properties, controlled transport tests, and a Node.js CI matrix.
- Package verification for the packed ESM, CJS, and type entry points.

[Unreleased]: https://github.com/agustinpobletec/safe-fetch-guard/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/agustinpobletec/safe-fetch-guard/tree/v0.1.0

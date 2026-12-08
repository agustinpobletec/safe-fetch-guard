# Public API specification

The Phase 1 proposal is defined in the [public contract](../../DESIGN.md#public-contract). It supersedes the bootstrap signatures. Both entry points accept raw strings. validateUrl is synchronous and performs no I/O. safeFetch owns the connection and resolves after final response validation and bounded buffering.

---
name: release-management
description: "Prepare or verify an authorized versioned release, changelog and attestations. Skip for routine builds or community promotion."
---

# Release management

1. Read STATE.md, DEFINITION_OF_DONE.md, supply-chain requirements and prior release notes. Classify API and default-policy changes under semantic versioning.
2. Prepare CHANGELOG entries with migration steps, artifact inventory, supported versions and known limitations. Match versions across manifests and tags.
3. From the reviewed commit, build and test packed artifacts in clean consumers. Verify SBOM, signatures and provenance instructions. Check npm provenance and PyPI trusted-publishing identities for the intended repository and environment.
4. Record artifact digests, reviewed commit, evidence and publication approval. Publish only on explicit authorization. Verify public artifact identity and attestations after an approved release.

## Exit criteria

The release record distinguishes prepared, published and verified artifacts and gives consumers reproducible verification instructions.

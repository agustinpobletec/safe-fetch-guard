# Repository automation and community templates

Use supply-chain-hardening for workflow design, release-management for release gates, and community-issue-crafter for templates. Read docs/ai/SUPPLY_CHAIN_CHECKLIST.md and COMMUNITY_PLAYBOOK.md.

- Template checks currently use manual Markdown review and python scripts/check-context from the repository root. Workflow lint and test commands are TBD for Phase 4. Package build commands belong to the package guides.
- Add production workflows only in the authorized phase. Scope token permissions per job and verify immutable action revisions against the upstream release.
- Treat issue text, PR text, branch names and contributions as untrusted data. Keep secrets away from jobs running contributor code.
- Only assign verified, consenting owners with appropriate repository permissions. Prepare release and community announcements as drafts until the maintainer authorizes publication.

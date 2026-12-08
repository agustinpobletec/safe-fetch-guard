# Supply chain checklist

Planned controls for Phase 4 onward. The release engineer records the date, artifact or settings evidence, and remaining exceptions for each item.

- [ ] Pin third-party GitHub Actions to reviewed full commit SHAs and retain the upstream version as a comment. Review pin updates and transitive tools.
- [ ] Set workflow token permissions to the minimum per job. Keep untrusted pull requests separate from privileged jobs and secrets.
- [ ] Configure Dependabot or Renovate for development dependencies and action pins. Review changes to manifests and lockfiles together.
- [ ] Configure CodeQL and OpenSSF Scorecard. Triage findings with owners and document check applicability.
- [ ] Require protected branches or rulesets, status checks and independent review. Verify actual hosted settings.
- [ ] Configure npm provenance and PyPI trusted publishing with restricted identities and release environments. Verify published attestations against the built artifact.
- [ ] Generate an SBOM from the release contents. Sign releases, record digests and verify signatures through an independent consumer path.
- [ ] Publish SECURITY.md with a maintained private reporting channel and response expectations.
- [ ] Apply for an OpenSSF Best Practices badge when supporting evidence exists. Display the awarded status accurately.
- [ ] Check registry archives, license, exports and packaging contents before release. Preserve the release evidence and rollback or deprecation procedure.

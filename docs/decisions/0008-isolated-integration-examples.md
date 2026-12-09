# ADR 0008: Syntax-check standalone framework examples

- Status: Accepted
- Date: 2026-12-09

## Context

The example package had a manifest without a lockfile. Reproducible installs
require a verified lockfile, and registry access was unavailable during review.

## Decision

Keep standalone Express, Fastify and Next.js modules and check syntax in CI.
The examples do not execute in CI. Keep framework dependencies out of the
published package and its lockfile.

## Alternatives

Run framework tests in an isolated package with pinned dependencies and its
own lockfile once the dependency set can be installed and verified.

## Consequences

Syntax errors fail CI. Framework runtime compatibility remains unverified.

# Contributing

Thanks for helping improve `safe-fetch-guard`. Contributions should address a real user need and provide evidence; do not submit filler changes to increase activity, stars, downloads, issues, pull requests, or other project metrics.

## Prepare the environment

Use Node.js 22, 24, or 26 and Python 3.11 or newer for repository scripts. From the repository root:

```sh
python scripts/bootstrap
cd packages/ts
npm ci --ignore-scripts
cd ../..
python scripts/check-all
```

`python scripts/check-all` runs context and documentation checks, TypeScript lint/build/tests with coverage, offline package verification, and framework example syntax checks. To run a package check directly, use `npm run lint`, `npm run build`, `npm test`, or `npm run verify:pack` from `packages/ts`. See [`docs/examples/README.md`](docs/examples/README.md).

## Propose and review a change

1. Look for an existing issue or decision and identify the user impact before starting.
2. For a policy/API change, ask for maintainer approval and record the decision in a numbered ADR before changing behavior.
3. Make a focused branch and keep commits small, using Conventional Commits such as `docs: explain redirect limits` or `test: cover mapped address boundary`.
4. Open a pull request with the relevant tests, exact commands and observed results. State checks that could not be run; do not claim a hosted CI result until it is visible in Actions.
5. Keep unrelated changes out of the pull request. A maintainer reviews and merges; do not push release tags or publish a package.

## Add an evasion fixture

Read [`fixtures/evasion/AGENTS.md`](fixtures/evasion/AGENTS.md), the [fixture contract](.github/skills/evasion-corpus-builder/references/fixture-contract.md), and the relevant threat-model and policy documents first. Add a minimal synthetic case to the neutral JSON corpus with a unique ID, category, input, expected result and public source where available. Do not include real credentials, private infrastructure, operational exploit instructions, or a live target. Run `python scripts/check-all`; the corpus runner exercises the cases against the TypeScript implementation.

## Security reports

Do not report suspected vulnerabilities in public issues or pull requests. Follow [`SECURITY.md`](SECURITY.md), which explains the current repository-visibility limitation and the reporting channel's status. Do not test against third-party services or include secrets in a reproduction.

## AI coding agents

Agents must follow [`AGENTS.md`](AGENTS.md), the applicable nested instructions, and the current phase in [`docs/ai/STATE.md`](docs/ai/STATE.md). Keep changes defensive and in the explicitly authorized phase; use only offline public vectors, cite evidence for security claims, and update the project state with actual checks and unresolved gaps. Do not accept generated changes without reviewing their source and tests.

## Code of conduct

Participation follows the [Contributor Covenant](CODE_OF_CONDUCT.md). The project currently has no published contact email; the conduct-reporting placeholder must be configured by the maintainer before inviting external contributors.

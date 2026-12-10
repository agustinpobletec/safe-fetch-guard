# ADR 0010: Compile with TypeScript 7

- Status: Accepted
- Date: 2026-12-09
- Owner: repository maintainer

## Context

TypeScript 7 removes `moduleResolution=node10` and rejects the CommonJS build with TS5108. The published ESM, CommonJS and declaration output and the public API must not change.

## Decision

Pin the `typescript` development dependency to 7.0.2. Keep `module: CommonJS` in `tsconfig.cjs.json` and change only its `moduleResolution` from `Node` to `Bundler`. The ESM and partial-build projects stay on `NodeNext`. Build scripts are unchanged. Remove the Dependabot rule that ignored TypeScript major updates.

Resolution mode only affects how the compiler looks up imports. The sources import Node built-ins and relative `.js` paths, and the package has no runtime dependencies.

## Alternatives considered

- Stay on TypeScript 5.9.3: no change in risk today, but it leaves the project unable to take compiler updates.
- `module: NodeNext` for the CommonJS build: the package is `type: module`, so this would emit ESM unless the build rewrote package metadata.
- `module: Node16` or `NodeNext` with `.cts` sources: changes file names and the published layout.

## Security and compatibility consequences

- A local comparison at upgrade time, whose output is not kept in the repository and which CI does not repeat, found that, compared with the 5.9.3 build, every emitted `.js` and `.d.ts` file is byte-identical and the packed file list is the same. Eleven `.js.map` files differ only in `mappings`.
- Runtime dependencies stay at zero.
- TypeScript 7 is a native compiler delivered through optional per-platform packages. The lockfile now pins 20 `@typescript/typescript-*` entries with integrity hashes, and npm installs the one matching the host. This widens the development supply chain. Installing with `--omit=optional` leaves no compiler.
- `Bundler` resolution is more permissive than Node's CommonJS resolver, so a future third-party or extensionless import could type-check but fail under `require`. The packed-archive consumer check (`verify:pack`) loads the CommonJS build and type-checks it with `NodeNext`.

## Verification

From `packages/ts`: `npm ci --ignore-scripts`, `npm run lint`, `npm run build`, `npm test` and `npm run verify:pack`. For compiler upgrades, compare the emitted `.js` and `.d.ts` files and the `npm pack` file list with the previous build.

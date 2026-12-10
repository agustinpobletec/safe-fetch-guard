# Scoped contributor issues (draft)

> **UNPUBLISHED DRAFT. NOT POSTED.** These issue texts have not been filed on GitHub. They require owner approval before any issue is opened, labeled, or assigned. Labels are suggestions to apply only after triage. Follow the [scoped contribution template](../../.github/ISSUE_TEMPLATE/scoped_contribution.md) when filing.

Each issue below was checked against the repository at commit `a6ef058`. Each names the gap, the files, observable acceptance criteria, and the command that verifies them. Issues do not require any change to the public API.

---

## 1. Add missing Python boundary cases to option tests

**Suggested labels:** good first issue (after triage)

### Context and impact

`packages/py/tests/test_options.py` covers many invalid options, but its `test_invalid` table does not include several boundary values that the implementation rejects and that the TypeScript suite covers. The Python port must match the TypeScript reference, so these cases should be pinned by tests. Verified in: [`test_options.py`](../../packages/py/tests/test_options.py) lines 17 to 42; [`_options.py`](../../packages/py/src/safe_fetch_guard/_options.py) `_integer` and the `signal` check; [`options.test.mjs`](../../packages/ts/test/options.test.mjs) lines 51 to 53.

### Scope

- Only `packages/py/tests/test_options.py`.
- Missing cases to add to the invalid list: `{"timeout_ms": 120001}`, `{"max_redirects": -1}`, `{"max_redirects": True}`, `{"max_response_bytes": 0}`, `{"max_response_bytes": True}`, `{"signal": True}`.
- Add a valid-boundary assertion for `timeout_ms` 120000, `max_redirects` 0, and `max_response_bytes` 1.
- Out of scope: changing `_options.py` or any default value.

### Acceptance criteria

1. Each added invalid case raises `SafeFetchError` with code `INVALID_POLICY` and does not include the supplied value in the message.
2. The valid-boundary assertion accepts the listed values.
3. No existing test is weakened.
4. If an added case fails against the current code, report it as a defect and do not change the test to pass.

### Starting points

Read the `RequestConfiguration` and `_integer` helpers in `_options.py`. Ask the maintainer if the expectation for a bool value is unclear.

### Verification

```sh
cd packages/py
python -m unittest discover -s tests -p "test_options.py"
python -m ruff check src tests
python -m mypy
```

Install the pinned tools from `packages/py/requirements-dev.txt` first. The commands follow [`packages/py/AGENTS.md`](../../packages/py/AGENTS.md).

---

## 2. Document the Python gate commands in CONTRIBUTING

**Suggested labels:** documentation, good first issue (after triage)

### Context and impact

[`CONTRIBUTING.md`](../../CONTRIBUTING.md) lists only the repository and TypeScript commands. The Python gates are documented in [`packages/py/AGENTS.md`](../../packages/py/AGENTS.md), and the root [`AGENTS.md`](../../AGENTS.md) states that `python scripts/check-all` does not run Python unit, lint, type, or coverage checks. A contributor who changes `packages/py` can miss those checks entirely.

### Scope

- Only `CONTRIBUTING.md`, in the section that describes repository scripts.
- Add the install step from `packages/py/requirements-dev.txt`, the ruff, mypy, unittest, and coverage commands, and the statement that `check-all` excludes them.
- Out of scope: changing `check-all` or the CI workflow.

### Acceptance criteria

1. A contributor can run every Python check named in `packages/py/AGENTS.md` by following only `CONTRIBUTING.md`.
2. The text states that `check-all` does not run Python checks.
3. No link is broken and the file keeps LF line endings with a final newline.

### Starting points

Compare the commands with `packages/py/AGENTS.md` line 6 and with the coverage gate `scripts/check-python-coverage`.

### Verification

```sh
python scripts/check-docs
python scripts/check-context
```

---

## 3. Make check-docs verify the error-code tables against errors.ts

**Suggested labels:** help wanted (maintainer review required, because this edits a gate script)

### Context and impact

`scripts/check-docs` compares option rows from the README with the source defaults (around line 167 and the README set at line 162). It does not compare the error-code tables with the codes defined in [`packages/ts/src/errors.ts`](../../packages/ts/src/errors.ts). Both the root README and the TypeScript README list the same 17 codes today, but nothing prevents one table from drifting, for example after a new code is added to `errors.ts`.

### Scope

- `scripts/check-docs` and, only if needed, the two README error tables.
- The check should extract the code keys from `errors.ts` and compare them with the first column of the error table in `README.md` and `packages/ts/README.md`.
- Out of scope: changing error messages or adding codes.

### Acceptance criteria

1. `python scripts/check-docs` passes on the current tree.
2. A temporary copy with one code removed from a README table makes the check fail and name the file and the missing code. Revert the temporary change afterward.
3. A temporary extra README row makes the check fail as well.

### Starting points

Read the option-row comparison in `check-docs` as the model for the new check. The `messages` object in `errors.ts` is the source of truth.

### Verification

```sh
python scripts/check-docs
python scripts/check-all
```

---

## 4. Add a Python README request-options drift check

**Suggested labels:** help wanted (after triage)

### Context and impact

The request-options table in the TypeScript README is checked against source defaults, but the Python README table is not. [`packages/py/README.md`](../../packages/py/README.md) lists `method` (GET), `max_redirects` (3), `timeout_ms` (5000), and `max_response_bytes` (1048576). The defaults and ranges in [`_options.py`](../../packages/py/src/safe_fetch_guard/_options.py) are the source. Because the README can drift silently, the check should cover both packages.

### Scope

- `scripts/check-docs` only, to extend the option-row comparison to `packages/py/README.md` and `packages/py/src/safe_fetch_guard/_options.py`.
- Out of scope: changing any default or the Python API.

### Acceptance criteria

1. `python scripts/check-docs` passes on the current tree.
2. A temporary edit that changes one Python README default makes the check fail and name the row. Revert the temporary change afterward.

### Starting points

The existing TypeScript comparison in `check-docs` shows how README rows are matched to source. Python defaults are set in `snapshot_options`.

### Verification

```sh
python scripts/check-docs
```

---

## 5. Add offline runtime smoke tests for the framework examples

**Suggested labels:** help wanted, larger task (design first)

### Context and impact

[`docs/examples/README.md`](../examples/README.md) states that CI parses the example modules with `node --check` and that the examples are not executed. The modules in [`docs/examples/src`](../examples/src) (Express, Fastify, Next.js route handler, and a shared HTTP error helper) have no runtime coverage, so a regression in how they call `validateUrl`, `safeFetch`, or the error codes would not be detected. The design choice of isolated examples is recorded in [ADR 0008](../decisions/0008-isolated-integration-examples.md), which must be read first.

### Scope

- A design note first, proposed as a numbered ADR under `docs/decisions/` following the ADR index. Owner approval is required before code changes, because ADR 0008 defines isolation from the framework dependencies.
- Afterward, an offline test that loads each example with stubs. It must not contact a real destination and must not install frameworks in the core package.
- Out of scope: running examples against live hosts, adding framework dependencies to `packages/ts`.

### Acceptance criteria

1. The ADR is accepted by the owner and listed in the decisions index.
2. Each example is exercised offline and returns the documented status or error code for at least one allowed and one denied URL.
3. No test performs DNS or network I/O.

### Starting points

Read [ADR 0008](../decisions/0008-isolated-integration-examples.md), [`http-error.mjs`](../examples/src/http-error.mjs), and the existing `check-docs` loop over `docs/examples/src/*.mjs`.

### Verification

```sh
python scripts/check-all
```

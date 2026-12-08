# Workflow design template

This inert example is for Phase 4 review. Replace the symbolic revision with a verified 40-character commit from the upstream action and the check placeholder with the reviewed repository command before activation.

```yaml
name: Repository checks
on: [pull_request]
permissions: {}
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@REVIEWED_FULL_COMMIT_SHA
        with:
          persist-credentials: false
      - name: Check repository
        run: REPLACE_WITH_VERIFIED_CHECK_COMMAND
```

Document the reviewed action release alongside the SHA. Keep publishing in a separate protected workflow with its own reviewed identity, trusted trigger and narrowly scoped token permissions.

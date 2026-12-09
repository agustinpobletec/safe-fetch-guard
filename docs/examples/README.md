# Integration examples

The [integration guide](../INTEGRATIONS.md) links to Express, Fastify and a
Next.js App Router handler. CI parses the JavaScript modules with
`node --check`. The examples are not executed in CI. To adapt a module, use
the framework already installed in your application and install the library
after publication. Keep `http-error.mjs` alongside the selected module.

The handler reports an upstream status as JSON and does not forward upstream
headers or content. Deploy only behind application authentication, rate and
concurrency limits, and network egress controls.

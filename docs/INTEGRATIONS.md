# Framework integration guides

CI syntax-checks the linked modules. The examples are not executed in CI.

- [Express](examples/src/express.mjs) exports a factory for an app with a
  `GET /fetch?url=…` route.
- [Fastify](examples/src/fastify.mjs) exports a factory for the same route.
- [Next.js](examples/src/next-route.mjs) exports a Web API `GET` handler.
  Use it in an App Router route such as `app/api/fetch/route.js`.

Each module validates the input and calls `safeFetch` without forwarding
request headers. Copy the [error mapper](examples/src/http-error.mjs) alongside
the chosen module. Responses contain a status as JSON or a stable error code.
Apply application authentication, rate and concurrency limits, and network
egress controls before exposing a URL-fetching endpoint. See the
[security model](SECURITY_MODEL.md).

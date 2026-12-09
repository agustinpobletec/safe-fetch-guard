# TLS test fixtures

`loopback.crt` and `loopback.key.pem` are test-only fixtures for local HTTP/TLS tests. The private key is unencrypted so the test server can load it. Neither file is a production certificate, credential, or key; never deploy or reuse them.

The certificate covers only `fixture.example` and `127.0.0.1`. Regenerate the pair from the repository root with `python scripts/generate-test-certificate`; if OpenSSL is not on `PATH`, pass its executable using `--openssl`. The generator creates a self-signed test certificate with a 100-year validity period. Check its dates and subject alternative names with `openssl x509 -in packages/ts/test/certs/loopback.crt -noout -dates -ext subjectAltName`.

The TLS tests do not assert a particular date, but Node's normal certificate validation necessarily checks the machine clock against the certificate validity interval. Keep the system clock correct; the long validity period avoids near-term expiration-driven test failures.

Generic secret scanners may flag the committed PEM private key. It is intentionally public test material. If a scanner is enabled, any exception must be limited to this exact fixture path; do not suppress key findings globally.

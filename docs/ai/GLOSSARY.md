# Glossary

| Term | Meaning in this project |
| --- | --- |
| SSRF | Server-side request forgery, where an untrusted party influences a server-side outbound request and can reach resources through that server's network identity. |
| DNS rebinding | A hostname supplies different address answers over time, making a separate connection-time lookup dangerous after validation. |
| Pinning | Connecting to the specific numeric address accepted by policy for the current hop. |
| SNI | TLS Server Name Indication, which carries a hostname during the handshake. Certificate identity verification is a separate requirement. |
| Host / authority | HTTP destination identity, including the port when applicable, retained even when the socket connects by numeric address. |
| Link-local | An address scoped to the local link. Some cloud environments expose instance metadata through link-local destinations. |
| IPv4-mapped IPv6 | An IPv6 representation that embeds an IPv4 address and requires classification of that embedded address. |
| NAT64 | Translation between IPv6 and IPv4. Some destination addresses encode IPv4 under a translation prefix. |
| Redirect hop | One transition to the URL designated by an HTTP redirect, with a fresh policy decision and destination check. |
| Provenance | Evidence relating a distributed package to its source and build process. |
| SBOM | Software bill of materials describing the components of a distributed artifact. |
| ADR | Architecture decision record documenting a choice, alternatives, rationale and consequences. |

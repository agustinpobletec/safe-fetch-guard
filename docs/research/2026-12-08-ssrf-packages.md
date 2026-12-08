# Which existing package contracts cover the intended fetch boundary?

Desk review, 2026-12-08. Compared upstream interfaces and published maintenance signals. No package was executed or tested for vulnerabilities.

| Package | Maintenance evidence | IPv6 and rebinding | Redirects and adoption limits |
| --- | --- | --- | --- |
| npm request-filtering-agent | Upstream release listing labels v3.3.1 latest. Multiple 3.x releases are visible. | Documents private IPv6 filtering and filtering at DNS lookup time to mitigate rebinding. Mapped and NAT64 parity with our proposed policy was not established. | Provides an HTTP(S) Agent. Redirect policy and using the correct agent on every hop depend on the consuming client. Behind a proxy it checks the proxy peer. Built-in fetch is outside its http.Agent interface. |
| PyPI safehttpx | PyPI reports a release on 2026-09-28. Its documentation records a runtime dependency change to httpx2 starting at 0.2.0. | Documents DNS validation and rebinding mitigation. The reviewed description does not specify prefix-by-prefix IPv6 behavior or the mixed-answer decision. | The documented entry point is async GET. A whole-chain redirect budget and validation contract were not established from the description. Custom transports and whitelisting affect enforcement. Using the original httpx requires an earlier version according to the maintainer. |

Sources: [request-filtering-agent README, supported clients and proxy behavior](https://github.com/azu/request-filtering-agent), [release history](https://github.com/azu/request-filtering-agent/releases), [npm listing](https://www.npmjs.com/package/request-filtering-agent), [safehttpx project description, metadata and release history](https://pypi.org/project/safehttpx/).

Both projects document related defenses and show release activity. Release activity alone says little about response times or future maintenance. An undocumented behavior is an evidence gap, not a finding of exposure. The proposed differentiator is a zero-dependency standalone transport with a documented policy and shared conformance suite. Comparative security and adoption claims require later evidence.

## README evidence gate

| Package | Outstanding behavioral claim | Verification state | README eligibility |
| --- | --- | --- | --- |
| request-filtering-agent | Mapped IPv6 and NAT64 equivalence to this policy | No versioned code test | Excluded |
| request-filtering-agent | End-to-end redirect behavior across client configurations | No versioned code test | Excluded |
| safehttpx | Per-prefix IPv6 coverage and mixed-answer selection | No versioned code test | Excluded |
| safehttpx | Per-hop validation and whole-chain redirect budget | No versioned code test | Excluded |

For each unresolved comparison, record the exact upstream package and client versions, an offline test path, observed outcome and date before moving the claim into README. Treat all other untested behavioral comparisons in this desk review the same way.

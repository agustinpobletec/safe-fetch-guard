# 0003 Caller headers and Phase 2 option limits

Status: accepted, 2026-12-08. Decision owner: project maintainer.

The approved API has no caller header option. The Phase 2 brief requires rejection of caller-supplied Host and stripping credentials on cross-origin redirects. This admits two observable contracts for a JavaScript caller passing a headers property.

Reject every defined headers option, including an empty object, with INVALID_POLICY before DNS or dialing. Type the option as `headers?: never`. The error names the option and omits all supplied values. Reject undocumented options and unsupported methods before I/O. TLS chain and identity checks are mandatory.

Generate exactly five headers per hop: Host from the current authority (port only when nondefault), User-Agent safe-fetch-guard/<package version>, Accept */*, Accept-Encoding gzip, deflate, br, and Connection close. Never send Authorization, Cookie or Proxy-Authorization. Count every followed redirect including same-origin hops. Default and hard maximum are three; callers may choose integers from zero to three. Accept identity, gzip, deflate and br individually; bound decoded bytes.

Allowlisted caller headers require a separate v1.x ADR and security review.

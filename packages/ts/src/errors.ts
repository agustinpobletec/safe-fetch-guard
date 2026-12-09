const messages = Object.freeze({
  INVALID_POLICY: 'Invalid request policy.', INVALID_URL: 'Invalid URL.', CREDENTIALS: 'URL credentials are forbidden.',
  SCHEME: 'Scheme is not permitted.', PORT: 'Port is not permitted.', HOST: 'Host is not permitted.',
  ADDRESS: 'Destination address is not permitted.', DNS: 'Name resolution failed.', CONNECTION: 'Connection failed.',
  TLS: 'TLS authentication failed.', REDIRECT: 'Invalid redirect.', REDIRECT_LIMIT: 'Redirect limit reached.',
  TIMEOUT: 'Request deadline expired.', ABORTED: 'Request was cancelled.', RESPONSE_LIMIT: 'Response exceeds the byte limit.',
  RESPONSE_ENCODING: 'Invalid response encoding.', RESPONSE_PROTOCOL: 'Invalid HTTP response.'
})
export type SafeFetchErrorCode = keyof typeof messages

export class SafeFetchError extends Error {
  readonly code: SafeFetchErrorCode
  constructor(code: SafeFetchErrorCode, option?: 'headers') {
    super(option === 'headers' ? 'The headers option is not supported.' : messages[code])
    this.name = 'SafeFetchError'
    this.code = code
  }
}

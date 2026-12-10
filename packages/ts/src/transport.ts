import * as http from 'node:http';
import * as https from 'node:https';
import {isIP, type Socket} from 'node:net';
import {finished} from 'node:stream/promises';
import {TLSSocket} from 'node:tls';
import {
  createBrotliDecompress, createGunzip, createInflate,
} from 'node:zlib';
import {SafeFetchError} from './errors.js';
import {packageVersion} from './version.js';

const HEADER_LIMIT = 16 * 1024;
const DECODER_CHUNK_SIZE = 16 * 1024;
const REDIRECT_STATUSES = new Set([301, 302, 303, 307, 308]);
const BODYLESS_STATUSES = new Set([204, 205, 304]);
const HOP_BY_HOP_HEADERS = new Set([
  'connection', 'keep-alive', 'proxy-authenticate', 'proxy-authorization',
  'te', 'trailer', 'transfer-encoding', 'upgrade',
]);
const CONNECT_FAILURES = new Set([
  'ECONNREFUSED', 'ECONNRESET', 'EHOSTUNREACH', 'ENETUNREACH', 'EADDRNOTAVAIL',
  'ETIMEDOUT',
]);

export class DialFailure extends Error {
  constructor() {
    super('TCP connection failed before request transmission.');
    this.name = 'DialFailure';
  }
}

interface PeerResult {
  readonly response?: Response;
  readonly location?: string;
}

function errorCode(error: unknown): string | undefined {
  if (typeof error !== 'object' || error === null || !('code' in error)) return undefined;
  return typeof error.code === 'string' ? error.code : undefined;
}

function abortError(signal: AbortSignal): Error {
  return signal.reason instanceof SafeFetchError
    ? signal.reason
    : new SafeFetchError('ABORTED');
}

function classifyRequestError(
  error: unknown,
  signal: AbortSignal,
  tcpConnected: boolean,
  secureConnected: boolean,
  secure: boolean,
): Error {
  if (signal.aborted) return abortError(signal);
  const code = errorCode(error);
  if (!tcpConnected && code && CONNECT_FAILURES.has(code)) return new DialFailure();
  if (secure && !secureConnected) return new SafeFetchError('TLS');
  // Node reports a close or reset before the message ends as ECONNRESET.
  if (code?.startsWith('HPE_') || (tcpConnected && code === 'ECONNRESET')) {
    return new SafeFetchError('RESPONSE_PROTOCOL');
  }
  return new SafeFetchError('CONNECTION');
}

const TABBED_CODING = /\r\ntransfer-encoding:[^\r\n]*[^\t \r\n] *\t[\t ]*\r\n/i;
const STATUS_LINE = /^HTTP\/\d\.\d ([1-9])\d\d[ \r]/;
// Node's own limit does not count whitespace padding, so the raw head needs a bound of its own.
const RAW_HEAD_LIMIT = 8 * HEADER_LIMIT;

// Node hides two things about a head: it accepts RTSP and ICE status lines, and it trims a
// trailing tab after its parser has refused to read the value as chunked, framing the body until
// close. Both are visible only in the raw bytes. Anything not understood here is refused.
function inspectHeads(socket: Socket, refuse: () => void): void {
  let pending = '';
  const stop = (accepted: boolean) => {
    socket.removeListener('data', inspect);
    pending = '';
    if (!accepted) refuse();
  };
  const inspect = (chunk: Buffer) => {
    pending = (pending + chunk.toString('latin1')).replace(/^[\r\n]+/, '');
    for (let end = pending.indexOf('\r\n\r\n'); end >= 0; end = pending.indexOf('\r\n\r\n')) {
      const block = pending.slice(0, end + 2);
      const status = STATUS_LINE.exec(block);
      if (!status || block.length > RAW_HEAD_LIMIT) return stop(false);
      if (status[1] !== '1') return stop(!TABBED_CODING.test(block));
      pending = pending.slice(end + 4).replace(/^[\r\n]+/, '');
    }
    if (pending.length > RAW_HEAD_LIMIT) stop(false);
  };
  socket.prependListener('data', inspect);
}

function headerValues(message: http.IncomingMessage, name: string): string[] {
  return message.headersDistinct[name] ?? [];
}

function responseCoding(message: http.IncomingMessage): string {
  const codings = headerValues(message, 'content-encoding');
  if (codings.length > 1) throw new SafeFetchError('RESPONSE_ENCODING');
  const coding = codings[0]?.trim().toLowerCase() ?? 'identity';
  if (coding.includes(',')) throw new SafeFetchError('RESPONSE_ENCODING');
  if (!['identity', 'gzip', 'deflate', 'br'].includes(coding)) {
    throw new SafeFetchError('RESPONSE_ENCODING');
  }
  return coding;
}

function responseHeaders(message: http.IncomingMessage, coding: string): Headers {
  const connectionFields = headerValues(message, 'connection')
    .flatMap(value => value.split(','))
    .map(value => value.trim().toLowerCase())
    .filter(Boolean);
  const excluded = new Set([...HOP_BY_HOP_HEADERS, ...connectionFields]);
  excluded.add('content-length');
  if (coding !== 'identity') {
    excluded.add('content-encoding');
  }

  const headers = new Headers();
  for (const [name, values] of Object.entries(message.headersDistinct)) {
    if (excluded.has(name) || !values || values.length === 0) continue;
    for (const value of values) headers.append(name, value);
  }
  return headers;
}

function makeDecoder(coding: string) {
  switch (coding) {
    case 'identity': return undefined;
    case 'gzip': return createGunzip({chunkSize: DECODER_CHUNK_SIZE});
    case 'deflate': return createInflate({chunkSize: DECODER_CHUNK_SIZE});
    case 'br': return createBrotliDecompress({chunkSize: DECODER_CHUNK_SIZE});
    default: throw new SafeFetchError('RESPONSE_ENCODING');
  }
}

// Reads on after the decoder has stopped, because broken framing outranks a bad coding.
// Resolves false once the peer has sent more than `budget` further bytes.
async function framingEnds(
  message: http.IncomingMessage,
  budget: number,
  signal: AbortSignal,
): Promise<boolean> {
  let seen = 0;
  let count: ((chunk: Buffer) => void) | undefined;
  const exceeded = new Promise<boolean>(resolve => {
    count = chunk => {
      seen += chunk.length;
      if (seen > budget) resolve(false);
    };
    message.on('data', count);
  });
  message.resume();
  try {
    return await Promise.race([finished(message).then(() => true), exceeded]);
  } catch {
    if (signal.aborted) throw abortError(signal);
    throw new SafeFetchError('RESPONSE_PROTOCOL');
  } finally {
    message.off('data', count!);
  }
}

async function readResponseBody(
  message: http.IncomingMessage,
  method: 'GET' | 'HEAD',
  coding: string,
  maximum: number,
  signal: AbortSignal,
): Promise<ArrayBuffer | null> {
  // A 205 may still carry bytes, so they are validated like any body and then discarded.
  const discard = message.statusCode === 205;
  if (method === 'HEAD' || (!discard && BODYLESS_STATUSES.has(message.statusCode ?? 0))) {
    for await (const _chunk of message) {
      if (signal.aborted) throw abortError(signal);
    }
    if (!message.complete) throw new SafeFetchError('RESPONSE_PROTOCOL');
    return null;
  }

  const decoder = makeDecoder(coding);
  let encodedLength = 0;
  if (decoder) {
    // pipe() does not forward a premature close, which would leave the decoder waiting.
    const interrupted = () => {
      if (!message.complete) decoder.destroy(new SafeFetchError('RESPONSE_PROTOCOL'));
    };
    message.once('error', interrupted);
    message.once('close', interrupted);
    message.on('data', (chunk: Buffer) => { encodedLength += chunk.length; });
    message.pipe(decoder);
  }
  const chunks: Buffer[] = [];
  let length = 0;
  let corrupt = false;
  try {
    for await (const chunk of decoder ?? message) {
      if (signal.aborted) throw abortError(signal);
      const buffer = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
      if (buffer.length > maximum - length) throw new SafeFetchError('RESPONSE_LIMIT');
      length += buffer.length;
      chunks.push(buffer);
    }
  } catch (error) {
    if (signal.aborted) throw abortError(signal);
    if (error instanceof SafeFetchError) throw error;
    if (!decoder) throw new SafeFetchError('RESPONSE_PROTOCOL');
    corrupt = true;
  } finally {
    decoder?.destroy();
  }

  if (decoder) {
    message.unpipe(decoder);
    if (!await framingEnds(message, maximum, signal)) throw new SafeFetchError('RESPONSE_ENCODING');
  }
  if (!message.complete) throw new SafeFetchError('RESPONSE_PROTOCOL');
  // No bytes at all is a normal 205, whatever coding it declares.
  if (discard && decoder && encodedLength === 0) return null;
  // Inflate and Brotli ignore what follows their stream, so compare arrival with consumption.
  if (corrupt || (decoder && decoder.bytesWritten !== encodedLength)) {
    throw new SafeFetchError('RESPONSE_ENCODING');
  }
  if (discard) return null;
  const buffer = new ArrayBuffer(length);
  const bytes = new Uint8Array(buffer);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.length;
  }
  return buffer;
}

function hostName(url: URL): string {
  return url.hostname.replace(/^\[|\]$/g, '');
}

function redirectLocation(message: http.IncomingMessage): string {
  const locations = headerValues(message, 'location');
  if (locations.length !== 1 || !locations[0]?.trim()) {
    throw new SafeFetchError('REDIRECT');
  }
  return locations[0];
}

export function requestPeer(
  url: URL,
  peer: string,
  method: 'GET' | 'HEAD',
  maximum: number,
  signal: AbortSignal,
): Promise<PeerResult> {
  if (signal.aborted) return Promise.reject(abortError(signal));
  const family = isIP(peer);
  if (!family || peer.includes('%')) {
    return Promise.reject(new SafeFetchError('CONNECTION'));
  }

  const secure = url.protocol === 'https:';
  const originHost = hostName(url);
  const port = url.port ? Number(url.port) : secure ? 443 : 80;
  const path = `${url.pathname || '/'}${url.search}`;
  const headers = {
    Host: url.host,
    'User-Agent': `safe-fetch-guard/${packageVersion}`,
    Accept: '*/*',
    'Accept-Encoding': 'gzip, deflate, br',
    Connection: 'close',
  };

  return new Promise((resolve, reject) => {
    let agent: http.Agent | undefined;
    let request: http.ClientRequest | undefined;
    let tcpConnected = false;
    let secureConnected = !secure;
    let settled = false;

    const cleanup = () => {
      signal.removeEventListener('abort', onAbort);
      agent?.destroy();
    };
    const fail = (error: Error) => {
      if (settled) return;
      settled = true;
      request?.destroy();
      cleanup();
      reject(error);
    };
    const succeed = (result: PeerResult) => {
      if (settled) return;
      settled = true;
      cleanup();
      resolve(result);
    };
    const onAbort = () => fail(abortError(signal));

    signal.addEventListener('abort', onAbort, {once: true});
    if (signal.aborted) {
      onAbort();
      return;
    }

    const common = {
      hostname: peer,
      family,
      port,
      path,
      method,
      headers,
      setHost: false,
      maxHeaderSize: HEADER_LIMIT,
      // A process-wide --insecure-http-parser must not relax the framing this transport relies on.
      insecureHTTPParser: false,
    };

    try {
      if (secure) {
        const secureAgent = new https.Agent({keepAlive: false, maxSockets: 1});
        agent = secureAgent;
        request = https.request({
          ...common,
          agent: secureAgent,
          servername: isIP(originHost) ? undefined : originHost,
          rejectUnauthorized: true,
        });
      } else {
        const directAgent = new http.Agent({keepAlive: false, maxSockets: 1});
        agent = directAgent;
        request = http.request({...common, agent: directAgent});
      }
    } catch {
      cleanup();
      reject(new SafeFetchError('CONNECTION'));
      return;
    }

    // Node silently drops headers past its count cap; the byte cap above is the only limit.
    request.maxHeadersCount = 0;

    request.on('socket', socket => {
      inspectHeads(socket, () => fail(new SafeFetchError('RESPONSE_PROTOCOL')));
      socket.once('connect', () => { tcpConnected = true; });
      if (socket instanceof TLSSocket) {
        socket.once('secureConnect', () => { secureConnected = true; });
      }
    });

    request.on('error', error => {
      fail(classifyRequestError(error, signal, tcpConnected, secureConnected, secure));
    });
    request.on('upgrade', (_response, socket) => {
      socket.destroy();
      fail(new SafeFetchError('RESPONSE_PROTOCOL'));
    });

    request.on('response', message => {
      void (async () => {
        if (signal.aborted) throw abortError(signal);
        const status = message.statusCode;
        if (status === undefined || status < 200 || status > 599) {
          throw new SafeFetchError('RESPONSE_PROTOCOL');
        }
        // Only chunked is decoded here; any other transfer coding would reach the caller raw.
        const transfer = headerValues(message, 'transfer-encoding');
        if (transfer.length && (transfer.length > 1 || !/^chunked *$/i.test(transfer[0]!))) {
          throw new SafeFetchError('RESPONSE_PROTOCOL');
        }
        if (REDIRECT_STATUSES.has(status)) {
          const location = redirectLocation(message);
          message.destroy();
          succeed({location});
          return;
        }

        const coding = responseCoding(message);
        const body = await readResponseBody(message, method, coding, maximum, signal);
        if (signal.aborted) throw abortError(signal);
        let response: Response;
        try {
          response = new Response(body, {
            status,
            statusText: message.statusMessage ?? '',
            headers: responseHeaders(message, coding),
          });
        } catch {
          // Values the parser tolerates but the Fetch API does not, such as controls in the reason.
          throw new SafeFetchError('RESPONSE_PROTOCOL');
        }
        succeed({response});
      })().catch(error => {
        const failure = error instanceof SafeFetchError
          ? error
          : classifyRequestError(error, signal, tcpConnected, secureConnected, secure);
        fail(failure);
      });
    });

    request.end();
  });
}

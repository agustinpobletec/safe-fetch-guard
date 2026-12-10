import {SafeFetchError} from './errors.js';
import {snapshotPolicy} from './policy.js';
import type {UrlPolicy} from './policy.js';

export interface SafeFetchOptions {
  readonly headers?: never;
  readonly policy?: UrlPolicy;
  readonly method?: 'GET' | 'HEAD';
  readonly maxRedirects?: number;
  readonly timeoutMs?: number;
  readonly maxResponseBytes?: number;
  readonly signal?: AbortSignal;
}

export interface RequestConfiguration {
  readonly method: 'GET' | 'HEAD';
  readonly signal: AbortSignal | undefined;
  readonly policy: UrlPolicy;
  readonly maxRedirects: number;
  readonly timeoutMs: number;
  readonly maxResponseBytes: number;
}

const optionNames = [
  'headers', 'policy', 'method', 'maxRedirects', 'timeoutMs', 'maxResponseBytes', 'signal',
];

function invalid(): never {
  throw new SafeFetchError('INVALID_POLICY');
}

function integer(value: unknown, fallback: number, min: number, max: number): number {
  if (value === undefined) return fallback;
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < min || value > max) {
    invalid();
  }
  return value;
}

const readAborted = Object.getOwnPropertyDescriptor(AbortSignal.prototype, 'aborted')!.get!;

// The platform getter, so own members of the caller's signal are never consulted.
export function isAborted(signal: AbortSignal): boolean {
  return readAborted.call(signal) as boolean;
}

function requireSignal(signal: unknown): void {
  try {
    if (signal instanceof AbortSignal) {
      isAborted(signal);
      return;
    }
  } catch {
    // Same code as any other value that is not a signal.
  }
  invalid();
}

export function snapshotOptions(options: SafeFetchOptions = {}): RequestConfiguration {
  if (options === null || typeof options !== 'object' ||
      (Object.getPrototypeOf(options) !== Object.prototype && Object.getPrototypeOf(options) !== null)) {
    invalid();
  }
  const keys = Reflect.ownKeys(options);
  if (keys.includes('headers')) throw new SafeFetchError('INVALID_POLICY', 'headers');
  for (const key of keys) {
    if (typeof key !== 'string' || !optionNames.includes(key) ||
        !Object.hasOwn(Object.getOwnPropertyDescriptor(options, key)!, 'value')) {
      invalid();
    }
  }

  const method = options.method === undefined ? 'GET' : options.method;
  if (method !== 'GET' && method !== 'HEAD') invalid();
  const signal = options.signal;
  if (signal !== undefined) requireSignal(signal);

  const policy = options.policy === undefined ? {} : snapshotPolicy(options.policy);

  return {
    method,
    signal,
    policy,
    maxRedirects: integer(options.maxRedirects, 3, 0, 3),
    timeoutMs: integer(options.timeoutMs, 5000, 1, 120000),
    maxResponseBytes: integer(options.maxResponseBytes, 1048576, 1, 67108864),
  };
}

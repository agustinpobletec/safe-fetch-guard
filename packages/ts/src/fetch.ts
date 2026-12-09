import {lookup} from 'node:dns/promises'
import {isIP} from 'node:net'
import {SafeFetchError} from './errors.js'
import {addressAllowed, resolveRedirect, validateUrl} from './policy.js'
import type {UrlPolicy} from './policy.js'
import {DialFailure, requestPeer} from './transport.js'

export interface SafeFetchOptions {
  readonly headers?: never
  readonly policy?: UrlPolicy
  readonly method?: 'GET' | 'HEAD'
  readonly maxRedirects?: number
  readonly timeoutMs?: number
  readonly maxResponseBytes?: number
  readonly signal?: AbortSignal
}

interface Dependencies {
  lookup(name: string): Promise<{address: string, family: number}[]>
  request: typeof requestPeer
}

function integer(value: unknown, fallback: number, min: number, max: number): number {
  if (value === undefined) return fallback
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < min || value > max)
    throw new SafeFetchError('INVALID_POLICY')
  return value
}

function snapshot(options: SafeFetchOptions) {
  const keys = ['headers','policy','method','maxRedirects','timeoutMs','maxResponseBytes','signal']
  if (!options || (Object.getPrototypeOf(options) !== Object.prototype && Object.getPrototypeOf(options) !== null))
    throw new SafeFetchError('INVALID_POLICY')
  for (const key of Reflect.ownKeys(options)) {
    if (typeof key !== 'string' || !keys.includes(key) ||
        !Object.hasOwn(Object.getOwnPropertyDescriptor(options,key)!, 'value'))
      throw new SafeFetchError('INVALID_POLICY')
  }
  if (options.headers !== undefined) throw new SafeFetchError('INVALID_POLICY', 'headers')
  const method = options.method === undefined ? 'GET' : options.method
  if (method !== 'GET' && method !== 'HEAD') throw new SafeFetchError('INVALID_POLICY')
  if (options.signal !== undefined && !(options.signal instanceof AbortSignal)) throw new SafeFetchError('INVALID_POLICY')
  return {
    method, signal:options.signal,
    policy: options.policy === undefined ? {} : structuredClone(options.policy),
    redirects:integer(options.maxRedirects,3,0,3),
    timeout:integer(options.timeoutMs,5000,1,120000),
    bytes:integer(options.maxResponseBytes,1048576,1,67108864)
  }
}

// The injected transport boundary is internal. Only safeFetch is in the package exports.
export async function runFetch(input: string, options: SafeFetchOptions, deps: Dependencies): Promise<Response> {
  const start = performance.now()
  let config: ReturnType<typeof snapshot>
  try { config = snapshot(options) } catch (error) {
    throw error instanceof SafeFetchError ? error : new SafeFetchError('INVALID_POLICY')
  }
  const controller = new AbortController()
  const expire = () => controller.abort(new SafeFetchError('TIMEOUT'))
  const cancel = () => controller.abort(new SafeFetchError('ABORTED'))
  const check = () => {
    if (performance.now() - start >= config.timeout) expire()
    controller.signal.throwIfAborted()
  }
  const timer = setTimeout(expire, Math.max(0,config.timeout - (performance.now()-start)))
  config.signal?.addEventListener('abort', cancel, {once:true})
  if (config.signal?.aborted) cancel()
  const cancelled = new Promise<never>((_,reject) => {
    controller.signal.addEventListener('abort',() => reject(controller.signal.reason),{once:true})
  })
  async function execute() {
    let current = input
    for (let hop = 0; ; hop++) {
      check()
      const target = validateUrl(current,config.policy)
      const url = new URL(target.href)
      let candidates = [target.hostname]
      if (target.hostKind === 'dns') {
        let answers
        try { answers = await deps.lookup(target.hostname + '.') }
        catch { throw new SafeFetchError('DNS') }
        check()
        candidates = []
        for (const {address,family} of answers) {
          if ((family !== 4 && family !== 6) || isIP(address) !== family || address.includes('%'))
            throw new SafeFetchError('DNS')
          if (addressAllowed(address,config.policy)) candidates.push(address)
          else if (config.policy.mixedDnsAnswers !== 'filter') throw new SafeFetchError('ADDRESS')
        }
        if (!answers.length) throw new SafeFetchError('DNS')
        if (!candidates.length) throw new SafeFetchError('ADDRESS')
      }
      let next: string | undefined
      for (const peer of new Set(candidates)) {
        check()
        let result
        try { result = await deps.request(url,peer,config.method,config.bytes,controller.signal) }
        catch (error) {
          check()
          if (error instanceof DialFailure) continue
          throw error
        }
        check()
        if (result.response) return result.response
        if (!result.location) throw new SafeFetchError('REDIRECT')
        if (hop >= config.redirects) throw new SafeFetchError('REDIRECT_LIMIT')
        next = resolveRedirect(result.location,url.href)
        if (url.protocol === 'https:' && new URL(next).protocol === 'http:') throw new SafeFetchError('REDIRECT')
        break
      }
      if (!next) throw new SafeFetchError('CONNECTION')
      current = next
    }
  }
  try { return await Promise.race([execute(),cancelled]) }
  catch (error) {
    check()
    throw error instanceof SafeFetchError ? error : new SafeFetchError('CONNECTION')
  } finally {
    clearTimeout(timer)
    config.signal?.removeEventListener('abort',cancel)
  }
}

export function safeFetch(input: string, options: SafeFetchOptions = {}): Promise<Response> {
  return runFetch(input,options,{lookup:name => lookup(name,{all:true,verbatim:true}), request:requestPeer})
}

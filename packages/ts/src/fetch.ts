import {lookup} from 'node:dns/promises'
import {SafeFetchError} from './errors.js'
import {resolveRedirect, validateUrl} from './policy.js'
import {isAborted, snapshotOptions} from './options.js'
import type {SafeFetchOptions} from './options.js'
import {resolvePeers} from './resolver.js'
import type {AddressResolver} from './resolver.js'
import {DialFailure, requestPeer} from './transport.js'

export type {SafeFetchOptions} from './options.js'

interface Dependencies {
  lookup: AddressResolver
  request: typeof requestPeer
}

// The injected transport boundary is internal. Only safeFetch is in the package exports.
export async function runFetch(input: string, options: SafeFetchOptions, deps: Dependencies): Promise<Response> {
  const start = performance.now()
  let config: ReturnType<typeof snapshotOptions>
  try { config = snapshotOptions(options) } catch (error) {
    throw error instanceof SafeFetchError ? error : new SafeFetchError('INVALID_POLICY')
  }
  const controller = new AbortController()
  const expire = () => controller.abort(new SafeFetchError('TIMEOUT'))
  const cancel = () => controller.abort(new SafeFetchError('ABORTED'))
  const check = () => {
    if (performance.now() - start >= config.timeoutMs) expire()
    controller.signal.throwIfAborted()
  }
  const timer = setTimeout(expire, Math.max(0,config.timeoutMs - (performance.now()-start)))
  // Platform methods only: the caller's signal may carry replaced members.
  const caller = config.signal
  const cancelled = new Promise<never>((_,reject) => {
    controller.signal.addEventListener('abort',() => reject(controller.signal.reason),{once:true})
  })
  async function execute() {
    let current = input
    for (let hop = 0; ; hop++) {
      check()
      const target = validateUrl(current,config.policy)
      const url = new URL(target.href)
      const candidates = await resolvePeers(target,config.policy,deps.lookup)
      check()
      let next: string | undefined
      for (const peer of new Set(candidates)) {
        check()
        let result
        try { result = await deps.request(url,peer,config.method,config.maxResponseBytes,controller.signal) }
        catch (error) {
          check()
          if (error instanceof DialFailure) continue
          throw error
        }
        check()
        if (result.response) return result.response
        if (!result.location) throw new SafeFetchError('REDIRECT')
        if (hop >= config.maxRedirects) throw new SafeFetchError('REDIRECT_LIMIT')
        next = resolveRedirect(result.location,url.href)
        if (url.protocol === 'https:' && new URL(next).protocol === 'http:') throw new SafeFetchError('REDIRECT')
        break
      }
      if (!next) throw new SafeFetchError('CONNECTION')
      current = next
    }
  }
  try {
    if (caller) {
      EventTarget.prototype.addEventListener.call(caller,'abort',cancel,{once:true})
      if (isAborted(caller)) cancel()
    }
    return await Promise.race([execute(),cancelled])
  }
  catch (error) {
    check()
    throw error instanceof SafeFetchError ? error : new SafeFetchError('CONNECTION')
  } finally {
    clearTimeout(timer)
    try {
      if (caller) EventTarget.prototype.removeEventListener.call(caller,'abort',cancel)
    } catch {
      // Only a hostile signal can throw here; it must not replace the outcome.
    }
  }
}

export function safeFetch(input: string, options: SafeFetchOptions = {}): Promise<Response> {
  return runFetch(input,options,{lookup:name => lookup(name,{all:true,verbatim:true}), request:requestPeer})
}

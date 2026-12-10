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

const ABORT_POLL_MS = 25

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
  const caller = config.signal
  let observed: AbortSignal | undefined
  let poll: NodeJS.Timeout | undefined
  // A signal that stops being readable counts as aborted rather than leaking its error.
  const callerAborted = (signal: AbortSignal): boolean => {
    try { return isAborted(signal) } catch { return true }
  }
  const check = () => {
    // The event can be suppressed by the caller's own listeners; the state cannot.
    if (caller && callerAborted(caller)) cancel()
    if (performance.now() - start >= config.timeoutMs) expire()
    controller.signal.throwIfAborted()
  }
  const timer = setTimeout(expire, Math.max(0,config.timeoutMs - (performance.now()-start)))
  const cancelled = new Promise<never>((_,reject) => {
    controller.signal.addEventListener('abort',() => reject(controller.signal.reason),{once:true})
  })
  // An abort can happen before anything awaits this promise.
  cancelled.catch(() => {})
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
      // No caller listener can intercept a derived signal. Node 22 still reads the caller's
      // public members to derive it, so the platform state is also polled as a backstop.
      try {
        observed = AbortSignal.any([caller])
        observed.addEventListener('abort',cancel,{once:true})
      } catch { observed = undefined }
      poll = setInterval(() => { if (callerAborted(caller)) cancel() }, ABORT_POLL_MS)
      if (callerAborted(caller)) cancel()
    }
    return await Promise.race([execute(),cancelled])
  }
  catch (error) {
    check()
    throw error instanceof SafeFetchError ? error : new SafeFetchError('CONNECTION')
  } finally {
    clearTimeout(timer)
    clearInterval(poll)
    observed?.removeEventListener('abort',cancel)
  }
}

export function safeFetch(input: string, options: SafeFetchOptions = {}): Promise<Response> {
  return runFetch(input,options,{lookup:name => lookup(name,{all:true,verbatim:true}), request:requestPeer})
}

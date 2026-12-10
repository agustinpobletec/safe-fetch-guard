import test from 'node:test'
import assert from 'node:assert/strict'
import {runFetch} from '../dist/esm/fetch.js'
import {DialFailure} from '../dist/esm/transport.js'
import {validateUrl} from '../dist/esm/policy.js'
import {SafeFetchError} from '../dist/esm/errors.js'

function harness(answers = ['8.8.8.8'], request = async () => ({response: new Response('ok')})) {
  const names = [], peers = [], urls = []
  const deps = {
    lookup: async name => {
      names.push(name)
      return answers.map(address => ({address, family: address.includes(':') ? 6 : 4}))
    },
    request: (...args) => { urls.push(args[0].href); peers.push(args[1]); return request(...args) }
  }
  return {names, peers, urls, fetch: (options, input = 'https://fixture.example/') => runFetch(input, options, deps)}
}

for (const headers of [undefined, {}, {Host:'private-secret'}, null, 'private-secret']) {
  test('defined headers fail before DNS and TCP', async () => {
    const h = harness()
    await assert.rejects(h.fetch({headers}), e => e.code === 'INVALID_POLICY' &&
      /headers/.test(e.message) && !e.message.includes('private-secret'))
    assert.deepEqual([h.names,h.peers],[[],[]])
  })
}
for (const options of [{agent:{}},{proxy:true},{dispatcher:{}},{ca:'secret'},
  {rejectUnauthorized:false},{body:''},{method:'POST'},{maxRedirects:4}]) {
  test('reject invalid option ' + Object.keys(options)[0], async () => {
    const h = harness()
    await assert.rejects(h.fetch(options), {code:'INVALID_POLICY'})
    assert.deepEqual([h.names,h.peers],[[],[]])
  })
}
test('preserves an allowed non-default port through the connector', async () => {
  const h = harness()
  const response = await h.fetch(
    {policy:{allowedPorts:{https:[8443]}}},
    'https://fixture.example:8443/path?q=1'
  )
  assert.equal(response.status,200)
  assert.deepEqual(h.names,['fixture.example.'])
  assert.deepEqual(h.peers,['8.8.8.8'])
  assert.deepEqual(h.urls,['https://fixture.example:8443/path?q=1'])
})
test('mixed DNS defaults to reject; filter retries approved peers only', async () => {
  const addresses = ['8.8.8.8','127.0.0.1','1.1.1.1']
  const h = harness(addresses, async (_, peer) => {
    if (peer === addresses[0]) throw new DialFailure()
    return {response:new Response('ok')}
  })
  await assert.rejects(h.fetch({}),{code:'ADDRESS'})
  assert.deepEqual(h.peers,[])
  await h.fetch({policy:{mixedDnsAnswers:'filter'}})
  assert.deepEqual(h.peers,['8.8.8.8','1.1.1.1'])
  assert.equal(h.names.length,2)
})
test('fallback uses one DNS snapshot and never retries non-dial failures', async () => {
  let lookups = 0
  const attempts = []
  const response = new Response('ok')
  const success = await runFetch('https://fixture.example/',{},{
    lookup:async () => {
      lookups++
      return lookups === 1
        ? [{address:'8.8.8.8',family:4},{address:'1.1.1.1',family:4}]
        : [{address:'127.0.0.1',family:4}]
    },
    request:async (_url,peer) => {
      attempts.push(peer)
      if (attempts.length === 1) throw new DialFailure()
      return {response}
    }
  })
  assert.equal(response.status,success.status)
  assert.equal(lookups,1)
  assert.deepEqual(attempts,['8.8.8.8','1.1.1.1'])

  let calls = 0
  await assert.rejects(runFetch('https://fixture.example/',{},{
    lookup:async () => [{address:'8.8.8.8',family:4},{address:'1.1.1.1',family:4}],
    request:async () => {calls++; throw new Error('failure after request transmission')}
  }),error => error.code === 'CONNECTION' && !error.message.includes('transmission'))
  assert.equal(calls,1)
})
test('downgrade before second lookup; same-origin redirects consume budget', async () => {
  for (const [location,code,n] of [['http://other.example/','REDIRECT',1],['/again','REDIRECT_LIMIT',4]]) {
    const h = harness(undefined,async () => ({location}))
    await assert.rejects(h.fetch({maxRedirects:3}),{code})
    assert.equal(h.names.length,n)
  }
})
test('allows an HTTP-to-HTTPS redirect and validates the new hop', async () => {
  const visited = []
  let calls = 0
  const h = harness(undefined,async url => {
    visited.push(url.href)
    return ++calls === 1
      ? {location:'https://other.example/secure'}
      : {response:new Response('ok')}
  })
  assert.equal((await h.fetch({maxRedirects:1},'http://fixture.example/')).status,200)
  assert.deepEqual(h.names,['fixture.example.','other.example.'])
  assert.deepEqual(visited,['http://fixture.example/','https://other.example/secure'])
})
test('redirect to a new hostname resolves and validates that hop', async () => {
  const visited = []
  let calls = 0
  const h = harness(undefined,async url => {
    visited.push(url.hostname)
    return ++calls === 1
      ? {location:'https://other.example/next'}
      : {response:new Response('ok')}
  })
  assert.equal((await h.fetch({})).status,200)
  assert.deepEqual(h.names,['fixture.example.','other.example.'])
  assert.deepEqual(visited,['fixture.example','other.example'])
})
test('private redirect targets fail before another DNS lookup or request', async () => {
  const h = harness(undefined,async () => ({location:'https://127.0.0.1/'}))
  await assert.rejects(h.fetch({}),{code:'ADDRESS'})
  assert.deepEqual(h.names,['fixture.example.'])
  assert.deepEqual(h.peers,['8.8.8.8'])
})
test('DNS timeout prevents late dialing', async () => {
  let finish, calls = 0
  const waiting = new Promise(resolve => {finish = resolve})
  await assert.rejects(runFetch('https://fixture.example/',{timeoutMs:10},{
    lookup:() => waiting, request:() => {calls++}
  }),{code:'TIMEOUT'})
  finish([{address:'8.8.8.8',family:4}])
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(calls,0)
})
test('pre-aborted signals and malformed input stop before DNS', async () => {
  const controller = new AbortController()
  controller.abort()
  const h = harness()
  await assert.rejects(h.fetch({signal:controller.signal}),{code:'ABORTED'})
  await assert.rejects(h.fetch({},'not a URL'),{code:'INVALID_URL'})
  assert.deepEqual([h.names,h.peers],[[],[]])
})
test('unexpected option proxy failures are sanitized before DNS', async () => {
  const h = harness()
  const options = new Proxy({}, {ownKeys() {throw new Error('private option data')}})
  await assert.rejects(h.fetch(options),error => error.code === 'INVALID_POLICY' &&
    !error.message.includes('private option data'))
  assert.deepEqual([h.names,h.peers],[[],[]])
})
test('missing redirect metadata and exhausted dial attempts return safe errors', async () => {
  const missingLocation = harness(undefined,async () => ({}))
  await assert.rejects(missingLocation.fetch({}),{code:'REDIRECT'})
  const exhausted = harness(['8.8.8.8','1.1.1.1'],async () => {throw new DialFailure()})
  await assert.rejects(exhausted.fetch({}),{code:'CONNECTION'})
  assert.deepEqual(exhausted.names,['fixture.example.'])
  assert.deepEqual(exhausted.peers,['8.8.8.8','1.1.1.1'])
})
test('DNS errors do not reveal resolver details, URL paths, or query values', async () => {
  const secret = '10.23.45.67-private-dns-result'
  await assert.rejects(runFetch('https://fixture.example/private-path?token='+secret,{},{
    lookup:async () => {throw new Error(secret)},
    request:async () => {throw new Error('request must not run')}
  }),error => error.code === 'DNS' &&
    ![error.message,JSON.stringify(error),error.stack].some(value => value.includes(secret)) &&
    ![error.message,JSON.stringify(error),error.stack].some(value => value.includes('private-path')))
})
const hidden = (target, name, value) => Object.defineProperty(target, name, {value, enumerable: false})
const restrictivePolicies = {
  'class getter rules': () => ({denylist: new (class { get hosts() { return ['fixture.example'] } })()}),
  'Object.create allow rules': () => ({allowlist: Object.create({cidrs: ['1.1.1.1/32']})}),
  'prototype denylist': () => Object.create({denylist: {hosts: ['fixture.example']}}),
  'non-enumerable hosts': () => ({denylist: hidden({}, 'hosts', ['fixture.example'])}),
  'non-enumerable denylist': () => hidden({}, 'denylist', {hosts: ['fixture.example']}),
  'non-enumerable allowedSchemes': () => hidden({}, 'allowedSchemes', ['http']),
  'non-enumerable allowedPorts entry': () => ({allowedPorts: hidden({}, 'https', [8443])}),
  'overridden array iterator': () => {
    const hosts = ['fixture.example']
    hosts[Symbol.iterator] = function* () {}
    return {denylist: {hosts}}
  },
  'revoked proxy': () => { const {proxy, revoke} = Proxy.revocable({}, {}); revoke(); return proxy },
  'trapping proxy': () => new Proxy({}, {get() { throw new Error('SECRET') }, ownKeys() { throw new Error('SECRET') }}),
}
for (const [label, make] of Object.entries(restrictivePolicies)) {
  test(`safeFetch and validateUrl reject alike: ${label}`, async () => {
    let expected
    try { validateUrl('https://fixture.example/', make()) } catch (error) { expected = error }
    assert.ok(expected instanceof SafeFetchError, `validateUrl: ${expected}`)
    const h = harness(['93.184.216.34'])
    await assert.rejects(h.fetch({policy: make()}), {code: expected.code})
    assert.deepEqual(h.peers, [])
    if (expected.code === 'INVALID_POLICY') assert.deepEqual(h.names, [])
  })
}

test('safeFetch keeps non-enumerable CIDR rules for literals and DNS answers', async () => {
  const policy = () => ({denylist: hidden({}, 'cidrs', ['93.184.216.0/24'])})
  for (const input of ['https://93.184.216.34/', 'https://fixture.example/']) {
    const h = harness(['93.184.216.34'])
    await assert.rejects(h.fetch({policy: policy()}, input), {code: 'ADDRESS'})
    assert.deepEqual(h.peers, [])
  }
})

test('an object that only looks like a signal is an invalid policy', async () => {
  const trapped = new Proxy(new AbortController().signal, {get() { throw new Error('SECRET') }})
  for (const signal of [Object.create(AbortSignal.prototype), trapped]) {
    const h = harness()
    await assert.rejects(h.fetch({signal}), {code: 'INVALID_POLICY'})
    assert.deepEqual([h.names, h.peers], [[], []])
  }
})

test('overridden signal members cannot leak errors or break cancellation', async () => {
  const broken = () => { throw new Error('SECRET') }
  for (const name of ['addEventListener', 'removeEventListener', 'aborted']) {
    const controller = new AbortController()
    Object.defineProperty(controller.signal, name, name === 'aborted' ? {get: broken} : {value: broken})
    assert.equal((await harness().fetch({signal: controller.signal})).status, 200)
    const pending = harness(undefined, () => new Promise(() => {})).fetch({signal: controller.signal})
    controller.abort()
    await assert.rejects(pending, {code: 'ABORTED'})
  }
})

test('cancellation survives a runtime whose AbortSignal.any reads caller members', async t => {
  // Node 22 reads the public aborted and reason members of each source.
  const any = AbortSignal.any
  AbortSignal.any = signals => {
    for (const signal of signals) if (signal.aborted) return AbortSignal.abort(signal.reason)
    return any.call(AbortSignal, signals)
  }
  t.after(() => { AbortSignal.any = any })
  for (const get of [() => { throw new Error('SECRET') }, () => true]) {
    const controller = new AbortController()
    Object.defineProperty(controller.signal, 'aborted', {get})
    assert.equal((await harness().fetch({signal: controller.signal})).status, 200)
    // Abort with the request in flight, where only the signal subscription can notice it.
    const pending = harness(undefined, () => new Promise(() => { setImmediate(() => controller.abort()) }))
      .fetch({signal: controller.signal, timeoutMs: 2000})
    await assert.rejects(pending, {code: 'ABORTED'})
  }
})

test('a signal that turns hostile after validation cannot leak its error', async () => {
  // Turn hostile after each successive property read, covering validation and registration.
  for (let allowed = 0; allowed <= 8; allowed++) {
    let reads = 0
    const signal = new Proxy(new AbortController().signal, {
      get(target, key) {
        if (++reads > allowed) throw new Error('SECRET')
        return Reflect.get(target, key)
      },
    })
    try {
      await harness().fetch({signal})
    } catch (error) {
      assert.ok(error instanceof SafeFetchError, `after ${allowed} reads: ${error}`)
    }
  }
})

test('total deadline aborts an active request', async () => {
  let requestSignal
  await assert.rejects(runFetch('https://fixture.example/',{timeoutMs:10},{
    lookup:async () => [{address:'8.8.8.8',family:4}],
    request:(_url,_peer,_method,_maximum,signal) => new Promise((_,reject) => {
      requestSignal = signal
      signal.addEventListener('abort',() => reject(signal.reason),{once:true})
    })
  }),{code:'TIMEOUT'})
  assert.equal(requestSignal.aborted,true)
})

test('an earlier listener cannot hide a caller abort', async () => {
  for (const answer of [true, false]) {
    const controller = new AbortController()
    controller.signal.addEventListener('abort', event => event.stopImmediatePropagation())
    const started = performance.now()
    await assert.rejects(runFetch('https://fixture.example/', {signal: controller.signal, timeoutMs: 5000}, {
      lookup: async () => [{address: '93.184.216.34', family: 4}],
      request: async () => {
        controller.abort()
        if (answer) return {response: new Response('late')}
        return new Promise(() => {})
      },
    }), {code: 'ABORTED'})
    assert.ok(performance.now() - started < 2000)
  }
})

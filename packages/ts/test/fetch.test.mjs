import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {runFetch} from '../dist/esm/fetch.js'
import {DialFailure} from '../dist/esm/transport.js'

function harness(answers = ['8.8.8.8'], request = async () => ({response: new Response('ok')})) {
  const names = [], peers = []
  const deps = {
    lookup: async name => {
      names.push(name)
      return answers.map(address => ({address, family: address.includes(':') ? 6 : 4}))
    },
    request: (...args) => { peers.push(args[1]); return request(...args) }
  }
  return {names, peers, fetch: (options, input = 'https://fixture.example/') => runFetch(input, options, deps)}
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
const corpus = JSON.parse(readFileSync(new URL('../../../fixtures/evasion/translated-addresses.json', import.meta.url)))
for (const c of corpus.filter(c => c.stage === 'offline-transport')) {
  test(c.id, async () => {
    const h = harness(c.scenario.resolverAnswers)
    const result = h.fetch({}, c.input)
    if (c.expected.decision === 'deny') {
      await assert.rejects(result, {code:c.expected.code})
      assert.deepEqual(h.peers, [])
    } else {
      assert.equal((await result).status, 200)
      assert.deepEqual(h.peers,c.scenario.resolverAnswers)
    }
    assert.deepEqual(h.names,['fixture.example.'])
  })
}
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
test('downgrade before second lookup; same-origin redirects consume budget', async () => {
  for (const [location,code,n] of [['http://other.example/','REDIRECT',1],['/again','REDIRECT_LIMIT',4]]) {
    const h = harness(undefined,async () => ({location}))
    await assert.rejects(h.fetch({maxRedirects:3}),{code})
    assert.equal(h.names.length,n)
  }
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
test('DNS errors do not reveal resolver details, URL paths, or query values', async () => {
  const secret = '10.23.45.67-private-dns-result'
  await assert.rejects(runFetch('https://fixture.example/private-path?token='+secret,{},{
    lookup:async () => {throw new Error(secret)},
    request:async () => {throw new Error('request must not run')}
  }),error => error.code === 'DNS' &&
    ![error.message,JSON.stringify(error),error.stack].some(value => value.includes(secret)) &&
    ![error.message,JSON.stringify(error),error.stack].some(value => value.includes('private-path')))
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

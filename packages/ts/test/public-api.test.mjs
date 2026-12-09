import assert from 'node:assert/strict'
import {execFile} from 'node:child_process'
import {createRequire} from 'node:module'
import {promisify} from 'node:util'
import {fileURLToPath} from 'node:url'
import test from 'node:test'
import * as esm from '../dist/esm/index.js'

const require = createRequire(import.meta.url)
const cjs = require('../dist/cjs/index.js')
const execFileAsync = promisify(execFile)

test('ESM and CJS expose the same supported public surface only', async () => {
  const expected = ['SafeFetchError', 'safeFetch', 'validateUrl']
  assert.deepEqual(Object.keys(esm).sort(), expected)
  assert.deepEqual(Object.keys(cjs).sort(), expected)
  assert.equal('runFetch' in esm, false)
  assert.equal('requestPeer' in esm, false)
  assert.equal('DialFailure' in cjs, false)
  await assert.rejects(esm.safeFetch('not a URL'), {code: 'INVALID_URL'})
})

test('safeFetch uses native DNS through an offline resolver stub', async () => {
  const script = `
    import assert from 'node:assert/strict'
    import {createRequire, syncBuiltinESMExports} from 'node:module'
    const require = createRequire(import.meta.url)
    const dns = require('node:dns/promises')
    const lookups = []
    dns.lookup = async hostname => {
      lookups.push(hostname)
      return [{address: '127.0.0.1', family: 4}]
    }
    syncBuiltinESMExports()
    const {safeFetch} = await import('./dist/esm/index.js')
    await assert.rejects(safeFetch('https://fixture.example/'), {code: 'ADDRESS'})
    assert.deepEqual(lookups, ['fixture.example.'])
  `
  await execFileAsync(process.execPath, ['--input-type=module', '-e', script], {
    cwd: fileURLToPath(new URL('..', import.meta.url)),
  })
})

test('safeFetch pins the DNS-approved peer with an offline transport stub', async () => {
  const script = `
    import assert from 'node:assert/strict'
    import {EventEmitter} from 'node:events'
    import {Readable} from 'node:stream'
    import {createRequire, syncBuiltinESMExports} from 'node:module'
    const require = createRequire(import.meta.url)
    const dns = require('node:dns/promises')
    const http = require('node:http')
    const lookups = []
    let requestOptions
    dns.lookup = async hostname => {
      lookups.push(hostname)
      return [{address: '8.8.8.8', family: 4}]
    }
    http.request = options => {
      requestOptions = options
      const request = new EventEmitter()
      request.end = () => queueMicrotask(() => {
        const response = Readable.from([Buffer.from('ok')])
        response.statusCode = 200
        response.statusMessage = 'OK'
        response.headersDistinct = {}
        response.complete = true
        request.emit('response', response)
      })
      request.destroy = () => {}
      return request
    }
    syncBuiltinESMExports()
    const {safeFetch} = await import('./dist/esm/index.js')
    const response = await safeFetch('http://fixture.example/')
    assert.equal(await response.text(), 'ok')
    assert.deepEqual(lookups, ['fixture.example.'])
    assert.equal(requestOptions.hostname, '8.8.8.8')
    assert.equal(requestOptions.headers.Host, 'fixture.example')
  `
  await execFileAsync(process.execPath, ['--input-type=module', '-e', script], {
    cwd: fileURLToPath(new URL('..', import.meta.url)),
  })
})

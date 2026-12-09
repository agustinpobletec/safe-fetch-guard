import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import test from 'node:test'
import * as esm from '../dist/esm/index.js'

const require = createRequire(import.meta.url)
const cjs = require('../dist/cjs/index.js')

test('ESM and CJS expose the same supported public surface only', async () => {
  const expected = ['SafeFetchError', 'safeFetch', 'validateUrl']
  assert.deepEqual(Object.keys(esm).sort(), expected)
  assert.deepEqual(Object.keys(cjs).sort(), expected)
  assert.equal('runFetch' in esm, false)
  assert.equal('requestPeer' in esm, false)
  assert.equal('DialFailure' in cjs, false)
  await assert.rejects(esm.safeFetch('not a URL'), {code: 'INVALID_URL'})
})

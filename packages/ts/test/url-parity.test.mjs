import assert from 'node:assert/strict';
import test from 'node:test';
import {resolveRedirect, validateUrl} from '../dist/esm/policy.js';

test('rejects hosts that still end in a dot after removing one', () => {
  for (const host of ['8.8.8.8..', '0..', '127.0.0.1..', '0x8080808..', '1.0..', 'public.example..',
    '8.8.8.8..:99999', '[::1.]']) {
    assert.throws(() => validateUrl(`http://${host}/`), {code: 'HOST'}, host);
  }
  assert.throws(() => resolveRedirect('//8.8.8.8..', 'http://public.example/'), {code: 'HOST'});
  assert.equal(validateUrl('http://8.8.8.8./').hostname, '8.8.8.8');
});

test('rejects U+0085 and lone surrogates before any other URL rule', () => {
  for (const bad of ['\u0085', '\ud800', '\udfff']) {
    for (const input of [`http://example.com/${bad}`, `http://example.com/?q=${bad}`,
      `http://example.com/#${bad}`, `http://u@a.com/${bad}`, `ftp://a.com/${bad}`,
      `http://127.0.0.1/${bad}`]) {
      assert.throws(() => validateUrl(input), {code: 'INVALID_URL'}, JSON.stringify(input));
    }
    assert.throws(() => resolveRedirect(`/a${bad}`, 'http://example.com/'), {code: 'INVALID_URL'});
  }
  assert.equal(validateUrl('http://example.com/\u{1f600}').href, 'http://example.com/%F0%9F%98%80');
});

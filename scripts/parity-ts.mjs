import {readFileSync, readdirSync} from 'node:fs';
import {isIP} from 'node:net';
import {runFetch} from '../packages/ts/dist/esm/fetch.js';
import {validateUrl} from '../packages/ts/dist/esm/policy.js';
import {SafeFetchError} from '../packages/ts/dist/esm/errors.js';
import {snapshotOptions} from '../packages/ts/dist/esm/options.js';

const root = new URL('../', import.meta.url);
const read = path => readFileSync(new URL(path, root), 'utf8');
const directory = 'fixtures/evasion/';
const cases = readdirSync(new URL(directory, root)).filter(x => x.endsWith('.json')).sort()
  .flatMap(name => JSON.parse(read(directory + name)));
const rows = [];
function rejected(error) {
  if (!(error instanceof SafeFetchError)) throw error;
  return {decision: 'deny', code: error.code};
}
for (const item of cases) {
  const names = [], requests = [];
  let validation, fetch;
  try {
    const target = validateUrl(item.input);
    validation = {decision: 'allow', href: target.href};
  } catch (error) { validation = rejected(error); }
  try {
    const response = await runFetch(item.input, {}, {
      lookup: async name => {
        names.push(name);
        return (item.scenario?.resolverAnswers ?? ['8.8.8.8']).map(address => ({address, family: isIP(address)}));
      },
      request: async (url, peer) => {
        requests.push({href: url.href, peer});
        return {response: new Response(null, {status: item.scenario?.responseStatus ?? 200})};
      }
    });
    fetch = {decision: 'allow', status: response.status};
  } catch (error) { fetch = rejected(error); }
  const stage = validation.decision === 'deny' ? 'pure' : fetch.decision === 'deny' ? 'offline-transport' : null;
  rows.push({id: item.id, expected: item.expected, validation, fetch, stage, names, requests});
}
const snake = name => name.replace(/[A-Z]/g, c => '_' + c.toLowerCase());
const optionsSource = read('packages/ts/src/options.ts');
const table = optionsSource.match(/const optionNames = \[([^\]]+)\]/)?.[1];
if (!table) throw Error('Cannot inspect TypeScript option keys');
const options = [...table.matchAll(/'([a-zA-Z]+)'/g)].map(match => snake(match[1])).sort();
const errorSource = read('packages/ts/src/errors.ts');
const messageTable = errorSource.match(/const messages = Object.freeze\(\{([^}]+)\}/)?.[1];
if (!messageTable) throw Error('Cannot inspect TypeScript error codes');
const errors = Object.fromEntries([...messageTable.matchAll(/([A-Z_]+):/g)].map(([,code]) => [code, new SafeFetchError(code).message]));
const defaults = Object.fromEntries(Object.entries(snapshotOptions({})).map(([k,v]) => [snake(k), v ?? null]));
console.log(JSON.stringify({rows, options, defaults, errors}));

import {execFileSync} from 'node:child_process';
import {mkdtemp, mkdir, readdir, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const packageRoot = fileURLToPath(new URL('../',import.meta.url));
const compiler = fileURLToPath(new URL('../node_modules/typescript/bin/tsc',import.meta.url));
const npmCli = process.env.npm_execpath;
if (!npmCli) throw new Error('Run this verification through npm run verify:pack.');

const temporaryRoot = await mkdtemp(join(tmpdir(),'safe-fetch-guard-pack-'));
const packDirectory = join(temporaryRoot,'pack');
const consumerDirectory = join(temporaryRoot,'consumer');

function npm(args,cwd) {
  execFileSync(process.execPath,[npmCli,...args],{cwd,stdio:'inherit'});
}

try {
  await Promise.all([mkdir(packDirectory),mkdir(consumerDirectory)]);
  npm(['pack','--ignore-scripts','--pack-destination',packDirectory],packageRoot);
  const archiveName = (await readdir(packDirectory)).find(name => name.endsWith('.tgz'));
  if (!archiveName) throw new Error('npm pack did not produce an archive.');
  const archive = join(packDirectory,archiveName);

  await writeFile(join(consumerDirectory,'package.json'),'{"private":true,"type":"module"}\n');
  npm(['install','--offline','--ignore-scripts','--no-audit','--no-fund','--no-save',
    '--package-lock=false',archive],consumerDirectory);

  execFileSync(process.execPath,['--input-type=module','-e',
    `import assert from 'node:assert/strict';
     import * as api from 'safe-fetch-guard';
     assert.deepEqual(Object.keys(api).sort(),['SafeFetchError','safeFetch','validateUrl']);
     assert.equal(api.validateUrl('https://8.8.8.8/').hostname,'8.8.8.8');`,
  ],{cwd:consumerDirectory,stdio:'inherit'});

  execFileSync(process.execPath,['-e',
    `const assert=require('node:assert/strict');
     const api=require('safe-fetch-guard');
     assert.deepEqual(Object.keys(api).sort(),['SafeFetchError','safeFetch','validateUrl']);
     assert.equal(api.validateUrl('https://8.8.8.8/').hostname,'8.8.8.8');`,
  ],{cwd:consumerDirectory,stdio:'inherit'});

  await Promise.all([
    writeFile(join(consumerDirectory,'esm-consumer.mts'),
      `import {safeFetch, validateUrl} from 'safe-fetch-guard';\n`+
      `validateUrl('https://8.8.8.8/');\n`+
      `safeFetch('https://8.8.8.8/', {method:'HEAD'});\n`+
      `// @ts-expect-error caller-controlled headers are unsupported\n`+
      `safeFetch('https://8.8.8.8/', {headers:{}});\n`),
    writeFile(join(consumerDirectory,'cjs-consumer.cts'),
      `import api = require('safe-fetch-guard');\n`+
      `api.validateUrl('https://8.8.8.8/');\n`+
      `api.safeFetch('https://8.8.8.8/', {method:'GET'});\n`+
      `// @ts-expect-error caller-controlled headers are unsupported\n`+
      `api.safeFetch('https://8.8.8.8/', {headers:{}});\n`),
  ]);
  execFileSync(process.execPath,[compiler,'--noEmit','--strict','--target','ES2022',
    '--module','NodeNext','--moduleResolution','NodeNext','esm-consumer.mts','cjs-consumer.cts'],
  {cwd:consumerDirectory,stdio:'inherit'});
} finally {
  await rm(temporaryRoot,{recursive:true,force:true});
}

import {execFileSync} from 'node:child_process';
import {mkdtemp, mkdir, readdir, readFile, rm, writeFile} from 'node:fs/promises';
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

function npmCapture(args,cwd) {
  return execFileSync(process.execPath,[npmCli,...args],{
    cwd,
    encoding:'utf8',
    stdio:['ignore','pipe','inherit'],
  });
}

function assertNoRuntimeHooksOrDependencies(manifest, location) {
  const runtimeDependencyFields = [
    'dependencies', 'optionalDependencies', 'peerDependencies',
    'bundledDependencies', 'bundleDependencies',
  ];
  for (const field of runtimeDependencyFields) {
    const value = manifest[field];
    if (Array.isArray(value) ? value.length > 0 : value && Object.keys(value).length > 0) {
      throw new Error(`${location} declares runtime dependency metadata in "${field}".`);
    }
  }

  const installHooks = [
    'preinstall', 'install', 'postinstall', 'prepare', 'prepublish', 'prepublishOnly',
  ];
  for (const hook of installHooks) {
    if (manifest.scripts?.[hook]) {
      throw new Error(`${location} declares the lifecycle script "${hook}".`);
    }
  }
}

const productionModules = [
  'errors', 'fetch', 'index', 'ip', 'options', 'policy', 'resolver', 'transport', 'version',
];
const expectedArchivePaths = new Set([
  'LICENSE',
  'README.md',
  'package.json',
  'dist/cjs/package.json',
  ...['cjs','esm'].flatMap(format =>
    productionModules.flatMap(module =>
      ['.js','.d.ts','.js.map'].map(extension => `dist/${format}/${module}${extension}`),
    ),
  ),
]);

async function packageFiles(root, prefix = '') {
  const files = [];
  for (const entry of await readdir(join(root,prefix),{withFileTypes:true})) {
    const path = prefix ? `${prefix}/${entry.name}` : entry.name;
    if (entry.isDirectory()) files.push(...await packageFiles(root,path));
    else files.push(path);
  }
  return files;
}

try {
  await Promise.all([mkdir(packDirectory),mkdir(consumerDirectory)]);
  const sourceManifest = JSON.parse(await readFile(join(packageRoot,'package.json'),'utf8'));
  assertNoRuntimeHooksOrDependencies(sourceManifest,'Source package.json');
  if (JSON.stringify(sourceManifest.files) !== JSON.stringify(['dist'])) {
    throw new Error('The package allowlist must contain only "dist".');
  }

  const packResult = JSON.parse(npmCapture(
    ['pack','--json','--ignore-scripts','--pack-destination',packDirectory],
    packageRoot,
  ))[0];
  if (!packResult || !Array.isArray(packResult.files)) {
    throw new Error('npm pack did not return a valid archive manifest.');
  }

  const packedPaths = packResult.files.map(file => file.path).sort();
  const unexpectedPaths = packedPaths.filter(path => !expectedArchivePaths.has(path));
  if (unexpectedPaths.length > 0) {
    throw new Error(`Unexpected files in package archive: ${unexpectedPaths.join(', ')}`);
  }
  const missingPaths = [...expectedArchivePaths].filter(path => !packedPaths.includes(path));
  if (missingPaths.length > 0) {
    throw new Error(`Required files missing from package archive: ${missingPaths.join(', ')}`);
  }
  console.log(`Verified archive contents: ${packedPaths.join(', ')}`);

  const archives = (await readdir(packDirectory)).filter(name => name.endsWith('.tgz'));
  if (archives.length !== 1) throw new Error('npm pack did not produce exactly one archive.');
  const archiveName = archives[0];
  const archive = join(packDirectory,archiveName);

  await writeFile(join(consumerDirectory,'package.json'),'{"private":true,"type":"module"}\n');
  npm(['install','--offline','--ignore-scripts','--no-audit','--no-fund','--no-save',
    '--package-lock=false',archive],consumerDirectory);
  const installedPackageDirectory = join(consumerDirectory,'node_modules',sourceManifest.name);
  const installedManifest = JSON.parse(await readFile(join(installedPackageDirectory,'package.json'),'utf8'));
  assertNoRuntimeHooksOrDependencies(installedManifest,'Packed package.json');
  const installedPaths = (await packageFiles(installedPackageDirectory)).sort();
  const unexpectedInstalledPaths = installedPaths.filter(path => !expectedArchivePaths.has(path));
  if (unexpectedInstalledPaths.length > 0) {
    throw new Error(`Unexpected installed package files: ${unexpectedInstalledPaths.join(', ')}`);
  }
  const missingInstalledPaths = [...expectedArchivePaths].filter(path => !installedPaths.includes(path));
  if (missingInstalledPaths.length > 0) {
    throw new Error(`Required installed package files missing: ${missingInstalledPaths.join(', ')}`);
  }

  const packageName = JSON.stringify(sourceManifest.name);
  execFileSync(process.execPath,['--input-type=module','-e',
    `import assert from 'node:assert/strict';
     import * as api from ${packageName};
     assert.deepEqual(Object.keys(api).sort(),['SafeFetchError','safeFetch','validateUrl']);
     assert.equal(api.validateUrl('https://8.8.8.8/').hostname,'8.8.8.8');`,
  ],{cwd:consumerDirectory,stdio:'inherit'});

  execFileSync(process.execPath,['-e',
    `const assert=require('node:assert/strict');
     const api=require(${packageName});
     assert.deepEqual(Object.keys(api).sort(),['SafeFetchError','safeFetch','validateUrl']);
     assert.equal(api.validateUrl('https://8.8.8.8/').hostname,'8.8.8.8');`,
  ],{cwd:consumerDirectory,stdio:'inherit'});

  await Promise.all([
    writeFile(join(consumerDirectory,'esm-consumer.mts'),
      `import {safeFetch, validateUrl} from ${packageName};\n`+
      `validateUrl('https://8.8.8.8/');\n`+
      `safeFetch('https://8.8.8.8/', {method:'HEAD'});\n`+
      `// @ts-expect-error caller-controlled headers are unsupported\n`+
      `safeFetch('https://8.8.8.8/', {headers:{}});\n`),
    writeFile(join(consumerDirectory,'cjs-consumer.cts'),
      `import api = require(${packageName});\n`+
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

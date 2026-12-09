import {mkdirSync, rmSync, writeFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const compiler = fileURLToPath(new URL('../node_modules/typescript/bin/tsc', import.meta.url));
const mode = process.argv[2];
const projects = mode === '--policy'
  ? ['tsconfig.policy.json']
  : mode === '--options'
    ? ['tsconfig.options.json']
  : mode === '--resolver'
    ? ['tsconfig.resolver.json']
  : mode === '--transport'
    ? ['tsconfig.transport.json']
  : mode === '--check'
    ? ['tsconfig.esm.json', 'tsconfig.cjs.json']
    : ['tsconfig.esm.json', 'tsconfig.cjs.json'];

if (mode !== undefined && !['--policy', '--options', '--resolver', '--transport', '--check'].includes(mode)) {
  process.stderr.write(`Unknown build mode: ${mode}\n`);
  process.exitCode = 2;
} else {
  if (mode !== '--check') {
    rmSync(new URL('../dist/', import.meta.url), {recursive: true, force: true});
  }
  for (const project of projects) {
    const args = ['--project', project];
    if (mode === '--check') args.push('--noEmit');
    const result = spawnSync(process.execPath, [compiler, ...args], {cwd: root, stdio: 'inherit'});
    if (result.error) throw result.error;
    if (result.status !== 0) {
      process.exitCode = result.status ?? 1;
      break;
    }
  }

  if (!process.exitCode && !['--policy', '--options', '--resolver', '--transport', '--check'].includes(mode)) {
    const cjs = new URL('../dist/cjs/', import.meta.url);
    mkdirSync(cjs, {recursive: true});
    writeFileSync(new URL('package.json', cjs), '{"type":"commonjs"}\n');
  }
}

import { build } from 'esbuild';
import { copyFileSync, mkdirSync, existsSync, statSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '..');
const docs = resolve(root, 'docs');

mkdirSync(resolve(docs, 'assets'), { recursive: true });

await build({
  entryPoints: [resolve(here, 'src/main.js')],
  bundle: true,
  minify: true,
  format: 'iife',
  target: ['es2020'],
  outfile: resolve(docs, 'app.js'),
  legalComments: 'none',
  logLevel: 'info',
});

copyFileSync(resolve(here, 'index.html'), resolve(docs, 'index.html'));
copyFileSync(resolve(here, 'src/style.css'), resolve(docs, 'style.css'));

const blend = resolve(root, 'blender/mushika_mandir.blend');
if (existsSync(blend)) {
  copyFileSync(blend, resolve(docs, 'assets/mushika-mandir.blend'));
}

for (const f of ['app.js', 'index.html', 'style.css', 'assets/mushika-mandir.glb', 'assets/mushika-mandir.blend']) {
  const p = resolve(docs, f);
  if (existsSync(p)) console.log(f.padEnd(34), (statSync(p).size / 1024).toFixed(1) + ' KB');
  else console.log(f.padEnd(34), 'MISSING');
}

#!/usr/bin/env node
// Bulk-extract HotS CASC files into a folder, keeping the lowercase in-storage paths.
// The casclib CLI extracts one file per process (seconds each); this opens the storage once.
//
//   node tools/casc_extract.mjs "<HotS install>/HeroesData" <out-dir> [mask ...]
//   default mask: mods\*        e.g. masks: "mods\*.xml" "mods\*.galaxy" "mods\*gamestrings.txt"
//
// Existing files are skipped (so a rerun resumes). Uses @jamiephan/casclib from the Try Mode clone.
import { createRequire } from 'node:module';
import { mkdirSync, existsSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(join(here, '..', 'HeroesOfTheStorm_TryMode2.0', 'package.json'));
const { Storage } = require('@jamiephan/casclib');

const [storagePath, outDir, ...masks] = process.argv.slice(2);
if (!storagePath || !outDir) {
  console.error('usage: node tools/casc_extract.mjs <HeroesData> <out-dir> [mask ...]');
  process.exit(2);
}
const out = resolve(outDir);
const storage = Storage.open(storagePath);
let done = 0, skipped = 0, failed = 0;
const seen = new Set();
try {
  for (const mask of masks.length ? masks : ['mods\\*']) {
    for (const entry of storage.files(mask)) {
      const name = entry.fileName;
      if (seen.has(name)) continue;
      seen.add(name);
      const dest = join(out, ...name.split(/[\\/]/));
      if (existsSync(dest)) { skipped++; continue; }
      try {
        mkdirSync(dirname(dest), { recursive: true });
        writeFileSync(dest, await storage.readFileAsync(name), { flag: 'wx' });
        if (++done % 5000 === 0) console.log(`${done} extracted...`);
      } catch (err) {
        failed++;
        console.error(`FAIL ${name}: ${err.message}`);
      }
    }
  }
} finally {
  storage.close();
}
console.log(`extracted ${done}, skipped ${skipped} existing, failed ${failed} -> ${out}`);
process.exit(failed ? 1 : 0);

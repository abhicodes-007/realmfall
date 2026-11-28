// Builds every released version (each vX.Y.Z tag) into <out>/vX.Y.Z/, and a list of them
// at <out>/versions/, so old versions stay playable next to the current one.
//
//   node --experimental-strip-types scripts/archive.mjs [--out dist] [--cache .archive-cache] [--jobs 4]
//
// Each tag is built from its own source and lockfile, exactly as it was released, and the
// raw build is kept in the cache directory: tags never move, so a cached build is only
// redone if its tag now points at a different commit. Copying a build into <out> adds a
// small script to its index.html that gives it its own saves (see SHIM) and a banner
// saying which version it is.

import { execFileSync, spawn } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { cpus, tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 ? args[i + 1] : fallback;
};
const OUT = resolve(opt('out', 'dist'));
const CACHE = resolve(opt('cache', '.archive-cache'));
const JOBS = Number(opt('jobs', Math.min(4, cpus().length)));
const ROOT = resolve(import.meta.dirname, '..');

const git = (...a) => execFileSync('git', a, { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();

const tags = git('tag', '-l', 'v*', '--sort=-v:refname')
  .split('\n')
  .filter((t) => /^v\d+\.\d+\.\d+$/.test(t));
if (!tags.length) throw new Error('No vX.Y.Z tags found (is this a shallow clone? fetch with --tags)');

function run(cmd, a, cwd) {
  return new Promise((ok, fail) => {
    const p = spawn(cmd, a, {
      cwd,
      env: { ...process.env, PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD: '1', CI: '1' },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let log = '';
    p.stdout.on('data', (d) => (log += d));
    p.stderr.on('data', (d) => (log += d));
    p.on('close', (code) => (code === 0 ? ok(log) : fail(new Error(`${cmd} ${a.join(' ')} failed in ${cwd}:\n${log}`))));
  });
}

/** Builds one tag into the cache, unless it is already there for the same commit. */
async function build(tag) {
  const commit = git('rev-parse', `${tag}^{commit}`);
  const dir = join(CACHE, tag);
  const meta = join(dir, '.archive.json');
  if (existsSync(meta) && JSON.parse(readFileSync(meta, 'utf8')).commit === commit) return 'cached';

  const src = join(tmpdir(), `realmfall-archive-${tag}`);
  rmSync(src, { recursive: true, force: true });
  git('worktree', 'prune');
  git('worktree', 'add', '--detach', '--force', src, commit);
  try {
    await run('npm', ['ci', '--ignore-scripts', '--no-audit', '--no-fund', '--loglevel=error'], src);
    // The tag's own `vite build`, with its own vite.config.ts. (Its `npm run build` also runs
    // `tsc --noEmit`, which only checks types and changes nothing in the output.)
    rmSync(dir, { recursive: true, force: true });
    await run('npx', ['vite', 'build', '--outDir', dir, '--emptyOutDir', '--logLevel', 'warn'], src);
    writeFileSync(meta, JSON.stringify({ tag, commit, built: new Date().toISOString() }));
    return 'built';
  } finally {
    git('worktree', 'remove', '--force', src);
  }
}

// Runs in an archived version before the game does. Every save key gets a per-version
// prefix, so an old version starts with its own heroes and can never read or overwrite the
// current game's saves (old code doesn't know newer save formats). The game only uses
// localStorage.getItem and setItem; removeItem is covered too in case.
const SHIM = (tag, latest) => `<script>
(function () {
  var P = 'realmfall@${tag}:';
  try {
    var L = window.localStorage, S = Storage.prototype, g = S.getItem, s = S.setItem, r = S.removeItem;
    S.getItem = function (k) { return g.call(this, this === L ? P + k : k); };
    S.setItem = function (k, v) { return s.call(this, this === L ? P + k : k, v); };
    S.removeItem = function (k) { return r.call(this, this === L ? P + k : k); };
  } catch (e) {}
  addEventListener('DOMContentLoaded', function () {
    try { if (sessionStorage.getItem(P + 'banner') === 'off') return; } catch (e) {}
    var b = document.createElement('div');
    b.id = 'archive-banner';
    b.innerHTML = 'Realmfall ${tag} · ${latest ? 'the current version, with saves apart from the main game' : 'an old version, with its own saves'} · <a href="../">Play the latest</a> · <a href="../versions/">All versions</a> <button aria-label="Hide">×</button>';
    b.querySelector('button').onclick = function () {
      b.remove();
      try { sessionStorage.setItem(P + 'banner', 'off'); } catch (e) {}
    };
    document.body.appendChild(b);
  });
})();
</script>
<style>
#archive-banner { position: fixed; top: max(4px, env(safe-area-inset-top)); left: 50%; transform: translateX(-50%); z-index: 2147483647;
  max-width: calc(100vw - 16px); box-sizing: border-box; padding: 3px 4px 3px 10px; border-radius: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  background: rgba(20, 12, 8, 0.85); border: 1px solid #6a4a28; color: #d8c8a8; font: 12px/18px system-ui, sans-serif; }
#archive-banner a { color: #e8b860; }
#archive-banner button { margin-left: 4px; padding: 0 6px; border: 0; background: none; color: #d8c8a8; font: inherit; font-size: 15px; cursor: pointer; }
</style>`;

function install(tag, latest) {
  const dest = join(OUT, tag);
  rmSync(dest, { recursive: true, force: true });
  cpSync(join(CACHE, tag), dest, { recursive: true, filter: (f) => !f.endsWith('.archive.json') });
  const index = join(dest, 'index.html');
  const html = readFileSync(index, 'utf8')
    .replace('<head>', `<head>\n${SHIM(tag, latest)}\n<meta name="robots" content="noindex" />`)
    .replace(/<title>[^<]*<\/title>/, `<title>Realmfall ${tag}</title>`);
  writeFileSync(index, html);
}

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

async function versionsPage() {
  const { CHANGELOG } = await import('../src/changelog.ts');
  const notes = new Map(CHANGELOG.map((c) => [`v${c.version}`, c]));
  const latest = `v${CHANGELOG[0].version}`;
  const rows = tags
    .map((tag) => {
      const c = notes.get(tag);
      const date = c?.date ?? git('log', '-1', '--format=%cs', tag);
      const list = c ? `<ul>${c.notes.map((n) => `<li>${esc(n)}</li>`).join('')}</ul>` : '';
      const now = tag === latest ? ' <span class="now">current</span>' : '';
      const title = c?.title ? ` ${esc(c.title)}` : '';
      return `<section><h2><a href="../${tag}/">${tag}</a>${title}${now} <time>${date}</time></h2>${list}</section>`;
    })
    .join('\n');
  mkdirSync(join(OUT, 'versions'), { recursive: true });
  writeFileSync(
    join(OUT, 'versions', 'index.html'),
    `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Realmfall versions</title>
<link rel="icon" href="../icon.svg" type="image/svg+xml" />
<style>
  body { margin: 0 auto; max-width: 760px; padding: 16px; background: #0a0604; color: #d8c8a8; font: 15px/1.5 system-ui, sans-serif; }
  h1 { color: #e8b860; font-size: 22px; }
  h2 { margin: 24px 0 4px; font-size: 17px; }
  a { color: #e8b860; }
  time, .note { color: #9a8a6a; font-size: 13px; font-weight: normal; }
  .now { padding: 1px 6px; border-radius: 8px; background: #6a4a28; color: #f4e4c4; font-size: 12px; font-weight: normal; }
  ul { margin: 4px 0; padding-left: 20px; }
  li { margin: 2px 0; }
</style>
</head>
<body>
<h1>Realmfall versions</h1>
<p><a href="../">Play the latest version</a>. Every release below is playable as it was released. <span class="note">Each old version keeps its own heroes, separate from the current game's.</span></p>
${rows}
</body>
</html>
`,
  );
}

mkdirSync(CACHE, { recursive: true });
const queue = [...tags];
const failed = [];
await Promise.all(
  Array.from({ length: JOBS }, async () => {
    for (let tag; (tag = queue.shift()); ) {
      const t = Date.now();
      try {
        const how = await build(tag);
        console.log(`${tag}: ${how}${how === 'built' ? ` in ${Math.round((Date.now() - t) / 1000)}s` : ''}`);
      } catch (e) {
        failed.push(tag);
        console.error(`${tag}: FAILED\n${e.message}`);
      }
    }
  }),
);
if (failed.length) {
  console.error(`Could not build ${failed.join(', ')}`);
  process.exit(1);
}
for (const tag of tags) install(tag, tag === tags[0]);
await versionsPage();
console.log(`Archived ${tags.length} versions into ${OUT}`);

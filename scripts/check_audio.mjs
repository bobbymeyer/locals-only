// Phase 7c check: the web build plays music and effects. Usage: node scripts/check_audio.mjs [web-dir]
// Asserts only: console clean, audio callback exists, title and level output is non-silent. Sfx windows are printed, not asserted (they overlap music).
// Wraps the engine's ScriptProcessor audio callback to record peak output per phase, clicks keys to trigger sfx.
import { chromium } from 'playwright';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const dir = path.resolve(process.argv[2] || 'build/web-debug');   // debug build skips fighter select; keys: Enter x4 = splash, press start, menu, new game
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.zip': 'application/zip', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => {
  const f = path.join(dir, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]);
  if (!f.startsWith(dir) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
await new Promise(r => srv.on('listening', r));
const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
const pg = await b.newPage({ viewport: { width: 960, height: 720 } });
const log = []; pg.on('console', m => log.push(`${m.type()}: ${m.text()}`)); pg.on('pageerror', e => log.push('pageerror: ' + e.message));
await pg.addInitScript(() => {
  window.__peak = 0; window.__procs = 0;
  const wrap = AudioContext.prototype.createScriptProcessor;
  AudioContext.prototype.createScriptProcessor = function (...a) {
    const node = wrap.apply(this, a); window.__procs++;
    let cb = null;
    Object.defineProperty(node, 'onaudioprocess', { set(f) { cb = f; node.addEventListener('audioprocess', e => {
      f(e);   // engine fills the output buffer first, then we measure it
      let m = 0; for (let c = 0; c < e.outputBuffer.numberOfChannels; c++) for (const x of e.outputBuffer.getChannelData(c)) m = Math.max(m, Math.abs(x));
      window.__peak = Math.max(window.__peak, m); }); }, get() { return cb; } });
    return node;
  };
});
await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.waitForTimeout(6000);
const press = async (k, ms = 200) => { await pg.keyboard.down(k); await pg.waitForTimeout(ms); await pg.keyboard.up(k); await pg.waitForTimeout(300); };
const reset = () => pg.evaluate(() => { window.__peak = 0; });
const peak = () => pg.evaluate(() => window.__peak);
const res = {};
await pg.mouse.click(480, 360);
await pg.waitForTimeout(1500);
res.procs = await pg.evaluate(() => window.__procs);
res.title = await peak();                        // logo/title menu: remix.ogg
for (let i = 0; i < 4; i++) { await press('Enter', 300); await pg.waitForTimeout(900); } await pg.waitForTimeout(3000);
await reset(); await pg.waitForTimeout(3000); res.level = await peak();   // level music
await reset(); await press('a', 150); await pg.waitForTimeout(150); res.attack_sfx_window = await peak();
await reset(); await press('f', 150); await pg.waitForTimeout(150); res.special_window = await peak();
fs.writeFileSync('checks/audio-console.log', log.join('\n') + '\n');
const bad = log.filter(l => /^(error|pageerror)|Can't play|Couldn't|Unable|Error loading|can't load sample/i.test(l));
console.log(JSON.stringify(res), bad.length ? '\nPROBLEMS:\n' + bad.join('\n') : '\nconsole clean');
await b.close(); srv.close();
process.exit(bad.length || !(res.procs > 0) || !(res.level > 0.02) || !(res.title > 0.02) ? 1 : 0);

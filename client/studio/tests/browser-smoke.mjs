// Focused UI integration test. A local synthetic bridge records the editing commands independently of the VRM renderer.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { tmpdir } from 'node:os';
import { createServer } from 'node:http';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import path from 'node:path';
import { once } from 'node:events';
import { setTimeout as wait } from 'node:timers/promises';

const viewer = new URL('../', import.meta.url);
const browser =
  process.env.CHROMIUM_PATH ||
  (process.platform === 'win32'
    ? path.join(process.env['ProgramFiles(x86)'], 'Microsoft', 'Edge', 'Application', 'msedge.exe')
    : 'chromium');
const html = `<!doctype html><html><head><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/dist/studio.css">
  <script type="importmap">{"imports":{"three":"/dist/three.module.js"}}</script></head>
  <body><output id="assistant-status">Listening</output><button id="start">Greet Riruru</button><div id="studio-root"></div><script type="module">
  import {mountStudio} from '/dist/studio.js';const catalog=await (await fetch('/assets/catalog.json')).json();
  window.studio=mountStudio(document.querySelector('#studio-root'),{catalog,apply:a=>window.applied=a,stage:s=>window.stage=s,
  onMount:()=>document.querySelector('#companion-dock').appendChild(document.querySelector('#assistant-status'))});
  </script></body></html>`;
const server = createServer(async (req, res) => {
  try {
    if (req.url === '/') {
      res.setHeader('content-type', 'text/html');
      res.end(html);
      return;
    }
    if (!/^\/(dist\/[\w.]+|assets\/catalog\.json)$/.test(req.url)) {
      res.writeHead(404).end();
      return;
    }
    const file = req.url.slice(1);
    res.setHeader(
      'content-type',
      file.endsWith('.js') ? 'text/javascript' : file.endsWith('.css') ? 'text/css' : 'application/json',
    );
    res.end(await readFile(new URL(file, viewer)));
  } catch (e) {
    res.writeHead(500).end(String(e));
  }
});
await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const address = 'http://127.0.0.1:' + server.address().port;
const profile = await mkdtemp(path.join(tmpdir(), 'riruru-studio-ui-'));
const proc = spawn(
  browser,
  [
    '--headless=new',
    '--disable-gpu',
    '--no-first-run',
    '--disable-extensions',
    '--disable-background-networking',
    '--remote-debugging-port=0',
    '--user-data-dir=' + profile,
    'about:blank',
  ],
  { windowsHide: true, stdio: 'ignore' },
);
let startupError = null;
proc.on('error', (e) => {
  startupError = e;
});
let ws;
let testFailure;
async function until(check, limit = 15000) {
  const end = Date.now() + limit;
  while (Date.now() < end) {
    if (startupError) throw startupError;
    if (proc.exitCode !== null) throw Error('Edge exited before the UI check completed.');
    const v = await check();
    if (v) return v;
    await wait(80);
  }
  throw Error('Timed out waiting for ' + String(check).slice(0, 100));
}
try {
  const port = await until(async () => {
    try {
      return (await readFile(path.join(profile, 'DevToolsActivePort'), 'utf8')).split(/\r?\n/)[0];
    } catch {
      return null;
    }
  });
  const pages = await (await fetch('http://127.0.0.1:' + port + '/json/list', {signal:AbortSignal.timeout(5000)})).json();
  ws = new WebSocket(pages.find((p) => p.type === 'page').webSocketDebuggerUrl);
  await once(ws, 'open');
  let seq = 0;
  const pending = new Map();
  ws.addEventListener('message', (ev) => {
    const r = JSON.parse(ev.data);
    if (!pending.has(r.id)) return;
    const { resolve, reject } = pending.get(r.id);
    pending.delete(r.id);
    if (r.error) reject(Error(r.error.message));
    else resolve(r.result);
  });
  const call = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const id = ++seq;
      const timeout = setTimeout(() => {
        if (pending.delete(id)) reject(Error('DevTools call timed out: ' + method));
      }, 30000);
      timeout.unref();
      pending.set(id, {
        resolve: value => { clearTimeout(timeout); resolve(value); },
        reject: error => { clearTimeout(timeout); reject(error); },
      });
      ws.send(JSON.stringify({ id, method, params }));
    });
  const evaluate = async (expression) => {
    const v = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (v.exceptionDetails) throw Error(v.exceptionDetails.exception?.description || v.exceptionDetails.text);
    return v.result.value;
  };
  for (const [width, height] of [
    [442, 760],
    [1280, 820],
  ]) {
    await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
    await call('Page.navigate', { url: address });
    await until(() => evaluate("!!document.querySelector('.st-panel-title')"));
    await until(() => evaluate("document.querySelector('#greeting-dock #start')?.offsetWidth > 0"));
    assert.equal(await evaluate('document.body.scrollWidth<=innerWidth'), true);
    const fits = await evaluate(
      "(()=>{const p=document.querySelector('.st-panel').getBoundingClientRect();return [p.x,p.y,p.width,p.height]})()",
    );
    if (width === 442) {
      assert.equal(fits[0], 0);
      assert.ok(fits[1] > height / 2);
    } else {
      assert.ok(fits[0] > width / 2);
      assert.ok(fits[1] < 80);
    }
    await evaluate("window.studio.setPreset('gothic-automata')");
    await until(() => evaluate("window.applied?.parts.hair==='bob'"));
    await evaluate(
      "(()=>{const s=document.querySelector('.st-preset select');s.value='crimson-noir';s.dispatchEvent(new Event('change',{bubbles:true}));})()",
    );
    await until(() => evaluate("window.applied?.parts.hair==='long-wine'"));
    await evaluate('document.querySelector(\'button[aria-label="Undo"]\').click()');
    await until(() => evaluate("window.applied?.parts.hair==='bob'"));
    await evaluate('document.querySelector(\'button[aria-label="Redo"]\').click()');
    await until(() => evaluate("window.applied?.parts.bangs==='blunt'"));
    await evaluate(
      "Array.from(document.querySelectorAll('.st-tabs button')).find(x=>x.textContent==='Jewelry').click()",
    );
    assert.ok(await evaluate("document.querySelectorAll('.st-toggle').length>=14"));
    await evaluate("document.querySelector('.st-toggle input').click()");
    await until(() => evaluate('window.applied.accessories.blindfold.enabled'));
    await evaluate("document.querySelector('.st-companion-btn').click()");
    assert.equal(await evaluate("document.querySelector('.st-companion').hidden"), false);
    await evaluate('document.querySelector(\'button[aria-label="Hide customization panel"]\').click()');
    await until(() => evaluate("!document.querySelector('.st-panel')"));
    await evaluate("document.querySelector('.st-edit').click()");
    await until(() => evaluate("!!document.querySelector('.st-panel')"));
    await evaluate("window.studio.setPreset('gothic-automata');");
    await wait(350);
  }
  console.log('Studio controls passed at 442×760 and 1280×820.');
} catch (error) {
  testFailure = error;
} finally {
  if (ws) ws.close();
  if (proc.pid && proc.exitCode === null) {
    const done = once(proc, 'exit');
    // Edge starts child processes that can hold the isolated profile lock
    // after the browser parent exits. Stop only the tree launched above.
    if (process.platform === 'win32') {
      const killer = spawn('taskkill', ['/PID', String(proc.pid), '/T', '/F'],
        { windowsHide: true, stdio: 'ignore' });
      await Promise.race([once(killer, 'exit').catch(() => {}), wait(2500)]);
      if (killer.exitCode === null) killer.kill();
    } else proc.kill();
    if (proc.exitCode === null) proc.kill();
    await Promise.race([done, wait(3000)]);
  }
  server.closeAllConnections();
  server.close();
  const target = path.resolve(profile);
  if (
    path.dirname(target) === path.resolve(tmpdir()) &&
    path.basename(target).startsWith('riruru-studio-ui-')
  )
    try {
      const removed = await Promise.race([
        rm(target, { recursive: true, force: true, maxRetries: 4, retryDelay: 200 }).then(() => true),
        wait(3000).then(() => false),
      ]);
      if (!removed) console.warn('Browser checks passed; temporary profile cleanup exceeded 3 seconds.');
    } catch (error) {
      if (!['EBUSY', 'EPERM'].includes(error.code)) throw error;
      // A still-closing Edge process may keep the lockfile temporarily.
      console.warn('Browser checks passed; Windows still holds the temporary profile lock.');
    }
}
// Some Chromium builds keep a DevTools socket alive after the page closes.
// This is a standalone smoke command, so explicitly release the test process.
if (testFailure) {
  console.error(testFailure);
  process.exit(1);
}
process.exit(0);

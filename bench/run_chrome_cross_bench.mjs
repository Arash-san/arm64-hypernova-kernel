#!/usr/bin/env node
// run_chrome_cross_bench.mjs — Automated CDP runner for WebGL2 Stress (3x) + Speedometer 3.1 (3x)
// Works identically against Omarchy Chrome (local launch) AND Android Chrome (--cdp-port via adb forward)!
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';

const args = process.argv.slice(2);
const getArg = (k, def) => {
  const idx = args.indexOf(k);
  return idx >= 0 && idx + 1 < args.length ? args[idx + 1] : def;
};

const label = getArg('--label', 'omarchy-v9.1');
const outPath = getArg('--out', './chrome-bench.json');
const cdpPort = parseInt(getArg('--cdp-port', '9222'), 10);
const attachOnly = args.includes('--attach');
const runs = parseInt(getArg('--runs', '3'), 10);
const webglUrlArg = getArg('--webgl-url', '');
const httpPort = parseInt(getArg('--http-port', '18765'), 10);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Tiny static HTTP server for cross_os_webgl.html
const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const htmlPath = fs.existsSync(path.join(scriptDir, 'cross_os_webgl.html'))
  ? path.join(scriptDir, 'cross_os_webgl.html')
  : path.join(scriptDir, 'cross_os_webgl.html');
let server = null;
if (!webglUrlArg) {
  const htmlContent = fs.readFileSync(htmlPath);
  server = http.createServer((req, res) => {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
    res.end(htmlContent);
  });
  await new Promise((r) => server.listen(httpPort, '127.0.0.1', r));
}
const webglUrl = webglUrlArg || `http://127.0.0.1:${httpPort}/cross_os_webgl.html?runs=${runs}`;

let chromeProc = null;
const profileDir = `/tmp/chrome-bench-${Date.now()}`;
if (!attachOnly) {
  const env = {
    ...process.env,
    WAYLAND_DISPLAY: process.env.WAYLAND_DISPLAY || 'wayland-1',
    XDG_RUNTIME_DIR: process.env.XDG_RUNTIME_DIR || '/run/user/1000',
  };
  chromeProc = spawn('google-chrome-stable', [
    `--remote-debugging-port=${cdpPort}`,
    `--user-data-dir=${profileDir}`,
    '--ozone-platform=wayland',
    '--enable-gpu-rasterization',
    '--enable-zero-copy',
    '--ignore-gpu-blocklist',
    '--no-first-run',
    '--no-default-browser-check',
    '--start-maximized',
    '--window-size=1472,920',
    'about:blank',
  ], { env, stdio: 'ignore' });
}

async function waitForCdp(port, timeoutMs = 20000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`);
      if (res.ok) {
        const list = await res.json();
        const page = list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl);
        if (page) return page;
      }
    } catch {}
    await sleep(300);
  }
  throw new Error(`Timed out waiting for Chrome CDP on port ${port}`);
}

class CDP {
  constructor(wsUrl) {
    this.wsUrl = wsUrl;
    this.id = 0;
    this.pending = new Map();
  }
  async connect() {
    this.ws = new WebSocket(this.wsUrl);
    await new Promise((res, rej) => {
      this.ws.addEventListener('open', res, { once: true });
      this.ws.addEventListener('error', rej, { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data.toString());
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expression) {
    const r = await this.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result?.value;
  }
  close() {
    try { this.ws.close(); } catch {}
  }
}

function summarize(arr) {
  const s = [...arr].sort((a, b) => a - b);
  const n = s.length;
  const mean = s.reduce((a, b) => a + b, 0) / n;
  const med = n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
  return { min: +s[0].toFixed(2), median: +med.toFixed(2), max: +s[n - 1].toFixed(2), mean: +mean.toFixed(2) };
}

try {
  const page = await waitForCdp(cdpPort);
  const cdp = new CDP(page.webSocketDebuggerUrl);
  await cdp.connect();
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');

  // 1. WebGL2 Stress Benchmark (runs x2 phases inside the page)
  console.error(`[${label}] Running WebGL2 stress (${runs} runs) at ${webglUrl}...`);
  await cdp.send('Page.navigate', { url: webglUrl });
  let webglRes = null;
  let lastHud = '';
  const wt0 = Date.now();
  while (Date.now() - wt0 < 300000) {
    await sleep(1000);
    try {
      webglRes = await cdp.eval('window.__BENCH_RESULT__ || null');
      if (webglRes) break;
      const hudTxt = await cdp.eval('document.getElementById("hud")?.textContent || ""');
      if (hudTxt && hudTxt !== lastHud) {
        console.error(`[${label}] HUD: ${hudTxt}`);
        lastHud = hudTxt;
      }
    } catch {}
  }
  if (!webglRes) throw new Error('WebGL benchmark timed out');
  console.error(`[${label}] WebGL done: renderer="${webglRes.renderer}" smooth=${webglRes.runs.map(r => r.smooth_raf.fps).join('/')}fps heavy=${webglRes.runs.map(r => r.heavy_gpu.fps).join('/')}fps`);

  // 2. Speedometer 3.1 (3 full runs!)
  const spScores = [];
  for (let i = 0; i < runs; i++) {
    console.error(`[${label}] Speedometer 3.1 run ${i + 1}/${runs}...`);
    await cdp.send('Page.navigate', { url: 'https://browserbench.org/Speedometer3.1/?startAutomatically=true' });
    // Wait for Start Test button (or auto-start)
    let started = false;
    for (let t = 0; t < 40; t++) {
      await sleep(500);
      const st = await cdp.eval(`(() => {
        if (document.body && document.body.classList.contains('running')) return 'running';
        const btn = document.querySelector('button.start-tests-button') || [...document.querySelectorAll('button')].find(b => /start/i.test(b.textContent));
        if (btn && !btn.disabled) { btn.click(); return 'clicked'; }
        if (window.benchmarkClient && typeof window.benchmarkClient.start === 'function') { window.benchmarkClient.start(); return 'api'; }
        return 'wait:' + window.innerWidth + 'x' + window.innerHeight + ':' + (document.title || 'no-title');
      })()`);
      if (st === 'running' || st === 'clicked' || st === 'api') {
        console.error(`[${label}] Speedometer 3.1 started (${st})`);
        started = true;
        break;
      }
      if (t === 39) console.error(`[${label}] Last DOM state: ${st}`);
    }
    if (!started) throw new Error('Could not start Speedometer 3.1');

    // Poll until result appears
    let score = null;
    const st0 = Date.now();
    while (Date.now() - st0 < 240000) {
      await sleep(1500);
      const val = await cdp.eval(`(() => {
        const el = document.querySelector('#result-number, .result-number, #summary .score');
        const txt = el ? el.textContent.trim() : '';
        const num = parseFloat(txt);
        return (!isNaN(num) && num > 0) ? num : null;
      })()`);
      if (val !== null) {
        score = val;
        break;
      }
    }
    if (score === null) throw new Error(`Speedometer run ${i + 1} timed out`);
    console.error(`[${label}] Speedometer 3.1 run ${i + 1}/${runs}: ${score}`);
    spScores.push(score);
    await sleep(2000);
  }

  const finalOut = {
    label,
    timestamp: new Date().toISOString(),
    webgl: webglRes,
    webgl_summary: {
      smooth_fps: summarize(webglRes.runs.map((r) => r.smooth_raf.fps)),
      smooth_p99_ms: summarize(webglRes.runs.map((r) => r.smooth_raf.p99_ms)),
      heavy_fps: summarize(webglRes.runs.map((r) => r.heavy_gpu.fps)),
      heavy_1pct_low_fps: summarize(webglRes.runs.map((r) => r.heavy_gpu.low_1pct_fps)),
      heavy_p99_ms: summarize(webglRes.runs.map((r) => r.heavy_gpu.p99_ms)),
    },
    speedometer31: {
      runs: spScores,
      summary: summarize(spScores),
    },
  };
  fs.writeFileSync(outPath, JSON.stringify(finalOut, null, 2));
  console.log(JSON.stringify(finalOut, null, 2));
  cdp.close();
} finally {
  if (chromeProc) {
    try { chromeProc.kill('SIGTERM'); } catch {}
    await sleep(500);
    try { fs.rmSync(profileDir, { recursive: true, force: true }); } catch {}
  }
  if (server) server.close();
}

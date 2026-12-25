// renderer/render.mjs — Puppeteer frame renderer (test contact sheet + final chunks).
// Usage:
//   node renderer/render.mjs --mode test
//   node renderer/render.mjs --mode final --start 0 --end 150 --out frames
// On GitHub Actions SwiftShader gives WebGL2 without a GPU.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import puppeteer from 'puppeteer';
import { startServer } from './server.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');

function arg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  if (i >= 0 && i + 1 < process.argv.length) return process.argv[i + 1];
  return def;
}
const mode = arg('mode', 'test');
const width = parseInt(arg('width', mode === 'test' ? '360' : '1080'), 10);
const height = parseInt(arg('height', mode === 'test' ? '640' : '1920'), 10);
const subframes = parseInt(arg('subframes', mode === 'test' ? '2' : '16'), 10);
const startFrame = parseInt(arg('start', '0'), 10);
const endFrameArg = arg('end', '');
const outDir = path.resolve(ROOT, arg('out', mode === 'test' ? 'output/test/frames' : 'frames'));

function loadTiming() {
  const p = path.join(ROOT, 'output', 'timing.json');
  if (!fs.existsSync(p)) throw new Error('output/timing.json is missing; run tts.py first');
  return JSON.parse(fs.readFileSync(p, 'utf8'));
}

function pickTestTimes(timing) {
  const lines = timing.lines;
  const picks = [
    [0, 0.80], [1, 0.95], [3, 0.70], [4, 0.55], [5, 0.90],
    [6, 0.95], [7, 0.75], [8, 0.92], [9, 0.75], [11, 0.92],
    [13, 0.85], [14, 0.60], [15, 0.95], [16, 0.80], [18, 0.84],
  ];
  const times = [];
  for (const [idx, u] of picks) {
    const ln = lines[Math.min(idx, lines.length - 1)];
    const span = ln.end - ln.start;
    times.push(Math.min(timing.total - 0.05, ln.start + span * u));
  }
  return times;
}

const FFMPEG = process.env.FFMPEG_BIN || 'ffmpeg';
function chromePath() {
  const candidates = [
    process.env.CHROME_PATH,
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/opt/google/chrome/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ].filter(Boolean);
  for (const p of candidates) {
    try { if (fs.existsSync(p)) return p; } catch (e) { /* ignore */ }
  }
  return null;
}

async function launchBrowser() {
  const opts = { headless: true, args: browserArgs() };
  const exe = chromePath();
  if (exe) opts.executablePath = exe;
  return puppeteer.launch(opts);
}

function browserArgs() {
  return [
    '--no-sandbox',
    '--disable-setuid-sandbox',
    '--disable-dev-shm-usage',
    '--use-gl=angle',
    '--use-angle=swiftshader',
    '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist',
    '--enable-webgl',
    '--disable-web-security',
    '--font-render-hinting=none',
    '--force-color-profile=srgb',
    '--hide-scrollbars',
  ];
}

async function openFilmPage(browser, port, w, h, sf) {
  const page = await browser.newPage();
  await page.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => { errors.push('PAGEERROR: ' + e.message); });
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push('CONSOLE: ' + msg.text());
  });
  page.on('requestfailed', (req) => {
    const u = req.url();
    if (!u.includes('preview-audio')) errors.push(`REQFAIL: ${u} ${req.failure() && req.failure().errorText}`);
  });
  const url = `http://127.0.0.1:${port}/preview.html?render=1&w=${w}&h=${h}&subframes=${sf}`;
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  try {
    await page.waitForFunction('window.__FILM_READY__ === true', { timeout: 120000 });
  } catch (e) {
    const info = await page.evaluate(() => ({
      ready: window.__FILM_READY__,
      text: document.getElementById('loadingText') ? document.getElementById('loadingText').textContent : '',
    })).catch(() => ({}));
    throw new Error(`Film page did not become ready: ${e.message} ${JSON.stringify(info)} ${errors.join(' | ')}`);
  }
  const info = await page.evaluate(() => window.__FILM_INFO__);
  return { page, errors, info };
}

async function renderOne(page, frameIndex, filePath) {
  await page.evaluate((f) => window.renderFrame(f), frameIndex);
  await page.screenshot({ path: filePath, type: 'png', captureBeyondViewport: false, optimizeForSpeed: true });
}

async function main() {
  const timing = loadTiming();
  const fps = timing.fps || 30;
  const totalFrames = Math.max(1, Math.round(timing.total * fps));
  fs.mkdirSync(outDir, { recursive: true });
  const report = [];
  const t0 = Date.now();

  if (mode === 'test') {
    const times = pickTestTimes(timing);
    report.push(`LorrieEX test render — ${width}x${height}, ${subframes} sub-frames`);
    report.push(`timing: ${timing.total.toFixed(2)} s, ${totalFrames} frames @ ${fps} fps`);
    report.push(`test frames: ${times.length}`);
    const { server, port } = await startServer(ROOT, 0);
    const browser = await launchBrowser();
    let errors = [];
    try {
      const { page, errors: pageErrors, info } = await openFilmPage(browser, port, width, height, subframes);
      errors = pageErrors;
      report.push(`engine info: ${JSON.stringify(info)}`);
      for (let i = 0; i < times.length; i++) {
        const t = times[i];
        const f = Math.round(t * fps);
        const file = path.join(outDir, `test_${String(i).padStart(2, '0')}.png`);
        await page.evaluate((tt) => window.renderAtTime(tt), t);
        await page.screenshot({ path: file, type: 'png', captureBeyondViewport: false, optimizeForSpeed: true });
        report.push(`test ${String(i).padStart(2, '0')}: t=${t.toFixed(2)}s f=${f} -> ${path.relative(ROOT, file)}`);
        console.log(`[test] ${i + 1}/${times.length} t=${t.toFixed(2)}s`);
      }
      // stability check: sequential frames inside one held pose must not drift
      const dl = timing.lines[Math.min(15, timing.lines.length - 1)];
      const base = dl.start + (dl.end - dl.start) * 0.5;
      const startF = Math.round(base * fps);
      for (let k = 0; k < 16; k++) {
        await page.evaluate((f) => window.renderFrame(f), startF + k);
      }
      await page.evaluate((tt) => window.renderAtTime(tt), (startF + 15) / fps);
      const stabPath = path.join(ROOT, 'output', 'test', 'stability.jpg');
      await page.screenshot({ path: stabPath, type: 'jpeg', quality: 88, captureBeyondViewport: false });
      report.push(`stability check: ${path.relative(ROOT, stabPath)} after 16 sequential frames`);
      await page.close();

      // contact sheet 5 x 3
      const contact = path.join(ROOT, 'output', 'test', 'contact-sheet.jpg');
      const ff = spawnSync(FFMPEG, [
        '-y', '-v', 'error', '-framerate', '1', '-i', path.join(outDir, 'test_%02d.png'),
        '-vf', 'tile=5x3:padding=6:margin=6:color=0x061a22', '-frames:v', '1', '-q:v', '2', contact,
      ], { encoding: 'utf8' });
      if (ff.status === 0) report.push(`contact sheet: ${path.relative(ROOT, contact)}`);
      else report.push(`contact sheet failed: ${(ff.stderr || '').slice(-500)}`);

      // 1080x1920 hero still (trio / cover wall moment)
      const heroPage = await openFilmPage(browser, port, 1080, 1920, 4);
      const heroLine = timing.lines[Math.min(15, timing.lines.length - 1)];
      const heroTime = heroLine.start + (heroLine.end - heroLine.start) * 0.88;
      await heroPage.page.evaluate((tt) => window.renderAtTime(tt), heroTime);
      const heroPath = path.join(ROOT, 'output', 'test', 'hero.jpg');
      await heroPage.page.screenshot({ path: heroPath, type: 'jpeg', quality: 90, captureBeyondViewport: false });
      report.push(`hero: ${path.relative(ROOT, heroPath)} @ t=${heroTime.toFixed(2)}s`);
      await heroPage.page.close();

      if (errors.length) {
        report.push('page errors:');
        report.push(...errors.slice(0, 30));
      }
    } catch (e) {
      report.push('ERROR: ' + (e && e.stack ? e.stack : e));
      report.push('--- page errors ---');
      report.push(...(errors || []).slice(0, 40));
      throw e;
    } finally {
      await browser.close();
      server.close();
      report.push(`elapsed: ${((Date.now() - t0) / 1000).toFixed(1)} s`);
      const rp = path.join(ROOT, 'output', 'test', 'report.txt');
      fs.mkdirSync(path.dirname(rp), { recursive: true });
      fs.writeFileSync(rp, report.join('\n') + '\n');
      console.log(report.join('\n'));
    }
    return;
  }

  // ---- final chunk render ----
  let endFrame = endFrameArg ? parseInt(endFrameArg, 10) : totalFrames;
  endFrame = Math.min(endFrame, totalFrames);
  report.push(`LorrieEX final chunk — frames [${startFrame}, ${endFrame}) of ${totalFrames}`);
  report.push(`render: ${width}x${height}, ${subframes} sub-frames`);
  const { server, port } = await startServer(ROOT, 0);
  const browser = await launchBrowser();
  let errors = [];
  try {
    const { page, errors: pageErrors } = await openFilmPage(browser, port, width, height, subframes);
    errors = pageErrors;
    const chunkT0 = Date.now();
    for (let f = startFrame; f < endFrame; f++) {
      const file = path.join(outDir, `frame_${String(f).padStart(5, '0')}.png`);
      if (fs.existsSync(file) && fs.statSync(file).size > 1000) continue;
      await renderOne(page, f, file);
      const done = f - startFrame + 1;
      if (done % 5 === 0 || f === endFrame - 1) {
        const elapsed = (Date.now() - chunkT0) / 1000;
        const rate = elapsed / done;
        const eta = rate * (endFrame - f - 1);
        console.log(`[final] frame ${f}/${endFrame} (${done}/${endFrame - startFrame}) ${rate.toFixed(2)} s/frame eta ${eta.toFixed(0)}s`);
      }
    }
    await page.close();
    if (errors.length) {
      console.log('page errors:\n' + errors.slice(0, 30).join('\n'));
    }
  } finally {
    await browser.close();
    server.close();
  }
  console.log(`chunk done in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
}

main().catch((e) => {
  console.error(e && e.stack ? e.stack : e);
  process.exit(1);
});

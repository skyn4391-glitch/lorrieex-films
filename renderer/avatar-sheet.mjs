// renderer/avatar-sheet.mjs — asset review sheets: avatar lineups + mocap clip sheets.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer';
import { startServer } from './server.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
function chromePath() {
  const c = [process.env.CHROME_PATH, '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/opt/google/chrome/google-chrome'];
  for (const p of c) if (p && fs.existsSync(p)) return p;
  return null;
}
const jobs = [
  { url: '/avatar-preview.html', w: 1800, h: 1100, ready: 'window.__AVATAR_READY__ === true', name: 'avatar-lineup', collect: 'window.__AVATAR_INFO__' },
  { url: '/avatar-preview.html?bare=1', w: 1800, h: 1100, ready: 'window.__AVATAR_READY__ === true', name: 'avatar-bare', collect: 'window.__AVATAR_INFO__' },
  { url: '/clip-preview.html?sheet=0', w: 1200, h: 3780, ready: 'window.__CLIP_SHEET_READY__ === true', name: 'clip-sheet-1', collect: 'window.__CLIP_SHEET_INFO__' },
  { url: '/clip-preview.html?sheet=1', w: 1200, h: 3780, ready: 'window.__CLIP_SHEET_READY__ === true', name: 'clip-sheet-2', collect: 'window.__CLIP_SHEET_INFO__' },
];
const { server, port } = await startServer(ROOT, 0);
const browser = await puppeteer.launch({
  headless: true,
  executablePath: chromePath() || undefined,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--force-color-profile=srgb', '--hide-scrollbars'],
});
fs.mkdirSync(path.join(ROOT, '_assets_review'), { recursive: true });
for (const job of jobs) {
  const page = await browser.newPage();
  await page.setViewport({ width: job.w, height: job.h, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => errors.push('PAGEERROR: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('CONSOLE: ' + m.text()); });
  await page.goto(`http://127.0.0.1:${port}${job.url}`, { waitUntil: 'domcontentloaded', timeout: 120000 });
  try {
    await page.waitForFunction(job.ready, { timeout: 180000 });
  } catch (e) {
    console.log(job.name, 'not ready', errors.join(' | '));
    throw e;
  }
  const info = job.collect ? await page.evaluate((expr) => eval(expr), job.collect) : null;
  await page.screenshot({ path: path.join(ROOT, '_assets_review', `${job.name}.jpg`), type: 'jpeg', quality: 88 });
  if (info) fs.writeFileSync(path.join(ROOT, '_assets_review', `${job.name}.json`), JSON.stringify({ info, errors }, null, 2));
  console.log(job.name, 'errors:', errors.length);
  await page.close();
}
await browser.close();
server.close();

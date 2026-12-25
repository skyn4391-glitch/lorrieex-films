// renderer/avatar-sheet.mjs — renders avatar-preview.html to a JPEG lineup for asset review.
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
const { server, port } = await startServer(ROOT, 0);
const browser = await puppeteer.launch({
  headless: true,
  executablePath: chromePath() || undefined,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--force-color-profile=srgb', '--hide-scrollbars'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1800, height: 1100, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => errors.push('PAGEERROR: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push('CONSOLE: ' + m.text()); });
await page.goto(`http://127.0.0.1:${port}/avatar-preview.html`, { waitUntil: 'domcontentloaded', timeout: 120000 });
try {
  await page.waitForFunction('window.__AVATAR_READY__ === true', { timeout: 180000 });
} catch (e) {
  console.log('not ready', await page.evaluate(() => document.body.innerText).catch(() => ''), errors.join(' | '));
  throw e;
}
const info = await page.evaluate(() => window.__AVATAR_INFO__);
fs.mkdirSync(path.join(ROOT, '_assets_review'), { recursive: true });
await page.screenshot({ path: path.join(ROOT, '_assets_review', 'avatar-lineup.jpg'), type: 'jpeg', quality: 90 });
fs.writeFileSync(path.join(ROOT, '_assets_review', 'avatar-info.json'), JSON.stringify({ info, errors }, null, 2));
console.log(JSON.stringify({ errors, count: info.length, first: info[0] && { meshes: info[0].meshes, used: info[0].used, bbox: info[0].bbox } }, null, 2));
await browser.close();
server.close();

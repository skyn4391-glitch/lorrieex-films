// renderer/server.mjs — tiny static server for the preview and headless render.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.mp4': 'video/mp4',
  '.m4a': 'audio/mp4',
  '.wav': 'audio/wav',
  '.mp3': 'audio/mpeg',
  '.ttf': 'font/ttf',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
};

export function startServer(rootDir, port = 0) {
  const root = path.resolve(rootDir);
  const server = http.createServer((req, res) => {
    try {
      const url = new URL(req.url, 'http://127.0.0.1');
      let rel = decodeURIComponent(url.pathname);
      if (rel === '/') rel = '/index.html';
      const full = path.resolve(root, '.' + rel);
      if (!full.startsWith(root + path.sep) && full !== root) {
        res.writeHead(403); res.end('forbidden'); return;
      }
      fs.stat(full, (err, st) => {
        if (err) { res.writeHead(404); res.end('not found'); return; }
        let file = full;
        if (st.isDirectory()) file = path.join(full, 'index.html');
        fs.readFile(file, (err2, data) => {
          if (err2) { res.writeHead(404); res.end('not found'); return; }
          const ext = path.extname(file).toLowerCase();
          const headers = {
            'Content-Type': MIME[ext] || 'application/octet-stream',
            'Cache-Control': 'no-store',
            'Access-Control-Allow-Origin': '*',
          };
          if (ext === '.mp4' || ext === '.m4a' || ext === '.wav') {
            // basic range support for media previews
            const range = req.headers.range;
            if (range) {
              const m = /bytes=(\d*)-(\d*)/.exec(range);
              if (m) {
                const start = m[1] ? parseInt(m[1], 10) : 0;
                const end = m[2] ? parseInt(m[2], 10) : data.length - 1;
                const chunk = data.subarray(start, Math.min(end + 1, data.length));
                res.writeHead(206, {
                  ...headers,
                  'Content-Range': `bytes ${start}-${start + chunk.length - 1}/${data.length}`,
                  'Accept-Ranges': 'bytes',
                  'Content-Length': chunk.length,
                });
                res.end(chunk);
                return;
              }
            }
          }
          headers['Content-Length'] = data.length;
          res.writeHead(200, headers);
          res.end(data);
        });
      });
    } catch (e) {
      res.writeHead(500); res.end(String(e));
    }
  });
  return new Promise((resolve, reject) => {
    server.on('error', reject);
    server.listen(port, '127.0.0.1', () => {
      resolve({ server, port: server.address().port });
    });
  });
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
  const p = parseInt(process.env.PORT || '8080', 10);
  startServer(root, p).then(({ port }) => {
    console.log(`LorrieEX Films preview: http://127.0.0.1:${port}/`);
    console.log(`Live 3D engine:         http://127.0.0.1:${port}/preview.html`);
  });
}

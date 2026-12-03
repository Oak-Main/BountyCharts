// Tiny static file server for local tests. Usage: node serve.mjs <dir> <port>
import http from 'node:http';
import { createReadStream, existsSync, statSync } from 'node:fs';
import { join, extname, resolve, sep } from 'node:path';
const root = resolve(process.argv[2]); const port = Number(process.argv[3] || 4600);
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.avif': 'image/avif', '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.woff': 'font/woff', '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8', '.wasm': 'application/wasm', '.webmanifest': 'application/manifest+json', '.pf_meta': 'application/octet-stream', '.pf_index': 'application/octet-stream', '.pf_fragment': 'application/octet-stream', '.pagefind': 'application/octet-stream' };
function pick(urlPath) {
  const clean = decodeURIComponent(urlPath.split('?')[0].split('#')[0]);
  const base = resolve(join(root, clean));
  if (base !== root && !base.startsWith(root + sep)) return null;
  const tries = [base, base + '.html', join(base, 'index.html')];
  for (const t of tries) if (existsSync(t) && statSync(t).isFile()) return t;
  return null;
}
http.createServer((req, res) => {
  const f = pick(req.url);
  if (!f) { const nf = [join(root, '404.html'), join(root, '404', 'index.html')].find(existsSync); res.writeHead(404, { 'content-type': 'text/html; charset=utf-8' }); return nf ? createReadStream(nf).pipe(res) : res.end('not found'); }
  res.writeHead(200, { 'content-type': types[extname(f).toLowerCase()] || 'application/octet-stream', 'cache-control': 'no-store' });
  createReadStream(f).pipe(res);
}).listen(port, '127.0.0.1', () => console.log(`serving ${root} on http://127.0.0.1:${port}`));

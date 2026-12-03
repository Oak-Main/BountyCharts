// Tiny static file server for the visual tests. Usage: node serve.mjs <dir> <port>
// The folder is listed once at start. A request is only ever looked up in that list,
// so nothing from the request is used to build a file path.
import http from "node:http";
import { createReadStream, readdirSync } from "node:fs";
import { extname, join, resolve } from "node:path";

const root = resolve(process.argv[2]);
const port = Number(process.argv[3] || 4173);

const types = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".avif": "image/avif",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
  ".xml": "application/xml",
  ".txt": "text/plain; charset=utf-8",
  ".webmanifest": "application/manifest+json",
};

// URL path ("/about/index.html") -> absolute file path.
const files = new Map();
const walk = (dir, prefix) => {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const url = `${prefix}/${entry.name}`;
    if (entry.isDirectory()) walk(join(dir, entry.name), url);
    else files.set(url, join(dir, entry.name));
  }
};
walk(root, "");

const lookup = (pathname) => {
  let clean = pathname;
  try {
    clean = decodeURIComponent(pathname);
  } catch {
    return undefined;
  }
  const bare = clean.replace(/\/+$/, "");
  for (const key of [clean, `${bare}.html`, `${bare}/index.html`]) {
    const file = files.get(key);
    if (file) return file;
  }
  return undefined;
};

http
  .createServer((req, res) => {
    const pathname = new URL(req.url, "http://localhost").pathname;
    const file = lookup(pathname);
    if (!file) {
      const notFound = files.get("/404.html") ?? files.get("/404/index.html");
      res.writeHead(404, { "content-type": "text/html; charset=utf-8" });
      if (notFound) createReadStream(notFound).pipe(res);
      else res.end("not found");
      return;
    }
    res.writeHead(200, {
      "content-type": types[extname(file).toLowerCase()] || "application/octet-stream",
      "cache-control": "no-store",
    });
    createReadStream(file).pipe(res);
  })
  .listen(port, "127.0.0.1", () => console.log(`serving ${root} on http://127.0.0.1:${port}`));

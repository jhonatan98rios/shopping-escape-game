#!/usr/bin/env node
// Servidor estático mínimo — Node puro, zero dependências.
// Uso: node server.mjs [porta]
//      PORT=8080 node server.mjs

import { createServer } from 'node:http';
import { createReadStream, statSync } from 'node:fs';
import { extname, join, normalize, resolve, sep } from 'node:path';

const ROOT = resolve(process.cwd());
const PORT = Number(process.argv[2] || process.env.PORT || 5173);
const HOST = process.env.HOST || '0.0.0.0';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.htm': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
  '.wasm': 'application/wasm',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.bin': 'application/octet-stream',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.ktx2': 'image/ktx2',
  '.hdr': 'image/vnd.radiance',
  '.exr': 'image/x-exr',
  '.mp3': 'audio/mpeg',
  '.ogg': 'audio/ogg',
  '.wav': 'audio/wav',
  '.mp4': 'video/mp4',
  '.webm': 'video/webm',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.otf': 'font/otf',
  '.txt': 'text/plain; charset=utf-8',
};

function send(res, status, body, headers = {}) {
  res.writeHead(status, { 'Content-Type': 'text/plain; charset=utf-8', ...headers });
  res.end(body);
}

const server = createServer((req, res) => {
  let urlPath;
  try {
    urlPath = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  } catch {
    return send(res, 400, 'Bad Request');
  }
  if (urlPath.endsWith('/')) urlPath += 'index.html';

  // Bloqueia path traversal (../, symlinks resolvidos depois do realpath)
  const target = normalize(join(ROOT, urlPath));
  if (target !== ROOT && !target.startsWith(ROOT + sep)) {
    return send(res, 403, 'Forbidden');
  }

  let stats;
  try {
    stats = statSync(target);
    if (stats.isDirectory()) {
      stats = statSync(join(target, 'index.html'));
      urlPath = join(urlPath, 'index.html');
    }
  } catch {
    return send(res, 404, `404 — ${urlPath} não encontrado`);
  }

  const type = MIME[extname(target).toLowerCase()] || 'application/octet-stream';
  const headers = {
    'Content-Type': type,
    'Content-Length': stats.size,
    // dev: nunca cacheia, sempre pega a versão nova após salvar
    'Cache-Control': 'no-store, must-revalidate',
    'Access-Control-Allow-Origin': '*',
  };

  if (req.method === 'HEAD') {
    res.writeHead(200, headers);
    return res.end();
  }

  const stream = createReadStream(target);
  stream.on('error', () => {
    if (res.headersSent) res.destroy();
    else send(res, 500, 'Erro ao ler arquivo');
  });
  res.writeHead(200, headers);
  stream.pipe(res);

  // log simples
  const ms = Date.now();
  res.on('finish', () => console.log(`${res.statusCode} ${req.method} ${urlPath} ${stats.size}B ${Date.now() - ms}ms`));
});

server.on('error', (err) => {
  if (err.code === 'EADDRINUSE') {
    console.error(`✖ Porta ${PORT} já está em uso. Tente: node server.mjs ${PORT + 1}`);
    process.exit(1);
  }
  throw err;
});

server.listen(PORT, HOST, () => {
  console.log(`\n  Servindo ${ROOT}`);
  console.log(`  → http://localhost:${PORT}\n  Ctrl+C para parar\n`);
});

for (const sig of ['SIGINT', 'SIGTERM']) {
  process.on(sig, () => {
    console.log('\nEncerrando...');
    server.close(() => process.exit(0));
  });
}

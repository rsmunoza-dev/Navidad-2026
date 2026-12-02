const http = require('http');
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..', 'docs');
const slidesRoot = path.join(root, 'slides');
const guionRoot = path.join(root, 'guion');
const slideCount = (fs.readFileSync(path.join(slidesRoot, 'navidad.html'), 'utf8')
  .match(/<section class="slide"/g) || []).length;

const types = {
  '.html': 'text/html; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.webp': 'image/webp',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
};

function createServer() {
  const listeners = new Set();
  let currentSlide = null;
  const heartbeat = setInterval(() => {
    for (const listener of listeners) listener.write(': keep-alive\n\n');
  }, 15000);
  heartbeat.unref();
  const server = http.createServer((req, res) => {
    let pathname;
    try {
      pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
    } catch {
      res.writeHead(400).end('Invalid URL');
      return;
    }

    if (pathname === '/sync/events' && req.method === 'GET') {
      res.writeHead(200, {
        'Content-Type': 'text/event-stream',
        'Cache-Control': 'no-cache, no-transform',
        Connection: 'keep-alive',
      });
      res.write(`data: ${JSON.stringify({ slide: currentSlide })}\n\n`);
      listeners.add(res);
      req.on('close', () => listeners.delete(res));
      return;
    }
    if (pathname === '/sync/slide' && req.method === 'POST') {
      if (req.headers.origin && req.headers.origin !== `http://${req.headers.host}`) {
        res.writeHead(403).end('Origin not allowed');
        return;
      }
      let body = '';
      req.setEncoding('utf8');
      req.on('data', chunk => {
        body += chunk;
        if (body.length > 1024) req.destroy();
      });
      req.on('end', () => {
        let slide;
        try {
          ({ slide } = JSON.parse(body));
        } catch {
          res.writeHead(400).end('Invalid JSON');
          return;
        }
        if (!Number.isInteger(slide) || slide < 1 || slide > slideCount) {
          res.writeHead(400).end('Invalid slide');
          return;
        }
        currentSlide = slide;
        const event = `data: ${JSON.stringify({ slide })}\n\n`;
        for (const listener of listeners) listener.write(event);
        res.writeHead(204).end();
      });
      return;
    }
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      res.writeHead(405, { Allow: 'GET, HEAD' }).end('Method not allowed');
      return;
    }
    const base = pathname.startsWith('/guion/') ? guionRoot : slidesRoot;
    const relative = pathname === '/' ? 'navidad.html'
      : base === guionRoot ? pathname.slice('/guion/'.length) : pathname.slice(1);
    const file = path.resolve(base, relative);
    if (!file.startsWith(base + path.sep) || path.extname(file) === '.pptx') {
      res.writeHead(404).end('Not found');
      return;
    }
    fs.readFile(file, (err, data) => {
      if (err) {
        res.writeHead(err.code === 'ENOENT' ? 404 : 500).end(err.code === 'ENOENT' ? 'Not found' : 'Server error');
        return;
      }
      res.writeHead(200, { 'Content-Type': types[path.extname(file)] || 'application/octet-stream' });
      res.end(req.method === 'HEAD' ? undefined : data);
    });
  });
  server.on('close', () => clearInterval(heartbeat));
  return server;
}

if (require.main === module) {
  const host = process.env.HOST || '127.0.0.1';
  const port = Number(process.env.PORT || 8000);
  createServer().listen(port, host, () => console.log(`Presentation available at http://${host}:${port}/`));
}

module.exports = { createServer, slideCount };

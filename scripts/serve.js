const http = require('http');
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..', 'docs', 'slides');
const host = process.env.HOST || '127.0.0.1';
const port = Number(process.env.PORT || 8000);

const types = {
  '.html': 'text/html; charset=utf-8',
  '.webp': 'image/webp',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
};

http.createServer((req, res) => {
  const { pathname } = new URL(req.url, 'http://localhost');
  const rel = pathname === '/' ? 'navidad.html' : decodeURIComponent(pathname);
  const file = path.join(root, rel);
  // Block path traversal and the bundled .pptx
  if (!file.startsWith(root + path.sep) || path.extname(file) === '.pptx') {
    res.writeHead(404).end('Not found');
    return;
  }
  fs.readFile(file, (err, data) => {
    if (err) {
      res.writeHead(err.code === 'ENOENT' ? 404 : 500).end(err.code === 'ENOENT' ? 'Not found' : 'Server error');
      return;
    }
    res.writeHead(200, { 'Content-Type': types[path.extname(file)] || 'application/octet-stream' });
    res.end(data);
  });
}).listen(port, host, () => console.log(`Presentation available at http://localhost:${port}/`));

import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';

try {
  process.loadEnvFile(new URL('../.env', import.meta.url));
} catch (error) {
  if (error.code !== 'ENOENT') throw error;
}

const files = {
  '/': ['index.html', 'text/html'],
  '/app.js': ['app.js', 'text/javascript'],
  '/style.css': ['style.css', 'text/css'],
};
const port = Number(process.env.FRONTEND_PORT || 5173);

createServer(async (req, res) => {
  const path = new URL(req.url, 'http://localhost').pathname;
  try {
    if (path === '/config') {
      res.writeHead(200, {'Content-Type': 'application/json', 'Cache-Control': 'no-store'});
      res.end(JSON.stringify({apiUrl: process.env.API_URL || 'http://127.0.0.1:8000'}));
      return;
    }
    const file = files[path];
    if (!file) {
      res.writeHead(404);
      res.end('Page not found');
      return;
    }
    const content = await readFile(new URL('./public/' + file[0], import.meta.url));
    res.writeHead(200, {'Content-Type': file[1] + '; charset=utf-8', 'X-Content-Type-Options': 'nosniff'});
    res.end(content);
  } catch (error) {
    console.error(error);
    res.writeHead(500);
    res.end('Could not load frontend.');
  }
}).listen(port, '127.0.0.1', () => console.log('Frontend running at http://127.0.0.1:' + port));



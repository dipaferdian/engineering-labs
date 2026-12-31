const http = require('node:http');
const { performance } = require('node:perf_hooks');

const host = '127.0.0.1';
const port = Number(process.env.PORT || 9500);
const delayMs = 500;
let active = 0;

const server = http.createServer((req, res) => {
  const path = new URL(req.url, `http://${host}`).pathname;
  if (!['/fast', '/wait', '/block'].includes(path)) {
    res.writeHead(404).end('Not found');
    return;
  }
  const start = performance.now();
  active++;
  const activeAtStart = active;
  res.once('close', () => { active--; });
  function reply() {
    if (res.destroyed) return;
    res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
    res.end(JSON.stringify({ path, pid: process.pid, activeAtStart,
      handlerMs: Math.round(performance.now() - start) }));
  }
  if (path === '/wait') {
    setTimeout(reply, delayMs); // Timer yields control; not actual disk/network I/O.
  } else if (path === '/block') {
    while (performance.now() - start < delayMs) { /* deliberate CPU busy loop */ }
    reply();
  } else {
    reply();
  }
});
server.listen(port, host, () => console.log(`Listening at http://${host}:${server.address().port}`));

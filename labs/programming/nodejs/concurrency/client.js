const http = require('node:http');
const { performance } = require('node:perf_hooks');
const port = Number(process.env.PORT || 9500);
const count = 4;
function request(path) {
  return new Promise((resolve, reject) => {
    const start = performance.now();
    const req = http.get({ host: '127.0.0.1', port, path, agent: false }, (res) => {
      let body = '';
      res.setEncoding('utf8');
      res.on('data', chunk => { body += chunk; });
      res.on('error', reject);
      res.on('end', () => {
        try {
          if (res.statusCode !== 200) throw new Error(`HTTP ${res.statusCode}`);
          resolve({ ...JSON.parse(body), clientMs: Math.round(performance.now() - start) });
        } catch (err) { reject(err); }
      });
    });
    req.setTimeout(10000, () => req.destroy(new Error('Request timeout')));
    req.on('error', reject);
  });
}
async function batch(path) {
  const start = performance.now();
  const results = await Promise.all(Array.from({ length: count }, () => request(path)));
  console.log(`
${path}: batch ${Math.round(performance.now() - start)} ms`);
  console.table(results);
}
(async () => {
  await batch('/wait');
  await batch('/block');
})().catch(err => { console.error(err.message); process.exitCode = 1; });

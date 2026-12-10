const http = require("node:http");

const HOST = "127.0.0.1";
const PORT = Number(process.env.PORT || 9101);
const INSTANCE = process.env.INSTANCE || "backend-a";
const DELAY = Number(process.env.DELAY || 0);

let requestCount = 0;
let activeRequests = 0;

const server = http.createServer((req, res) => {
  requestCount++;
  activeRequests++;

  const currentRequest = requestCount;
  const startTime = Date.now();

  res.once("close", () => {
    activeRequests--;
  });

  console.log(
    `[${INSTANCE}] ${req.method} ${req.url} ` + `active=${activeRequests}`,
  );

  setTimeout(() => {
    if (res.destroyed) return;

    const data = {
      service: "Product Service",
      instance: INSTANCE,
      pid: process.pid,
      method: req.method,
      path: req.url,
      host: req.headers.host,
      peer_ip: req.socket.remoteAddress,
      peer_port: req.socket.remotePort,
      local_port: req.socket.localPort,
      request_count: currentRequest,
      active_requests: activeRequests,
      processing_time_ms: Date.now() - startTime,
    };

    res.writeHead(200, {
      "Content-Type": "application/json",
    });

    res.end(JSON.stringify(data, null, 2));
  }, DELAY);
});

server.listen(PORT, HOST, () => {
  console.log(`${INSTANCE} running at http://${HOST}:${PORT}`);
});

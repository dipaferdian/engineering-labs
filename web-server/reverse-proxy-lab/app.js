const http = require("node:http");

const HOST = "127.0.0.1";
const PORT = Number(process.env.PORT || 9000);
const SERVICE_NAME = process.env.SERVICE_NAME || "Backend API";

const server = http.createServer((req, res) => {
  const data = {
    service: SERVICE_NAME,
    method: req.method,
    path: req.url,
    host: req.headers.host,
    peer_ip: req.socket.remoteAddress,
    peer_port: req.socket.remotePort,
    local_ip: req.socket.localAddress,
    local_port: req.socket.localPort,
    x_real_ip: req.headers["x-real-ip"] || null,
    x_forwarded_for: req.headers["x-forwarded-for"] || null,
    x_forwarded_proto: req.headers["x-forwarded-proto"] || null,
  };

  console.log(`${req.method} ${req.url}`);

  res.writeHead(200, {
    "Content-Type": "application/json",
  });

  res.end(JSON.stringify(data, null, 2));
});

server.listen(PORT, HOST, () => {
  console.log(`${SERVICE_NAME} running at http://${HOST}:${PORT}`);
});

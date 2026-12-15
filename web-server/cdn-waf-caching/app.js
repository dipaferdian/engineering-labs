const http = require("node:http");

const HOST = "127.0.0.1";
const PORT = 9200;

let requestCount = 0;

const server = http.createServer((req, res) => {
  const currentRequest = ++requestCount;
  const url = new URL(req.url, "http://localhost");

  const isPublic = url.pathname === "/public/products";

  const hasCredentials = Boolean(
    req.headers.authorization || req.headers.cookie,
  );

  const cacheable = isPublic && !hasCredentials;

  const data = {
    service: "Origin Server",
    pid: process.pid,
    request_id: currentRequest,
    path: req.url,
    generated_at: new Date().toISOString(),
    cacheable,
  };

  if (isPublic) {
    data.products = [
      { id: 1, name: "Keyboard" },
      { id: 2, name: "Monitor" },
    ];
  } else if (url.pathname === "/private/profile") {
    data.profile = {
      name: "Demo User",
      type: "Private Data Example",
    };
  }

  console.log(
    `[Origin] Request ${currentRequest}: ` + `${req.method} ${req.url}`,
  );

  const status = isPublic || url.pathname === "/private/profile" ? 200 : 404;

  res.writeHead(status, {
    "Content-Type": "application/json",
    "Cache-Control": cacheable ? "public, max-age=30" : "private, no-store",
  });

  res.end(JSON.stringify(data, null, 2));
});

server.listen(PORT, HOST, () => {
  console.log(`Origin running at http://${HOST}:${PORT}`);
});

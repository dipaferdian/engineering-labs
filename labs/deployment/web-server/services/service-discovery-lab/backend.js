const http = require("node:http");
const { randomUUID } = require("node:crypto");

const HOST = "127.0.0.1";
const PORT = Number(process.env.PORT || 9301);
const INSTANCE = process.env.INSTANCE || `backend-${PORT}`;
const REGISTRY = "http://127.0.0.1:9390";
const BOOT_ID = randomUUID();

let ready = true;

function sendJson(res, status, data) {
  res.writeHead(status, {
    "Content-Type": "application/json",
    "Cache-Control": "no-store",
  });

  res.end(JSON.stringify(data, null, 2));
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://localhost");

  if (req.method === "GET" && url.pathname === "/livez") {
    return sendJson(res, 200, {
      instance: INSTANCE,
      alive: true,
    });
  }

  if (req.method === "GET" && url.pathname === "/readyz") {
    return sendJson(res, ready ? 200 : 503, {
      instance: INSTANCE,
      ready,
    });
  }

  if (req.method === "POST" && url.pathname === "/lab/readiness") {
    ready = url.searchParams.get("ready") === "true";

    return sendJson(res, 200, {
      instance: INSTANCE,
      ready,
    });
  }

  if (req.method === "GET" && url.pathname === "/products") {
    if (!ready) {
      return sendJson(res, 503, {
        error: "Service not ready",
      });
    }

    return sendJson(res, 200, {
      service: "product-service",
      instance: INSTANCE,
      pid: process.pid,
      port: PORT,
      products: [
        { id: 1, name: "Keyboard" },
        { id: 2, name: "Monitor" },
      ],
    });
  }

  sendJson(res, 404, {
    error: "Not found",
  });
});

async function heartbeat() {
  try {
    const params = new URLSearchParams({
      id: INSTANCE,
      port: String(PORT),
      boot: BOOT_ID,
    });

    const response = await fetch(`${REGISTRY}/register?${params}`, {
      method: "POST",
      signal: AbortSignal.timeout(1000),
    });

    await response.text();

    if (!response.ok) {
      throw new Error(`Registry status ${response.status}`);
    }
  } catch (error) {
    console.error(`[${INSTANCE}] Heartbeat failed`);
  } finally {
    setTimeout(heartbeat, 2000);
  }
}

server.listen(PORT, HOST, () => {
  console.log(`[${INSTANCE}] Listening on ${HOST}:${PORT}`);

  heartbeat();
});

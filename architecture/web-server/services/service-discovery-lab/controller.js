const http = require("node:http");

const HOST = "127.0.0.1";
const REGISTRY_PORT = 9390;
const GATEWAY_PORT = 9300;

const LEASE_TTL = 10000;
const CHECK_INTERVAL = 2000;
const CHECK_TIMEOUT = 1000;
const FAILURE_THRESHOLD = 2;
const SUCCESS_THRESHOLD = 2;

const registry = new Map();

let cursor = 0;

function sendJson(res, status, data) {
  res.writeHead(status, {
    "Content-Type": "application/json",
    "Cache-Control": "no-store",
  });

  res.end(JSON.stringify(data, null, 2));
}

function expireLeases() {
  const now = Date.now();

  for (const [port, instance] of registry) {
    if (now - instance.lastSeen >= LEASE_TTL) {
      registry.delete(port);

      console.log(`[Registry] Expired ${instance.id}`);
    }
  }
}

function register(id, port, boot) {
  const existing = registry.get(port);

  if (existing && existing.id === id && existing.boot === boot) {
    existing.lastSeen = Date.now();
    return;
  }

  registry.set(port, {
    id,
    boot,
    port,
    lastSeen: Date.now(),
    healthy: false,
    successes: 0,
    failures: 0,
  });

  console.log(`[Registry] Registered ${id}:${port}`);
}

function recordHealth(instance, success) {
  const previous = instance.healthy;

  if (success) {
    instance.successes++;
    instance.failures = 0;

    if (instance.successes >= SUCCESS_THRESHOLD) {
      instance.healthy = true;
    }
  } else {
    instance.failures++;
    instance.successes = 0;

    if (instance.failures >= FAILURE_THRESHOLD) {
      instance.healthy = false;
    }
  }

  if (previous !== instance.healthy) {
    console.log(
      `[Health] ${instance.id}: ` +
        `${instance.healthy ? "HEALTHY" : "UNHEALTHY"}`,
    );
  }
}

async function checkHealth(instance) {
  let success = false;

  try {
    const response = await fetch(`http://${HOST}:${instance.port}/readyz`, {
      redirect: "manual",
      signal: AbortSignal.timeout(CHECK_TIMEOUT),
    });

    await response.text();
    success = response.status === 200;
  } catch {
    success = false;
  }

  // Ignore results from removed or replaced instances.
  if (registry.get(instance.port) === instance) {
    recordHealth(instance, success);
  }
}

async function healthLoop() {
  try {
    expireLeases();

    await Promise.all([...registry.values()].map(checkHealth));

    expireLeases();
  } finally {
    setTimeout(healthLoop, CHECK_INTERVAL);
  }
}

const registryServer = http.createServer((req, res) => {
  const url = new URL(req.url, "http://localhost");

  expireLeases();

  if (req.method === "POST" && url.pathname === "/register") {
    const id = url.searchParams.get("id");
    const boot = url.searchParams.get("boot");
    const port = Number(url.searchParams.get("port"));

    if (!id || !boot || !Number.isInteger(port) || port < 9301 || port > 9389) {
      return sendJson(res, 400, {
        error: "Invalid registration",
      });
    }

    register(id, port, boot);

    return sendJson(res, 200, {
      registered: true,
      lease_ttl_ms: LEASE_TTL,
    });
  }

  if (req.method === "GET" && url.pathname === "/services") {
    return sendJson(res, 200, {
      service: "product-service",
      instances: [...registry.values()].map((instance) => ({
        id: instance.id,
        endpoint: `${HOST}:${instance.port}`,
        healthy: instance.healthy,
        successes: instance.successes,
        failures: instance.failures,
        last_seen_ms_ago: Date.now() - instance.lastSeen,
      })),
    });
  }

  sendJson(res, 404, {
    error: "Not found",
  });
});

const gateway = http.createServer(async (req, res) => {
  if (req.method !== "GET" || req.url !== "/products") {
    return sendJson(res, 404, {
      error: "Only GET /products is supported",
    });
  }

  expireLeases();

  const available = [...registry.values()].filter(
    (instance) => instance.healthy,
  );

  if (available.length === 0) {
    return sendJson(res, 503, {
      error: "No healthy backend available",
    });
  }

  const start = cursor++ % available.length;
  const candidates = [...available.slice(start), ...available.slice(0, start)];

  const attempts = [];

  for (const instance of candidates) {
    if (
      registry.get(instance.port) !== instance ||
      !instance.healthy ||
      Date.now() - instance.lastSeen >= LEASE_TTL
    ) {
      continue;
    }

    attempts.push(instance.id);

    try {
      const response = await fetch(`http://${HOST}:${instance.port}/products`, {
        redirect: "manual",
        signal: AbortSignal.timeout(1500),
      });

      const body = await response.text();

      if (response.status === 503) {
        console.log(`[Failover] ${instance.id}: HTTP 503`);

        continue;
      }

      res.writeHead(response.status, {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
        "X-Selected-Backend": instance.id,
        "X-Upstream-Attempts": attempts.join(", "),
      });

      res.end(body);

      console.log(`[Gateway] Selected ${instance.id}`);

      return;
    } catch {
      console.log(`[Failover] ${instance.id}: Request failed`);
    }
  }

  sendJson(res, attempts.length ? 502 : 503, {
    error: "No backend could serve the request",
    attempts,
  });
});

registryServer.listen(REGISTRY_PORT, HOST, () => {
  console.log(`[Registry] Listening on ${HOST}:${REGISTRY_PORT}`);

  healthLoop();
});

gateway.listen(GATEWAY_PORT, HOST, () => {
  console.log(`[Gateway] Listening on ${HOST}:${GATEWAY_PORT}`);
});

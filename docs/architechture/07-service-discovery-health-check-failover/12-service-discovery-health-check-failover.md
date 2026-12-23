# Service Discovery, Health Checks, dan Failover

> Engineering Labs — Web Infrastructure & Server Architecture, tahap 7.
>
> Stack: Linux (Ubuntu), Node.js 22+, Nginx, curl, jq, ss, tcpdump. Tidak membutuhkan npm dependency.

## 1. Tujuan dan posisi roadmap

Materi sebelumnya: Web Server → Virtual Host → Reverse Proxy → Load Balancer → TLS Termination → CDN, WAF, Caching. Materi ini melengkapi fondasi tersebut dengan mekanisme pengelolaan endpoint yang berubah, deteksi kegagalan, dan pengalihan traffic.

Setelah melakukan lab, kamu diharapkan dapat menjelaskan perbedaan registration, discovery, heartbeat, lease, readiness, liveness, active/passive health check, retry, failover, dan recovery; membuktikan perubahan routing tanpa reload Nginx; serta mengetahui batas redundancy pada satu mesin.

Materi telah diberikan, tetapi lab belum dianggap selesai sampai kamu sendiri memverifikasinya.

## 2. What & Why: masalah static upstream

Pada lab Load Balancer, kita menggunakan konfigurasi berikut:

```nginx
upstream product_backend {
    zone product_backend 64k;
    server 127.0.0.1:9101;
    server 127.0.0.1:9102;
    server 127.0.0.1:9103;
}
```

Nginx mengetahui alamat backend karena administrator menuliskannya. `upstream` adalah kelompok tujuan, bukan otomatis sebuah registry. `zone` membagikan state upstream antar-worker, bukan database discovery. Konfigurasi statis cukup untuk endpoint stabil, tetapi daftar tersebut harus diperbarui ketika instance berpindah alamat atau bertambah. Passive failure detection dapat menghindari endpoint yang gagal, tetapi tidak menemukan instance baru dari luar konfigurasi.

```text
Before: static configuration
Administrator --> Nginx config --> Backend A, B, C

After: dynamic endpoint management
Backend instances --> Registry --> Routing state
                                      |
Client ---------------------------> Gateway --> Eligible backend
```

Contoh perubahan production: process crash, database unavailable meskipun TCP masih listening, IP berubah, autoscaling menambahkan replica, deployment belum siap. Tidak semua perubahan merupakan kegagalan dan tidak semua kegagalan membutuhkan restart.

| Konsep | Arti literal / teknis | Tanggung jawab |
|---|---|---|
| Service Discovery | Penemuan layanan | Menemukan endpoint instance |
| Health Check | Pemeriksaan kesehatan | Menilai kondisi instance berdasarkan kriteria |
| Load Balancing | Pembagian beban | Memilih endpoint yang memenuhi syarat |
| Failover | Beralih ketika gagal | Mengalihkan traffic atau tanggung jawab ke alternatif |
| Recovery | Pemulihan | Memperbaiki atau mengembalikan komponen |

Discovery dan health check biasanya berjalan di luar lifecycle request pengguna. Failover dapat terjadi pada request tertentu atau pada perubahan routing untuk request berikutnya.

## 3. Service Discovery dan Service Registry

Service adalah identitas logis layanan, misalnya `product-service`. Instance adalah satu process/deployment yang menjalankan layanan tersebut. Endpoint adalah alamat yang dapat dihubungi, misalnya `http://127.0.0.1:9301` (scheme, address, port). Identitas layanan relatif stabil, sedangkan endpoint dapat berubah.

Registry adalah sumber informasi instance. Ia dapat berbentuk memory, DNS, distributed key-value store, atau API orchestration. Contoh representasi:

```json
{
  "service": "product-service",
  "instances": [
    {"id": "backend-a", "address": "10.0.0.11", "port": 9000},
    {"id": "backend-b", "address": "10.0.0.12", "port": 9000}
  ]
}
```

Registration adalah proses memasukkan instance ke registry. Deregistration adalah proses menghapusnya. Discovery adalah proses membaca/menemukan informasi tersebut; tidak identik dengan registration.

### 3.1. Lifecycle registration dan discovery

```text
Backend                   Registry                 Gateway
   |                          |                        |
   | Start listening          |                        |
   | POST /register --------->| Save endpoint          |
   |<----- 200 OK ------------|                        |
   |                          |<--- Read/watch state --|
   |                          |---- Endpoint list ---->|
   |<----------------------------- Application request|
```

1. Backend mulai listening pada endpoint.
2. Backend sendiri (self-registration) atau komponen infrastruktur mendaftarkan identitas dan alamatnya.
3. Registry menyimpan data, bisa dengan masa berlaku tertentu.
4. Consumer discovery mengambil daftar melalui lookup, polling, watch, atau membaca state lokal.
5. Load balancer menggunakan daftar dan status eligibility untuk menentukan tujuan. Tidak harus query registry melalui jaringan pada setiap request.

### 3.2. Client-side vs server-side discovery

```text
Client-side: Application --> Registry (lookup)
                 |---------> Selected backend

Server-side: Client --> Gateway --> Selected backend
                           ^
                        Registry
```

| Aspek | Client-side | Server-side |
|---|---|---|
| Yang melakukan discovery | Aplikasi pemanggil | Gateway / load balancer |
| Yang memilih backend | Client | Gateway |
| Kebutuhan client | Library/logic discovery | Endpoint stabil |
| Trade-off | Logic tersebar di client | Gateway dapat menjadi bottleneck/SPOF |

Lab menggunakan self-registration pada backend dan server-side discovery pada gateway. Keduanya adalah pilihan pada dimensi yang berbeda.

### 3.3. DNS-based discovery

```dns
product.service.test. IN A 10.0.0.11
product.service.test. IN A 10.0.0.12
product.service.test. IN A 10.0.0.13
```

A/AAAA memberikan alamat IPv4/IPv6. SRV memberikan target hostname, port, priority, weight. DNS mengembalikan data yang telah dipublikasikan; tidak otomatis mengetahui apakah aplikasi siap. TTL DNS mengendalikan caching hasil resolusi, bukan lease registration atau interval health check.

Nginx OSS sejak 1.27.3 menyediakan parameter upstream `resolve` yang sebelumnya tersedia secara komersial. Contoh konseptual (bukan konfigurasi lab yang siap dipakai):

```nginx
upstream discovery_backend {
    zone discovery_backend 64k;
    resolver 10.0.0.53 valid=5s;
    server product.service.test:9000 resolve;
}
```

`resolver` menunjuk DNS server yang sungguh tersedia, `valid` mengatur validitas hasil resolusi, `resolve` memungkinkan perubahan alamat upstream terdeteksi tanpa reload. `zone` diperlukan untuk upstream dinamis ini. Periksa `nginx -v` dan dokumentasi versi yang terpasang. Jangan mengganti package Nginx hanya untuk lab ini. Kita menggunakan gateway Node.js sehingga tidak bergantung pada fitur tersebut.

## 4. Heartbeat dan Lease

Heartbeat secara literal berarti detak jantung: pesan periodik yang menandakan pengirim masih dapat berkomunikasi dengan penerima. Lease adalah masa berlaku hak/registration. Lease TTL menentukan berapa lama registration dianggap berlaku tanpa pembaruan.

```text
Backend                         Registry
   |-- POST /register --------->| lastSeen = now
   |-- heartbeat (2s) --------->| renew lease
   |-- heartbeat (2s) --------->| renew lease
   X process stops              |
                                | no renewals
                                | age >= 10s
                                | delete registration
```

Pada lab, heartbeat menggunakan endpoint `/register` yang sama: registration pertama membuat record; registration berikutnya dengan identitas yang sama memperbarui `lastSeen`. Lease dihitung oleh controller sejak heartbeat terakhir diterima, bukan sejak backend mulai berjalan. Expiration diperiksa oleh health loop dan handler request, sehingga penghapusan fisik dapat sedikit terlambat dibanding TTL.

Heartbeat bukan readiness. Backend masih dapat melakukan heartbeat ketika database down. Sebaliknya network partition dapat membuat heartbeat gagal walaupun backend masih hidup. Lease bukan bukti pasti process mati; ia membatasi penggunaan informasi yang sudah tidak diperbarui.

## 5. Health Checks

Health check menilai kemampuan komponen berdasarkan sinyal tertentu. Health checker memulai komunikasi, menerima status/response atau error, lalu memperbarui state sesuai kebijakan.

| Tingkat | Bukti | Batasan |
|---|---|---|
| Process | PID masih ada | Process bisa hang |
| TCP | Port menerima koneksi | Business logic belum tentu berfungsi |
| HTTP | Endpoint merespons sesuai kriteria | Endpoint dangkal belum tentu membuktikan dependency |
| Dependency | Dependency yang penting tersedia | Pemeriksaan terlalu berat dapat menambah beban |

### 5.1. Startup, liveness, readiness

- Startup: initialization telah selesai. Dalam Kubernetes, startup probe yang dikonfigurasi menunda liveness/readiness probe sampai startup berhasil.
- Liveness: process masih mampu berfungsi; kegagalan berulang dapat menjadi dasar restart oleh supervisor. Endpoint sendiri tidak melakukan restart.
- Readiness: instance layak menerima traffic baru. Kegagalan biasanya mengeluarkan instance dari routing tanpa menghentikan process.

```text
Process starts -> Initializing -> Startup passed -> Ready
                                                    |
                                               Database fails
                                                    |
                                     Liveness OK / Readiness FAIL
                                                    |
                                         Exclude from traffic
                                                    |
                                     Dependency recovered -> Ready
```

Lab mensimulasikan dependency dengan boolean `ready`, bukan database nyata. `/livez` dan `/readyz` adalah endpoint yang kita buat; bukan endpoint otomatis dari Node.js. Tidak ada `/startupz` dalam implementasi ini. Tidak ada supervisor yang melakukan restart otomatis.

### 5.2. Active vs passive

```text
Passive: Client --> Load Balancer --> Backend (real request fails)
Active:  Health Checker -----------> Backend (GET /readyz periodically)
```

Passive mendeteksi kegagalan dari traffic aplikasi. Active mengirim probe walaupun tidak ada pengguna. Nginx OSS menyediakan passive failure detection (`max_fails`, `fail_timeout`); active HTTP health check bawaan tersedia di NGINX Plus. Lab ini membuat active checker sendiri. Gateway mencatat failure saat request dan mencoba alternatif, tetapi hanya active checker yang mengubah health state: ini bukan implementasi passive ejection penuh.

### 5.3. Parameter dan threshold

| Parameter | Nilai lab | Fungsi |
|---|---:|---|
| Heartbeat delay | 2 s | Jeda setelah heartbeat selesai |
| Lease TTL | 10 s | Batas umur registration |
| Check interval | 2 s | Jeda setelah satu putaran probe selesai |
| Check timeout | 1 s | Batas satu probe, termasuk membaca body |
| Failure threshold | 2 | Dua kegagalan berturut-turut menandai unhealthy |
| Success threshold | 2 | Dua keberhasilan berturut-turut menandai healthy |
| Application attempt timeout | 1.5 s | Batas per percobaan gateway |

Instance baru mulai `healthy: false`. Satu keberhasilan belum cukup untuk menerima traffic. Counter kegagalan direset saat probe sukses dan sebaliknya. Setelah healthy, satu kegagalan belum mengeluarkan instance. Mekanisme ini mengurangi perubahan status akibat gangguan sesaat (flapping), dengan trade-off deteksi lebih lambat.

```text
Probe result:   OK   OK   FAIL  FAIL   OK   OK
Health:        false true true false false true
```

Jadwal tidak presisi real-time: latency jaringan, durasi probe, dan event loop memengaruhi waktu deteksi. Health state adalah hasil observasi terakhir, bukan jaminan masa depan.

## 6. Failover dan reliability mechanisms

Failover mengalihkan traffic atau tanggung jawab dari komponen gagal ke alternatif yang tersedia. Failover tidak memperbaiki komponen yang gagal.

| Mekanisme | Fungsi |
|---|---|
| Timeout | Membatasi waktu menunggu |
| Retry | Mencoba ulang operasi, bisa ke endpoint sama atau berbeda |
| Failover | Beralih ke alternatif |
| Backoff | Jeda antar-retry |
| Jitter | Variasi jeda untuk mengurangi retry serentak |
| Circuit Breaker | Menghentikan sementara panggilan ke dependency yang terus gagal |
| Recovery | Memulihkan layanan |
| Failback | Mengalihkan kembali ke komponen utama setelah pulih |
| Restart | Menjalankan kembali process |
| Rescheduling | Menempatkan workload pada node lain |

### 6.1. Active-active dan active-passive

```text
Active-active:   LB --> A (active), B (active), C (active)
Active-passive:  LB --> A (primary), B (standby)
```

Pada active-active semua instance eligible dapat melayani traffic. Pada active-passive standby mengambil alih saat primary gagal. Nginx upstream `backup` merupakan contoh sederhana active-passive untuk routing. Lab gateway menggunakan active-active.

### 6.2. Circuit breaker dan cascading failure

Ketika service C gagal, service B dapat menunggu terlalu lama, sehingga request pada service A ikut menumpuk. Ini disebut cascading failure. Timeout, bounded retry, backoff, jitter, dan circuit breaker membantu membatasi dampaknya.

```text
CLOSED -- too many failures --> OPEN
   ^                             |
   | success                     | wait interval
   +-------- HALF-OPEN <---------+
                  | failure
                  +-------------> OPEN
```

CLOSED: request diizinkan; OPEN: request ke dependency ditolak sementara; HALF-OPEN: sejumlah kecil percobaan untuk menguji pemulihan. Circuit breaker bukan firewall. Lab tidak mengimplementasikan circuit breaker atau exponential backoff.

Retry dapat menggandakan efek operasi apabila server sudah memproses request tetapi response hilang. Idempotency berarti pengulangan operasi memiliki efek yang dimaksud sama seperti satu kali operasi. Gateway hanya meneruskan GET `/products` yang read-only. Jangan memperluas retry ke pembayaran/POST tanpa idempotency key, deduplication, dan kebijakan yang tepat.

## 7. Control Plane vs Data Plane

Plane berarti ranah tanggung jawab, bukan nama process tertentu.

```text
Control Plane:  Backend -> Registry <- Health Checker
                              |
                         routing state
                              v
Data Plane:     Client -> Gateway -> Selected backend
```

Control plane mengelola membership, health, dan konfigurasi. Data plane meneruskan traffic aplikasi menggunakan state tersebut. Dalam lab kedua peran ada dalam satu process `controller.js`, tetapi listening socket berbeda. Gateway membaca `Map` langsung, bukan HTTP lookup ke port registry pada setiap request.

## 8. Lab architecture dan prerequisites

```text
                         CONTROL PLANE
              POST /register       GET /readyz
                 +---------------------+
                 v                     |
Backend A/B/C --> Registry :9390 + Active Checker
                       | shared Map
                       v
Client --> Nginx :8086 --> Gateway :9300 --> Backend A :9301
                                      |----> Backend B :9302
                                      |----> Backend C :9303
                                      +----> Backend D :9304 (scale-out)
                         DATA PLANE

All listeners bind 127.0.0.1, HTTP over TCP.
Registry + Gateway + checker = same Node.js process.
```

| Endpoint | Owner | Tujuan |
|---|---|---|
| 127.0.0.1:8086 | Nginx | Entry point |
| 127.0.0.1:9300 | controller.js | Data plane |
| 127.0.0.1:9390 | controller.js | Control plane |
| 127.0.0.1:9301–9304 | backend.js (separate processes) | Business service dan probe |

Gunakan Node.js 22+, Nginx Ubuntu, curl, jq, ss, tcpdump (opsional observability). Periksa software dan port sebelum menjalankan:

```bash
node --version
nginx -v
curl --version
jq --version
sudo ss -ltnp | grep -E ':(8086|9300|930[1-4]|9390)\b'
```

Jika ada output port, identifikasi process; jangan mematikan service lain sembarangan. Tidak ada output grep berarti tidak ditemukan listener yang cocok pada saat pemeriksaan.

Dari root repository `engineering-labs`:

```bash
cd systems-infrastructure/web-server/services/service-discovery-lab
```

```text
engineering-labs/
└── systems-infrastructure/
    └── web-server/
        └── services/
            └── service-discovery-lab/
                ├── backend.js
                └── controller.js
/etc/nginx/
├── sites-available/service-discovery-lab
└── sites-enabled/service-discovery-lab -> ../sites-available/service-discovery-lab
/var/log/nginx/
├── discovery.access.log
└── discovery.error.log
```

`backend.js` dan `controller.js` dibuat developer, dibaca Node.js saat process start; perubahan membutuhkan restart process terkait. Nginx site dibuat administrator, dibaca saat test/start/reload; symlink mengaktifkannya pada instalasi Ubuntu yang menyertakan `sites-enabled/*`. Log dibuat/ditulis Nginx, bukan file konfigurasi. Registry state hanya berada dalam RAM, tidak ada file database yang perlu dibuat. Source code lab tidak berisi secret; interface administratif tetap tidak boleh diekspos ke jaringan publik.

## 9. Lab 1 — Backend dengan health endpoints

Tujuan: membedakan process hidup, readiness, dan business operation. Buat `backend.js` di direktori lab:

```javascript
const http = require('node:http');
const { randomUUID } = require('node:crypto');

const HOST = '127.0.0.1';
const PORT = Number(process.env.PORT || 9301);
const INSTANCE = process.env.INSTANCE || `backend-${PORT}`;
const REGISTRY = 'http://127.0.0.1:9390';
const BOOT_ID = randomUUID();

let ready = true;

function sendJson(res, status, data) {
    res.writeHead(status, {
        'Content-Type': 'application/json',
        'Cache-Control': 'no-store'
    });
    res.end(JSON.stringify(data, null, 2));
}

const server = http.createServer((req, res) => {
    const url = new URL(req.url, 'http://localhost');

    if (req.method === 'GET' && url.pathname === '/livez') {
        return sendJson(res, 200, { instance: INSTANCE, alive: true });
    }

    if (req.method === 'GET' && url.pathname === '/readyz') {
        return sendJson(res, ready ? 200 : 503, {
            instance: INSTANCE, ready
        });
    }

    if (req.method === 'POST' && url.pathname === '/lab/readiness') {
        ready = url.searchParams.get('ready') === 'true';
        return sendJson(res, 200, { instance: INSTANCE, ready });
    }

    if (req.method === 'GET' && url.pathname === '/products') {
        if (!ready) {
            return sendJson(res, 503, { error: 'Service not ready' });
        }
        return sendJson(res, 200, {
            service: 'product-service',
            instance: INSTANCE,
            pid: process.pid,
            port: PORT,
            products: [
                { id: 1, name: 'Keyboard' },
                { id: 2, name: 'Monitor' }
            ]
        });
    }

    sendJson(res, 404, { error: 'Not found' });
});

async function heartbeat() {
    try {
        const params = new URLSearchParams({
            id: INSTANCE,
            port: String(PORT),
            boot: BOOT_ID
        });
        const response = await fetch(`${REGISTRY}/register?${params}`, {
            method: 'POST',
            signal: AbortSignal.timeout(1000)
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
```

### Penjelasan code dan lifecycle

| Komponen | Asal, fungsi, dan penggunaan |
|---|---|
| `node:http` | Built-in module; membuat HTTP server di atas TCP |
| `PORT`, `INSTANCE` | Environment variables saat start; satu file dapat dijalankan sebagai banyak process |
| `BOOT_ID` | UUID baru per process start, bukan credential; membedakan instance yang restart pada port sama |
| `ready` | State memory per process; default true untuk lab |
| `sendJson()` | Menghasilkan status, headers, body; `no-store` mencegah HTTP cache menyimpan hasil probe/data lab |
| `new URL()` | Memisahkan path dan query; base URL hanya untuk parsing relative path |
| `GET /livez` | Mengembalikan 200 saat handler dapat berjalan |
| `GET /readyz` | 200 jika ready, 503 jika tidak; dibaca active checker |
| `POST /lab/readiness` | Test control untuk mengubah state tanpa mematikan process |
| `GET /products` | Business endpoint read-only; 503 jika not ready |
| `heartbeat()` | HTTP client yang mengirim identitas ke registry setelah socket listening |
| `URLSearchParams` | Melakukan encoding parameter query registration |
| `AbortSignal.timeout(1000)` | Membatasi operasi fetch dan pembacaan body |
| `finally` + `setTimeout` | Mengulangi heartbeat walaupun gagal; tidak menumpuk interval yang overlap |

Saat process start, UUID dibuat, listener dibuka, baru heartbeat pertama dikirim. Jika registry belum berjalan, backend tetap dapat merespons direct request, tetapi tidak ditemukan gateway hingga registration berhasil. Heartbeat tidak mengirim nilai `ready`; status tersebut diperiksa secara independen.

Endpoint administratif ini sengaja tidak diautentikasi untuk lab loopback. Jangan mengeksposnya pada production. `BOOT_ID` bukan token keamanan. Tidak ada database nyata, startup probe, atau graceful deregistration pada code ini.

## 10. Lab 2 — Service Registry, Active Health Checker, dan Gateway

Buat `controller.js` pada direktori yang sama. Satu process membuka dua HTTP listener, menyimpan membership di `Map`, melakukan probe dan routing.

```javascript
const http = require('node:http');

const HOST = '127.0.0.1';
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
        'Content-Type': 'application/json',
        'Cache-Control': 'no-store'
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
        failures: 0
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
        console.log(`[Health] ${instance.id}: ${instance.healthy ? 'HEALTHY' : 'UNHEALTHY'}`);
    }
}

async function checkHealth(instance) {
    let success = false;
    try {
        const response = await fetch(`http://${HOST}:${instance.port}/readyz`, {
            redirect: 'manual',
            signal: AbortSignal.timeout(CHECK_TIMEOUT)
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
    const url = new URL(req.url, 'http://localhost');
    expireLeases();

    if (req.method === 'POST' && url.pathname === '/register') {
        const id = url.searchParams.get('id');
        const boot = url.searchParams.get('boot');
        const port = Number(url.searchParams.get('port'));

        if (!id || !boot || !Number.isInteger(port) || port < 9301 || port > 9389) {
            return sendJson(res, 400, { error: 'Invalid registration' });
        }
        register(id, port, boot);
        return sendJson(res, 200, {
            registered: true,
            lease_ttl_ms: LEASE_TTL
        });
    }

    if (req.method === 'GET' && url.pathname === '/services') {
        return sendJson(res, 200, {
            service: 'product-service',
            instances: [...registry.values()].map(instance => ({
                id: instance.id,
                endpoint: `${HOST}:${instance.port}`,
                healthy: instance.healthy,
                successes: instance.successes,
                failures: instance.failures,
                last_seen_ms_ago: Date.now() - instance.lastSeen
            }))
        });
    }
    sendJson(res, 404, { error: 'Not found' });
});

const gateway = http.createServer(async (req, res) => {
    if (req.method !== 'GET' || req.url !== '/products') {
        return sendJson(res, 404, { error: 'Only GET /products is supported' });
    }
    expireLeases();
    const available = [...registry.values()].filter(instance => instance.healthy);
    if (available.length === 0) {
        return sendJson(res, 503, { error: 'No healthy backend available' });
    }
    const start = cursor++ % available.length;
    const candidates = [...available.slice(start), ...available.slice(0, start)];
    const attempts = [];

    for (const instance of candidates) {
        if (registry.get(instance.port) !== instance || !instance.healthy ||
            Date.now() - instance.lastSeen >= LEASE_TTL) {
            continue;
        }
        attempts.push(instance.id);
        try {
            const response = await fetch(`http://${HOST}:${instance.port}/products`, {
                redirect: 'manual',
                signal: AbortSignal.timeout(1500)
            });
            const body = await response.text();
            if (response.status === 503) {
                console.log(`[Failover] ${instance.id}: HTTP 503`);
                continue;
            }
            res.writeHead(response.status, {
                'Content-Type': 'application/json',
                'Cache-Control': 'no-store',
                'X-Selected-Backend': instance.id,
                'X-Upstream-Attempts': attempts.join(', ')
            });
            res.end(body);
            console.log(`[Gateway] Selected ${instance.id}`);
            return;
        } catch {
            console.log(`[Failover] ${instance.id}: Request failed`);
        }
    }
    sendJson(res, attempts.length ? 502 : 503, {
        error: 'No backend could serve the request',
        attempts
    });
});

registryServer.listen(REGISTRY_PORT, HOST, () => {
    console.log(`[Registry] Listening on ${HOST}:${REGISTRY_PORT}`);
    healthLoop();
});

gateway.listen(GATEWAY_PORT, HOST, () => {
    console.log(`[Gateway] Listening on ${HOST}:${GATEWAY_PORT}`);
});
```

### 10.1. Data model dan fungsi internal

`Map` adalah built-in JavaScript key-value collection. Key = port, value = object instance. Karena semua backend berada pada loopback yang sama, port cukup sebagai key untuk lab ini; production membutuhkan identitas endpoint yang lebih lengkap dan autentikasi.

| Field | Siapa yang menentukan | Penggunaan |
|---|---|---|
| `id` | Backend environment | Identitas yang ditampilkan pada log/header |
| `boot` | Backend UUID | Mendeteksi restart pada port sama |
| `port` | Backend environment | Destination TCP port; controller menerima 9301–9389 saja |
| `lastSeen` | Controller saat menerima registration | Menghitung lease age |
| `healthy` | Controller health checker | Eligibility traffic |
| `successes`, `failures` | Controller health checker | Counter berturut-turut |

`register()` memperbarui timestamp untuk id dan boot yang sama. Jika identitas berbeda pada port sama, object diganti dan health kembali false; state lama tidak diwariskan. `expireLeases()` membandingkan timestamp dengan TTL lalu menghapus record. `recordHealth()` mengubah state berdasarkan threshold. `checkHealth()` mengirim GET `/readyz`, membaca body, mengecek status tepat 200, menganggap timeout/error sebagai failure. Redirect tidak diikuti agar probe tidak salah mengevaluasi endpoint lain. Pemeriksaan identitas object menghindari hasil probe lama mengubah record pengganti. `healthLoop()` menjalankan probe secara paralel dengan `Promise.all`, kemudian menjadwalkan putaran baru setelah selesai sehingga tidak overlap. Tidak ada database/file state; restart mengosongkan Map.

### 10.2. Registry API

| Method dan path | Caller | Request | Response |
|---|---|---|---|
| POST `/register` | Backend | Query `id`, `port`, `boot` | 200 + TTL, atau 400 jika invalid |
| GET `/services` | Operator | Tidak ada parameter | Daftar instance dan state health |
| GET `/products` (port 9300) | Client/Nginx | Path persis `/products` | JSON backend atau error |

Registration hanya memvalidasi keberadaan id/boot dan range port. Tidak membuktikan kepemilikan endpoint; tidak cocok untuk jaringan multi-tenant. Jangan gunakan input arbitrer pada production.

### 10.3. Data plane: request selection dan retry

```text
GET /products :9300
        |
        +--> expire leases
        +--> filter healthy records
        |       no candidate --> 503
        +--> cursor % count (round robin)
        +--> recheck candidate identity / health / lease
        +--> GET /products to candidate (timeout 1.5s)
               | success/non-503 HTTP -> return response
               | transport failure or HTTP 503 -> next candidate
               + exhausted -> 502 if attempted, otherwise 503
```

`cursor++ % available.length` memilih starting position. Array `candidates` menempatkan backend terpilih di awal, lalu sisanya, sehingga satu request hanya mencoba tiap candidate paling banyak sekali. Daftar diambil pada awal request; perubahan membership dapat mengubah urutan distribusi. Sebelum setiap percobaan, eligibility diperiksa ulang.

`fetch()` membuka atau menggunakan kembali koneksi HTTP internal. Body dibaca sampai selesai sebelum header dikirim ke client, sehingga gateway dapat mencoba alternatif tanpa meneruskan response parsial. Tidak ada forwarding header lengkap, request streaming, request body, query string, atau WebSocket. Selain 503, HTTP status upstream diteruskan (termasuk 500); ini kebijakan lab, bukan aturan HTTP universal. Attempt timeout berlaku per kandidat, bukan total request deadline. Tidak ada passive ejection: failure log gateway tidak langsung mengubah `healthy`.

`X-Selected-Backend` menunjukkan backend terakhir yang berhasil menghasilkan response yang diteruskan; `X-Upstream-Attempts` menunjukkan urutan percobaan. Header tersebut untuk observability lab, bukan autentikasi.

### 10.4. Menjalankan controller

Terminal 1, dari direktori lab:

```bash
node --check backend.js
node --check controller.js
node controller.js
```

Expected output (contoh, bukan hasil laptop):

```text
[Registry] Listening on 127.0.0.1:9390
[Gateway] Listening on 127.0.0.1:9300
```

Terminal lain:

```bash
curl -sS http://127.0.0.1:9390/services | jq
```

Expected: `{"service":"product-service","instances":[]}`. Registry tersedia tetapi belum mengetahui instance.

## 11. Lab 3 — Automatic Service Registration

Tujuan: membuktikan registration otomatis dan initial health state.

Terminal 2:

```bash
INSTANCE=backend-a PORT=9301 node backend.js
```

Terminal 3:

```bash
INSTANCE=backend-b PORT=9302 node backend.js
```

Terminal 4:

```bash
INSTANCE=backend-c PORT=9303 node backend.js
```

Environment variables berlaku pada command tersebut. Ketiga process memiliki PID, memory, dan port berbeda meskipun source code sama. Jangan menjalankan dua process dengan bind endpoint yang sama.

Amati controller:

```text
[Registry] Registered backend-a:9301
[Registry] Registered backend-b:9302
[Registry] Registered backend-c:9303
[Health] backend-a: HEALTHY
[Health] backend-b: HEALTHY
[Health] backend-c: HEALTHY
```

Urutan aktual bergantung waktu start. Status HEALTHY baru muncul setelah dua probe sukses. Periksa:

```bash
curl -sS http://127.0.0.1:9390/services | jq '.instances[] | {id, endpoint, healthy}'
```

Expected: tiga endpoint dengan `healthy: true`. Jalankan ulang jika probe belum selesai. `last_seen_ms_ago` akan kembali kecil saat heartbeat diterima.

## 12. Lab 4 — Dynamic Load Balancing

```bash
for i in $(seq 1 6); do
    curl -fsS http://127.0.0.1:9300/products | jq -r '.instance'
done
```

Expected dengan tiga backend healthy dan membership stabil: masing-masing menerima dua request. Starting order dapat berbeda karena registration order dan cursor. Periksa response headers:

```bash
curl -i http://127.0.0.1:9300/products
```

Contoh `X-Selected-Backend: backend-a`, `X-Upstream-Attempts: backend-a`. Bedakan port gateway dengan port yang dilaporkan dalam JSON backend. Gateway memilih endpoint setiap request, bukan DNS round robin.

## 13. Lab 5 — Dynamic Scaling tanpa reload

```bash
sudo ss -ltnp '( sport = :9304 )'
INSTANCE=backend-d PORT=9304 node backend.js
```

Jalankan backend D di terminal baru. Pada terminal pengujian:

```bash
curl -sS http://127.0.0.1:9390/services | jq '.instances[] | {id, healthy}'
```

Setelah D healthy:

```bash
for i in $(seq 1 8); do
    curl -fsS http://127.0.0.1:9300/products | jq -r '.instance'
done
```

Expected: A, B, C, D masing-masing dua kali dengan pool stabil. Tidak mengubah `controller.js`, restart controller, atau reload Nginx. Ini membuktikan dynamic membership, bukan autoscaling otomatis: penambahan process masih kita lakukan secara manual.

## 14. Lab 6 — Liveness vs Readiness Failure

Simulasikan dependency failure pada A tanpa menghentikan process:

```bash
curl -i -X POST 'http://127.0.0.1:9301/lab/readiness?ready=false'
curl -i http://127.0.0.1:9301/livez
curl -i http://127.0.0.1:9301/readyz
sudo ss -ltnp '( sport = :9301 )'
```

Expected: POST 200, `/livez` 200, `/readyz` 503, port masih listening. Direct `/products` juga 503. Setelah dua probe gagal:

```bash
curl -sS http://127.0.0.1:9390/services | jq '.instances[] | {id, healthy, failures, last_seen_ms_ago}'
```

A tetap terdaftar, heartbeat tetap diterima, tetapi `healthy: false`.

```bash
for i in $(seq 1 6); do
    curl -fsS http://127.0.0.1:9300/products | jq -r '.instance'
done
```

Expected: tidak ada A setelah health state berubah. Sebelum itu, A mungkin masih dipilih dan gateway melakukan failover karena A menjawab 503. In-flight request tidak dibatalkan hanya karena perubahan health state.

## 15. Lab 7 — Recovery dan automatic rejoin

```bash
curl -i -X POST 'http://127.0.0.1:9301/lab/readiness?ready=true'
curl -i http://127.0.0.1:9301/readyz
```

Readiness langsung 200, tetapi gateway masih menunggu dua probe sukses. Periksa `/services` sampai A healthy, lalu kirim lagi beberapa request gateway. Expected: A kembali dipilih tanpa restart. Tidak ada perubahan PID atau BOOT_ID pada eksperimen ini.

## 16. Lab 8 — Process Failure dan Lease Expiration

Hentikan B dengan Ctrl+C pada terminalnya. Tidak ada handler deregistration, sehingga menyerupai process yang hilang tanpa pemberitahuan registry.

```bash
watch -n 1 'curl -sS http://127.0.0.1:9390/services | jq'
```

Amati urutan (waktu relatif terhadap heartbeat/probe terakhir):

1. Port 9302 tidak lagi listening; heartbeat berhenti.
2. Health checker menemukan kegagalan. Setelah dua probe gagal, B unhealthy.
3. Lease 10 detik sejak heartbeat terakhir habis; record dihapus saat expiration diperiksa.

| State | Registered | Eligible |
|---|---|---|
| Healthy, valid lease | Ya | Ya |
| Unhealthy, valid lease | Ya | Tidak |
| Expired | Tidak | Tidak |

Hentikan `watch` dengan Ctrl+C. Jalankan lagi B:

```bash
INSTANCE=backend-b PORT=9302 node backend.js
```

UUID boot baru menandakan process baru. Health state tidak diwariskan. Periksa bahwa B kembali healthy setelah dua probe. Jika process baru mulai sebelum lease lama habis, `register()` mengganti record dengan boot baru.

## 17. Lab 9 — Failover dan seluruh backend unavailable

### 17.1. Race window pada kegagalan

Health checker tidak mengetahui kegagalan seketika. Jalankan request loop:

```bash
while true; do
    curl -sS -D - -o /dev/null http://127.0.0.1:9300/products \
      | grep -iE '^HTTP/|^X-Selected-Backend:|^X-Upstream-Attempts:'
    sleep 0.5
done
```

Hentikan satu backend di terminalnya. Contoh yang mungkin muncul sebelum probe mengubah health:

```http
HTTP/1.1 200 OK
X-Selected-Backend: backend-c
X-Upstream-Attempts: backend-b, backend-c
```

Controller mungkin mencatat `[Failover] backend-b: Request failed`. Jika checker sudah mendeteksi kegagalan, backend B langsung dilewati; satu attempt merupakan perilaku yang valid. Alternatif eksperimen: ubah readiness A menjadi false segera setelah probe sukses sehingga A menghasilkan 503 sementara masih ada pada pool. Hentikan loop dengan Ctrl+C. Pulihkan readiness/start backend yang dihentikan.

### 17.2. Tidak ada kandidat

Ubah readiness semua backend yang sedang berjalan menjadi false (sesuaikan daftar port jika D tidak dijalankan):

```bash
for port in 9301 9302 9303 9304; do
    curl -sS -X POST "http://127.0.0.1:$port/lab/readiness?ready=false"
done
```

Setelah seluruh health state false:

```bash
curl -i http://127.0.0.1:9300/products
```

Expected 503 dengan `No healthy backend available`. Dalam window sebelum health state berubah, mungkin 502 apabila seluruh kandidat yang sempat dicoba gagal/503. Status tersebut merupakan pilihan implementasi gateway lab, bukan definisi universal untuk seluruh proxy.

Pulihkan semua instance untuk lab berikutnya:

```bash
for port in 9301 9302 9303 9304; do
    curl -sS -X POST "http://127.0.0.1:$port/lab/readiness?ready=true"
done
```

Jika ada port yang telah dihentikan, start ulang backend terkait. Tunggu dengan memeriksa `/services` sampai pool kembali healthy.

## 18. Lab 10 — Integrasi Nginx

Tujuan: mempertahankan endpoint stabil untuk client, sementara controller menangani dynamic discovery. Nginx tidak membaca registry langsung.

Buat file `/etc/nginx/sites-available/service-discovery-lab`:

```bash
sudo nano /etc/nginx/sites-available/service-discovery-lab
```

```nginx
server {
    listen 127.0.0.1:8086;
    server_name discovery.lab.test;

    access_log /var/log/nginx/discovery.access.log;
    error_log /var/log/nginx/discovery.error.log;

    location / {
        proxy_pass http://127.0.0.1:9300;
        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_connect_timeout 2s;
        proxy_read_timeout 20s;
    }
}
```

| Directive | Fungsi dan dampak |
|---|---|
| `listen 127.0.0.1:8086` | Bind loopback; tidak dapat diakses langsung dari mesin lain |
| `server_name` | Memilih virtual host berdasarkan Host; tidak membuat DNS record |
| `access_log` / `error_log` | Lokasi catatan HTTP dan diagnostic error |
| `location /` | Prefix matching semua path; gateway tetap hanya menerima `/products` |
| `proxy_pass` | Nginx menjadi HTTP client ke gateway; bukan ke setiap backend |
| `proxy_http_version 1.1` | Menentukan HTTP version upstream, bukan jaminan reuse koneksi |
| `Host $host` | Meneruskan hostname hasil pemrosesan Nginx |
| `X-Real-IP`, `X-Forwarded-For` | Metadata client IP; overwrite header incoming untuk boundary lab |
| `X-Forwarded-Proto` | Metadata scheme asal; lab menggunakan HTTP |
| `proxy_connect_timeout 2s` | Batas pembentukan koneksi menuju gateway |
| `proxy_read_timeout 20s` | Batas antara operasi read dari gateway, bukan total deadline |

Forwarded headers tidak otomatis diteruskan gateway ke backend karena gateway membuat request GET baru tanpa menyalin header. Tidak ada TLS pada lab ini; Nginx dapat ditambahkan TLS seperti lab sebelumnya jika diperlukan.

Aktifkan (lewati ln jika symlink yang benar sudah tersedia):

```bash
sudo ln -s /etc/nginx/sites-available/service-discovery-lab \
  /etc/nginx/sites-enabled/service-discovery-lab
sudo nginx -t && sudo systemctl reload nginx
sudo ss -ltnp '( sport = :8086 or sport = :9300 or sport = :9390 )'
```

Jika Nginx tidak berjalan, setelah validasi gunakan `sudo systemctl start nginx`. Jangan restart service lain untuk memperbaiki konflik port.

```bash
curl -i --resolve discovery.lab.test:8086:127.0.0.1 \
  http://discovery.lab.test:8086/products
```

`--resolve` memberi curl pemetaan hostname+port ke IP untuk request ini tanpa mengubah `/etc/hosts`. Expected 200 dan headers pemilihan backend. Ulangi scaling/readiness melalui gateway dan amati bahwa Nginx tetap dapat menggunakan alamat 9300 yang stabil.

## 19. Lab 11 — Observability dan packet capture

Observability adalah kemampuan memahami state internal berdasarkan telemetry: logs (catatan kejadian), metrics (ukuran numerik), traces (perjalanan operasi lintas komponen). Lab menggunakan log, API state, headers, dan packet capture; belum mengimplementasikan metrics exporter maupun distributed tracing.

```bash
watch -n 1 'curl -sS http://127.0.0.1:9390/services | jq'
sudo ss -ltnp | grep -E ':(8086|9300|930[1-4]|9390)\b'
sudo tail -n 0 -F /var/log/nginx/discovery.access.log
```

Jalankan masing-masing command monitoring pada terminal terpisah. `watch -n 1` mengulang setiap detik. `ss -ltnp` menampilkan listening TCP socket numeric dan process. `tail -n 0 -F` mengikuti log baru termasuk rotasi file.

**Active probe:**

```bash
sudo tcpdump -i lo -nn -A 'tcp port 9301'
```

Tanpa request aplikasi, cari `GET /readyz HTTP/1.1` secara periodik. Kemudian kirim beberapa request gateway untuk membedakan `/products` dan `/readyz`.

**Heartbeat:**

```bash
sudo tcpdump -i lo -nn -A 'tcp port 9390'
```

Cari `POST /register?id=backend-a&port=9301&boot=... HTTP/1.1` (ilustrasi). `-i lo` memilih loopback; `-nn` tidak melakukan name/service resolution; `-A` menampilkan payload ASCII. TCP dapat membagi pesan menjadi beberapa segment, sehingga satu paket tidak selalu memuat HTTP request lengkap. Stop dengan Ctrl+C. Jangan capture payload sensitif di production tanpa izin.

```text
Heartbeat:           Backend --> Registry :9390
Active health probe: Checker --> Backend :9301–9304
User traffic:        Client --> Nginx :8086 --> Gateway :9300 --> Backend
```

Bukti yang dicari adalah arah komunikasi dan independensi jadwal probe/heartbeat dari traffic user.

## 20. Lab 12 — Single Point of Failure

Pastikan A ready. Stop controller saja dengan Ctrl+C, jangan stop backend.

```bash
curl -i http://127.0.0.1:9301/products
curl -i --resolve discovery.lab.test:8086:127.0.0.1 \
  http://discovery.lab.test:8086/products
sudo tail -n 20 /var/log/nginx/discovery.error.log
```

Expected: direct backend 200, melalui Nginx 502 karena port 9300 tidak tersedia. Backend juga mulai mencatat heartbeat failure. Redundancy backend tidak menjamin availability keseluruhan. Controller adalah SPOF sekaligus registry dan gateway; Nginx dan mesin lokal juga SPOF.

Start ulang controller:

```bash
node controller.js
```

Map baru kosong. Backend akan mendaftar lagi melalui heartbeat; setelah dua probe sukses, gateway melayani traffic kembali. Saat proses recovery dapat muncul 503 sebelum ada kandidat healthy. Controller restart tidak otomatis me-restart backend.

## 21. High Availability, Fault Tolerance, dan Disaster Recovery

| Konsep | Tujuan |
|---|---|
| Redundancy | Menyediakan resource alternatif |
| High Availability (HA) | Meminimalkan downtime |
| Fault Tolerance | Mempertahankan fungsi dalam batas model kegagalan |
| Disaster Recovery (DR) | Memulihkan layanan dan data setelah gangguan besar |
| Failover | Mengalihkan traffic/tanggung jawab ketika komponen gagal |

```text
Client --> Redundant edge --> LB A / LB B
                                |
                         Application pool
                         A / B / C (separate machines)
                                |
                         Replicated data layer
```

Satu laptop dengan banyak process hanya membuktikan process-level redundancy. Machine failure mematikan semuanya. Production dapat memerlukan multi-node, multi-AZ, atau multi-region, disertai desain data consistency, capacity, dan recovery. Replication bukan pengganti backup. Registry/gateway replication membutuhkan strategi consistency dan handling network partition; lab ini tidak mengimplementasikan consensus.

## 22. Graceful Shutdown dan Connection Draining

Shutdown terencana berbeda dengan crash. Draining berarti menghentikan traffic baru sambil memberi kesempatan in-flight request selesai.

```text
SIGTERM -> Mark not ready -> Wait for routing update
        -> Stop accepting new connections/requests
        -> Finish in-flight work (bounded deadline)
        -> Deregister/stop heartbeat -> Exit
```

Urutan aktual bergantung platform. Node.js menyediakan `server.close()` untuk menghentikan penerimaan koneksi baru dan menunggu koneksi terkait selesai sesuai semantics versi Node.js.

```javascript
// Concept only — not a complete shutdown implementation.
process.on('SIGTERM', () => {
    server.close(() => {
        process.exit(0);
    });
});
```

Snippet belum mengatur readiness, timer heartbeat, deregistration, batas waktu, atau request aktif secara lengkap. Jangan menganggapnya implementasi production. Code lab sengaja tidak memasang signal handler agar Ctrl+C menunjukkan failure detection dan lease expiration. Draining memerlukan koordinasi dengan gateway/LB, karena readiness false saja tidak otomatis menjamin semua proxy sudah memperbarui state.

## 23. Local vs Production

| Lab | Production |
|---|---|
| Map in-memory | Consul Catalog, Kubernetes API/EndpointSlice, registry HA |
| POST heartbeat + local lease | Registry TTL/lease, orchestration controllers |
| Active HTTP checker | Consul checks, Kubernetes probes, managed LB |
| Gateway GET-only | Envoy, HAProxy, Nginx dengan discovery yang sesuai |
| Process dijalankan manual | systemd, container runtime, Kubernetes workload controller |
| Console/access logs | Centralized logs, Prometheus, Grafana, OpenTelemetry |

Production perlu authentication/authorization pada registration dan administrative endpoint, TLS/mTLS jika melewati boundary jaringan, pembatasan target registration, identity validation, lease yang sesuai, monotonic timing, bounded concurrency, request size limit, total deadline/retry budget, backoff+jitter, connection draining, dan monitoring. Penggunaan `Date.now()` pada lab rentan terhadap perubahan wall clock. Gateway menampung body response dalam memory dan dapat mencoba seluruh kandidat, sehingga bukan general-purpose proxy. Jika banyak backend gagal, 1.5 detik per kandidat dapat terakumulasi dan melampaui timeout Nginx. Gunakan total deadline dan retry budget pada production.

### Hubungan dengan Kubernetes

| Konsep Kubernetes | Mental model |
|---|---|
| Pod | Unit workload, dapat berisi satu atau lebih container |
| Service | Stable service identity/network endpoint |
| EndpointSlice | Informasi endpoint dan kondisi |
| CoreDNS | DNS-based discovery |
| Readiness probe | Traffic eligibility melalui kondisi readiness |
| Liveness probe | Keputusan restart container |
| Startup probe | Menunda liveness/readiness sampai initialization berhasil |
| Deployment | Desired replica state, rollout dan pengelolaan replica |

Kubernetes mengotomatisasi mekanisme tersebut; tidak menggantikan fondasi TCP, DNS, HTTP, dan failure handling.

## 24. Troubleshooting berbasis layer

| Gejala | Layer / dugaan | Diagnosis dan solusi |
|---|---|---|
| `EADDRINUSE` | Bind TCP endpoint | `ss -ltnp`; identifikasi pemilik port, gunakan port yang tidak konflik |
| Registry kosong | Registration belum diterima | `curl /services`; cek log backend dan port 9390 |
| `Heartbeat failed` | Registry tidak dapat dihubungi atau status non-2xx | Cek listener 9390; pastikan PORT dalam range 9301–9389 |
| Healthy false tetapi registered | Active probe gagal atau belum mencapai success threshold | `curl -i /readyz`; periksa counter dan log checker |
| Liveness 200, readiness 503 | Process hidup tetapi not ready | Pulihkan readiness simulasi, tunggu dua probe |
| Instance menghilang | Lease expired | Cek heartbeat/log dan process; restart jika sengaja dihentikan |
| Gateway 503 | Tidak ada kandidat eligible | Periksa `/services` dan freshness lease |
| Gateway 502 JSON | Semua kandidat yang dicoba gagal | Cek `attempts`, direct backend request, log Failover |
| Nginx 502 | Gateway gagal dihubungi atau mengirim response tidak valid, atau gateway sendiri memberi 502 | Cek direct port 9300 dan Nginx error log |
| Nginx 504 | Gateway tidak merespons sesuai timeout | Cek durasi attempt dan pool; jangan sekadar memperbesar timeout |
| Gateway 404 | Method/path tidak didukung | Gunakan GET persis `/products`, tanpa query |
| Tidak terlihat failover multi-attempt | Checker sudah mengeluarkan backend | Ini normal; amati race window atau readiness change sebelum probe |

Urutan command diagnosis:

```bash
sudo nginx -t
sudo ss -ltnp | grep -E ':(8086|9300|930[1-4]|9390)\b'
curl -i http://127.0.0.1:9390/services
curl -i http://127.0.0.1:9301/livez
curl -i http://127.0.0.1:9301/readyz
curl -i http://127.0.0.1:9301/products
curl -i http://127.0.0.1:9300/products
curl -i --resolve discovery.lab.test:8086:127.0.0.1 http://discovery.lab.test:8086/products
sudo tail -n 30 /var/log/nginx/discovery.error.log
sudo journalctl -u nginx -n 30
```

Untuk melihat log baru saja gunakan `sudo tail -n 0 -F /var/log/nginx/discovery.error.log` pada terminal lain sambil mengirim request. `Connection refused` menunjukkan kegagalan membuka TCP connection saat itu; tidak membuktikan bahwa process masih mati sekarang. Periksa timestamp, port, status response, dan log controller.

## 25. Cleanup

Hentikan loop, watch, tcpdump, backend A–D, dan controller dengan Ctrl+C pada terminal masing-masing. Jika ingin menonaktifkan site Nginx lab (tanpa mengganggu site lain):

```bash
sudo unlink /etc/nginx/sites-enabled/service-discovery-lab
sudo nginx -t && sudo systemctl reload nginx
sudo ss -ltnp | grep -E ':(8086|9300|930[1-4]|9390)\b'
```

File `sites-available` tetap ada; tidak perlu menghapus log atau menghentikan seluruh Nginx. Jika symlink sudah tidak ada, lewati unlink. Tidak ada data registry persistent yang perlu dibersihkan. Tidak ada `/etc/hosts` yang perlu dikembalikan karena kita menggunakan `--resolve`.

## 26. End-to-End Infrastructure Lifecycle

```text
Client
  | DNS -> destination IP -> TCP/TLS (HTTP/1.1 or HTTP/2 example)
  v
CDN Edge
  | TLS termination -> WAF -> cache lookup
  |   BLOCK -> reject; HIT -> respond
  |   MISS/BYPASS -> origin request
  v
Origin Nginx
  | TLS (if HTTPS) -> virtual host -> location -> reverse proxy
  v
Load Balancer / Dynamic Gateway <--- Routing state (control plane)
  |                                   ^       ^
  | select eligible endpoint      Registry  Health checker
  | retry/failover if needed          ^       |
  v                                   |       |
Backend pool -------------------- heartbeat  +--- probes to backend
  | application logic / data layer
  v
HTTP response -> gateway -> origin -> edge (cache if permitted) -> client
```

Ini diagram production konseptual, bukan seluruh komponen dijalankan bersamaan pada lab ini. Discovery dan health check tidak harus dijalankan secara sinkron pada setiap request. TLS, WAF, CDN, caching, dan topology adalah pilihan arsitektur sesuai kebutuhan.

## 27. Checklist dan roadmap

- [ ] Lab 1 — Backend health endpoints
- [ ] Lab 2 — Registry dan active health checker
- [ ] Lab 3 — Automatic registration
- [ ] Lab 4 — Dynamic load balancing
- [ ] Lab 5 — Scaling tanpa reload
- [ ] Lab 6 — Liveness vs readiness failure
- [ ] Lab 7 — Recovery dan automatic rejoin
- [ ] Lab 8 — Process failure dan lease expiration
- [ ] Lab 9 — Failover dan unavailability
- [ ] Lab 10 — Integrasi Nginx
- [ ] Lab 11 — Observability
- [ ] Lab 12 — Single point of failure

Mental model seluruh Web Infrastructure:

| Komponen | Pertanyaan |
|---|---|
| DNS | Where is the destination address? |
| TCP | How do we establish transport communication? |
| TLS | How do we secure communication? |
| HTTP | How do we exchange application messages? |
| Web Server | How should I serve this request? |
| Virtual Host | Which website configuration? |
| Reverse Proxy | Where should I forward it? |
| Load Balancer | Which backend should receive it? |
| TLS Termination | Where does TLS end? |
| Caching | Can I reuse an existing response? |
| CDN | Which edge should serve the client? |
| WAF | Should this HTTP request be allowed? |
| Service Discovery | Where are the service instances? |
| Health Check | Are they eligible to serve traffic? |
| Failover | What alternative can serve when one fails? |

Usulan kelanjutan roadmap: Linux & System Engineering (process, PID/PPID, thread, file descriptor, socket, syscall, kernel, signals, systemd, memory, namespaces, cgroups) → Container & Networking → Orchestration → Distributed Systems → Observability & Reliability → System Design. Container tetap merupakan process yang memanfaatkan mekanisme kernel Linux; fondasi ini membantu memahami Docker dan Kubernetes.

## 28. Referensi resmi

- [Nginx HTTP Upstream Module](https://nginx.org/en/docs/http/ngx_http_upstream_module.html)
- [Nginx HTTP Proxy Module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [Node.js HTTP](https://nodejs.org/api/http.html)
- [Node.js Global APIs — fetch, AbortSignal](https://nodejs.org/api/globals.html)
- [Kubernetes — Liveness, Readiness, Startup Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/)
- [Kubernetes — Service](https://kubernetes.io/docs/concepts/services-networking/service/)
- [Kubernetes — EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)
- [HashiCorp Consul Documentation](https://developer.hashicorp.com/consul/docs)

Semua expected output di bagian lab adalah ilustrasi yang dapat berubah berdasarkan timing dan environment. Catatan pengujian terisolasi, jika tersedia, dicantumkan di bawah; bukan hasil dari laptop pengguna.

## 29. Catatan pengujian aktual (environment terisolasi)

Source code `backend.js` dan `controller.js` diekstrak langsung dari code fence dokumen ini dan dijalankan dengan Node.js v22.16.0. Pengujian Nginx menggunakan konfigurasi server block yang sama, dengan prefix, PID, dan lokasi log sementara agar tidak mengubah konfigurasi sistem. Process eksperimen dihentikan setelah pengujian.

| Pengujian | Hasil aktual |
|---|---|
| JavaScript syntax (`node --check`) | Lulus untuk kedua file |
| Registry kosong / gateway 503 | Lulus |
| Registration dan initial health | Lulus |
| Round Robin 3 backend (6 request) | Masing-masing 2 request |
| Scale-out 4 backend (8 request) | Masing-masing 2 request |
| Liveness 200, readiness 503 | Lulus |
| Failover ketika backend menjawab 503 | Lulus; gateway menjawab 200 melalui alternatif |
| Health-based exclusion dan recovery/rejoin | Lulus |
| Process failure dan lease expiration | Lulus |
| Nginx syntax dan forwarding | Lulus |
| Controller berhenti: direct backend 200, Nginx 502 | Lulus |
| Controller restart: registration ulang dan routing pulih | Lulus |

Pengujian tidak mencakup packet capture manual, systemd reload pada Ubuntu pengguna, failover transport-error dengan timing tertentu, distributed registry, atau graceful shutdown production. Tidak ada klaim bahwa lab pengguna sudah selesai. Verifikasi setiap langkah pada laptopmu menggunakan checklist di atas.

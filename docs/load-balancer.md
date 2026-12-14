# Load Balancer — Konsep, Mental Model, dan Lab Praktik

> Tahap 4 — Infrastruktur Web dan Arsitektur Server.
>
> **Fokus:** Memahami bagaimana traffic didistribusikan ke beberapa instance backend yang menjalankan layanan yang sama.
>
> **Environment:** Ubuntu/Linux, Nginx Open Source, JavaScript (Node.js), built-in module `node:http`, HTTP melalui loopback, tanpa framework tambahan.

## Daftar isi

1. Masalah yang diselesaikan Load Balancer
2. Pengertian dan fungsi Load Balancer
3. Reverse Proxy vs Load Balancer
4. Backend Pool
5. Load Balancing Algorithms
6. Layer 4 vs Layer 7 Load Balancing
7. Session dan Session Affinity
8. Health Check dan Failover
9. Lab praktik (11 eksperimen)
10. Konfigurasi akhir
11. Struktur project
12. Mental model end-to-end
13. Checklist dan troubleshooting
14. Referensi
15. Kesimpulan dan roadmap

## 1. Masalah yang Diselesaikan Load Balancer

Pada lab Reverse Proxy, satu backend dapat melayani seluruh request untuk suatu layanan:

```text
Client → Nginx Reverse Proxy → Node.js Backend :9000
```

Seiring pertambahan pengguna, kapasitas CPU, RAM, jaringan, dan pemrosesan request dapat menjadi terbatas. Ada dua pendekatan scaling:

### Vertical Scaling (Scale Up)

Menambah resource satu server.

```text
Server                  Server
2 vCPU, 4 GB RAM  ──→   8 vCPU, 16 GB RAM
```

### Horizontal Scaling (Scale Out)

Menambah instance aplikasi.

```text
Backend A  ──→  Backend A + Backend B + Backend C
```

Instance dapat berjalan pada satu mesin atau mesin berbeda. Jika semua instance berada pada satu mesin, mereka tetap berbagi resource dan risiko kegagalan mesin tersebut.

Pertanyaan utama: **bagaimana menentukan instance backend yang menerima setiap request?**

## 2. Apa itu Load Balancer?

**Load Balancer** adalah komponen yang mendistribusikan traffic ke beberapa backend berdasarkan strategi pemilihan tertentu.

```text
Client A ──┐
Client B ──┼──→ Load Balancer
Client C ──┘          │
                ┌─────┼─────┐
                ▼     ▼     ▼
             Backend Backend Backend
                A     B     C
                └── Same Service ──┘
```

Client cukup mengenal satu entry point, misalnya `shop.example.com`. Load Balancer dapat meneruskan traffic ke backend seperti `10.0.0.11:9000`, `10.0.0.12:9000`, atau `10.0.0.13:9000` (alamat ilustratif).

Mental model:

```text
Receive Traffic
       ↓
Identify Available Backends
       ↓
Apply Selection Algorithm
       ↓
Select Backend
       ↓
Forward Traffic
```

Tujuan: meningkatkan kapasitas, ketersediaan, dan fleksibilitas pemeliharaan. Namun, database, jaringan, dan Load Balancer sendiri masih bisa menjadi bottleneck atau single point of failure.

## 3. Reverse Proxy vs Load Balancer

```text
Reverse Proxy — Routing to Different Services

Client → Nginx
            ├── /api/products/ → Product Service
            ├── /api/users/    → User Service
            └── /              → Frontend Service

Load Balancer — Selecting an Instance of the Same Service

Client → Nginx
            ├── Product Service A
            ├── Product Service B
            └── Product Service C
```

| Aspek | Reverse Proxy | Load Balancer |
|---|---|---|
| Fungsi utama | Meneruskan request | Mendistribusikan traffic |
| Backend | Satu atau beberapa | Umumnya beberapa instance |
| Pemilihan | Routing rules | Balancing algorithm |
| Tujuan | Mengatur akses backend | Kapasitas dan ketersediaan |
| Directive Nginx | `proxy_pass` | `upstream` dan `proxy_pass` |

Satu Nginx dapat menjalankan kedua fungsi tersebut sekaligus. Perbedaan di atas adalah pembagian tanggung jawab, bukan kategori software yang saling eksklusif.

### Kombinasi Virtual Host, Reverse Proxy, dan Load Balancer

```text
                     Client
                        ↓
                    Nginx :443
                        ↓
              Virtual Host Selection
                 shop.example.com
                        ↓
                 Location Selection
               /                    \
      /api/products/             /api/users/
             ↓                        ↓
        Product Pool               User Pool
         /   |   \                  /   \
        A    B    C                A     B
```

- Virtual Host: website mana yang diminta?
- Reverse Proxy: layanan mana yang dituju?
- Load Balancer: instance mana dari layanan tersebut yang dipilih?

## 4. Backend Pool

Backend Pool merupakan kumpulan backend yang dapat dipilih Load Balancer untuk menangani traffic. Di Nginx HTTP, kelompok ini didefinisikan dengan `upstream`.

```nginx
upstream product_backend {
    server 127.0.0.1:9101;
    server 127.0.0.1:9102;
    server 127.0.0.1:9103;
}

server {
    listen 127.0.0.1:8082;

    location / {
        proxy_pass http://product_backend;
    }
}
```

Perbedaan dari lab sebelumnya:

```nginx
# Single backend
proxy_pass http://127.0.0.1:9000;

# Backend pool (alternative)
proxy_pass http://product_backend;
```

`product_backend` adalah nama kelompok upstream dalam konfigurasi Nginx, tidak harus berupa hostname yang terdaftar pada DNS.

```text
proxy_pass → product_backend
                   ├── 127.0.0.1:9101
                   ├── 127.0.0.1:9102
                   └── 127.0.0.1:9103
```

## 5. Load Balancing Algorithms

### 5.1 Round Robin

Request didistribusikan bergiliran ke backend yang tersedia. Ini strategi default Nginx HTTP upstream dengan bobot sama.

```text
Request:  1  2  3  4  5  6
Backend:  A  B  C  A  B  C
```

Urutan awal tidak selalu A karena runtime state dan traffic sebelumnya.

### 5.2 Weighted Round Robin

Backend memiliki bobot berbeda, ditentukan administrator.

```nginx
upstream product_backend {
    server 127.0.0.1:9101 weight=3;
    server 127.0.0.1:9102 weight=2;
    server 127.0.0.1:9103 weight=1;
}
```

Proporsi ideal = bobot backend / total bobot.

| Backend | Weight | Proporsi ideal | Dari 60 request |
|---|---:|---:|---:|
| A | 3 | 50% | 30 |
| B | 2 | 33,3% | 20 |
| C | 1 | 16,7% | 10 |

Bobot bukan pengukuran otomatis CPU/RAM. Distribusi dipengaruhi ketersediaan backend, concurrency, dan runtime state.

### 5.3 Least Connections

Memilih backend dengan jumlah koneksi aktif paling sedikit, dengan mempertimbangkan bobot.

```nginx
upstream product_backend {
    least_conn;
    server 127.0.0.1:9101;
    server 127.0.0.1:9102;
    server 127.0.0.1:9103;
}
```

Contoh bobot sama:

```text
Backend A: 8 active connections
Backend B: 2 active connections  ← Selected
Backend C: 5 active connections
```

Jika kandidat memiliki nilai yang sama, Nginx menggunakan weighted round robin di antara kandidat tersebut. Jumlah koneksi aktif bukan pengukuran langsung CPU/RAM.

### 5.4 IP Hash

Memilih backend berdasarkan hash IP client.

```nginx
upstream product_backend {
    ip_hash;
    server 127.0.0.1:9101;
    server 127.0.0.1:9102;
    server 127.0.0.1:9103;
}
```

```text
Client IP A → Hash → Backend B
Client IP B → Hash → Backend A
Client IP C → Hash → Backend C
Client IP A → Hash → Backend B
```

Pemetaan di atas ilustratif. Nginx menggunakan tiga octet pertama IPv4 atau seluruh alamat IPv6. IP yang sama cenderung memperoleh backend sama selama konfigurasi dan ketersediaan tidak berubah. Source port bukan dasar pemilihan IP Hash.

| Algoritma | Dasar pemilihan |
|---|---|
| Round Robin | Giliran |
| Weighted Round Robin | Bobot |
| Least Connections | Koneksi aktif dan bobot |
| IP Hash | Hash IP client |

## 6. Layer 4 vs Layer 7 Load Balancing

```text
Layer 4: Client TCP Connection → L4 LB → Selected Backend

Layer 7: HTTP Request → L7 LB → Inspect Host/Path → Selected Backend
```

| Aspek | Layer 4 | Layer 7 |
|---|---|---|
| Layer | Transport | Application |
| Unit distribusi untuk contoh ini | Koneksi TCP | Dapat per HTTP request |
| Memahami HTTP path/Host | Tidak diperlukan | Ya |
| TLS passthrough | Bisa | Umumnya perlu TLS termination untuk membaca HTTP terenkripsi |
| Modul Nginx | `stream` | `http` |

Lab ini berfokus pada Layer 7 HTTP Load Balancing. Client-side TCP connection dan upstream-side TCP connection terpisah; koneksi dapat digunakan kembali sesuai konfigurasi.

## 7. Load Balancer dan Session

Setiap backend process memiliki memory sendiri. Bila session tersimpan hanya di memory Backend A:

```text
Login Request        → Load Balancer → Backend A → Session stored
View Profile Request → Load Balancer → Backend B → Session not found
```

Dua pendekatan:

- **Session Affinity / Sticky Session:** berusaha mengarahkan client ke instance yang sama. IP Hash adalah salah satu pendekatan sederhana, tetapi perubahan IP atau kegagalan backend dapat mengubah pemetaan.
- **Shared Session Storage:** menyimpan session pada penyimpanan bersama seperti Redis sehingga setiap instance dapat membaca session yang sama.

```text
                   Load Balancer
                         ↓
                A        B        C
                └────────┼────────┘
                         ↓
                Shared Session Storage
```

Aplikasi yang mudah di-scale umumnya tidak bergantung pada state lokal satu instance. Shared session storage juga memerlukan pengelolaan kapasitas dan ketersediaan tersendiri.

## 8. Health Check dan Failover

```text
Load Balancer
    ├── Backend A: Available   → Receive traffic
    ├── Backend B: Unavailable → Skip temporarily
    └── Backend C: Available   → Receive traffic
```

| Passive Health Check | Active Health Check |
|---|---|
| Mengamati kegagalan traffic nyata | Mengirim pemeriksaan berkala |
| Contoh: connection refused | Contoh: GET /health |
| Masalah diketahui setelah percobaan komunikasi | Masalah dapat ditemukan sebelum request pengguna tiba |

Nginx Open Source memiliki passive failure detection melalui `max_fails` dan `fail_timeout`. Active HTTP health check bawaan tersedia pada NGINX Plus. Lab ini menguji mekanisme pasif; pendalaman health checks dan failover ada pada tahap 7 roadmap.

---

## 9. Lab Praktik — Nginx dan JavaScript

### Target arsitektur

```text
Client (curl / Browser)
           ↓
lb.lab.test:8082
           ↓
Nginx 127.0.0.1:8082
           ↓
     product_backend
      /    |    \
   :9101 :9102 :9103
      A    B     C
      Node.js Instances
      Same Source Code
```

| Komponen | Endpoint / konfigurasi |
|---|---|
| Nginx | `127.0.0.1:8082` |
| Hostname | `lb.lab.test` |
| Backend A | `127.0.0.1:9101` |
| Backend B | `127.0.0.1:9102` |
| Backend C | `127.0.0.1:9103` |
| Backend runtime | Node.js, `node:http` |
| Protokol | HTTP |

Port dipisahkan dari lab sebelumnya agar tidak mengganggu listener lain. Semua listener baru menggunakan loopback. Lab mengasumsikan instalasi Nginx Ubuntu yang menggunakan `sites-available`/`sites-enabled`.

### Lab 1 — Membuat Multiple Backend Instances

**Tujuan:** membedakan source code, process, dan application instance.

```bash
node --version
sudo ss -ltnp '( sport = :8082 or sport = :9101 or sport = :9102 or sport = :9103 )'
mkdir -p ~/load-balancer-lab
cd ~/load-balancer-lab
```

Jika port sudah digunakan, identifikasi service terlebih dahulu; jangan menghentikan service yang tidak terkait lab. Kita dapat menyalin aplikasi dari lab sebelumnya (`cp ~/reverse-proxy-lab/app.js .`), lalu mengganti isinya dengan versi berikut. Jika file sebelumnya tidak tersedia, langsung buat `app.js`.

```javascript
const http = require('node:http');

const HOST = '127.0.0.1';
const PORT = Number(process.env.PORT || 9101);
const INSTANCE = process.env.INSTANCE || 'backend-a';
const DELAY = Number(process.env.DELAY || 0);

let requestCount = 0;
let activeRequests = 0;

const server = http.createServer((req, res) => {
    requestCount++;
    activeRequests++;

    const currentRequest = requestCount;
    const startTime = Date.now();

    res.once('close', () => {
        activeRequests--;
    });

    console.log(
        `[${INSTANCE}] ${req.method} ${req.url} ` +
        `active=${activeRequests}`
    );

    setTimeout(() => {
        if (res.destroyed) return;

        const data = {
            service: 'Product Service',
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
            processing_time_ms: Date.now() - startTime
        };

        res.writeHead(200, {
            'Content-Type': 'application/json'
        });

        res.end(JSON.stringify(data, null, 2));
    }, DELAY);
});

server.listen(PORT, HOST, () => {
    console.log(
        `${INSTANCE} running at http://${HOST}:${PORT}`
    );
});
```

Tidak perlu dependency npm tambahan. File ini menggunakan CommonJS; jalankan dalam direktori tanpa konfigurasi `type: module`, atau gunakan ekstensi `.cjs` jika diperlukan.

| Komponen | Fungsi |
|---|---|
| `INSTANCE` | Identitas instance |
| `process.pid` | Process ID |
| `requestCount` | Jumlah request yang diterima process |
| `activeRequests` | Jumlah response yang masih aktif |
| `DELAY` | Simulasi durasi pemrosesan dalam ms |
| `process.env` | Membaca environment variable |

Jalankan setiap command pada terminal terpisah, semuanya di direktori `~/load-balancer-lab`:

```bash
# Terminal A
INSTANCE=backend-a PORT=9101 node app.js

# Terminal B
INSTANCE=backend-b PORT=9102 node app.js

# Terminal C
INSTANCE=backend-c PORT=9103 node app.js
```

Terminal lain:

```bash
ps -ef | grep '[n]ode app.js'
sudo ss -ltnp '( sport = :9101 or sport = :9102 or sport = :9103 )'
```

```text
app.js (Same Source Code)
    ├── Process A → PID 12001 → Port 9101 → Own Memory
    ├── Process B → PID 12002 → Port 9102 → Own Memory
    └── Process C → PID 12003 → Port 9103 → Own Memory
```

PID di atas ilustratif. Ketiga process mempunyai counter masing-masing. Satu source code tidak berarti satu process.

### Lab 2 — Mengakses Backend Secara Langsung

```bash
curl http://127.0.0.1:9101/products
curl http://127.0.0.1:9102/products
curl http://127.0.0.1:9103/products
```

Contoh response yang disederhanakan:

```json
{
    "service": "Product Service",
    "instance": "backend-a",
    "pid": 12001,
    "method": "GET",
    "path": "/products",
    "local_port": 9101,
    "request_count": 1
}
```

Backend B dan C mengembalikan `service` yang sama, tetapi `instance`, `pid`, dan `local_port` berbeda. Client masih memilih endpoint sendiri.

### Lab 3 — Membuat Konfigurasi Load Balancer

```bash
sudo nano /etc/nginx/sites-available/load-balancer-lab
```

Isi file:

```nginx
upstream product_backend {
    zone product_backend 64k;

    server 127.0.0.1:9101;
    server 127.0.0.1:9102;
    server 127.0.0.1:9103;
}

server {
    listen 127.0.0.1:8082;
    server_name lb.lab.test;

    access_log /var/log/nginx/load-balancer.access.log;
    error_log /var/log/nginx/load-balancer.error.log;

    location / {
        proxy_pass http://product_backend;
        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

| Directive | Fungsi |
|---|---|
| `upstream` | Mendefinisikan kelompok backend |
| `product_backend` | Nama kelompok backend |
| `zone` | Shared memory konfigurasi dan runtime state upstream antar-worker |
| `server` di upstream | Endpoint anggota kelompok |
| `server {}` | Server block untuk layanan HTTP |
| `proxy_pass` | Meneruskan request ke kelompok backend |

```text
nginx.conf
    └── http {
          ├── upstream product_backend { ... }
          └── server {
                listen 127.0.0.1:8082;
                location / { proxy_pass ...; }
              }
        }
```

`upstream` berada dalam konteks `http`, bukan di dalam `server` atau `location`. Pada Ubuntu standar, `sites-enabled` disertakan dalam blok `http`. Pastikan nama upstream tidak bertabrakan dengan konfigurasi lain.

### Lab 4 — Mengaktifkan Konfigurasi

```bash
sudo ln -s /etc/nginx/sites-available/load-balancer-lab \
  /etc/nginx/sites-enabled/load-balancer-lab
sudo nginx -t && sudo systemctl reload nginx
```

Lewati pembuatan symlink jika link yang benar sudah ada. Jika Nginx belum berjalan, gunakan `sudo systemctl start nginx` setelah validasi berhasil.

```bash
sudo ss -ltnp '( sport = :8082 or sport = :9101 or sport = :9102 or sport = :9103 )'
sudo nano /etc/hosts
```

Tambahkan pemetaan berikut jika belum tersedia; jangan menghapus entri lain:

```text
127.0.0.1 lb.lab.test
```

```bash
getent hosts lb.lab.test
curl http://lb.lab.test:8082/products
```

Alternatif tanpa mengubah `/etc/hosts`:

```bash
curl --resolve lb.lab.test:8082:127.0.0.1 \
  http://lb.lab.test:8082/products
```

Command lab berikutnya mengasumsikan pemetaan `/etc/hosts` sudah tersedia. Jika tidak, tambahkan `--resolve lb.lab.test:8082:127.0.0.1` pada setiap curl terkait.

Client tidak lagi memilih port backend; Nginx menentukan instance yang melayani request.

### Lab 5 — Mengamati Round Robin

```bash
for i in $(seq 1 6); do
    curl -s http://lb.lab.test:8082/products
    echo
done
```

Untuk menampilkan field `instance`, gunakan `jq`. Jika belum tersedia, instal dengan `sudo apt install jq` (membutuhkan akses repository).

```bash
for i in $(seq 1 6); do
    curl -s http://lb.lab.test:8082/products | jq -r '.instance'
done
```

Contoh urutan:

```text
backend-a
backend-b
backend-c
backend-a
backend-b
backend-c
```

Hitung distribusi 30 request:

```bash
for i in $(seq 1 30); do
    curl -s http://lb.lab.test:8082/products | jq -r '.instance'
done | sort | uniq -c
```

Contoh hasil ideal:

```text
10 backend-a
10 backend-b
10 backend-c
```

Semua request menggunakan hostname, destination IP, dan port yang sama. Urutan awal dapat berbeda; hasil ini bukan pengukuran aktual laptop.

### Lab 6 — Weighted Round Robin

Edit file di `sites-available` dan ganti hanya blok `upstream`:

```nginx
upstream product_backend {
    zone product_backend 64k;

    server 127.0.0.1:9101 weight=3;
    server 127.0.0.1:9102 weight=2;
    server 127.0.0.1:9103 weight=1;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx

for i in $(seq 1 60); do
    curl -s http://lb.lab.test:8082/products | jq -r '.instance'
done | sort | uniq -c
```

Hasil ideal:

```text
30 backend-a
20 backend-b
10 backend-c
```

Bobot A = 3 / (3 + 2 + 1) = 50%. Bobot bukan nilai kapasitas yang diukur secara otomatis.

### Lab 7 — Least Connections

Hentikan ketiga process lab dengan `Ctrl+C` pada terminal masing-masing. Jalankan kembali dengan delay berbeda:

```bash
# Terminal A: Slow backend
INSTANCE=backend-a PORT=9101 DELAY=2000 node app.js

# Terminal B: Fast backend
INSTANCE=backend-b PORT=9102 DELAY=100 node app.js

# Terminal C: Medium backend
INSTANCE=backend-c PORT=9103 DELAY=500 node app.js
```

Ganti blok upstream:

```nginx
upstream product_backend {
    zone product_backend 64k;
    least_conn;

    server 127.0.0.1:9101;
    server 127.0.0.1:9102;
    server 127.0.0.1:9103;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx

seq 1 30 | xargs -P 6 -I '{}' \
  sh -c 'curl -s http://lb.lab.test:8082/products | jq -r ".instance"'
```

Untuk menghitung distribusi:

```bash
seq 1 30 | xargs -P 6 -I '{}' \
  sh -c 'curl -s http://lb.lab.test:8082/products | jq -r ".instance"' \
  | sort | uniq -c
```

`-P 6` menjalankan hingga enam command bersamaan. Backend B berpotensi menerima lebih banyak request karena lebih cepat menyelesaikan response. Distribusi bergantung timing dan concurrency, bukan rasio tetap.

Jika request dikirim satu per satu, semua backend mungkin memiliki nol koneksi aktif saat pemilihan. Karena itu concurrent requests diperlukan agar perbedaannya terlihat.

Delay menggunakan timer JavaScript, bukan simulasi beban CPU sebenarnya. Setelah eksperimen, hentikan ketiga instance dan jalankan kembali tanpa `DELAY` seperti Lab 1 agar lab berikutnya lebih cepat dan konsisten.

### Lab 8 — IP Hash dan Session Affinity

Ganti blok upstream:

```nginx
upstream product_backend {
    zone product_backend 64k;
    ip_hash;

    server 127.0.0.1:9101;
    server 127.0.0.1:9102;
    server 127.0.0.1:9103;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx

for i in $(seq 1 6); do
    curl -s http://lb.lab.test:8082/products | jq -r '.instance'
done
```

Contoh hasil (backend yang sebenarnya bisa berbeda):

```text
backend-b
backend-b
backend-b
backend-b
backend-b
backend-b
```

```text
Client IP 127.0.0.1 → IP Hash → Same Backend
```

IP client sama meskipun source port berubah. Ini menunjukkan affinity, bukan pengujian session login yang sesungguhnya. Affinity tidak menjamin session tetap tersedia jika backend gagal.

### Lab 9 — Backend Failure dan Passive Health Check

Kembalikan Round Robin dan ganti upstream:

```nginx
upstream product_backend {
    zone product_backend 64k;

    server 127.0.0.1:9101 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:9102 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:9103 max_fails=1 fail_timeout=10s;
}
```

Tambahkan directive berikut di dalam `location /` tanpa menghapus `proxy_pass` dan forwarding headers:

```nginx
proxy_connect_timeout 2s;
proxy_next_upstream error timeout;
proxy_next_upstream_tries 3;
```

| Parameter | Fungsi |
|---|---|
| `max_fails=1` | Ambang satu percobaan gagal yang dihitung |
| `fail_timeout=10s` | Jendela penghitungan kegagalan dan periode backend dianggap unavailable |
| `proxy_connect_timeout` | Batas waktu membangun koneksi upstream |
| `proxy_next_upstream` | Kondisi percobaan ke backend lain |
| `proxy_next_upstream_tries` | Batas total percobaan upstream |

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Hentikan Backend B dengan `Ctrl+C`, lalu kirim request:

```bash
for i in $(seq 1 10); do
    curl -s http://lb.lab.test:8082/products | jq -r '.instance'
done
```

Backend A dan C seharusnya tetap melayani request.

```text
Client → Nginx → Backend B (Connection refused)
                   ↓ Retry
                 Backend A or C → Response
```

Nginx mengetahui kegagalan setelah percobaan komunikasi nyata, bukan melalui pemeriksaan aktif berkala. Setelah ambang kegagalan tercapai, backend dapat dilewati sementara.

```bash
sudo tail -n 20 /var/log/nginx/load-balancer.error.log
```

Contoh error:

```text
connect() failed (111: Connection refused) while connecting to upstream
```

Jalankan kembali B:

```bash
INSTANCE=backend-b PORT=9102 node app.js
```

Setelah periode unavailable berakhir dan traffic berikutnya berhasil, B dapat kembali digunakan. Retry tidak menjamin semua request berhasil; bergantung pada HTTP method, kondisi kegagalan, dan apakah response sudah dikirim ke client. Jangan menganggap request yang melakukan perubahan data selalu aman untuk diulang.

### Lab 10 — Primary dan Backup Backend

Ganti upstream:

```nginx
upstream product_backend {
    zone product_backend 64k;

    server 127.0.0.1:9101;
    server 127.0.0.1:9102;
    server 127.0.0.1:9103 backup;
}
```

Pertahankan directive retry dari Lab 9. Pastikan semua instance berjalan.

```bash
sudo nginx -t && sudo systemctl reload nginx

for i in $(seq 1 6); do
    curl -s http://lb.lab.test:8082/products | jq -r '.instance'
done
```

Backend C seharusnya tidak menerima traffic normal selama primary tersedia.

Hentikan A dan B dengan `Ctrl+C`, lalu ulangi request. Backend C dapat mengambil alih ketika primary tidak tersedia.

```text
Normal:    Nginx → A or B (Primary); C standby
Failure:   Nginx → C (Backup); A and B unavailable
```

Ini contoh failover, bukan distribusi traffic biasa ke semua backend. Jalankan kembali A dan B setelah eksperimen. Jika primary belum langsung dipilih, pertimbangkan periode `fail_timeout` yang masih berlaku.

### Lab 11 — Mengamati Upstream Access Log

Buat file log format:

```bash
sudo nano /etc/nginx/conf.d/load-balancer-log.conf
```

```nginx
log_format load_balancer_log
    '$remote_addr '
    '"$request" '
    'status=$status '
    'upstream=$upstream_addr '
    'upstream_status=$upstream_status '
    'request_time=$request_time '
    'upstream_time=$upstream_response_time';
```

Pastikan `conf.d/*.conf` disertakan dalam konteks `http` sebelum file site yang menggunakan format tersebut. Pada Ubuntu standar biasanya sudah demikian.

Ubah directive `access_log` di server block menjadi:

```nginx
access_log /var/log/nginx/load-balancer.access.log load_balancer_log;
```

```bash
sudo nginx -t && sudo systemctl reload nginx
sudo tail -f /var/log/nginx/load-balancer.access.log
```

Terminal lain:

```bash
curl http://lb.lab.test:8082/products
curl http://lb.lab.test:8082/products
curl http://lb.lab.test:8082/products
```

Contoh log (setiap request satu baris):

```text
127.0.0.1 "GET /products HTTP/1.1" status=200 upstream=127.0.0.1:9101 upstream_status=200 request_time=0.003 upstream_time=0.002
127.0.0.1 "GET /products HTTP/1.1" status=200 upstream=127.0.0.1:9102 upstream_status=200 request_time=0.002 upstream_time=0.001
```

| Variable | Fungsi |
|---|---|
| `$remote_addr` | IP client yang diketahui Nginx |
| `$request` | HTTP request line |
| `$status` | Status response kepada client |
| `$upstream_addr` | Alamat backend yang digunakan |
| `$upstream_status` | Status upstream |
| `$request_time` | Durasi request di Nginx, dalam detik |
| `$upstream_response_time` | Waktu menerima response upstream, dalam detik |

Jika ada retry, `$upstream_addr` dan `$upstream_status` dapat berisi beberapa nilai. Status akhir client dapat berbeda dari status percobaan pertama. Hentikan `tail -f` dengan `Ctrl+C`.

---

## 10. Konfigurasi Akhir Load Balancer

Kembalikan seluruh backend menjadi primary dengan Round Robin. Simpan konfigurasi berikut pada `/etc/nginx/sites-available/load-balancer-lab`:

```nginx
upstream product_backend {
    zone product_backend 64k;

    server 127.0.0.1:9101 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:9102 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:9103 max_fails=1 fail_timeout=10s;
}

server {
    listen 127.0.0.1:8082;
    server_name lb.lab.test;

    access_log /var/log/nginx/load-balancer.access.log
               load_balancer_log;
    error_log /var/log/nginx/load-balancer.error.log;

    location / {
        proxy_pass http://product_backend;
        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_connect_timeout 2s;
        proxy_read_timeout 30s;

        proxy_next_upstream error timeout;
        proxy_next_upstream_tries 3;
    }
}
```

Konfigurasi mengasumsikan `load_balancer_log` dari Lab 11 telah tersedia. `proxy_read_timeout` adalah batas waktu antara operasi pembacaan upstream, bukan batas total durasi response.

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -i http://lb.lab.test:8082/products
```

## 11. Struktur Akhir Project

```text
~/load-balancer-lab/
    └── app.js

/etc/nginx/
    ├── nginx.conf
    ├── conf.d/
    │   └── load-balancer-log.conf
    ├── sites-available/
    │   └── load-balancer-lab
    └── sites-enabled/
        └── load-balancer-lab (symlink)

/var/log/nginx/
    ├── load-balancer.access.log
    └── load-balancer.error.log
```

### Menghentikan lab (opsional)

Jika ingin melanjutkan ke TLS Termination, konfigurasi dapat dipertahankan. Jika ingin menonaktifkan lab saja, hapus symlink yang sesuai (pastikan memang symlink lab), validasi dan reload, kemudian hentikan tiga process Node.js dengan `Ctrl+C` pada masing-masing terminal.

```bash
ls -l /etc/nginx/sites-enabled/load-balancer-lab
sudo unlink /etc/nginx/sites-enabled/load-balancer-lab
sudo nginx -t && sudo systemctl reload nginx
```

File asli tetap berada di `sites-available`. Tidak perlu menghentikan seluruh Nginx atau menghapus konfigurasi lab lainnya. Jika diinginkan, hapus hanya entri `lb.lab.test` yang ditambahkan ke `/etc/hosts`.

## 12. Mental Model End-to-End

```text
Client / Browser
        ↓
Hostname: lb.lab.test
        ↓
Name Resolution
        ↓
Destination IP + Port: 127.0.0.1:8082
        ↓
TCP Connection 1
        ↓
NGINX LOAD BALANCER
        ├── Match listen
        ├── Match server_name
        ├── Match location
        ├── Select upstream pool
        ├── Consider known backend availability
        ├── Apply balancing algorithm
        └── Select backend instance
                  ↓
           TCP Connection 2
                  ↓
          Selected Backend B
                  ↓
          Application Logic
                  ↓
            HTTP Response
                  ↓
            Nginx → Client
```

Pemilihan upstream dapat diulang jika percobaan pertama gagal dan kebijakan retry mengizinkannya. Koneksi TCP dapat digunakan kembali; diagram bukan berarti setiap request selalu membutuhkan dua handshake baru.

## 13. Checklist dan Troubleshooting

- [ ] Lab 1 — Membuat multiple Node.js backend instances.
- [ ] Lab 2 — Mengakses setiap backend secara langsung.
- [ ] Lab 3 — Membuat upstream pool.
- [ ] Lab 4 — Mengaktifkan konfigurasi Load Balancer.
- [ ] Lab 5 — Mengamati Round Robin.
- [ ] Lab 6 — Mengamati Weighted Round Robin.
- [ ] Lab 7 — Mengamati Least Connections.
- [ ] Lab 8 — Mengamati IP Hash.
- [ ] Lab 9 — Menguji Backend Failure.
- [ ] Lab 10 — Menguji Primary dan Backup Backend.
- [ ] Lab 11 — Mengamati Upstream Access Log.

### Troubleshooting singkat

| Kondisi | Pemeriksaan |
|---|---|
| `EADDRINUSE` atau `Address already in use` | Periksa port dengan `ss -ltnp`; identifikasi process sebelum mengubah service. |
| `Could not resolve host` | Periksa `getent hosts lb.lab.test` atau gunakan `curl --resolve`. |
| `Connection refused` menuju port 8082 | Periksa listener Nginx dan status service. |
| `502 Bad Gateway` | Periksa listener backend, direct curl, serta error log Nginx. |
| `504 Gateway Timeout` | Periksa delay backend dan timeout upstream. |
| `unknown log format` | Pastikan `log_format` dimuat dalam konteks `http` sebelum digunakan. |
| Distribusi tidak sesuai harapan | Periksa algoritma yang aktif, bobot, status backend, concurrency, dan log upstream. |

```bash
sudo nginx -t
sudo nginx -T
systemctl status nginx
sudo journalctl -u nginx -n 30 --no-pager
sudo ss -ltnp '( sport = :8082 or sport = :9101 or sport = :9102 or sport = :9103 )'
sudo tail -n 20 /var/log/nginx/load-balancer.error.log
```

Lab bertujuan mengamati mekanisme, bukan mengukur kapasitas production. PID, port ephemeral, urutan distribusi, dan durasi response merupakan ilustrasi dan dapat berbeda. Semua instance berjalan pada satu mesin, sehingga lab tidak membuktikan high availability antarmesin.

## 14. Referensi Dokumentasi

- [Nginx — HTTP Load Balancing](https://nginx.org/en/docs/http/load_balancing.html)
- [Nginx — HTTP Upstream Module](https://nginx.org/en/docs/http/ngx_http_upstream_module.html)
- [Nginx — HTTP Proxy Module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [Node.js — HTTP Module](https://nodejs.org/api/http.html)

## 15. Kesimpulan dan Roadmap

| Komponen | Mental model |
|---|---|
| Web Server | How should I serve this request? |
| Virtual Host | Which website should I select? |
| Reverse Proxy | Where should I forward this request? |
| Load Balancer | Which backend instance should I select? |

```text
[1] Web Server              — Dibahas
[2] Virtual Host            — Dibahas
[3] Reverse Proxy           — Dibahas
[4] Load Balancer           — Materi sekarang
[5] TLS Termination         — Berikutnya
[6] CDN, WAF, dan Caching
[7] Service Discovery, Health Checks, dan Failover
```

Pada tahap TLS Termination, arsitektur lab akan dikembangkan menjadi:

```text
Browser
   │ HTTPS (Encrypted)
   ▼
Nginx Load Balancer
   │ TLS Termination
   │ HTTP (Unencrypted, in this example)
   ├── Node.js Backend A
   ├── Node.js Backend B
   └── Node.js Backend C
```

Kita akan memahami di mana TLS berakhir, bagaimana sertifikat digunakan, dan bagaimana koneksi antara Load Balancer dan backend dapat diamankan.

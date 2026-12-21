# Reverse Proxy — Konsep, Mental Model, dan Lab Praktik

> Tahap 3 — Roadmap Infrastruktur Web dan Arsitektur Server.
>
> Environment: Ubuntu/Linux, Nginx, JavaScript (Node.js), dan built-in module `node:http`. Tidak menggunakan framework tambahan.
>
> Prasyarat: Web Server, Virtual Host, IP Address, TCP, TLS, dan HTTP. Seluruh endpoint lab menggunakan loopback dan HTTP biasa.

## 1. Konsep dan tujuan Reverse Proxy

**Reverse Proxy** adalah perantara yang menerima request dari client atas nama backend, meneruskan request ke upstream yang sesuai, dan mengembalikan response kepada client.

```text
Direct access:
Client ──HTTP──> Backend Application

Reverse proxy:
Client ──HTTP──> Nginx ──HTTP──> Backend Application
Client <──────── Nginx <──────── Backend Response
```

Backend dapat berjalan tanpa Nginx. Reverse Proxy ditambahkan untuk memisahkan tanggung jawab aplikasi dan infrastruktur, menyediakan entry point, mengatur routing, dan dapat menangani TLS, caching, serta pembatasan traffic.

| Nginx Reverse Proxy | Backend Application |
|---|---|
| Menerima traffic client | Menjalankan business logic |
| Memilih upstream | Memproses data |
| Dapat menangani TLS | Mengakses database jika diperlukan |
| Meneruskan request dan response | Menghasilkan response aplikasi |

Nginx dan Node.js sama-sama dapat menerima HTTP request. Perbedaannya pada peran yang dijalankan dalam arsitektur ini.

### Forward Proxy vs Reverse Proxy

```text
Forward Proxy:
Client A ─┐
Client B ─┴─> Forward Proxy ──> External Servers

Reverse Proxy:
Clients ──> Reverse Proxy ──┬─> Backend A
                            └─> Backend B
```

Forward Proxy bertindak atas nama client. Reverse Proxy berada di depan layanan backend dan bertindak sebagai perantara atas nama server.

### Downstream dan Upstream

```text
Client ───────────> Nginx ───────────> Backend
      Downstream          Upstream
```

Kedua istilah bersifat relatif terhadap komponen yang sedang dibahas. Dari perspektif Nginx, client merupakan downstream dan backend merupakan upstream.

## 2. Hubungan Reverse Proxy dengan TCP dan HTTP

HTTP Reverse Proxy menggunakan koneksi transport yang terpisah pada sisi client dan upstream.

```text
Client                 Nginx                      Backend
127.0.0.1:52341        127.0.0.1:8081             127.0.0.1:9000
       ├── TCP 1 ──────┤
                       ├── TCP 2 (source :45120) ─┤
```

Nginx berperan sebagai server terhadap client dan sebagai client terhadap backend. Koneksi dapat digunakan kembali bergantung pada konfigurasi; tidak setiap HTTP request memerlukan handshake TCP baru. Source port di atas hanya contoh.

Backend biasanya melihat IP proxy sebagai TCP peer. Forwarding headers dapat membawa metadata client awal:

| Header | Fungsi |
|---|---|
| `Host` | Hostname/authority yang diminta |
| `X-Real-IP` | IP client yang diketahui proxy |
| `X-Forwarded-For` | Informasi IP client dan rantai proxy |
| `X-Forwarded-Proto` | Skema request menuju proxy |
| `Forwarded` | Header standar untuk metadata proxy |

TCP peer address berbeda dengan nilai HTTP header. Backend hanya boleh memercayai metadata dari proxy tepercaya sesuai konfigurasi. Pada lab satu proxy ini, Nginx mengganti `X-Forwarded-For` dengan `$remote_addr`.

### Hubungan dengan Web Server dan Virtual Host

```text
Incoming connection
    ↓
listen          → Which local endpoint?
    ↓
server_name     → Which website configuration?
    ↓
location        → How should this URI be handled?
    ↓
    ├── root       → Read static resource from filesystem
    └── proxy_pass → Forward to upstream service
```

Name-based Virtual Hosting memilih konfigurasi berdasarkan hostname, sedangkan Path-based Routing memilih aturan berdasarkan URI. Load Balancing memilih instance dari suatu kelompok backend; topik tersebut dibahas pada tahap berikutnya.

## 3. Persiapan dan arsitektur lab

```text
Ubuntu Laptop
    │
    ├── curl / Browser
    │        │ HTTP over TCP 1
    │        ▼
    ├── Nginx Reverse Proxy
    │   127.0.0.1:8081
    │        │ HTTP over TCP 2
    │        ▼
    └── Node.js Backend
        127.0.0.1:9000
```

| Komponen | Konfigurasi |
|---|---|
| Hostname | `proxy.lab.test` |
| Proxy endpoint | `127.0.0.1:8081` |
| Backend endpoint awal | `127.0.0.1:9000` |
| Backend tambahan | `9001`, `9002`, `9003` |
| Protokol | HTTP |
| Response | JSON |

Port `8081` dipilih agar tidak mengganggu lab Virtual Host sebelumnya pada port `8080`.

Gunakan instalasi Nginx yang sudah tersedia. Periksa environment dan port terlebih dahulu:

```bash
node --version
npm --version
nginx -v
sudo ss -ltnp '( sport = :8081 or sport = :9000 or sport = :9001 or sport = :9002 or sport = :9003 )'
```

Jika ada listener, identifikasi process dan konfigurasi yang terkait. Jangan menghentikan service yang tidak berkaitan dengan lab. Jika sebelumnya sudah menjalankan backend lab dengan bahasa lain, hentikan hanya process lab tersebut sebelum menggunakan port yang sama.

## Lab 1 — Membuat Backend Application

Dari root repository, buka direktori reverse proxy lab.

```bash
cd systems-infrastructure/web-server/services/reverse-proxy-lab
```

Contoh ini menggunakan CommonJS. `npm init -y` tidak diperlukan untuk menjalankan `node:http`, tetapi berguna untuk membuat metadata project. Pastikan `package.json` tidak mengatur `"type": "module"` jika menggunakan `require()` di `app.js`.

Isi `app.js`:

```javascript
const http = require('node:http');

const HOST = '127.0.0.1';
const PORT = Number(process.env.PORT || 9000);
const SERVICE_NAME = process.env.SERVICE_NAME || 'Backend API';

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
        x_real_ip: req.headers['x-real-ip'] || null,
        x_forwarded_for: req.headers['x-forwarded-for'] || null,
        x_forwarded_proto: req.headers['x-forwarded-proto'] || null
    };

    console.log(`${req.method} ${req.url}`);

    res.writeHead(200, {
        'Content-Type': 'application/json'
    });

    res.end(JSON.stringify(data, null, 2));
});

server.listen(PORT, HOST, () => {
    console.log(`${SERVICE_NAME} running at http://${HOST}:${PORT}`);
});
```

| Komponen | Fungsi |
|---|---|
| `node:http` | Built-in module HTTP server |
| `http.createServer()` | Membuat server dengan request handler |
| `req` dan `res` | Object request dan response |
| `req.method` | HTTP method |
| `req.url` | Request URL yang diterima backend, dapat mencakup query string |
| `req.headers` | HTTP request headers, nama header dalam lowercase |
| `req.socket.remoteAddress` | IP address TCP peer |
| `req.socket.remotePort` | Port TCP peer |
| `req.socket.localAddress` | IP lokal socket |
| `req.socket.localPort` | Port lokal socket |
| `res.writeHead()` | Menentukan status code dan response headers |
| `res.end()` | Mengakhiri dan mengirim response |
| `server.listen()` | Menjalankan listener pada alamat dan port lokal |
| `process.env` | Membaca environment variable untuk konfigurasi instance |

```text
Node.js Process
    ↓
http.createServer()
    ↓
server.listen(9000, '127.0.0.1')
    ↓
Bind & Listen → Accept Connection → Parse HTTP Request
    ↓
Execute Request Handler
    ↓
Generate JSON → Send HTTP Response
```

Jalankan pada terminal pertama:

```bash
node app.js
```

Output yang diharapkan:

```text
Backend API running at http://127.0.0.1:9000
```

Pada terminal lain:

```bash
sudo ss -ltnp '( sport = :9000 )'
```

Node.js sekarang berfungsi sebagai HTTP server. Biarkan process berjalan selama lab berikutnya. Kode ini adalah aplikasi observasi untuk lab lokal, bukan deployment production.

## Lab 2 — Direct Backend Access

```bash
curl -i http://127.0.0.1:9000/products
```

Contoh response body (source port aktual dapat berbeda):

```json
{
    "service": "Backend API",
    "method": "GET",
    "path": "/products",
    "host": "127.0.0.1:9000",
    "peer_ip": "127.0.0.1",
    "peer_port": 52341,
    "local_ip": "127.0.0.1",
    "local_port": 9000,
    "x_real_ip": null,
    "x_forwarded_for": null,
    "x_forwarded_proto": null
}
```

```text
curl:52341 ──TCP/HTTP──> Node.js:9000
           <──────────── JSON Response
```

TCP peer backend adalah curl. Pada request ini tidak ada proxy yang menambahkan forwarding headers.

## Lab 3 — Reverse Proxy Configuration

Buat konfigurasi lab (jika sudah ada file dengan nama sama, periksa dan simpan konfigurasi lama terlebih dahulu):

```bash
sudo nano /etc/nginx/sites-available/reverse-proxy-lab
```

```nginx
server {
    listen 127.0.0.1:8081;
    server_name proxy.lab.test;

    access_log /var/log/nginx/reverse-proxy.access.log;
    error_log /var/log/nginx/reverse-proxy.error.log;

    location / {
        proxy_pass http://127.0.0.1:9000;
        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

| Directive / Variable | Fungsi |
|---|---|
| `listen` | Endpoint penerima koneksi |
| `server_name` | Pemilihan Virtual Host |
| `location` | Pemilihan aturan berdasarkan URI |
| `proxy_pass` | Endpoint upstream |
| `proxy_http_version` | Versi HTTP komunikasi upstream |
| `proxy_set_header` | Mengatur request header menuju backend |
| `$host` | Hostname request yang ditentukan Nginx (tanpa port pada contoh ini) |
| `$remote_addr` | IP client yang diketahui Nginx |
| `$scheme` | Skema request menuju Nginx |

Tanpa pengaturan `Host` khusus, Nginx secara default menggunakan `$proxy_host` pada request upstream. Pada lab ini hostname yang ditentukan Nginx diteruskan melalui `$host`.

## Lab 4 — Enable Configuration

Buat symlink jika belum ada dan pastikan link menunjuk ke file yang benar:

```bash
ls -l /etc/nginx/sites-enabled/
sudo ln -s /etc/nginx/sites-available/reverse-proxy-lab \
  /etc/nginx/sites-enabled/reverse-proxy-lab
```

Lewati `ln -s` jika link yang benar sudah tersedia.

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Jika Nginx belum berjalan, gunakan `sudo nginx -t && sudo systemctl start nginx`.

```bash
sudo ss -ltnp '( sport = :8081 or sport = :9000 )'
```

Contoh output ringkas:

```text
LISTEN  127.0.0.1:8081  nginx
LISTEN  127.0.0.1:9000  node
```

Kedua process memiliki listening endpoint sendiri. Nginx membaca konfigurasi melalui directive `include` pada konfigurasi utama; symbolic link menunjuk ke file asli di `sites-available`.

## Lab 5 — Access Through Reverse Proxy

### Menggunakan Host header

```bash
curl -i http://127.0.0.1:8081/products \
  -H 'Host: proxy.lab.test'
```

Contoh response body:

```json
{
    "service": "Backend API",
    "method": "GET",
    "path": "/products",
    "host": "proxy.lab.test",
    "peer_ip": "127.0.0.1",
    "peer_port": 45120,
    "local_ip": "127.0.0.1",
    "local_port": 9000,
    "x_real_ip": "127.0.0.1",
    "x_forwarded_for": "127.0.0.1",
    "x_forwarded_proto": "http"
}
```

### Menggunakan hostname

Edit `/etc/hosts` tanpa menghapus entri yang sudah ada:

```bash
sudo nano /etc/hosts
```

Tambahkan jika belum tersedia dan tidak bertentangan dengan entri lain:

```text
127.0.0.1 proxy.lab.test
```

```bash
getent hosts proxy.lab.test
curl http://proxy.lab.test:8081/products
```

Alternatif tanpa mengubah `/etc/hosts`:

```bash
curl --resolve proxy.lab.test:8081:127.0.0.1 \
  http://proxy.lab.test:8081/products
```

Untuk lab selanjutnya, command menggunakan hostname `proxy.lab.test`. Jika tidak mengatur `/etc/hosts`, tambahkan opsi `--resolve` di atas pada setiap command curl yang menggunakan hostname tersebut. Bila environment menggunakan HTTP proxy eksternal, tambahkan `--noproxy '*'` untuk request lokal ini.

| Informasi | Direct Access | Reverse Proxy |
|---|---|---|
| Client destination port | 9000 | 8081 |
| Backend TCP peer | curl | Nginx |
| Host | 127.0.0.1:9000 | proxy.lab.test |
| X-Real-IP | null | 127.0.0.1 |
| X-Forwarded-For | null | 127.0.0.1 |
| X-Forwarded-Proto | null | http |

Karena semua process berjalan melalui loopback, IP yang terlihat sama tetapi socket dan process berbeda.

## Lab 6 — Observe Two TCP Connections

Pastikan backend tetap berjalan. Pada terminal lain, jalankan packet capture (install `tcpdump` jika belum tersedia):

```bash
sudo tcpdump -i lo -nn -A 'tcp port 8081 or tcp port 9000'
```

Pada terminal ketiga:

```bash
curl http://127.0.0.1:8081/products -H 'Host: proxy.lab.test'
```

Contoh pasangan endpoint:

```text
Connection 1: 127.0.0.1:52341 → 127.0.0.1:8081 (curl → Nginx)
Connection 2: 127.0.0.1:45120 → 127.0.0.1:9000 (Nginx → Node.js)
```

Contoh HTTP request yang disederhanakan:

```http
GET /products HTTP/1.1
Host: proxy.lab.test
User-Agent: curl
Accept: */*
```

Request upstream:

```http
GET /products HTTP/1.1
Host: proxy.lab.test
X-Real-IP: 127.0.0.1
X-Forwarded-For: 127.0.0.1
X-Forwarded-Proto: http
```

Header aktual dapat memuat informasi lain. TCP adalah byte stream; HTTP request bisa terbagi dalam beberapa segment. Bandingkan pasangan endpoint dan data HTTP yang tampak pada kedua koneksi. Hentikan capture dengan `Ctrl+C`.

## Lab 7 — Forwarding Headers

```bash
curl http://127.0.0.1:8081/products \
  -H 'Host: proxy.lab.test' \
  -H 'X-Forwarded-For: 192.0.2.50'
```

Potongan response yang diharapkan:

```json
{
    "peer_ip": "127.0.0.1",
    "x_real_ip": "127.0.0.1",
    "x_forwarded_for": "127.0.0.1"
}
```

Mengapa nilai dari client tidak diteruskan begitu saja?

```nginx
proxy_set_header X-Forwarded-For $remote_addr;
```

Nginx mengganti nilai header dengan IP client yang diketahui proxy. Bandingkan dengan alternatif berikut:

```nginx
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
```

```text
Incoming X-Forwarded-For: 192.0.2.50
Known client IP:         127.0.0.1

$remote_addr               → 127.0.0.1
$proxy_add_x_forwarded_for → 192.0.2.50, 127.0.0.1
```

Jika ingin mencoba alternatif kedua, ubah directive, validasi dan reload, ulangi curl, lalu kembalikan ke `$remote_addr` dan reload lagi sebelum melanjutkan. Nilai header sebelumnya dapat berasal dari client; aplikasi tidak boleh menganggap semua IP dalam daftar telah diverifikasi.

## Lab 8 — Path-based Routing

Jalankan source code yang sama sebagai tiga instance yang mewakili layanan logis berbeda. Hentikan backend awal dengan `Ctrl+C`. Pastikan port `9000`, `9001`, dan `9002` tersedia.

Terminal 1:

```bash
cd systems-infrastructure/web-server/services/reverse-proxy-lab
SERVICE_NAME="Frontend Service" PORT=9000 node app.js
```

Terminal 2:

```bash
cd systems-infrastructure/web-server/services/reverse-proxy-lab
SERVICE_NAME="Product Service" PORT=9001 node app.js
```

Terminal 3:

```bash
cd systems-infrastructure/web-server/services/reverse-proxy-lab
SERVICE_NAME="User Service" PORT=9002 node app.js
```

Pada terminal pengelolaan, edit `/etc/nginx/sites-available/reverse-proxy-lab` dan ganti isi dengan:

```nginx
server {
    listen 127.0.0.1:8081;
    server_name proxy.lab.test;

    access_log /var/log/nginx/reverse-proxy.access.log;
    error_log /var/log/nginx/reverse-proxy.error.log;

    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;

    location / {
        proxy_pass http://127.0.0.1:9000;
    }

    location /api/products/ {
        proxy_pass http://127.0.0.1:9001;
    }

    location /api/users/ {
        proxy_pass http://127.0.0.1:9002;
    }
}
```

`proxy_set_header` pada level `server` diwarisi oleh location yang tidak mendefinisikan directive `proxy_set_header` sendiri.

```bash
sudo nginx -t && sudo systemctl reload nginx
curl http://proxy.lab.test:8081/
curl http://proxy.lab.test:8081/api/products/100
curl http://proxy.lab.test:8081/api/users/20
```

| Request path | Expected service | Expected local_port |
|---|---|---:|
| `/` | Frontend Service | 9000 |
| `/api/products/100` | Product Service | 9001 |
| `/api/users/20` | User Service | 9002 |

```text
Client → Nginx :8081
             ├── /              → Frontend :9000
             ├── /api/products/ → Product  :9001
             └── /api/users/    → User     :9002
```

Ini adalah routing berdasarkan path, bukan load balancing. Backend dipilih berdasarkan jenis layanan, bukan distribusi traffic antarinstance yang saling menggantikan.

## Lab 9 — Trailing Slash pada proxy_pass

Tambahkan dua location di dalam server block lab, tanpa menghapus location sebelumnya:

```nginx
location /preserve/ {
    proxy_pass http://127.0.0.1:9000;
}

location /strip/ {
    proxy_pass http://127.0.0.1:9000/;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx
curl http://proxy.lab.test:8081/preserve/products
curl http://proxy.lab.test:8081/strip/products
```

| Incoming path | Upstream path |
|---|---|
| `/preserve/products` | `/preserve/products` |
| `/strip/products` | `/products` |

Untuk prefix location sederhana ini:

```text
proxy_pass http://127.0.0.1:9000;
    → No URI specified: preserve request URI

proxy_pass http://127.0.0.1:9000/;
    → URI specified: replace matched location prefix with /
```

Yang menentukan perilaku tersebut adalah keberadaan URI pada `proxy_pass`, bukan semata-mata karakter slash. Rewrite, variable, dan jenis location lain memiliki aturan tambahan. Amati field `path` pada response Node.js.

## Lab 10 — 502 Bad Gateway

Hentikan hanya Product Service (`9001`) dengan `Ctrl+C` pada terminalnya. Biarkan Nginx dan instance lain berjalan.

```bash
curl -i http://proxy.lab.test:8081/api/products/100
```

Hasil yang diharapkan jika tidak ada listener lain pada port 9001:

```http
HTTP/1.1 502 Bad Gateway
```

```text
Client ──TCP success──> Nginx :8081
                            │
                            └── Connection refused → Product :9001 (stopped)
Client <── 502 Bad Gateway ── Nginx
```

```bash
sudo tail -n 10 /var/log/nginx/reverse-proxy.error.log
```

Contoh pesan:

```text
connect() failed (111: Connection refused) while connecting to upstream
```

Uji layanan lain:

```bash
curl -i http://proxy.lab.test:8081/api/users/20
```

User Service seharusnya tetap memberikan `200 OK`. Kegagalan satu backend tidak otomatis menghentikan seluruh proxy.

Jalankan kembali Product Service di terminalnya:

```bash
cd systems-infrastructure/web-server/services/reverse-proxy-lab
SERVICE_NAME="Product Service" PORT=9001 node app.js
```

Ulangi request Product Service untuk memastikan response kembali `200 OK`.

## Lab 11 — 504 Gateway Timeout

Buat backend yang sengaja menunda response selama 10 detik:

```bash
cd systems-infrastructure/web-server/services/reverse-proxy-lab
nano slow-app.js
```

```javascript
const http = require('node:http');

const server = http.createServer((req, res) => {
    console.log('Request received');

    setTimeout(() => {
        res.writeHead(200, {
            'Content-Type': 'application/json'
        });

        res.end(JSON.stringify({
            service: 'Slow Backend',
            message: 'Response after 10 seconds'
        }));
    }, 10000);
});

server.listen(9003, '127.0.0.1', () => {
    console.log('Slow Backend running on port 9003');
});
```

Pastikan port `9003` tersedia. Jalankan pada terminal baru:

```bash
node slow-app.js
```

Uji direct access:

```bash
curl -i http://127.0.0.1:9003/
```

Backend seharusnya memberikan response setelah sekitar 10 detik. Tambahkan location berikut di dalam server block Nginx yang sama:

```nginx
location /slow/ {
    proxy_pass http://127.0.0.1:9003/;
    proxy_connect_timeout 2s;
    proxy_read_timeout 3s;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -i http://proxy.lab.test:8081/slow/
```

Hasil yang diharapkan setelah sekitar tiga detik:

```http
HTTP/1.1 504 Gateway Timeout
```

```text
Time     Client              Nginx                   Slow Backend
0s       GET /slow/ ────────> Forward GET / ────────> Start timer
3s       <── 504 Timeout ──── Close upstream         Still processing
10s                                                  Response too late
```

`proxy_connect_timeout` mengatur waktu pembentukan koneksi upstream. `proxy_read_timeout` mengatur batas waktu di antara operasi pembacaan upstream, bukan batas total waktu response. Backend lab tidak mengirim data selama 10 detik sehingga timeout tiga detik terpicu sebelum response headers diterima.

```bash
sudo tail -n 10 /var/log/nginx/reverse-proxy.error.log
```

| Kondisi | Hasil umum pada lab |
|---|---|
| Tidak ada listener pada endpoint Nginx | Connection refused; tidak ada HTTP response |
| Resource tidak ditemukan pada layanan yang mengembalikan 404 | 404 Not Found |
| Nginx tidak dapat terhubung ke backend yang berhenti | 502 Bad Gateway |
| Upstream tidak memberikan response tepat waktu | 504 Gateway Timeout |

Status 502 dan 504 dapat memiliki penyebab lain pada production. Backend observasi `app.js` sendiri selalu mengembalikan 200 pada request normal.

## Lab 12 — Upstream Access Log

Tujuannya mengetahui upstream yang dipilih, status response, dan durasi pemrosesan request.

Periksa apakah `conf.d/*.conf` disertakan di dalam blok `http` pada konfigurasi Nginx. Pada konfigurasi Ubuntu standar, buat file berikut:

```bash
sudo nano /etc/nginx/conf.d/reverse-proxy-log.conf
```

```nginx
log_format upstream_log
    '$remote_addr '
    '"$request" '
    'status=$status '
    'upstream=$upstream_addr '
    'upstream_status=$upstream_status '
    'request_time=$request_time '
    'upstream_time=$upstream_response_time';
```

Jika `conf.d` tidak disertakan, tempatkan directive `log_format` di dalam blok `http` sebelum konfigurasi yang menggunakannya. Definisikan nama `upstream_log` hanya satu kali.

Pada file `/etc/nginx/sites-available/reverse-proxy-lab`, ubah directive access log menjadi:

```nginx
access_log /var/log/nginx/reverse-proxy.access.log upstream_log;
```

```bash
sudo nginx -t && sudo systemctl reload nginx
sudo tail -f /var/log/nginx/reverse-proxy.access.log
```

Di terminal lain:

```bash
curl http://proxy.lab.test:8081/
curl http://proxy.lab.test:8081/api/products/100
curl http://proxy.lab.test:8081/api/users/20
```

Contoh output, satu baris per request:

```text
127.0.0.1 "GET / HTTP/1.1" status=200 upstream=127.0.0.1:9000 upstream_status=200 request_time=0.002 upstream_time=0.001
127.0.0.1 "GET /api/products/100 HTTP/1.1" status=200 upstream=127.0.0.1:9001 upstream_status=200 request_time=0.003 upstream_time=0.002
127.0.0.1 "GET /api/users/20 HTTP/1.1" status=200 upstream=127.0.0.1:9002 upstream_status=200 request_time=0.002 upstream_time=0.001
```

| Variable | Fungsi |
|---|---|
| `$remote_addr` | IP client yang diketahui Nginx |
| `$request` | HTTP request line |
| `$status` | Status response kepada client |
| `$upstream_addr` | Alamat upstream yang digunakan |
| `$upstream_status` | Status upstream |
| `$request_time` | Durasi request sejak byte awal dibaca hingga pencatatan log |
| `$upstream_response_time` | Waktu menerima response upstream |

Waktu aktual berbeda-beda. Hentikan `tail -f` dengan `Ctrl+C`.

## 4. Konfigurasi akhir lab

Setelah Lab 12, isi lengkap `/etc/nginx/sites-available/reverse-proxy-lab` seharusnya seperti berikut. Pastikan `upstream_log` sudah didefinisikan seperti pada Lab 12 sebelum menggunakan konfigurasi ini.

```nginx
server {
    listen 127.0.0.1:8081;
    server_name proxy.lab.test;

    access_log /var/log/nginx/reverse-proxy.access.log upstream_log;
    error_log /var/log/nginx/reverse-proxy.error.log;

    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;

    location / {
        proxy_pass http://127.0.0.1:9000;
    }

    location /api/products/ {
        proxy_pass http://127.0.0.1:9001;
    }

    location /api/users/ {
        proxy_pass http://127.0.0.1:9002;
    }

    location /preserve/ {
        proxy_pass http://127.0.0.1:9000;
    }

    location /strip/ {
        proxy_pass http://127.0.0.1:9000/;
    }

    location /slow/ {
        proxy_pass http://127.0.0.1:9003/;
        proxy_connect_timeout 2s;
        proxy_read_timeout 3s;
    }
}
```

```text
systems-infrastructure/web-server/services/reverse-proxy-lab/
    ├── package.json
    ├── app.js
    └── slow-app.js

/etc/nginx/
    ├── nginx.conf
    ├── conf.d/
    │   └── reverse-proxy-log.conf
    ├── sites-available/
    │   └── reverse-proxy-lab
    └── sites-enabled/
        └── reverse-proxy-lab (symlink)

/var/log/nginx/
    ├── reverse-proxy.access.log
    └── reverse-proxy.error.log
```

```text
Client → proxy.lab.test:8081 → Nginx Reverse Proxy
                                 │
                                 ├── /               → Frontend :9000
                                 ├── /api/products/  → Product  :9001
                                 ├── /api/users/     → User     :9002
                                 ├── /preserve/      → Frontend :9000
                                 ├── /strip/         → Frontend :9000
                                 └── /slow/          → Slow     :9003

All backends: Node.js on 127.0.0.1
```

### Menghentikan lab

Hentikan masing-masing process Node.js dengan `Ctrl+C` pada terminalnya. Untuk menonaktifkan konfigurasi Reverse Proxy tanpa menghapus file aslinya:

```bash
sudo unlink /etc/nginx/sites-enabled/reverse-proxy-lab
sudo nginx -t && sudo systemctl reload nginx
```

Lakukan `unlink` hanya jika link lab tersebut masih tersedia. Jangan menghentikan Nginx secara keseluruhan apabila masih digunakan oleh lab atau website lain. Pemetaan `/etc/hosts` yang khusus ditambahkan untuk lab ini dapat dihapus jika tidak diperlukan lagi. File konfigurasi dan source code dapat disimpan untuk pembelajaran berikutnya.

## 5. Mental model end-to-end

```text
Client
    ↓
Hostname → Name Resolution → Destination IP + Port
    ↓
TCP Connection 1
    ↓
NGINX REVERSE PROXY
    ├── Match listen
    ├── Match server_name
    ├── Select location
    ├── Process URI and set forwarding headers
    └── Select upstream
                ↓
        TCP Connection 2
                ↓
        NODE.JS BACKEND
                ├── Receive HTTP Request
                ├── Execute Handler
                ├── Application Logic
                └── Generate Response
                ↓
              Nginx
                ├── Return Response
                └── Access Log
                ↓
              Client
```

```text
Web Server    → How should I serve this request?
Virtual Host  → Which website configuration should I use?
Reverse Proxy → Which upstream should receive this request?
Load Balancer → Which instance should handle this traffic?
```

## 6. Checklist praktik

- [ ] Lab 1 — Membuat Backend Application
- [ ] Lab 2 — Direct Backend Access
- [ ] Lab 3 — Reverse Proxy Configuration
- [ ] Lab 4 — Enable Configuration
- [ ] Lab 5 — Access Through Reverse Proxy
- [ ] Lab 6 — Observe Two TCP Connections
- [ ] Lab 7 — Forwarding Headers
- [ ] Lab 8 — Path-based Routing
- [ ] Lab 9 — Trailing Slash
- [ ] Lab 10 — 502 Bad Gateway
- [ ] Lab 11 — 504 Gateway Timeout
- [ ] Lab 12 — Upstream Access Log

## 7. Posisi roadmap

```text
[1] Web Server
       ↓
[2] Virtual Host
       ↓
[3] Reverse Proxy ← Current Topic
       ↓
[4] Load Balancer ← Next Topic
       ↓
[5] TLS Termination
       ↓
[6] CDN, WAF, and Caching
       ↓
[7] Service Discovery, Health Checks, and Failover
```

Setelah Reverse Proxy selesai, kita dapat menggunakan kembali `app.js` untuk menjalankan beberapa instance dari layanan yang sama dan mempelajari distribusi traffic pada Load Balancer.

## Referensi teknis

- [Node.js HTTP API](https://nodejs.org/api/http.html)
- [Nginx HTTP Proxy Module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [Nginx HTTP Upstream Module](https://nginx.org/en/docs/http/ngx_http_upstream_module.html)
- [Nginx HTTP Log Module](https://nginx.org/en/docs/http/ngx_http_log_module.html)

> Catatan: konfigurasi menggunakan Nginx native Ubuntu, HTTP, dan loopback. Source port, waktu, serta output yang ditampilkan adalah contoh. Pengujian pada laptop pengguna belum dilakukan.

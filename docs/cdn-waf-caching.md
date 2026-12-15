# CDN, WAF, dan Caching — Konsep, Mental Model, dan Lab Praktik

> Tahap 6 — Web Infrastructure & Server Architecture. Kelanjutan Web Server, Virtual Host, Reverse Proxy, Load Balancer, dan TLS Termination.
>
> Environment: Ubuntu/Linux, Nginx Open Source, JavaScript (Node.js, built-in `node:http`), curl, ModSecurity v3 (opsional). Seluruh eksperimen lokal menggunakan HTTP dan loopback; tidak membutuhkan domain publik atau layanan cloud.

## Daftar isi

1. Masalah dan pembagian tanggung jawab
2. Caching: fungsi, jenis, lifecycle, dan storage
3. Cache key, TTL, freshness, dan invalidation
4. HTTP cache policy dan revalidation
5. CDN: edge, origin, DNS, dan TLS
6. WAF: engine, connector, rules, dan logging
7. End-to-end request lifecycle
8. Lab praktik (12 eksperimen)
9. Konfigurasi akhir dan hubungan antarfile
10. Troubleshooting, termasuk log ModSecurity yang tidak muncul
11. Local vs production, cleanup, checklist, dan referensi

## 1. Masalah dan pembagian tanggung jawab

Pada lab TLS Termination, Nginx menerima HTTPS, mendekripsi HTTP request, memilih upstream pool, dan meneruskan request ke salah satu backend Node.js. Tanpa cache, setiap request yang diteruskan membutuhkan pemrosesan backend, walaupun resource yang diminta sama.

```text
Client --HTTPS--> Nginx --HTTP--> Node.js --optional--> Database
                     |
                     +-- TLS termination, routing, load balancing
```

| Masalah | Mekanisme | Tanggung jawab |
|---|---|---|
| Request berulang terhadap resource yang sama | Caching | Menggunakan ulang response yang masih memenuhi kebijakan |
| Client jauh dari origin | CDN | Menyediakan entry point dan layanan distribusi di edge |
| HTTP request melanggar security policy | WAF | Memeriksa request dan mengambil keputusan keamanan |

Ketiganya dapat dijalankan oleh satu produk, tetapi bukan konsep yang sama. Cache dapat digunakan tanpa CDN, CDN dapat meneruskan traffic tanpa cache, dan WAF dapat bekerja tanpa CDN maupun cache.

## 2. Caching: fungsi, jenis, lifecycle, dan storage

Secara literal, cache adalah tempat penyimpanan sementara untuk akses ulang. Secara teknis, caching adalah mekanisme menyimpan representasi data atau hasil pemrosesan agar tidak perlu mengambil atau menghitung ulang setiap kali dibutuhkan.

HTTP cache menyimpan response yang dapat digunakan kembali menurut kebijakan HTTP. Response mencakup status, headers, dan body; bukan hanya file HTML. Cache bukan database sumber kebenaran dan tidak menjamin data selalu terbaru.

```text
WITHOUT CACHE                     WITH CACHE (fresh response)
Client -> Proxy -> Origin         Client -> Proxy -> Origin  (MISS)
Client -> Proxy -> Origin         Client -> Proxy -> Cache   (HIT)
Client -> Proxy -> Origin         Client -> Proxy -> Cache   (HIT)
         3 origin requests                  1 origin request
```

### 2.1. Lapisan caching

| Lokasi | Jenis | Data yang disimpan | Pengguna |
|---|---|---|---|
| Browser | Private HTTP cache | HTTP response | Satu user agent |
| CDN edge | Shared HTTP cache | Response dari origin | Banyak client |
| Nginx | Reverse proxy cache | Response upstream | Banyak client |
| Node.js / Redis | Application cache | Hasil query atau komputasi | Application code |
| Database | Internal cache | Page, index, atau hasil yang didukung engine | Database engine |

Cache tidak selalu berada di RAM. Nginx proxy cache menyimpan response di disk dan metadata dalam shared memory. Redis dapat menjadi application cache, tetapi tidak otomatis memahami HTTP caching policy. OS page cache juga dapat mempercepat pembacaan disk, terpisah dari keputusan freshness HTTP.

### 2.2. Lifecycle HTTP cache

```text
Client request
    |
    v
Check method, route and cache policy
    |-- bypass/disabled -----------------> Origin (no reuse)
    v
Compute cache key -> Lookup
    |-- fresh HIT -----------------------> Return stored response
    |-- MISS or EXPIRED -----------------> Origin request
                                               |
                                               v
                                    Receive status, headers, body
                                               |
                                    Check response cacheability
                                       |                 |
                                     store             do not store
                                       |                 |
                                       +--------+--------+
                                                v
                                          Return response
```

Nginx melakukan lookup sebelum meminta response upstream. Jika cache HIT, tidak ada request baru ke origin untuk transaksi tersebut. Jika MISS, Nginx sebagai HTTP client meminta response upstream dan mengevaluasi apakah response boleh disimpan. Pada request berikutnya, cache dapat menyediakan response tanpa menjalankan business logic origin lagi.

### 2.3. Istilah penting

| Istilah | Arti teknis |
|---|---|
| Cache key | Identitas entri yang dicari |
| Cache HIT | Response cache dapat langsung digunakan |
| Cache MISS | Tidak ada entri yang cocok |
| Freshness lifetime / TTL | Durasi response dianggap fresh menurut kebijakan |
| Expired / stale | Response masih tersimpan tetapi freshness habis |
| Revalidation | Memeriksa apakah representasi lama masih berlaku |
| Eviction | Menghapus entri karena kapasitas atau kebijakan penyimpanan |
| Invalidation | Membuat representasi tidak lagi berlaku |
| Purge | Penghapusan/invalidation yang diperintahkan administrator atau API |
| Cache stampede | Banyak request mencoba mengisi entri yang sama secara bersamaan |

## 3. Cache key, TTL, dan invalidation

Cache key menjawab: apakah request ini bisa memakai response yang sama dengan request sebelumnya?

```nginx
proxy_cache_key "$scheme|$host|$server_port|$request_uri";
```

Contoh key: `http|127.0.0.1|8084|/public/products?page=1`.

| Variabel | Sumber |
|---|---|
| `$scheme` | HTTP atau HTTPS yang diterima Nginx |
| `$host` | Hostname yang ditentukan Nginx |
| `$server_port` | Port lokal penerima request |
| `$request_uri` | URI asli termasuk query string |

Query string berbeda menghasilkan key berbeda. Variasi bahasa, encoding, tenant, atau identitas pengguna juga dapat memengaruhi response. Header `Vary` memberi tahu cache header request yang menentukan variasi representasi. Default `proxy_cache_key` Nginx berbeda dari key eksplisit lab; jangan menganggap semua konfigurasi otomatis mengisolasi virtual host yang berbagi upstream.

**Security boundary:** jangan menyimpan response personal pada shared cache hanya karena URI-nya sama. Lab ini mengizinkan cache hanya untuk route publik, dan melewati cache untuk setiap request yang membawa cookie atau Authorization.

### 3.1. TTL tidak sama dengan penghapusan file

```text
0s     MISS -> store response (TTL 30s)
5s     HIT  -> response lama masih fresh
20s    HIT  -> response lama masih fresh
31s    EXPIRED -> fetch response baru
```

TTL mengatur freshness. `inactive` mengatur penghapusan entri yang tidak diakses dalam interval tertentu, meski freshness masih berlaku. `max_size` mengatur target kapasitas disk melalui cache manager; bukan hard limit setiap saat. Stale response dapat tetap ada di disk.

Jika konten origin berubah pada detik ke-10, cache masih dapat menyajikan konten lama sampai freshness habis. Untuk mengurangi waktu ketidakkonsistenan, gunakan TTL yang sesuai, revalidation, versioned asset URLs, atau purge melalui mekanisme yang disediakan produk. Purge API bawaan Nginx komersial tidak diasumsikan tersedia pada Nginx Open Source standar.

## 4. HTTP cache policy dan revalidation

Origin menentukan kebijakan melalui response headers. Cache membaca kebijakan dan menentukan apakah response dapat disimpan/digunakan kembali.

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: public, max-age=30
```

| Directive | Makna |
|---|---|
| `public` | Mengizinkan penyimpanan shared cache sesuai aturan HTTP |
| `private` | Shared cache tidak boleh menyimpan response |
| `max-age=30` | Freshness lifetime 30 detik |
| `s-maxage=300` | Freshness lifetime khusus shared cache |
| `no-cache` | Response boleh disimpan, tetapi perlu validasi sebelum digunakan kembali |
| `no-store` | Cache tidak boleh menyimpan response |
| `must-revalidate` | Stale response harus divalidasi sebelum dipakai lagi |
| `immutable` | Resource diperkirakan tidak berubah selama freshness lifetime |

Contoh: public catalog `public, max-age=30`; asset dengan nama versi `public, max-age=31536000, immutable`; profile `private, no-store`; login dan payment response `no-store`.

`Cache-Control` bukan implementasi penyimpanan. Aplikasi Node.js dapat mengirim header tersebut tanpa menyimpan response apa pun. Cache di browser, proxy, atau CDN yang menjalankan mekanisme penyimpanan.

### 4.1. Revalidation

```text
Origin -> Cache: 200 OK, ETag: "version-1", body
... freshness expires ...
Cache -> Origin: If-None-Match: "version-1"
Origin -> Cache: 304 Not Modified (if unchanged)
Cache -> Client: reuse stored body according to HTTP policy
```

`ETag` adalah validator representasi, bukan signature TLS. `Last-Modified` dan `If-Modified-Since` merupakan pasangan validator berbasis waktu. Jika konten berubah, origin dapat mengirim 200 beserta body baru. Nginx mendukung revalidation melalui `proxy_cache_revalidate on` bila origin menyediakan validator. Origin lab ini belum membuat ETag, sehingga percobaan expiration mengambil response baru, bukan membuktikan 304.

## 5. CDN (Content Delivery Network)

Secara literal: jaringan distribusi konten. Secara teknis: infrastruktur server yang tersebar pada sejumlah lokasi jaringan untuk melayani client melalui edge dan meneruskan request ke origin bila diperlukan. CDN dapat menangani konten statis maupun traffic dinamis; tidak semua request dapat di-cache.

```text
Client Indonesia -> Edge Jakarta   --+
Client Japan     -> Edge Tokyo     --+--> Origin Singapore (if needed)
Client Germany   -> Edge Frankfurt --+
```

Lokasi hanya ilustrasi, bukan klaim lokasi provider tertentu.

| Istilah | Fungsi |
|---|---|
| Origin | Sumber response asli, misalnya Nginx atau backend |
| Edge | Entry point yang melayani client |
| PoP (Point of Presence) | Lokasi infrastruktur jaringan provider |
| Edge cache | Cache yang berada pada edge |
| Origin shield | Lapisan cache/perantara tambahan sebelum origin |
| DNS steering | Pemilihan endpoint melalui DNS |
| Anycast | Alamat IP yang diumumkan dari beberapa lokasi jaringan |
| Cache purge | Operasi invalidation pada edge yang ditargetkan |

### 5.1. DNS dan routing

Sebelum CDN: hostname -> DNS -> IP origin. Setelah CDN: hostname -> DNS -> endpoint CDN -> origin jika perlu. Provider bisa menggunakan DNS steering, Anycast, atau kombinasi. Pada Anycast, routing memilih jalur yang tersedia berdasarkan kebijakan jaringan; bukan jaminan lokasi terdekat secara geografis. DNS menyelesaikan nama, bukan melakukan HTTP caching.

### 5.2. TLS di edge dan origin

```text
Client --HTTPS/TLS 1--> CDN edge --HTTPS/TLS 2--> Nginx origin --HTTP/TLS 3 optional--> Backend
                           |                         |
                        WAF/cache                LB/routing
```

Jika CDN melakukan TLS termination, CDN menjadi TLS server bagi client dan TLS client bagi origin. Dua hubungan TLS membutuhkan autentikasi masing-masing. Sertifikat edge harus cocok dengan hostname publik yang diminta client. Sertifikat origin harus cocok dengan identitas yang diperiksa CDN; CA dan private key tidak otomatis sama dengan milik edge. Pada cache HIT, origin tidak perlu menerima request baru. HTTPS ke origin dengan verifikasi identitas merupakan praktik yang penting; private network saja tidak menjamin keamanan.

## 6. WAF (Web Application Firewall)

WAF adalah mekanisme kontrol keamanan pada aplikasi web yang memeriksa HTTP traffic dan mengevaluasi policy. Untuk HTTPS, isi HTTP harus tersedia setelah dekripsi TLS pada komponen yang dapat diperiksa WAF.

```text
Network firewall -> TLS endpoint -> HTTP parsing -> WAF -> Cache / Proxy -> App
                                                        |                  |
                                                    reject 403        authorization
```

| Komponen | Pertanyaan yang dijawab |
|---|---|
| Network firewall | Apakah koneksi jaringan ini boleh diterima? |
| WAF | Apakah HTTP request ini sesuai security policy? |
| Rate limiter | Apakah client melebihi batas traffic? |
| Application authentication | Siapa pengguna ini? |
| Application authorization | Apakah pengguna ini boleh melakukan tindakan ini? |

WAF dapat memeriksa method, URI, query, headers, dan body jika inspeksi tersebut diaktifkan. WAF tidak menggantikan input validation, parameterized queries, authentication, authorization, atau patching aplikasi.

### 6.1. ModSecurity engine vs connector vs rules

```text
Nginx HTTP module
      |
      v
ModSecurity Nginx connector (dynamic module)
      |
      v
libModSecurity engine
      |-- Rules/config -> inspect -> match -> action
      +-- Audit logging / diagnostic logging
```

- Connector meneruskan informasi HTTP transaction dari Nginx ke engine dan menjalankan intervensi yang diperintahkan engine.
- Engine menyediakan mekanisme evaluasi rules. Engine tanpa rules yang relevan tidak otomatis memblokir semua serangan.
- Rules mendefinisikan target inspeksi, kondisi, tindakan, dan pencatatan. OWASP CRS adalah kumpulan rules yang berbeda dari engine dan connector.
- `Off` menonaktifkan pemeriksaan engine. `DetectionOnly` mendeteksi dan mencatat tanpa disruptive action. `On` mengizinkan tindakan pemblokiran yang dikonfigurasi.

False positive berarti traffic normal dianggap melanggar rule; false negative berarti traffic berbahaya tidak terdeteksi. Production membutuhkan tuning dan observability.

### 6.2. Bagaimana satu rule bekerja?

```apache
SecRule REQUEST_HEADERS:X-Lab-Block "@streq yes" \
    "id:10001,phase:1,t:none,deny,status:403,log,auditlog,msg:'Engineering Labs test rule'"
```

| Bagian | Fungsi |
|---|---|
| `SecRule` | Mendefinisikan rule |
| `REQUEST_HEADERS:X-Lab-Block` | Mengambil nilai header tertentu dari request |
| `@streq yes` | Membandingkan nilai dengan string `yes` secara tepat |
| `id:10001` | ID unik rule dalam ruleset yang aktif |
| `phase:1` | Mengevaluasi saat request headers tersedia |
| `t:none` | Tidak menerapkan transformasi pada nilai uji |
| `deny,status:403` | Meminta penolakan HTTP 403 dalam blocking mode |
| `log,auditlog` | Meminta pencatatan rule match |
| `msg` | Pesan untuk membantu diagnosis |

Client mengirim header uji. Nginx membaca request; connector memasukkan header ke transaction engine; engine mengevaluasi kondisi. Jika cocok, engine mencatat match dan, dalam mode `On`, meminta Nginx menolak request. Header ini sengaja tidak berbahaya dan hanya digunakan untuk eksperimen di loopback. Rule ini bukan ruleset keamanan production.

### 6.3. Logging tidak sama dengan blocking

| Log | Pembuat | Fungsi |
|---|---|---|
| Nginx access log | Nginx | Request yang selesai, status, cache status, upstream |
| Nginx error log | Nginx/connector | Error, warning, dan pesan diagnostik sesuai level |
| ModSecurity audit log | WAF engine | Informasi transaksi yang dipilih audit policy |
| ModSecurity debug log | WAF engine | Detail internal untuk diagnosis sementara |
| Node.js stdout | Origin app | Request yang benar-benar mencapai origin |

HTTP 200 tidak membuktikan rule tidak match dalam DetectionOnly. HTTP 403 juga tidak otomatis membuktikan ModSecurity yang menolak (bisa access policy lain). Korelasikan request, status, dan rule ID di log.

## 7. End-to-end request lifecycle

```text
Client -> DNS -> CDN endpoint -> TCP -> TLS handshake
                                     |
                                     v
                                 HTTP request
                                     |
                          Edge security inspection
                             | block -> reject
                             v allow
                             Cache lookup
                             | HIT -> return response
                             v MISS/BYPASS
                       Origin connection (HTTP or HTTPS)
                             |
                     Origin reverse proxy / load balancer
                             |
                      Node.js business logic
                             |
                     Response -> Edge -> evaluate cache policy
                             |
                            Client
```

Urutan di atas adalah model arsitektur, bukan jaminan urutan semua provider. Pada lab, rule ModSecurity phase 1 harus dapat memeriksa header sebelum proxy/cache handler melayani response. Lab 11 membuktikan perilaku aktual dengan cache HIT yang sudah disiapkan.

## 8. Lab praktik (12 eksperimen)

### Arsitektur, prerequisites, dan path

```text
                       curl
                         |
           +-------------+--------------+
           v                            v
127.0.0.1:8084 Edge A          127.0.0.1:8085 Edge B
  WAF (phase 1, Lab 10)            no WAF in this lab
  edge_a_cache                     edge_b_cache
  /var/cache/nginx/edge-a          /var/cache/nginx/edge-b
           | HTTP                       | HTTP
           +-------------+--------------+
                         v
              127.0.0.1:9200 Node.js
                     Origin
```

Dua edge logis memakai satu instance Nginx, bukan dua PoP fisik. Port baru menghindari konflik dengan Virtual Host (8080), Reverse Proxy (8081), Load Balancer (8082), dan TLS (8083/8443). Periksa port aktual terlebih dahulu. Gunakan direktori project `cdn-waf-caching` yang sedang kamu gunakan, atau buat `~/cdn-cache-waf-lab` jika belum ada; tidak perlu membuat dua folder.

```bash
node --version
nginx -v
curl --version
sudo ss -ltnp '( sport = :8084 or sport = :8085 or sport = :9200 )'
```

`jq` opsional untuk menyaring JSON (`sudo apt install jq` jika diperlukan). Asumsi Nginx dari Ubuntu dengan `conf.d/*.conf` dan `sites-enabled/*` di dalam `http {}` serta worker user `www-data`. Periksa dengan `sudo nginx -T` sebelum mengubah file. Jangan menghentikan service lain jika ada konflik.

> Semua output di langkah lab merupakan expected behavior, bukan hasil dari laptop pengguna. Setelah setiap edit Nginx: `sudo nginx -t && sudo systemctl reload nginx` (atau start jika belum berjalan).

### Lab 1 — Membuat origin server

Buka terminal di folder project. Untuk folder baru saja:

```bash
mkdir -p ~/cdn-cache-waf-lab
cd ~/cdn-cache-waf-lab
nano app.js
```

File `app.js`:

```javascript
const http = require('node:http');

const HOST = '127.0.0.1';
const PORT = 9200;
let requestCount = 0;

const server = http.createServer((req, res) => {
    const currentRequest = ++requestCount;
    const url = new URL(req.url, 'http://localhost');
    const isPublic = url.pathname === '/public/products';
    const hasCredentials = Boolean(
        req.headers.authorization || req.headers.cookie
    );
    const cacheable = isPublic && !hasCredentials &&
        (req.method === 'GET' || req.method === 'HEAD');

    const data = {
        service: 'Origin Server',
        pid: process.pid,
        request_id: currentRequest,
        path: req.url,
        generated_at: new Date().toISOString(),
        cacheable
    };

    if (isPublic) {
        data.products = [
            { id: 1, name: 'Keyboard' },
            { id: 2, name: 'Monitor' }
        ];
    } else if (url.pathname === '/private/profile') {
        data.profile = {
            name: 'Demo User',
            type: 'Private Data Example'
        };
    }

    console.log(`[Origin] Request ${currentRequest}: ${req.method} ${req.url}`);
    const status = (isPublic || url.pathname === '/private/profile') ? 200 : 404;
    res.writeHead(status, {
        'Content-Type': 'application/json',
        'Cache-Control': cacheable ? 'public, max-age=30' : 'private, no-store'
    });
    res.end(JSON.stringify(data, null, 2));
});

server.listen(PORT, HOST, () => {
    console.log(`Origin running at http://${HOST}:${PORT}`);
});
```

`node:http` membuat HTTP server, `req.url` adalah request target yang diterima, `new URL()` memisahkan pathname dan query, `req.headers` memberikan header request, `requestCount` menghitung request per process, dan `generated_at` adalah waktu response dibuat. Counter akan reset saat process restart. Header `Cache-Control` menentukan policy, bukan penyimpanan. Route private hanya data dummy, bukan implementasi autentikasi. Pembatasan GET/HEAD dibuat eksplisit untuk mencegah method lain diberi kebijakan public cache.

```bash
node app.js
```

Expected: `Origin running at http://127.0.0.1:9200`. Biarkan process aktif.

### Lab 2 — Direct origin access

```bash
curl -i http://127.0.0.1:9200/public/products
for i in $(seq 1 3); do
    curl -sS http://127.0.0.1:9200/public/products | jq '{request_id,generated_at}'
done
```

Expected: `200 OK`, `Cache-Control: public, max-age=30`, counter bertambah pada setiap request. Periksa stdout origin. Belum ada cache di jalur ini.

### Lab 3 — Membuat cache storage Nginx

```bash
sudo install -d -o www-data -g www-data -m 750 \
  /var/cache/nginx/edge-a /var/cache/nginx/edge-b
sudo nano /etc/nginx/conf.d/cdn-cache-lab.conf
```

Isi file (konteks `http`, bukan `server`):

```nginx
proxy_cache_path /var/cache/nginx/edge-a
    levels=1:2
    keys_zone=edge_a_cache:10m
    max_size=100m
    inactive=10m
    use_temp_path=off;

proxy_cache_path /var/cache/nginx/edge-b
    levels=1:2
    keys_zone=edge_b_cache:10m
    max_size=100m
    inactive=10m
    use_temp_path=off;

map "$http_authorization|$http_cookie" $lab_skip_cache {
    "|"     0;
    default 1;
}
```

`install -d` membuat direktori, `-o/-g` menetapkan pemilik/group, `-m` menentukan permission. Jika worker user bukan `www-data`, sesuaikan pemilik. Cache manager dan worker perlu akses yang sesuai. Jangan membuka akses dengan `chmod 777`.

| Directive | Fungsi / dampak |
|---|---|
| `proxy_cache_path` | Mendaftarkan disk cache beserta zone; tanpa zone yang sesuai konfigurasi location gagal |
| `levels=1:2` | Membagi file berdasarkan potongan hash ke subdirektori |
| `keys_zone=...:10m` | Shared memory metadata, bukan kapasitas seluruh body |
| `max_size=100m` | Target kapasitas disk yang dikelola cache manager |
| `inactive=10m` | Eviction ketika tidak diakses selama interval tersebut |
| `use_temp_path=off` | File sementara menggunakan direktori cache |
| `map` | Membentuk variabel policy: 0 jika kedua header kosong, 1 bila salah satu ada |

Nginx worker menyimpan response ke filesystem. Metadata digunakan untuk lookup; cache loader dapat memuat metadata dari file yang sudah ada setelah startup. Nama file diturunkan dari hash cache key, bukan path URL biasa. Reload tidak otomatis mengosongkan disk cache.

### Lab 4 — Konfigurasi Edge A dan Edge B

File `/etc/nginx/sites-available/cdn-cache-lab`:

```bash
sudo nano /etc/nginx/sites-available/cdn-cache-lab
```

```nginx
server {
    listen 127.0.0.1:8084;
    server_name edge-a.lab.test 127.0.0.1;

    access_log /var/log/nginx/edge-a.access.log;
    error_log /var/log/nginx/edge-a.error.log;

    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;

    add_header X-Edge edge-a always;
    add_header X-Cache-Status $upstream_cache_status always;

    location = /public/products {
        proxy_pass http://127.0.0.1:9200;
        proxy_cache edge_a_cache;
        proxy_cache_key "$scheme|$host|$server_port|$request_uri";
        proxy_cache_valid 200 30s;
        proxy_cache_bypass $lab_skip_cache;
        proxy_no_cache $lab_skip_cache;
        proxy_cache_lock on;
    }

    location / {
        proxy_cache off;
        proxy_pass http://127.0.0.1:9200;
    }
}

server {
    listen 127.0.0.1:8085;
    server_name edge-b.lab.test 127.0.0.1;

    access_log /var/log/nginx/edge-b.access.log;
    error_log /var/log/nginx/edge-b.error.log;

    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;

    add_header X-Edge edge-b always;
    add_header X-Cache-Status $upstream_cache_status always;

    location = /public/products {
        proxy_pass http://127.0.0.1:9200;
        proxy_cache edge_b_cache;
        proxy_cache_key "$scheme|$host|$server_port|$request_uri";
        proxy_cache_valid 200 30s;
        proxy_cache_bypass $lab_skip_cache;
        proxy_no_cache $lab_skip_cache;
        proxy_cache_lock on;
    }

    location / {
        proxy_cache off;
        proxy_pass http://127.0.0.1:9200;
    }
}
```

| Directive | Fungsi dan alasan |
|---|---|
| `listen` | Endpoint lokal penerima TCP; dua edge dibedakan dengan port |
| `server_name` | Pemilihan virtual host |
| `proxy_pass` | Endpoint origin yang menerima request jika cache tidak dapat melayani |
| `location = /public/products` | Exact match terhadap normalized URI path; query string bukan bagian matching location |
| `proxy_cache` | Mengaktifkan cache dan memilih zone yang didefinisikan di Lab 3 |
| `proxy_cache_valid 200 30s` | Fallback freshness untuk status 200; header upstream dapat menentukan freshness dengan prioritas lebih tinggi |
| `proxy_cache_bypass` | Tidak menggunakan response yang tersimpan bila kondisi bernilai nonzero |
| `proxy_no_cache` | Tidak menyimpan response upstream bila kondisi bernilai nonzero |
| `proxy_cache_lock on` | Membatasi pengisian cache key yang sama secara bersamaan; bukan jaminan hanya satu request upstream jika timeout lock terjadi |
| `proxy_cache off` | Menonaktifkan cache untuk location lain |
| `add_header ... always` | Menambahkan diagnostic header bahkan pada status non-2xx bila nilai tidak kosong |
| `$upstream_cache_status` | Status cache aktual; kosong jika pemrosesan cache tidak terjadi |
| `proxy_set_header` | Membentuk metadata request ke origin; XFF ditimpa karena lab satu proxy |

Default cache Nginx tidak diaktifkan sampai `proxy_cache` menunjuk zone. Default method cache adalah GET dan HEAD; HEAD dapat dikonversi ke GET pada upstream untuk penggunaan cache. Konfigurasi lab tidak mengabaikan `Cache-Control`, `Set-Cookie`, atau `Vary` dari origin. Jangan menambahkan `proxy_ignore_headers` untuk memaksa data private masuk cache.

Mengaktifkan file:

```bash
# Create only if the link does not already exist.
sudo ln -s /etc/nginx/sites-available/cdn-cache-lab \
  /etc/nginx/sites-enabled/cdn-cache-lab
sudo nginx -t && sudo systemctl reload nginx
sudo ss -ltnp '( sport = :8084 or sport = :8085 or sport = :9200 )'
```

Jika Nginx belum aktif, gunakan `sudo systemctl start nginx` setelah validasi. Periksa link dengan `ls -l /etc/nginx/sites-enabled/cdn-cache-lab`. Jangan menimpa link yang menunjuk ke konfigurasi lain.

### Lab 5 — Cache MISS dan HIT

Gunakan satu URL baru agar tidak bergantung pada cache dari eksperimen lama:

```bash
RUN=$(date +%s%N)
URL="http://127.0.0.1:8084/public/products?run=$RUN"
curl -i "$URL"
curl -i "$URL"
```

Expected pertama: `200 OK`, `X-Edge: edge-a`, `X-Cache-Status: MISS`. Expected kedua sebelum 30 detik: `HIT`. Body termasuk `request_id` dan `generated_at` tetap sama. stdout Node.js mencatat satu request, bukan dua.

```bash
RUN=$(date +%s%N)
for i in $(seq 1 10); do
    curl -sSD - -o /dev/null \
      "http://127.0.0.1:8084/public/products?run=$RUN" \
      | grep -i '^X-Cache-Status:'
done
```

Expected ideal: 1 MISS, 9 HIT, 10 client requests, 1 origin request. Cache hit ratio = HIT / total request yang diukur × 100% = 90%. Definisikan denominator secara konsisten ketika mengukur production; request bypass dan disabled dapat dipisahkan dari request cache-eligible.

### Lab 6 — Cache expiration dan disk storage

```bash
RUN=$(date +%s%N)
URL="http://127.0.0.1:8084/public/products?run=$RUN"
curl -i "$URL"
curl -i "$URL"
sleep 31
curl -i "$URL"
```

Expected: MISS -> HIT -> EXPIRED jika entri lama masih ada; bisa MISS jika entri sudah terhapus. Request terakhir mengambil response baru dari origin. Bandingkan counter dan timestamp.

```bash
sudo du -sh /var/cache/nginx/edge-a
sudo find /var/cache/nginx/edge-a -type f
```

`du` menunjukkan disk usage, `find -type f` menampilkan file. Jangan edit file cache secara manual; formatnya internal Nginx. TTL 30 detik berbeda dari eviction `inactive=10m`.

### Lab 7 — Cache key dan private response

**A. Query berbeda:**

```bash
RUN=$(date +%s%N)
curl -i "http://127.0.0.1:8084/public/products?page=1&run=$RUN"
curl -i "http://127.0.0.1:8084/public/products?page=2&run=$RUN"
```

Expected: dua MISS independen walau path sama.

**B. Private route:**

```bash
curl -i http://127.0.0.1:8084/private/profile
curl -i http://127.0.0.1:8084/private/profile
```

Expected: `Cache-Control: private, no-store`, request ID berbeda. Karena location tidak menggunakan cache, `X-Cache-Status` dapat tidak muncul.

**C. Authorization dan cookie:**

```bash
RUN=$(date +%s%N)
URL="http://127.0.0.1:8084/public/products?run=$RUN"
curl -i "$URL" # MISS: populate anonymous cache
curl -i "$URL" -H 'Authorization: Bearer demo-token'
curl -i "$URL" -H 'Cookie: session=demo-session'
curl -i "$URL" # HIT: anonymous cache still exists
```

Expected credential requests: `BYPASS`, `private, no-store`. Mereka tidak membaca dan tidak mengisi anonymous cache. Request terakhir tetap HIT selama fresh. Hanya gunakan token dummy di lab; jangan memasukkan credential asli ke command atau log.

### Lab 8 — Simulasi dua CDN edge

```bash
RUN=$(date +%s%N)
A="http://127.0.0.1:8084/public/products?run=$RUN"
B="http://127.0.0.1:8085/public/products?run=$RUN"
curl -i "$A"
curl -i "$B"
curl -i "$A"
curl -i "$B"
```

| Request | Edge | Expected cache status | Origin request |
|---|---|---|---|
| 1 | A | MISS | Yes |
| 2 | B | MISS | Yes |
| 3 | A | HIT | No |
| 4 | B | HIT | No |

Cache zone, disk path, dan key port berbeda. Kedua edge dapat memiliki timestamp response berbeda. Ini simulasi independensi cache, bukan simulasi Anycast, geographical routing, atau latency global.

### Lab 9 — Cache saat origin down dan stale response

Pastikan origin hidup dan gunakan URL baru:

```bash
RUN=$(date +%s%N)
URL="http://127.0.0.1:8084/public/products?run=$RUN"
curl -i "$URL"
```

Stop Node.js dengan Ctrl+C pada terminal origin. Sebelum TTL habis:

```bash
curl -i "$URL"
```

Expected: 200 HIT. Setelah TTL:

```bash
sleep 31
curl -i "$URL"
```

Expected: 502 Bad Gateway jika tidak ada listener dan stale policy belum diaktifkan. Error log biasanya memuat `connect() failed (111: Connection refused) while connecting to upstream`. Ini TCP failure dari Nginx ke origin, bukan WAF failure.

**Optional — serve stale when origin fails.** Tambahkan hanya pada `location = /public/products` di server block Edge A, file `/etc/nginx/sites-available/cdn-cache-lab`:

```nginx
proxy_cache_use_stale error timeout http_502 http_503 http_504;
```

Validasi dan reload. Untuk hasil deterministik, hidupkan origin, isi key baru, hentikan origin, tunggu 31 detik, kirim request lagi. Jika expired entry masih tersedia, expected 200 dengan `X-Cache-Status: STALE`. Cache tidak bisa menyajikan stale content yang tidak pernah disimpan atau sudah dihapus. Kebijakan ini mengorbankan freshness demi availability; jangan terapkan pada data yang harus selalu akurat. Hapus directive tambahan setelah eksperimen bila ingin kembali ke baseline.

**Penting:** jalankan kembali `node app.js` dan verifikasi direct request sebelum Lab 10. Log dari origin-down experiment tetap tersimpan walaupun origin sudah hidup.

### Lab 10 — ModSecurity WAF dan audit log

#### 10.1. Instalasi connector

Ubuntu 24.04 menyediakan package `libnginx-mod-http-modsecurity` dari repository Ubuntu. Kompatibilitas bergantung pada paket/build Nginx.

```bash
apt-cache policy libnginx-mod-http-modsecurity
apt-get -s install --no-install-recommends libnginx-mod-http-modsecurity
```

`-s` mensimulasikan perubahan paket. Periksa apakah instalasi akan mengganti Nginx atau menghapus package lain. Jika cocok:

```bash
sudo apt install --no-install-recommends libnginx-mod-http-modsecurity
ls -l /etc/nginx/modules-enabled/
sudo nginx -T 2>&1 | grep -in modsecurity
```

Jika package tidak kompatibel, jangan memaksakan instalasi. Lab 1–9 tetap bisa digunakan. `load_module` biasanya disediakan package melalui file di `modules-enabled`; jangan menduplikasi directive jika sudah ada. Module harus dimuat pada main context sebelum konfigurasi HTTP yang menggunakan directive ModSecurity.

#### 10.2. Buat file rules dan audit log

Versi ini melengkapi konfigurasi awal dari materi dengan audit logging eksplisit, sehingga pengamatan tidak hanya bergantung pada Nginx error log.

```bash
sudo install -d -m 755 /etc/nginx/modsec
sudo install -d -o www-data -g www-data -m 750 /var/log/modsecurity
# Create the file without truncating any existing log.
sudo touch /var/log/modsecurity/cdn-lab.audit.log
sudo chown www-data:www-data /var/log/modsecurity/cdn-lab.audit.log
sudo chmod 640 /var/log/modsecurity/cdn-lab.audit.log
sudo nano /etc/nginx/modsec/cdn-lab.conf
```

Sesuaikan worker user jika berbeda. File konfigurasi rules sebaiknya dimiliki administrator dan tidak dapat ditulis oleh worker. Audit log dapat berisi informasi sensitif, sehingga akses perlu dibatasi.

Isi lengkap file `/etc/nginx/modsec/cdn-lab.conf` untuk tahap DetectionOnly:

```apache
SecRuleEngine DetectionOnly

SecAuditEngine RelevantOnly
SecAuditLogType Serial
SecAuditLog /var/log/modsecurity/cdn-lab.audit.log
SecAuditLogParts AHZ

SecRule REQUEST_HEADERS:X-Lab-Block "@streq yes" \
    "id:10001,phase:1,t:none,deny,status:403,log,auditlog,msg:'Engineering Labs test rule'"
```

| Directive | Fungsi | Jika tidak diatur / diubah |
|---|---|---|
| `SecRuleEngine DetectionOnly` | Evaluasi tanpa disruptive action | `On` mengizinkan blokir, `Off` menonaktifkan evaluasi |
| `SecAuditEngine RelevantOnly` | Memilih transaksi relevan untuk audit | `On` mencatat semua transaksi (untuk diagnosis singkat); `Off` menonaktifkan audit |
| `SecAuditLogType Serial` | Menulis transaksi ke satu file | Concurrent menggunakan mekanisme file terpisah dan konfigurasi lain |
| `SecAuditLog` | Menentukan lokasi log | Path atau permission yang salah dapat menghambat pencatatan |
| `SecAuditLogParts AHZ` | Memilih bagian informasi audit | A: awal transaksi; H: informasi tambahan/pesan rule; Z: akhir transaksi |
| `auditlog` | Menandai match untuk audit | Audit policy tetap berperan; format/hasil aktual bergantung versi engine |

AHZ dipilih agar tidak meminta pencatatan seluruh request/response headers atau body. Meski demikian pesan rule dan metadata masih bisa berisi data sensitif; tidak menjamin log bebas rahasia.

#### 10.3. Aktifkan WAF hanya pada Edge A

**File yang harus diedit: `/etc/nginx/sites-available/cdn-cache-lab`.** Bukan `conf.d/cdn-cache-lab.conf` dan bukan file rules.

```bash
sudo nano /etc/nginx/sites-available/cdn-cache-lab
```

Di dalam server block port 8084, sejajar dengan `listen` dan `server_name`, tambahkan:

```nginx
modsecurity on;
modsecurity_rules_file /etc/nginx/modsec/cdn-lab.conf;
```

Posisi (potongan, jangan mengganti konfigurasi lain dengan potongan ini):

```nginx
server {
    listen 127.0.0.1:8084;
    server_name edge-a.lab.test 127.0.0.1;

    modsecurity on;
    modsecurity_rules_file /etc/nginx/modsec/cdn-lab.conf;

    access_log /var/log/nginx/edge-a.access.log;
    error_log /var/log/nginx/edge-a.error.log info;

    # Keep all existing proxy and cache directives here.
}
```

`modsecurity on` mengaktifkan connector untuk context server, sedangkan `modsecurity_rules_file` menunjukkan file yang dibaca engine. Rules file menentukan mode dan tindakan. Jangan menambahkan keduanya pada Edge B. Dalam lab standar tanpa WAF global, Edge B tetap tidak memeriksa custom rule. Jika ada WAF global, periksa inheritance sebelum menyimpulkan.

```bash
sudo nginx -t && sudo systemctl reload nginx
```

`nginx -t` memeriksa konfigurasi file, bukan bukti worker aktif sudah menerima reload. Periksa `systemctl status nginx` dan `journalctl -u nginx` jika reload gagal.

#### 10.4. DetectionOnly experiment

Terminal 1 — perhatikan transaksi baru:

```bash
sudo tail -n 0 -F /var/log/modsecurity/cdn-lab.audit.log \
  /var/log/nginx/edge-a.error.log /var/log/nginx/edge-a.access.log
```

Terminal 2:

```bash
curl -i http://127.0.0.1:9200/public/products
RUN=$(date +%s%N)
URL="http://127.0.0.1:8084/public/products?run=$RUN"
curl -i "$URL"
curl -i "$URL" -H 'X-Lab-Block: yes'
```

Expected: kedua request Edge A 200, rule match pada request kedua dicatat (audit log dan/atau diagnostic log, tergantung engine/connector). Periksa ID `10001` atau pesan `Engineering Labs test rule`. Tidak adanya warning pada error log saja bukan bukti engine tidak bekerja.

Jika tidak muncul, ikuti troubleshooting di Bab 10, lalu lanjutkan blocking experiment.

#### 10.5. Blocking mode experiment

Edit `/etc/nginx/modsec/cdn-lab.conf`. Ubah **hanya**:

```apache
SecRuleEngine On
```

Simpan aturan dan audit directive lain. Validasi dan reload.

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -i http://127.0.0.1:8084/public/products
curl -i http://127.0.0.1:8084/public/products -H 'X-Lab-Block: yes'
curl -i http://127.0.0.1:8085/public/products -H 'X-Lab-Block: yes'
```

Expected: 200, 403, 200. Edge B sebagai kontrol negatif tidak memiliki custom rule. Bandingkan log dan status. Origin tidak perlu menerima request yang diblokir pada phase 1.

### Lab 11 — WAF dan cache bersama

Pastikan WAF Edge A berada pada `SecRuleEngine On`, origin aktif, dan cache policy baseline masih ada.

```bash
RUN=$(date +%s%N)
URL="http://127.0.0.1:8084/public/products?run=$RUN"
curl -i "$URL"                          # MISS
curl -i "$URL"                          # HIT
curl -i "$URL" -H 'X-Lab-Block: yes'     # 403
curl -i "$URL"                          # HIT
```

| Request | WAF | Cache | Status | Origin called? |
|---|---|---|---|---|
| 1 | allow | MISS | 200 | Yes |
| 2 | allow | HIT | 200 | No |
| 3 | block | not reached | 403 | No |
| 4 | allow | HIT | 200 | No |

Jika request ketiga tidak diblokir, jangan langsung menyimpulkan cache dapat melewati WAF; periksa apakah module, engine mode, dan phase-1 rule aktif. Jika request ketiga 403, periksa rule ID di audit log untuk memastikan penyebab.

### Lab 12 — Access log dengan cache dan upstream status

Tambahkan pada akhir `/etc/nginx/conf.d/cdn-cache-lab.conf` (di dalam konteks `http`):

```nginx
log_format cdn_lab_log
    '$remote_addr '
    'edge=$server_port '
    '"$request" '
    'status=$status '
    'cache=$upstream_cache_status '
    'upstream=$upstream_addr '
    'upstream_status=$upstream_status '
    'request_time=$request_time '
    'upstream_time=$upstream_response_time';
```

Jangan menduplikasi nama `cdn_lab_log`. Edit `/etc/nginx/sites-available/cdn-cache-lab`, ubah access log masing-masing server:

```nginx
# Edge A (8084)
access_log /var/log/nginx/edge-a.access.log cdn_lab_log;
```

```nginx
# Edge B (8085)
access_log /var/log/nginx/edge-b.access.log cdn_lab_log;
```

```bash
sudo nginx -t && sudo systemctl reload nginx
sudo tail -n 0 -F /var/log/nginx/edge-a.access.log /var/log/nginx/edge-b.access.log
```

Kirim request dari terminal lain seperti Lab 11. Contoh log disederhanakan (actual output satu baris per request):

```text
status=200 cache=MISS upstream=127.0.0.1:9200
status=200 cache=HIT upstream=-
status=200 cache=BYPASS upstream=127.0.0.1:9200
status=403 cache=- upstream=-
```

| Variable | Makna |
|---|---|
| `$remote_addr` | IP TCP peer yang diketahui Nginx (dapat dipengaruhi real-IP configuration) |
| `$server_port` | Port lokal edge |
| `$request` | Request line |
| `$status` | Status akhir menuju client |
| `$upstream_cache_status` | Hasil cache processing |
| `$upstream_addr` | Upstream yang dicoba |
| `$upstream_status` | Status percobaan upstream |
| `$request_time` | Durasi request di Nginx |
| `$upstream_response_time` | Durasi response upstream |

Status cache yang dapat dijumpai: MISS, HIT, EXPIRED, BYPASS, STALE, UPDATING (menyajikan stale saat update), REVALIDATED (validasi berhasil). Status UPDATING/REVALIDATED tidak otomatis muncul dengan konfigurasi baseline. Tanda `-` pada log berarti nilai tidak tersedia; header yang nilainya kosong dapat dihilangkan.

## 9. Konfigurasi akhir dan hubungan antarfile

Setelah selesai, berikut konfigurasi akhir lengkap. Jika WAF belum terinstal, jangan gunakan dua directive ModSecurity di Edge A; bagian cache tetap dapat dijalankan. Jika file sudah ada, gabungkan perubahan dan hindari definisi zone atau log format duplikat. Baseline akhir tidak mengaktifkan stale policy opsional.

### 9.1. `/etc/nginx/conf.d/cdn-cache-lab.conf`

```nginx
proxy_cache_path /var/cache/nginx/edge-a
    levels=1:2 keys_zone=edge_a_cache:10m
    max_size=100m inactive=10m use_temp_path=off;

proxy_cache_path /var/cache/nginx/edge-b
    levels=1:2 keys_zone=edge_b_cache:10m
    max_size=100m inactive=10m use_temp_path=off;

map "$http_authorization|$http_cookie" $lab_skip_cache {
    "|"     0;
    default 1;
}

log_format cdn_lab_log
    '$remote_addr '
    'edge=$server_port '
    '"$request" '
    'status=$status '
    'cache=$upstream_cache_status '
    'upstream=$upstream_addr '
    'upstream_status=$upstream_status '
    'request_time=$request_time '
    'upstream_time=$upstream_response_time';
```

### 9.2. `/etc/nginx/sites-available/cdn-cache-lab`

```nginx
server {
    listen 127.0.0.1:8084;
    server_name edge-a.lab.test 127.0.0.1;

    modsecurity on;
    modsecurity_rules_file /etc/nginx/modsec/cdn-lab.conf;

    access_log /var/log/nginx/edge-a.access.log cdn_lab_log;
    error_log /var/log/nginx/edge-a.error.log info;

    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;

    add_header X-Edge edge-a always;
    add_header X-Cache-Status $upstream_cache_status always;

    location = /public/products {
        proxy_pass http://127.0.0.1:9200;
        proxy_cache edge_a_cache;
        proxy_cache_key "$scheme|$host|$server_port|$request_uri";
        proxy_cache_valid 200 30s;
        proxy_cache_bypass $lab_skip_cache;
        proxy_no_cache $lab_skip_cache;
        proxy_cache_lock on;
    }

    location / {
        proxy_cache off;
        proxy_pass http://127.0.0.1:9200;
    }
}

server {
    listen 127.0.0.1:8085;
    server_name edge-b.lab.test 127.0.0.1;

    access_log /var/log/nginx/edge-b.access.log cdn_lab_log;
    error_log /var/log/nginx/edge-b.error.log;

    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;

    add_header X-Edge edge-b always;
    add_header X-Cache-Status $upstream_cache_status always;

    location = /public/products {
        proxy_pass http://127.0.0.1:9200;
        proxy_cache edge_b_cache;
        proxy_cache_key "$scheme|$host|$server_port|$request_uri";
        proxy_cache_valid 200 30s;
        proxy_cache_bypass $lab_skip_cache;
        proxy_no_cache $lab_skip_cache;
        proxy_cache_lock on;
    }

    location / {
        proxy_cache off;
        proxy_pass http://127.0.0.1:9200;
    }
}
```

### 9.3. `/etc/nginx/modsec/cdn-lab.conf`

```apache
SecRuleEngine On

SecAuditEngine RelevantOnly
SecAuditLogType Serial
SecAuditLog /var/log/modsecurity/cdn-lab.audit.log
SecAuditLogParts AHZ

SecRule REQUEST_HEADERS:X-Lab-Block "@streq yes" \
    "id:10001,phase:1,t:none,deny,status:403,log,auditlog,msg:'Engineering Labs test rule'"
```

### 9.4. File lifecycle

```text
/etc/nginx/nginx.conf (administrator/package)
  |
  +-- include modules-enabled/* (package loads connector)
  |
  +-- http {
        |
        +-- include conf.d/*.conf
        |     +-- cdn-cache-lab.conf
        |         +-- cache paths / shared-memory zones / map / log_format
        |
        +-- include sites-enabled/*
              +-- cdn-cache-lab (symbolic link)
                    -> sites-available/cdn-cache-lab
                          +-- Edge A -> edge_a_cache
                          |     +-- modsecurity_rules_file
                          |           -> modsec/cdn-lab.conf
                          |               +-- audit log
                          +-- Edge B -> edge_b_cache
      }
```

| File / direktori | Siapa yang membuat | Siapa yang memakai | Kapan / untuk apa |
|---|---|---|---|
| `app.js` di folder project | Developer | Node.js | Runtime origin; menghasilkan response dan cache policy |
| `/etc/nginx/nginx.conf` | Paket / admin | Nginx master | Startup/reload; menentukan include dan konteks |
| `/etc/nginx/modules-enabled/` | Paket / admin | Nginx master | Memuat dynamic module sebelum directive digunakan |
| `/etc/nginx/conf.d/cdn-cache-lab.conf` | Admin | Nginx | Startup/reload; mendefinisikan cache storage, policy map, format log |
| `/etc/nginx/sites-available/cdn-cache-lab` | Admin | Nginx | Startup/reload jika di-include; konfigurasi endpoint Edge A/B |
| `/etc/nginx/sites-enabled/cdn-cache-lab` | Admin | Nginx include | Memilih file konfigurasi melalui symlink, bukan salinan |
| `/etc/nginx/modsec/cdn-lab.conf` | Admin | ModSecurity | Rules dimuat melalui connector saat konfigurasi diproses |
| `/var/cache/nginx/edge-a` dan `edge-b` | Admin membuat folder, Nginx membuat entri | Nginx worker/cache manager | Runtime; cached response |
| `/var/log/nginx/edge-*.access.log` | Nginx | Admin / log collector | Runtime; request dan cache/upstream status |
| `/var/log/nginx/edge-*.error.log` | Nginx / connector | Admin | Runtime; error dan diagnostic message |
| `/var/log/modsecurity/cdn-lab.audit.log` | Admin/engine | ModSecurity / admin | Runtime; transaksi yang memenuhi audit policy |

Konfigurasi bukan file public website. Cache dan log juga bukan document root dan dapat berisi data internal. File konfigurasi harus dapat dibaca proses yang membutuhkan, tetapi perubahan sebaiknya dibatasi kepada administrator. Menghapus symlink menonaktifkan site setelah reload; file `sites-available` tetap ada. Menghapus file rules saat masih dirujuk dapat menyebabkan `nginx -t` gagal. Mengubah rules atau konfigurasi Nginx memerlukan reload yang berhasil; mengubah `app.js` memerlukan restart process Node.js yang terkait.

## 10. Troubleshooting

### 10.1. Urutan diagnosis berdasarkan layer

```text
Name resolution (if hostname used) -> getent / curl --resolve
    |
TCP listener -> ss / curl -v
    |
HTTP virtual host -> nginx -T / Host header
    |
WAF connector + engine + rules -> status comparison / audit log
    |
Cache policy -> X-Cache-Status / access log
    |
Upstream -> direct curl / ss / origin stdout
```

Jangan menghapus cache atau restart seluruh Nginx sebelum menentukan layer kegagalan.

### 10.2. Kasus nyata: `connect() failed (111: Connection refused)`

Log yang terlihat pada percakapan lab:

```text
2026/12/15 10:23:42 [error] ... connect() failed (111: Connection refused)
while connecting to upstream, client: 127.0.0.1, server: edge-a.lab.test,
request: "GET /public/products?run=1797304943984843508 HTTP/1.1",
upstream: "http://127.0.0.1:9200/public/products?run=1797304943984843508",
host: "127.0.0.1:8084"
```

`111` adalah `ECONNREFUSED` pada Linux. Pada saat log tercatat, Nginx gagal membuka koneksi ke origin. Penyebab umum: Node.js belum berjalan atau tidak bind pada endpoint 9200 yang diharapkan. Ini bukan bukti rule WAF match. Karena timestamp lama, bisa merupakan log Lab 9 saat origin sengaja dimatikan; penyebab aktual saat ini belum diketahui.

```bash
sudo ss -ltnp '( sport = :9200 )'
curl -i http://127.0.0.1:9200/public/products
```

Jika tidak ada listener, jalankan `node app.js` dari folder project yang benar. Setelah direct access 200, uji Edge A dengan query baru. `HIT` saja tidak membuktikan origin saat ini hidup karena response bisa dilayani dari cache.

### 10.3. Kasus nyata: log ModSecurity tidak muncul

Pisahkan pertanyaan: apakah engine tidak melakukan inspeksi, apakah rule tidak match, atau apakah rule match tetapi logging bermasalah? Root cause pada laptop belum terkonfirmasi.

**Langkah A — periksa konfigurasi di disk, connector, dan reload.**

```bash
sudo nginx -t
sudo nginx -T 2>&1 | grep -inE 'modsecurity|8084|edge-a'
sudo cat /etc/nginx/modsec/cdn-lab.conf
sudo systemctl status nginx --no-pager
sudo journalctl -u nginx -n 30 --no-pager
```

Perintah grep mempermudah navigasi, tetapi periksa server block lengkap dengan `sudo nginx -T` untuk memastikan `modsecurity on` dan rules path berada pada Edge A, bukan Edge B atau file yang tidak di-include. `nginx -T` mencetak konfigurasi Nginx, bukan seluruh isi external rules file. `nginx -t` yang berhasil belum membuktikan reload berjalan. Jalankan `sudo nginx -t && sudo systemctl reload nginx` jika konfigurasi sudah benar.

**Langkah B — uji route dan pastikan origin tersedia.**

```bash
curl -i http://127.0.0.1:9200/public/products
curl -i 'http://127.0.0.1:8084/public/products?run=diagnostic' \
  -H 'Host: edge-a.lab.test' -H 'X-Lab-Block: yes'
```

Mengirim Host yang jelas membantu memastikan virtual host yang diinginkan. Untuk perbandingan cache baru, gunakan `run=$(date +%s%N)`. Header name tidak case-sensitive pada HTTP, tetapi nilai untuk `@streq yes` harus cocok dengan string yang diuji.

**Langkah C — periksa log baru, bukan log lama.**

```bash
sudo tail -n 0 -F \
  /var/log/nginx/error.log \
  /var/log/nginx/edge-a.error.log \
  /var/log/nginx/edge-a.access.log \
  /var/log/modsecurity/cdn-lab.audit.log
```

`-n 0` tidak menampilkan baris lama; `-F` mengikuti nama file dan mencoba kembali ketika file berganti/hilang. Jalankan request dari terminal lain. Pastikan access log mencatat request baru; jika tidak, periksa endpoint atau log destination. Level `info` pada Edge A membantu diagnosis, tetapi tidak memaksa engine menulis audit log.

**Langkah D — periksa audit log dan permission.**

Pastikan directive audit lengkap dari Lab 10.2 tersedia. Periksa permission dan akses worker:

```bash
sudo ls -ld /var/log/modsecurity
sudo ls -l /var/log/modsecurity/cdn-lab.audit.log
sudo namei -l /var/log/modsecurity/cdn-lab.audit.log
sudo -u www-data test -w /var/log/modsecurity/cdn-lab.audit.log \
  && echo 'Worker can write audit file'
```

Gunakan worker user yang sebenarnya bila bukan `www-data`. File descriptor yang sudah dibuka oleh master dan kebijakan OS juga dapat memengaruhi akses aktual. Jika path atau izin bermasalah, perbaiki secara spesifik, bukan `chmod 777`. Periksa journal untuk masalah module atau AppArmor jika relevan.

Jika masih kosong, sementara ubah `SecAuditEngine RelevantOnly` menjadi `SecAuditEngine On` di `/etc/nginx/modsec/cdn-lab.conf`, validasi/reload, kirim satu request dummy, dan periksa apakah transaksi muncul. Setelah diagnosis, kembalikan ke `RelevantOnly` dan reload. Jika semua transaksi tidak tercatat, fokus pada aktivasi connector/engine, audit destination, permission, atau dukungan versi. Jika transaksi ada tetapi rule match tidak terlihat, fokus pada target, nilai header, ruleset, atau mode engine.

**Langkah E — buktikan blocking menggunakan kontrol positif dan negatif.**

Dalam lab lokal, set `SecRuleEngine On`, reload, lalu:

```bash
RUN=$(date +%s%N)
URL="http://127.0.0.1:8084/public/products?run=$RUN"
curl -i "$URL"
curl -i "$URL" -H 'X-Lab-Block: yes'
curl -i "http://127.0.0.1:8085/public/products?run=$RUN" \
  -H 'X-Lab-Block: yes'
```

| Observasi | Interpretasi |
|---|---|
| DetectionOnly + test header = 200 | Normal; tidak membuktikan rule match, cari log |
| On + normal = 200, test = 403, Edge B test = 200 | Bukti kuat custom rule aktif pada Edge A; korelasikan ID 10001 |
| On + test = 200 | Rule tidak memblokir; periksa mode, module, file, reload, dan matching |
| On + test = 403 tetapi audit kosong | Kemungkinan blocking berfungsi, logging perlu diagnosis tersendiri |
| 502 | Origin gagal pada request yang diteruskan; bukan bukti pemblokiran WAF |

Jika masih gagal, kumpulkan output tiga command berikut untuk diagnosis lebih lanjut:

```bash
sudo nginx -T 2>&1 | grep -inE 'modsecurity|8084|edge-a'
sudo cat /etc/nginx/modsec/cdn-lab.conf
curl -i http://127.0.0.1:8084/public/products -H 'X-Lab-Block: yes'
```

Sertakan log baru dan status direct origin. Jangan bagikan credential asli atau log yang mengandung informasi personal.

### 10.4. Troubleshooting lain

| Symptom | Evidence / command | Tindakan |
|---|---|---|
| `unknown directive "modsecurity"` | `nginx -T`, package policy, module files | Pastikan connector kompatibel dan dimuat; lewati WAF jika tidak tersedia |
| `Address already in use` | `sudo ss -ltnp` | Identifikasi listener konflik; jangan hentikan service sembarang |
| Selalu MISS | `curl -i`, cache headers, key, origin stdout | Pastikan route cacheable, key sama, sebelum TTL, dan tidak ada credential |
| Selalu BYPASS | Periksa `Authorization`, `Cookie` dan map | Gunakan anonymous request untuk eksperimen HIT |
| Header X-Cache-Status hilang | Periksa exact location, WAF blocking dan upstream log | Cache mungkin tidak dijalankan; nilai kosong bukan MISS |
| Cache permission denied | `namei -l`, `ls -ld`, Nginx error log | Sesuaikan akses direktori dengan worker user |
| 502 | `curl -i` ke origin dan error log | Perbaiki listener atau response upstream |
| 504 | Upstream timing dan error log | Diagnosis timeout, aplikasi, dan jaringan |
| Cache masih lama | TTL, key, stale policy | Perbaiki freshness atau invalidation; jangan asumsikan reload menghapus cache |
| Data personal tercache | Audit policy, route, credential handling | Nonaktifkan caching route yang bermasalah, tangani data tersimpan sesuai prosedur incident response |

## 11. Local vs production, cleanup, checklist, dan referensi

### 11.1. Local vs production

| Local lab | Production |
|---|---|
| Dua edge logis, satu mesin | PoP terdistribusi, DNS/Anycast, provider-managed routing |
| HTTP melalui loopback | HTTPS client-edge dan HTTPS origin dengan verification yang benar |
| Satu origin Node.js | Load-balanced origin, redundancy, capacity planning |
| Cache disk lokal | Cache tiering, limits, purge, monitoring, failover policy |
| Custom rule dummy | WAF ruleset (mis. CRS), body limits, tuning, review, alerting |
| Direct origin bisa diakses lokal | Origin dibatasi ke jalur yang dipercaya; cegah bypass WAF/CDN |
| Header forwarding ditimpa | Trusted proxy chain dan real client IP yang divalidasi |

CDN/WAF provider biasanya menyediakan edge network, certificate management untuk hostname yang dikonfigurasi, routing, dan platform logging; administrator tetap menentukan cache policy, hostname/DNS, origin TLS verification, origin access control, WAF configuration, monitoring, dan aplikasi yang aman. Fitur dan default berbeda per provider. Jangan menganggap setiap response publik aman dicache tanpa memeriksa variasi response dan credential. Cache dapat meningkatkan availability untuk konten tertentu, bukan menggantikan backend redundancy.

### 11.2. Cleanup tanpa mengganggu lab lain

Hentikan origin Node.js dengan Ctrl+C hanya pada terminal yang menjalankan origin lab. Hentikan `tail` dengan Ctrl+C. Nonaktifkan site:

```bash
sudo unlink /etc/nginx/sites-enabled/cdn-cache-lab
sudo nginx -t && sudo systemctl reload nginx
```

Konfigurasi cache global di `conf.d/cdn-cache-lab.conf` tetap aktif walaupun site dinonaktifkan. Jika ingin menonaktifkan cache manager lab juga, pindahkan hanya file tersebut ke nama yang tidak cocok dengan `*.conf` (asumsi include seperti Ubuntu standar), setelah memastikan tidak digunakan site lain:

```bash
sudo mv /etc/nginx/conf.d/cdn-cache-lab.conf \
  /etc/nginx/conf.d/cdn-cache-lab.conf.disabled
sudo nginx -t && sudo systemctl reload nginx
```

Cache file tidak otomatis dihapus. Jangan menghapus seluruh `/var/cache/nginx`, `/etc/nginx`, atau log global. Pertahankan konfigurasi dan log untuk pembelajaran; jika perlu membersihkan data cache, lakukan hanya pada direktori Edge A/B setelah tidak ada worker yang memakainya. Modul ModSecurity dapat tetap terpasang; tidak perlu uninstall jika digunakan lab lain. Untuk mengaktifkan kembali, pulihkan file `conf.d`, symlink, jalankan origin, validasi, lalu reload.

### 11.3. Checklist praktik (isi setelah verifikasi)

- [ ] Lab 1: origin Node.js dan field request ID/timestamp
- [ ] Lab 2: direct access tanpa cache
- [ ] Lab 3: cache disk dan metadata zone
- [ ] Lab 4: dua edge Nginx
- [ ] Lab 5: MISS/HIT dan hit ratio
- [ ] Lab 6: expiration vs eviction
- [ ] Lab 7: cache key, private route, credential bypass
- [ ] Lab 8: independensi cache antar-edge
- [ ] Lab 9: origin down, fresh HIT, optional STALE
- [ ] Lab 10: ModSecurity DetectionOnly, audit log, blocking
- [ ] Lab 11: WAF dapat memblokir request terhadap cached resource
- [ ] Lab 12: korelasi access log, cache status, dan origin stdout

### 11.4. Referensi resmi

- [RFC 9111 — HTTP Caching](https://datatracker.ietf.org/doc/html/rfc9111)
- [Nginx — HTTP Proxy Module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [Nginx — HTTP Map Module](https://nginx.org/en/docs/http/ngx_http_map_module.html)
- [Nginx — HTTP Log Module](https://nginx.org/en/docs/http/ngx_http_log_module.html)
- [Nginx — Caching Guide](https://blog.nginx.org/blog/nginx-caching-guide)
- [Node.js — HTTP Module](https://nodejs.org/api/http.html)
- [MDN — HTTP Caching](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching)
- [Cloudflare — CDN Reference Architecture](https://developers.cloudflare.com/reference-architecture/architectures/cdn/)
- [Ubuntu 24.04 — ModSecurity Nginx package](https://packages.ubuntu.com/noble/httpd/libnginx-mod-http-modsecurity)
- [ModSecurity Documentation](https://www.modsecurity.org/docs/)
- [ModSecurity v3 Reference Manual (legacy wiki)](https://github.com/owasp-modsecurity/ModSecurity/wiki/Reference-Manual-%28v3.x%29)
- [ModSecurity Nginx Connector](https://github.com/owasp-modsecurity/ModSecurity-nginx)
- [OWASP Core Rule Set](https://coreruleset.org/)

### 11.5. Kesimpulan dan roadmap

```text
Web Server          -> How do I serve the request?
Virtual Host        -> Which website configuration?
Reverse Proxy       -> Where do I forward it?
Load Balancer       -> Which backend instance?
TLS Termination     -> Where does TLS end?
Caching             -> Can I reuse an existing response?
CDN                 -> Which edge should serve the client?
WAF                 -> Should this HTTP request be allowed?
```

Posisi: Tahap 6 sedang dipelajari. Materi sudah diberikan, tetapi checklist lab belum dianggap selesai sampai eksperimen dikonfirmasi. Topik berikutnya: **Service Discovery, Health Checks, dan Failover**.

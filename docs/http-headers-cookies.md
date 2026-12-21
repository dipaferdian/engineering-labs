# HTTP Headers & Cookies

> Tahap 8 — HTTP Deep Dive | Engineering Labs

**Prasyarat:** HTTP Message & Request Processing, URL Parsing, Encoding, Decoding & Normalization, serta fondasi Reverse Proxy dan TLS.

**Materi berikutnya:** [HTTP Message Framing & TCP Byte Stream](http-message-framing.md).

**Tujuan:** memahami metadata HTTP, cara parser dan proxy memproses headers, lifecycle cookie dan session, trust boundary, serta dampak state terhadap scaling. Materi ini mengembangkan pembahasan sebelumnya sesuai roadmap `engineering.md`.

## 1. What & Why — HTTP Headers

Header secara literal berarti bagian kepala. Secara teknis, HTTP header field membawa metadata atau instruksi pemrosesan HTTP message: routing, representasi, authentication, caching, security, dan framing.

```http
POST /api/products?category=electronics HTTP/1.1
Host: shop.example.com
Content-Type: application/json
Content-Length: 27
Accept: application/json

{"name":"Laptop","price":1}
```

Body contoh di atas berukuran **27 byte** tanpa newline di akhir. Dalam message nyata, Content-Length harus sesuai byte yang benar-benar dikirim. Gunakan `Buffer.byteLength(body)` untuk menghitungnya.

```text
HTTP/1.1 message
├── Start line (method, request target, version)
├── Header fields (name: value, diakhiri CRLF)
├── Empty line (CRLF)
└── Optional message body
```

Header bukan bagian URL, JSON body, TCP header, atau TLS record. HTTP/2 dan HTTP/3 membawa semantik fields yang sama dalam format biner berbeda. Field name case-insensitive; HTTP/2 dan HTTP/3 mengharuskan lowercase pada wire.

Tanpa metadata, recipient tidak mengetahui format body, authority tujuan, credential, preferensi response, atau kebijakan cache. Header membawa informasi, tetapi implementasi recipient yang menjalankan mekanismenya. `Authorization` tidak otomatis membuat request terautentikasi.

## 2. Concept map dan fungsi header

| Kelompok | Fields | Tanggung jawab |
|---|---|---|
| Routing | Host, :authority | Authority tujuan |
| Representation | Content-Type, Content-Encoding | Format dan coding representasi |
| Negotiation | Accept, Accept-Encoding, Accept-Language | Preferensi client |
| Authentication | Authorization, WWW-Authenticate | Credential dan challenge |
| State | Cookie, Set-Cookie | Pertukaran state client/server |
| Cache | Cache-Control, ETag, If-None-Match, Vary, Age | Freshness, validation, pemilihan cached response |
| Proxy | Forwarded, X-Forwarded-For, X-Forwarded-Proto | Metadata request awal |
| Security | Origin, Referer, CSP, HSTS, Sec-Fetch-Site | Konteks dan kebijakan keamanan |
| Framing | Content-Length, Transfer-Encoding | Batas content/message |
| Connection | Connection, Upgrade | Opsi koneksi HTTP/1.x |

### 2.1 Routing

DNS menentukan IP tujuan; TCP menentukan koneksi IP/port; TLS SNI membantu pemilihan TLS configuration/certificate; HTTP Host atau :authority menyatakan authority tujuan; path memilih resource. SNI dan Host bukan field yang sama dan dapat berbeda. Proxy harus menerapkan kebijakan routing yang tepat.

### 2.2 Representation dan negotiation

`Content-Type: application/json` menjelaskan format data yang dikirim. `Accept: application/json` menyatakan preferensi format response. `Content-Encoding: gzip` menyatakan coding yang diterapkan; `Accept-Encoding: gzip, br` menyatakan coding yang diterima client. Server dapat mengembalikan 415 jika request media type tidak didukung, atau 406 jika tidak dapat memenuhi negotiation dan memilih tidak mengabaikan preferensi.

### 2.3 Caching

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Server
    B->>S: GET /products
    S-->>B: 200 + ETag v1 + Cache-Control: no-cache + body
    Note over B: Store representation
    B->>S: GET /products + If-None-Match: v1
    S-->>B: 304 Not Modified (no body)
    Note over B: Reuse cached representation
```

`no-cache` mengizinkan penyimpanan tetapi mengharuskan validasi sebelum reuse; `no-store` melarang cache menyimpan message terkait sesuai aturan HTTP caching. `private` membatasi penyimpanan pada private cache. `Vary: Accept-Encoding` membantu cache membedakan representasi berdasarkan request field. `Age` memperkirakan umur response sejak dibuat atau divalidasi origin. `Last-Modified` dan `If-Modified-Since` menyediakan validator berbasis waktu. Freshness dapat memungkinkan reuse tanpa request origin.

### 2.4 Security

- `Origin`: origin initiator pada kondisi tertentu; `Referer`: informasi halaman asal sesuai referrer policy.
- `Access-Control-Allow-Origin`: bagian kebijakan CORS, bukan autentikasi. Browser dapat memblokir akses response dan pada kondisi tertentu melakukan preflight sebelum request aktual. curl tidak menegakkan CORS.
- `Content-Security-Policy`: membatasi sumber resource dan eksekusi yang diizinkan.
- `Strict-Transport-Security`: menginstruksikan browser menggunakan HTTPS untuk host terkait.
- `X-Content-Type-Options: nosniff`: membatasi MIME sniffing pada konteks yang relevan.
- `Sec-Fetch-Site`: metadata hubungan site initiator dan target; dapat membantu kebijakan server.

### 2.5 Framing dan connection

Content-Length menyatakan panjang content dalam byte; Transfer-Encoding: chunked menyediakan framing HTTP/1.1 tanpa mengetahui panjang akhir sejak awal. Connection dan Upgrade berlaku pada HTTP/1.x sesuai aturan protokol. HTTP/2 dan HTTP/3 tidak menggunakan chunked transfer coding. Detail ada pada materi Message Framing.

## 3. How — parsing dan forwarding

```mermaid
sequenceDiagram
    participant B as Browser
    participant P as Nginx 443
    participant A as Node.js 8080
    B->>P: HTTPS request (encrypted HTTP)
    Note over P: TLS decrypt, parse headers, route
    P->>A: HTTP upstream request + forwarding fields
    Note over A: HTTP parser -> req.headers -> application
    A-->>P: HTTP response
    P-->>B: HTTPS response
```

Node.js menggunakan HTTP parser untuk mengubah message menjadi `IncomingMessage`. Handler dapat mulai berjalan setelah headers diproses, sebelum body selesai diterima. Body dibaca sebagai stream. `req.headers` adalah object dengan lowercase field names dan penanganan duplicate fields sesuai API; `req.rawHeaders` adalah array pasangan nama/value dengan casing dan urutan yang diterima parser. Raw headers bukan raw TCP packet atau salinan byte lengkap.

```javascript
import http from 'node:http';
http.createServer((req, res) => {
  console.log(req.method, req.url);
  console.log(req.headers, req.rawHeaders);
  res.setHeader('Content-Type', 'text/plain');
  res.end('Hello');
}).listen(8080, '127.0.0.1');
```

`curl -v -H 'X-Request-ID: request-001' http://127.0.0.1:8080/` mengirim field custom yang dapat diakses melalui `req.headers['x-request-id']`.

End-to-end fields umumnya diteruskan sesuai semantik dan kebijakan proxy. Hop-by-hop fields berlaku pada satu hop; proxy HTTP/1.1 harus memproses Connection dan menghapus field yang dinominasikannya sebelum forwarding. Proxy dapat membuat upstream message baru dengan headers berbeda. `Set-Cookie` tidak boleh digabung menjadi satu comma-separated field seperti banyak list-valued fields lainnya; Node.js mendukung array untuk beberapa Set-Cookie.

## 4. Forwarding headers dan trust boundary

```text
Browser 203.0.113.10 -- HTTPS:443 --> Nginx 10.0.0.5
                                      |
                                      | HTTP:8080
                                      v
                                  Node 10.0.0.8
Socket remoteAddress = 10.0.0.5
X-Forwarded-For = 203.0.113.10 (jika proxy mengaturnya)
X-Forwarded-Proto = https
```

| Field | Makna |
|---|---|
| Forwarded | Metadata standar RFC 7239 (for, by, host, proto) |
| X-Forwarded-For | Client IP atau rantai proxy |
| X-Forwarded-Proto | Scheme awal |
| X-Forwarded-Host | Host/authority awal |
| X-Real-IP | IP menurut proxy |

Contoh Nginx sebagai proxy pertama yang langsung menerima koneksi client:

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-Host $host;
}
```

`proxy_pass` menentukan upstream; `proxy_set_header` membentuk field upstream. `$remote_addr` adalah alamat peer menurut konfigurasi Nginx, `$scheme` scheme koneksi yang diterima, `$host` hostname yang dipilih Nginx (tidak selalu mempertahankan port asli). Secara default Nginx menggunakan `$proxy_host` untuk Host upstream jika tidak diubah. Jika ada CDN atau proxy tambahan, tentukan trusted proxy chain dan konfigurasi real IP secara eksplisit; jangan menyalin konfigurasi ini tanpa menilai topologi.

Client dapat mengirim X-Forwarded-For palsu. Trust boundary adalah batas kepercayaan terhadap komponen dan data. Batasi akses backend, sanitasi field pada edge, dan hanya percaya metadata dari jalur proxy yang terverifikasi. Jangan log credential atau cookie mentah di production.

## 5. What & Why — Cookies dan HTTP state

Cookie adalah pasangan nama/value yang disimpan client dan dikirim kembali pada request yang memenuhi aturan. HTTP stateless secara semantik: request baru tidak otomatis terhubung dengan identitas sebelumnya. Cookie membantu aplikasi mempertahankan konteks, misalnya login, cart, bahasa, theme, dan analytics.

| Field | Arah | Fungsi |
|---|---|---|
| Set-Cookie | Server → client | Instruksi menyimpan, memperbarui, menghapus cookie |
| Cookie | Client → server | Mengirim cookie yang sesuai |

Cookie bukan database, protocol terpisah, atau authentication lengkap. Browser mengelola cookie jar; backend menentukan makna value dan memvalidasinya. Cookie dapat berisi preference, opaque session ID, atau token. Session tidak bergantung pada satu koneksi TCP.

## 6. Cookie dan server-side session lifecycle

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Backend
    participant D as Session Store
    B->>A: POST /login + credentials
    Note over A: Validate credentials
    A->>D: Store random sid -> userId, expiry
    A-->>B: 200 + Set-Cookie: sid=abc; HttpOnly; Secure
    Note over B: Validate attributes and store cookie
    B->>A: GET /profile + Cookie: sid=abc
    A->>D: Lookup sid and validate expiry
    D-->>A: Session data
    Note over A: Authorization
    A-->>B: Profile response
    B->>A: POST /logout
    A->>D: Revoke session
    A-->>B: Set-Cookie: sid=; Path=/; Max-Age=0
```

Authentication memverifikasi identitas; authorization memeriksa izin. Setelah login sukses, buat/rotasi session ID menggunakan CSPRNG seperti `crypto.randomUUID()` dan simpan mapping di server. Browser hanya menerima identifier, bukan seluruh state. Pada request berikutnya backend memeriksa session existence, expiry, revocation, dan izin. Logout harus menghapus state server serta cookie dengan scope yang sesuai. Menghapus cookie saja tidak membatalkan credential yang sudah disalin.

## 7. Cookie attributes

```http
Set-Cookie: sid=abc123; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=3600
```

| Attribute | Fungsi | Jika tidak ada |
|---|---|---|
| Domain | Cakupan domain dan subdomain yang cocok | Host-only |
| Path | Cakupan URL path | Default path berdasarkan URL pembuat |
| Secure | Pengiriman melalui secure transport | Dapat dikirim melalui HTTP |
| HttpOnly | Membatasi akses API JavaScript | Dapat dibaca JS jika scope cocok |
| SameSite | Aturan konteks cross-site | Browser modern umumnya Lax-like default |
| Max-Age | Lifetime dalam detik | Mengikuti Expires jika ada |
| Expires | Waktu kedaluwarsa absolut | Session cookie jika Max-Age juga tidak ada |
| Partitioned | Storage dipartisi menurut top-level site (memerlukan Secure) | Tidak meminta partitioning ini |

Max-Age mengalahkan Expires. Session cookie biasanya berakhir ketika browser session berakhir, tetapi session restore dapat memulihkannya. Cookie attributes tidak dikirim kembali dalam Cookie header; hanya pasangan nama/value.

### Domain, Path, Port

Cookie dari shop.example.com tanpa Domain hanya berlaku pada host itu. Domain=example.com memperluas cakupan ke example.com dan subdomain yang cocok. Browser menolak domain yang tidak cocok dan umumnya public suffix. Path=/api cocok dengan /api dan /api/products, bukan /apix. Path bukan security boundary kuat. Cookie tidak diisolasi berdasarkan port: 127.0.0.1:8080 dan :8081 dapat menerima cookie yang sama.

### Origin vs Site

Origin = scheme + host + port (default port dinormalisasi). Schemeful site umumnya = scheme + registrable domain (public suffix diperhitungkan; IP/host khusus memiliki aturan terkait).

| Pasangan URL | Same-origin | Same-site |
|---|---|---|
| https://shop.example.com dan https://shop.example.com | Ya | Ya |
| https://shop.example.com dan https://api.example.com | Tidak | Ya |
| https://shop.example.com:443 dan :8443 | Tidak | Ya |
| http://shop.example.com dan https://shop.example.com | Tidak | Tidak |
| https://example.com dan https://other.com | Tidak | Tidak |

CORS menggunakan origin; SameSite menggunakan site. Fetch cross-origin juga dipengaruhi credentials mode (`credentials: 'include'` bila dibutuhkan), CORS response policy, dan cookie policy browser.

## 8. Cookie security

- HttpOnly mengurangi pencurian cookie melalui XSS, tetapi script berbahaya masih dapat membuat request yang membawa cookie secara otomatis.
- Secure bukan enkripsi cookie tersendiri. TLS melindungi transmisi; setelah TLS termination proxy dapat membaca header. Localhost memiliki pengecualian browser tertentu.
- SameSite membantu mengurangi CSRF (Cross-Site Request Forgery), bukan perlindungan tunggal. Gunakan CSRF token atau validasi Origin sesuai arsitektur, hindari side effect pada GET, dan lindungi dari XSS.

| Request context (asumsi aturan lain terpenuhi) | Strict | Lax eksplisit | None + Secure |
|---|---|---|---|
| Same-site | Ya | Ya | Ya |
| Cross-site top-level GET | Tidak | Ya | Ya |
| Cross-site top-level POST | Tidak | Tidak | Ya |
| Cross-site fetch/image | Tidak | Tidak | Ya |

Tabel adalah mental model; redirect, browser policy, third-party cookie blocking, partitioning, dan credentials mode dapat mengubah hasil. Default Lax-like pada beberapa browser memiliki pengecualian sementara untuk POST; jangan menyamakannya dengan Lax eksplisit.

Production example: `Set-Cookie: __Host-sid=<random-id>; Path=/; Secure; HttpOnly; SameSite=Lax`. Prefix __Host- mensyaratkan Secure, Path=/, tanpa Domain, dan konteks aman yang memenuhi syarat. Terapkan server-side idle/absolute expiry, rotation setelah login atau privilege change, revocation, dan cleanup.

## 9. Cookie vs Session vs Token vs JWT

| Konsep | Jenis dan fungsi |
|---|---|
| Cookie | Mekanisme storage dan transport HTTP |
| Session | State interaksi pengguna |
| Session ID | Identifier untuk lookup state |
| Token | Credential atau representasi informasi |
| JWT | Format token berisi claims |
| Authorization | HTTP field pembawa credential |
| Local Storage | Storage API per origin, tidak otomatis dikirim |
| Session Storage | Storage API per origin dan page session, tidak otomatis dikirim |

JWT dapat dibawa dalam cookie atau Authorization: Bearer. Session ID juga dapat dibawa melalui mekanisme lain. Signed JWT tidak otomatis terenkripsi; signature melindungi integritas dan autentisitas jika diverifikasi dengan benar. Validasi algorithm, signature, issuer, audience, expiration, dan claims yang relevan. Self-contained token mengurangi kebutuhan lookup tertentu tetapi revocation dan perubahan privilege lebih rumit.

## 10. Load balancer dan state

```text
Client (sid=abc) -> Load Balancer
                    |         |
                    v         v
                 App A      App B
                 Map: abc   Map: empty
                    |         |
                    +----+----+
                         v
                Shared session store (alternatif)
```

| Arsitektur | Trade-off |
|---|---|
| Local memory | Sederhana, state hilang saat restart atau pindah instance |
| Sticky session | Mengurangi perpindahan instance, tidak menjamin recovery |
| Shared store (Redis/database) | Semua instance dapat lookup, menambah dependency/network I/O |
| Self-contained token | Verifikasi lokal memungkinkan, revocation lebih kompleks |

Ini menghubungkan Tahap 4 Load Balancer dengan Tahap 10 State, Database & Storage.

## 11. Hands-on lab — HTTP Header, Cookie & Session Inspection

### Tujuan dan prerequisites

Buktikan header diterima parser, cookie disimpan client, session berada di memory process, dan cookie tidak terikat port. Gunakan Node.js 18+ (disarankan versi LTS yang masih didukung), curl, terminal Linux/WSL, dan browser. Tidak membutuhkan npm dependencies.

```text
headers-cookies/
├── server.mjs
└── cookies.txt   # Dibuat curl, berisi credential lab; jangan commit
```

```bash
mkdir -p headers-cookies
cd headers-cookies
```

Buat `server.mjs`:

```javascript
import http from 'node:http';
import { randomUUID } from 'node:crypto';

const sessions = new Map();
const port = Number(process.env.PORT ?? 8080);

function parseCookies(header = '') {
  const cookies = new Map();
  for (const part of header.split(';')) {
    const i = part.indexOf('=');
    if (i < 0) continue;
    const name = part.slice(0, i).trim();
    if (!cookies.has(name)) {
      cookies.set(name, part.slice(i + 1).trim());
    }
  }
  return cookies;
}

const server = http.createServer((req, res) => {
  const cookies = parseCookies(req.headers.cookie);
  let sid = cookies.get('sid');
  const receivedCookie = Boolean(sid);
  const sessionFound = sessions.has(sid);

  // Local lab only: inspect synthetic requests, never real credentials.
  console.log({ method: req.method, url: req.url,
    headers: req.headers, rawHeaders: req.rawHeaders,
    remoteAddress: req.socket.remoteAddress });

  if (!sessionFound) {
    sid = randomUUID();
    sessions.set(sid, { visits: 0 });
    res.setHeader('Set-Cookie',
      `sid=${sid}; Path=/; HttpOnly; SameSite=Lax`);
  }
  const session = sessions.get(sid);
  session.visits++;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  res.end(JSON.stringify({ visits: session.visits,
    receivedCookie, sessionFound, pid: process.pid }));
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Listening on 127.0.0.1:${port}, PID=${process.pid}`);
});
```

`Map` menyimpan state pada heap process; randomUUID membuat ID; parser sederhana memisahkan pasangan cookie pada semicolon dan tanda sama dengan pertama. Parser ini bukan pengganti library production. `sessionFound` membedakan cookie diterima dari session dikenali. `res.setHeader` mengatur response fields sebelum dikirim. `PORT` adalah environment variable; default 8080. Loopback membatasi akses lokal. Secure sengaja tidak dipasang karena lab menggunakan HTTP; tidak ada authentication, expiry, cleanup otomatis, atau perlindungan resource exhaustion.

### Step 1 — Start dan inspect headers

```bash
node server.mjs
# Terminal lain:
ss -ltnp | grep ':8080'
curl -v -H 'X-Request-ID: lab-001' http://127.0.0.1:8080/
```

`ss -ltnp` menampilkan listening TCP sockets, numeric addresses, dan process jika izin memungkinkan. `curl -v` menampilkan outgoing fields dengan `>` dan incoming fields dengan `<`. Bandingkan log `headers` dan `rawHeaders`. Coba `-H 'X-Lab: one' -H 'x-lab: two'` untuk melihat casing dan duplicate field handling. Jangan menyimpulkan semua duplicate fields digabung dengan cara sama.

### Step 2 — Tanpa cookie

```bash
curl -i http://127.0.0.1:8080/
curl -i http://127.0.0.1:8080/
```

Expected: setiap response membuat Set-Cookie baru dan `visits:1`, `receivedCookie:false`, `sessionFound:false`. `-i` menampilkan response headers. Pemanggilan curl terpisah tidak otomatis mempertahankan cookie.

### Step 3 — Cookie jar dan reuse

```bash
umask 077
curl -i -c cookies.txt http://127.0.0.1:8080/
cat cookies.txt
curl -v -b cookies.txt http://127.0.0.1:8080/
curl -b cookies.txt http://127.0.0.1:8080/
```

`-c` menulis cookie jar; `-b` membacanya. File dibuat curl di sisi client, bukan backend. Expected visits 1, 2, 3; dua request terakhir membawa Cookie dan menemukan session. PID tetap sama. Cookie jar format Netscape menyimpan domain, path, secure flag, expiration, name, value; HttpOnly dapat ditandai dengan prefix `#HttpOnly_`. Jangan membagikan cookie jar nyata. `umask 077` membatasi permission file baru.

### Step 4 — Browser dan HttpOnly

Buka http://127.0.0.1:8080/ pada browser. DevTools → Network: periksa Set-Cookie pada response awal dan Cookie pada request berikutnya. Application/Storage → Cookies: periksa value dan attributes. Console: jalankan `document.cookie`. Cookie sid tidak terlihat karena HttpOnly, tetapi browser masih mengirimnya. Cookie lain mungkin tetap terlihat; request tambahan seperti favicon dapat menaikkan visits. Hapus cookie lab dan ulangi untuk mengamati session baru.

Untuk menghubungkan dengan lab Burp sebelumnya, gunakan profil browser khusus lab yang telah dikonfigurasi proxy; periksa HTTP history untuk membandingkan outgoing Cookie dan incoming Set-Cookie. Jangan gunakan akun nyata atau credential production dalam eksperimen.

### Step 5 — Packet observation (opsional, Linux)

```bash
sudo tcpdump -i lo -nn -A 'tcp port 8080'
```

`-i lo` memilih loopback, `-nn` menonaktifkan name resolution, `-A` menampilkan payload ASCII. Jalankan curl lagi dan amati HTTP headers plaintext. TCP segment bukan batas HTTP message. HTTPS akan mengenkripsi HTTP fields pada wire; proxy TLS endpoint tetap dapat melihat plaintext setelah decrypt. Hentikan capture dengan Ctrl+C. Capture hanya traffic lab sendiri.

### Step 6 — Failure experiment: multiple instances

```bash
# Terminal baru, server A tetap berjalan
PORT=8081 node server.mjs
# Terminal client
curl -i -b cookies.txt http://127.0.0.1:8081/
curl -i -b cookies.txt http://127.0.0.1:8080/
```

Expected pada B: `receivedCookie:true`, `sessionFound:false`, `visits:1`, PID berbeda, Set-Cookie baru. Cookie tidak dibatasi port tetapi Map B tidak memiliki session A. Request berikutnya ke A masih mengenali session lama karena `-b` saja tidak menulis cookie jar baru. Ini mensimulasikan perpindahan backend tanpa memerlukan load balancer.

### Step 7 — Failure experiment: restart

Hentikan A dengan Ctrl+C, jalankan kembali `node server.mjs`, lalu `curl -i -b cookies.txt http://127.0.0.1:8080/`. Expected: cookie diterima tetapi session tidak ditemukan. Memory lama hilang saat process berhenti. PID dapat berubah atau didaur ulang oleh OS; jangan menggunakan PID sebagai identifier session.

### Step 8 — Trust boundary experiment

```bash
curl -i -H 'X-Forwarded-For: 192.0.2.100' \
  -H 'X-Forwarded-Proto: https' http://127.0.0.1:8080/
```

Log menunjukkan header yang diklaim client berbeda dari `remoteAddress` socket. Ini membuktikan header tidak membuktikan asal koneksi. Lab tidak mengimplementasikan trusted proxy resolution.

### Cleanup

Hentikan kedua server dan tcpdump dengan Ctrl+C. `rm -f cookies.txt`. Hapus cookie lab pada DevTools. Jangan commit cookie jar. Semua output di atas adalah expected behavior; eksperimen browser dan jaringan perlu diverifikasi pada environment sendiri.

## 12. Local vs production

| Aspek | Lab | Production |
|---|---|---|
| Transport | HTTP loopback | HTTPS; lindungi upstream sesuai threat model |
| Session storage | Map | Shared store atau token architecture |
| Lifetime | Tanpa expiry | Idle/absolute expiry, cleanup, revocation |
| Cookie | HttpOnly, SameSite=Lax | Secure, HttpOnly, scope minimum, SameSite sesuai flow |
| Authentication | Tidak ada | Credential validation, rotation, authorization |
| Proxy trust | Direct socket | Trusted proxy chain dan sanitasi |
| Logging | Header sintetis | Redaction cookie, Authorization, secrets |
| Resource limits | Tidak diterapkan | Bounded state, header limits, timeouts, rate limits |

## 13. Troubleshooting

| Gejala | Diagnosis dan solusi |
|---|---|
| Set-Cookie tidak muncul | Periksa response backend dan proxy, pastikan headers belum dikirim |
| Cookie tidak tersimpan | DevTools blocked reason: Domain, Secure, SameSite, browser policy |
| Cookie tersimpan tetapi tidak dikirim | Periksa URL, path, expiry, site context, credentials mode |
| document.cookie kosong | Periksa HttpOnly dan scope; bukan bukti cookie hilang |
| Cookie diterima tetapi login hilang | Periksa session lookup, expiry, instance, shared store |
| Login hilang setelah restart | Periksa persistence dan lifecycle process |
| Client IP/scheme salah | Bandingkan socket peer, proxy logs dan trusted forwarding config |
| Data privat muncul dari cache | Periksa cache policy dan cache key; cegah shared caching yang tidak sesuai |
| 400/431 atau koneksi ditutup | Periksa malformed fields, duplicate framing fields, header size limits |

```mermaid
flowchart TD
    A[Session bermasalah] --> B{Set-Cookie diterima?}
    B -->|Tidak| C[Periksa backend dan proxy]
    B -->|Ya| D{Cookie disimpan?}
    D -->|Tidak| E[Periksa attributes dan browser policy]
    D -->|Ya| F{Cookie dikirim?}
    F -->|Tidak| G[Periksa scope dan context]
    F -->|Ya| H{Session ditemukan?}
    H -->|Tidak| I[Periksa store, expiry, instance]
    H -->|Ya| J[Periksa authorization]
```

## 14. End-to-end lifecycle

1. Browser memproses URL dan menentukan origin, target, serta cookie yang memenuhi syarat.
2. DNS resolution dan koneksi TCP/TLS jika belum tersedia (HTTP/3 memakai QUIC).
3. Client membentuk HTTP message: method, target, headers, optional body.
4. Edge/proxy jika ada: TLS termination, parsing, routing, sanitasi forwarding fields, pemilihan upstream.
5. Backend parser menghasilkan request metadata dan body stream.
6. Aplikasi memvalidasi credential/session, authorization, menjalankan business logic dan mengakses data.
7. Backend membentuk response status, headers, optional Set-Cookie dan body.
8. Proxy meneruskan response; browser menerapkan cache/security policy dan memperbarui cookie jar.
9. Request berikutnya dapat membawa cookie yang sama meskipun koneksi atau backend berbeda.

DNS/TLS/TCP tidak selalu diulang setiap request. CDN cache dapat melayani response tanpa origin; proxy, load balancer, dan session store adalah pilihan arsitektur, bukan tahapan wajib.

## 15. Knowledge check

1. Siapa yang menyimpan cookie dari Set-Cookie? — Client/browser.
2. Content-Type vs Accept? — Format representasi aktual vs preferensi representasi response.
3. Apakah HttpOnly mencegah pengiriman cookie? — Tidak, membatasi akses API JavaScript.
4. Mengapa cookie sama tidak dikenali instance B? — Session store lokal terpisah.
5. Apakah X-Forwarded-For selalu terpercaya? — Tidak, tergantung trusted proxy boundary.
6. Apakah JWT menggantikan cookie? — Tidak, format token berbeda dari mekanisme storage/transport.
7. Apakah cookie terikat port? — Tidak.
8. Apakah logout cukup menghapus cookie? — Tidak jika session server masih valid dan credential sudah disalin.

**Indikator pemahaman:** mampu memprediksi headers yang diterima backend, membedakan socket peer dari forwarded IP, menjelaskan cookie scope dan lifecycle, serta membuktikan process isolation melalui eksperimen.

## 16. Referensi

- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)
- [RFC 9111 — HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html)
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html)
- [RFC 6265 — HTTP State Management Mechanism](https://www.rfc-editor.org/rfc/rfc6265.html) (fondasi; browser modern memiliki perkembangan tambahan)
- [RFC 7239 — Forwarded](https://www.rfc-editor.org/rfc/rfc7239.html)
- [MDN — HTTP Cookies](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies)
- [MDN — Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)
- [Node.js — HTTP](https://nodejs.org/api/http.html)
- [Nginx — Proxy Module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [OWASP — Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
- [OWASP — CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)

**Status:** materi tersedia; lab belum ditandai selesai. Berikutnya: HTTP Message Framing — bagaimana parser menemukan batas message dalam TCP byte stream.

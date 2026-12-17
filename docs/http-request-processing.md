# WEB-01.01 — HTTP Message & Request Processing

> Main Track: Web & Application Engineering | Supporting Track: Cybersecurity
>
> Security Mindset: diterapkan pada setiap materi melalui analisis data flow, trust boundary, asumsi, dan bukti.
>
> Roadmap aktif: `engineering-labs-roadmap.md`. Fondasi: Networking & Web Infrastructure.
>
> Prinsip: Depth over breadth. Mechanism over tools. Evidence over assumptions. Mastery over completion.

## 1. Tujuan dan batas pembelajaran

**Pertanyaan utama:** Apa yang sebenarnya terjadi ketika aplikasi menerima HTTP request, dan bagian mana dari request tersebut yang dapat dikendalikan oleh client?

Kita fokus pada satu mekanisme, bukan mengejar banyak vulnerability. Setelah materi ini, kamu diharapkan dapat menelusuri data dari HTTP message sampai menjadi input application logic, menjelaskan siapa yang membuat dan memproses setiap field, serta membedakan parsing, validation, authentication, dan authorization.

Materi sebelumnya menjelaskan cara request mencapai server: hostname, DNS, IP, TCP, TLS, HTTP, Nginx, reverse proxy, load balancer, CDN, WAF, caching, dan service discovery. Sekarang kita melihat apa yang terjadi setelah request mencapai aplikasi. Tidak perlu memasang ulang atau mengubah konfigurasi lab sebelumnya.

```text
Hostname -> DNS resolution -> IP address & routing
    -> TCP connection -> TLS handshake (if HTTPS)
    -> HTTP message -> Application processing
```

Diagram ini menggunakan HTTP/1.1 melalui TCP sebagai model awal. HTTP/2 juga umumnya berjalan melalui TCP, sedangkan HTTP/3 menggunakan QUIC melalui UDP. Koneksi yang telah dibangun dapat digunakan kembali; DNS, TCP dan TLS handshake tidak harus terjadi pada setiap request.

Lab memakai Node.js langsung melalui HTTP pada loopback. Kita belum memakai Nginx, TLS, browser security policy, atau Burp Suite agar dapat mengisolasi mekanisme yang sedang dipelajari. Semua pengujian menggunakan data dummy dan endpoint lokal milik sendiri.

## 2. HTTP dari perspektif security

Misalnya pengguna mengakses `https://shop.example.com/products?id=10`. Browser menampilkan halaman atau data produk. Di balik tampilan itu, client membentuk request yang membawa data ke server. Server menginterpretasikan data dan menentukan tindakan.

```text
Client / Browser
    | HTTP message (bytes)
    v
HTTP parser                  [syntax and message framing]
    | method, target, headers, body stream
    v
Application parsers          [URL, JSON, form, etc.]
    | structured input
    v
Validation / Authentication / Authorization
    | accepted operation, if allowed
    v
Business logic
    | database query, file operation, HTTP call, etc.
    v
HTTP response
```

Data dari client sudah melewati trust boundary ketika memasuki sistem. Parser tidak otomatis menjadikan data tepercaya. Salah satu akar web vulnerability adalah aplikasi menggunakan data tersebut dengan asumsi yang salah tentang identitas, hak akses, struktur, atau maknanya.

## 3. HTTP Message

Secara literal, *message* berarti pesan. HTTP Message adalah data yang dipertukarkan antara HTTP client dan HTTP server sesuai aturan HTTP. HTTP merupakan **protocol**, bukan program atau process. Browser, curl, Nginx, dan Node.js adalah software yang mengimplementasikan protocol tersebut.

| Jenis | Pengirim | Penerima | Tujuan |
|---|---|---|---|
| Request | HTTP client | HTTP server | Menyampaikan permintaan terhadap resource |
| Response | HTTP server | HTTP client | Menyampaikan hasil pemrosesan |

Client/server adalah peran dalam suatu koneksi. Nginx sebagai reverse proxy dapat berperan sebagai server terhadap browser, tetapi sebagai client terhadap backend.

### 3.1 Struktur request HTTP/1.1

```http
POST /orders?source=web HTTP/1.1
Host: shop.lab.test
Content-Type: application/json
Content-Length: 30
Cookie: session=demo123

{"product_id":10,"quantity":2}
```

```text
Request line
    |-- Method: POST
    |-- Request target: /orders?source=web
    `-- HTTP version: HTTP/1.1
Header section
    |-- Host
    |-- Content-Type
    |-- Content-Length
    `-- Cookie
Empty line (CRLF)
Optional message body
```

**Request line** menentukan method, target, dan versi protokol. Method menyatakan semantik operasi yang diminta, tetapi tidak menjalankan operasi sendiri. Misalnya `DELETE /products/10` tidak otomatis menghapus file atau row database. Handler aplikasi yang mengimplementasikan operasi tersebut.

**Request target** pada contoh adalah origin-form, yaitu path dan optional query. HTTP/1.1 juga memiliki bentuk lain, misalnya absolute-form pada forward proxy, authority-form untuk CONNECT, dan asterisk-form. Lab ini fokus pada origin-form.

**Headers** membawa metadata pesan dan instruksi pemrosesan. Contohnya `Host` membantu pemilihan virtual host, `Content-Type` menyatakan representasi content, dan `Cookie` membawa cookie yang dikirim client. Nilai header bukan otomatis bukti kebenaran klaimnya.

**Empty line** memisahkan header section dari body. Dalam HTTP/1.1, line ending adalah CRLF, yaitu Carriage Return (`\r`, byte 0x0D) dan Line Feed (`\n`, byte 0x0A). Akhir header section pada wire ditandai dengan `\r\n\r\n`.

```text
POST /orders HTTP/1.1\r\n
Host: shop.lab.test\r\n
Content-Type: application/json\r\n
Content-Length: 30\r\n
\r\n
{"product_id":10,"quantity":2}
```

Notasi `\r\n` di sini merepresentasikan byte CR dan LF, bukan empat karakter literal. Tampilan Markdown menggunakan baris baru agar mudah dibaca.

**Message body** membawa data yang akan diproses penerima. HTTP tidak mengetahui bahwa `product_id` adalah identitas produk atau `quantity` adalah jumlah pembelian. Application logic yang memberi makna.

Parser menentukan batas body berdasarkan aturan **message framing** (mekanisme penentuan batas pesan), misalnya `Content-Length` atau `Transfer-Encoding` pada HTTP/1.1. `Content-Length` menghitung byte, bukan jumlah karakter JavaScript. Body JSON ringkas di atas berukuran 30 byte UTF-8, tanpa newline tambahan. Pada contoh ini tidak ada transfer coding.

`Content-Type: application/json` hanya menyatakan representasi yang dikirim; tidak membuktikan bahwa body valid sebagai JSON.

### 3.2 Struktur response HTTP/1.1

```http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 11

{"ok":true}
```

Response terdiri dari status line, header section, baris kosong, dan body jika diizinkan oleh semantik dan framing pesan. Contoh body di atas berukuran 11 byte.

| Field | Fungsi |
|---|---|
| `HTTP/1.1` | Versi protocol |
| `200` | Status code |
| `OK` | Reason phrase (tidak menjadi dasar utama interpretasi status) |
| `Content-Type` | Representasi content |
| `Content-Length` | Panjang content dalam byte pada contoh ini |
| Body | Data hasil pemrosesan |

Status `200` bukan bukti bahwa authorization sudah benar. Begitu pula `403` tidak menjelaskan dengan sendirinya komponen yang menolak request: bisa aplikasi, proxy, atau WAF. Harus ada bukti tambahan dari body, log, dan perilaku sistem.

> HTTP mengatur pertukaran message. Application logic menentukan makna dan tindakan terhadap message tersebut.

## 4. Parsing: dari byte menjadi data terstruktur

*Parsing* berarti menguraikan data berdasarkan aturan sintaks menjadi representasi terstruktur yang dapat digunakan program. Parsing dilakukan di beberapa tempat, bukan hanya satu kali.

```text
GET /products?id=10 HTTP/1.1\r\nHost: shop.lab.test\r\n\r\n
    |
    | HTTP parser (Node.js runtime)
    v
req.method = "GET"
req.url = "/products?id=10"
req.headers.host = "shop.lab.test"
    |
    | URL parser (application code calls new URL())
    v
pathname = "/products"
searchParams.get("id") = "10"
```

| Mekanisme | Input | Output | Siapa yang menjalankan? |
|---|---|---|---|
| HTTP parsing | HTTP message bytes | Method, target, headers, body stream | HTTP implementation, misalnya Node.js |
| URL parsing | String request target | Path, query, dan komponen URL | Application / framework |
| Body collection | Readable Stream | Buffer berisi byte content | Application / framework |
| Text decoding | Buffer | JavaScript string | Application / framework |
| JSON parsing | JSON text | JavaScript value | Application / framework |
| Validation | Structured data | Diterima atau ditolak berdasarkan aturan | Application / policy |

`node:http` menyediakan `IncomingMessage` (`req`) dan `ServerResponse` (`res`). Ia tidak otomatis menghasilkan `req.body` berupa JSON object atau `req.query` seperti framework tertentu. Application code harus membaca body, menginterpretasikan formatnya, dan melakukan validation.

### 4.1 Parsing bukan validation

```json
{"quantity":-10}
```

JSON ini valid secara sintaks. Namun, jika pembelian mengharuskan quantity berupa bilangan bulat positif, data tersebut tidak valid secara bisnis.

```javascript
const data = JSON.parse('{"quantity":-10}');
const valid = Number.isInteger(data.quantity) && data.quantity > 0;
// valid === false
```

Parsing menjawab: **apakah data dapat diinterpretasikan?** Validation menjawab: **apakah data memenuhi aturan yang diharapkan?** Authentication menentukan identitas, authorization menentukan apakah identitas itu berhak melakukan operasi. Bahkan input yang valid secara sintaks dan bisnis belum tentu boleh digunakan oleh user tertentu.

## 5. Client-controlled input dan trust boundary

*Client-controlled input* adalah input yang dapat ditentukan atau dipengaruhi client. *Trust boundary* adalah batas antara komponen dengan tingkat kepercayaan berbeda.

```text
External / untrusted client
    | method, path, query, header, cookie, body
----+----------------------- trust boundary
    v
Server-side processing
    | parse, validate, authenticate, authorize
    v
Business logic / resource access
```

| Informasi | Asal | Implikasi |
|---|---|---|
| Method | HTTP client | Handler harus memeriksa method yang didukung |
| Path / query | HTTP client | Input harus diparsing dan divalidasi |
| Headers | Client atau perantara | Tidak otomatis tepercaya |
| Cookie | Dikirim kembali oleh client | Session/token harus diverifikasi |
| Body | HTTP client | Format, ukuran, dan nilai harus diperiksa |
| PID | Process server | Bukan field request dari client |
| TCP peer address | Metadata socket dari OS | Alamat peer langsung, bukan bukti identitas user |
| Verified user identity | Hasil authentication | Bergantung pada validitas mekanisme autentikasi |

Browser membatasi JavaScript dalam mengatur beberapa header dan cookie. HTTP client lain seperti curl dapat membentuk banyak field sendiri. Proxy juga dapat mengubah header sebelum request sampai ke backend.

Misalnya client mengirim `X-User-Role: admin`. Nilai tersebut adalah **claimed role**, bukan **verified role**. Application code tidak boleh menggunakan klaim tersebut sebagai bukti hak administrator. Cookie yang awalnya dibuat server melalui `Set-Cookie` pun perlu diverifikasi ketika dikirim kembali oleh client.

HTTPS tidak mengubah prinsip ini. TLS melindungi komunikasi dan mengautentikasi peer sesuai konfigurasi (misalnya server certificate). Client masih dapat mengirim data yang tidak sesuai aturan aplikasi.

| Mekanisme | Pertanyaan |
|---|---|
| TLS | Apakah komunikasi terlindungi dan peer yang dipersyaratkan terverifikasi? |
| Parsing | Apakah data dapat diinterpretasikan? |
| Validation | Apakah data memenuhi aturan? |
| Authentication | Siapa pengguna atau pihak yang berkomunikasi? |
| Authorization | Apakah pihak tersebut berhak melakukan operasi? |

## 6. Lab inti — Observe HTTP Request Processing

### Tujuan dan prerequisites

Buktikan bagaimana HTTP client mengirim byte, Node.js mem-parsing message, application code mengumpulkan body dan menghasilkan struktur data. Amati mana informasi dari client, dan mana metadata server.

Gunakan Linux, Node.js 22 (atau versi yang mendukung API yang dipakai), curl, ss, dan opsional tcpdump/jq. Tidak ada npm dependency. Seluruh koneksi hanya pada loopback `127.0.0.1:9400`, HTTP/1.1 tanpa TLS.

Dari root repository `engineering-labs`:

> Penamaan direktori mengikuti roadmap terbaru: `web-application/`. Jika lab sudah berada di direktori lama, gunakan lokasi yang sudah ada atau pindahkan/rename secara manual terlebih dahulu; tidak perlu membuat ulang `app.js` maupun mengulang lab. Perubahan dokumen ini tidak memindahkan file pada repository lokal.

```bash
mkdir -p web-application/http-deep-dive
cd web-application/http-deep-dive
node --version
curl --version
sudo ss -ltnp '( sport = :9400 )'
```

`ss -ltnp`: tampilkan listening (`-l`) TCP (`-t`) socket, port numerik (`-n`), dan process terkait (`-p`). Filter `sport` membatasi local port. Jika ada listener, identifikasi process terlebih dahulu; jangan menghentikan service lain sembarangan.

```text
engineering-labs/
├── engineering-labs-roadmap.md
└── web-application/
    └── http-deep-dive/
        ├── app.js
        └── http-request-processing.md (optional documentation location)
```

### Arsitektur dan data flow

```text
curl                         Node.js process
127.0.0.1:<ephemeral port> -> 127.0.0.1:9400
            TCP + HTTP/1.1       |
                                 v
                             HTTP parser
                                 |
                             IncomingMessage (req)
                                 |
                             URL / body / JSON parsing
                                 |
                             ServerResponse (res)
            HTTP response <------+
```

### Implementasi: `app.js`

Buat file `app.js`. File ini dibuat oleh kita, dibaca dan dijalankan runtime Node.js, bukan Nginx. Ia menyediakan server inspeksi, bukan endpoint bisnis atau authorization system.

```javascript
const http = require('node:http');

const HOST = '127.0.0.1';
const PORT = 9400;
const MAX_BODY_SIZE = 64 * 1024;

const server = http.createServer(async (req, res) => {
    const chunks = [];
    let receivedBytes = 0;

    try {
        const url = new URL(req.url, 'http://localhost');

        for await (const chunk of req.iterator({ destroyOnReturn: false })) {
            receivedBytes += chunk.length;

            if (receivedBytes > MAX_BODY_SIZE) {
                res.writeHead(413, {
                    'Connection': 'close',
                    'Content-Type': 'text/plain'
                });
                res.end('Content Too Large');
                return;
            }

            chunks.push(chunk);
        }

        const body = Buffer.concat(chunks);
        const bodyText = body.toString('utf8');

        let parsedJson = null;
        let jsonParseError = null;

        const contentType = req.headers['content-type'] || '';

        if (contentType.split(';')[0].trim().toLowerCase() === 'application/json') {
            try {
                parsedJson = JSON.parse(bodyText);
            } catch (error) {
                jsonParseError = error.message;
            }
        }

        const data = {
            request: {
                method: req.method,
                target: req.url,
                httpVersion: req.httpVersion,
                pathname: url.pathname,
                query: [...url.searchParams.entries()]
            },
            headers: req.headers,
            rawHeaders: req.rawHeaders,
            body: {
                length: body.length,
                text: bodyText,
                parsedJson,
                jsonParseError
            },
            socket: {
                remoteAddress: req.socket.remoteAddress,
                remotePort: req.socket.remotePort,
                localAddress: req.socket.localAddress,
                localPort: req.socket.localPort
            },
            process: {
                pid: process.pid
            }
        };

        console.log(JSON.stringify(data, null, 2));

        res.writeHead(200, {
            'Content-Type': 'application/json',
            'Cache-Control': 'no-store'
        });
        res.end(JSON.stringify(data, null, 2));
    } catch (error) {
        if (!res.headersSent && !res.destroyed) {
            res.writeHead(400, { 'Content-Type': 'text/plain' });
            res.end('Bad Request');
        }
        console.error(error.message);
    }
});

server.listen(PORT, HOST, () => {
    console.log(`Listening on http://${HOST}:${PORT}`);
});
```

Catatan revisi kecil dari materi chat: memakai `req.iterator({ destroyOnReturn: false })` agar `return` dini ketika melewati batas body tidak otomatis menghancurkan request stream oleh iterator sebelum response 413 dapat dikirim. Koneksi diminta ditutup melalui header `Connection: close`. Ini tetap contoh lab, bukan jaminan response 413 selalu diterima ketika jaringan atau client memutus koneksi.

### Cara menjalankan

```bash
node --check app.js
node app.js
```

Expected output:

```text
Listening on http://127.0.0.1:9400
```

Biarkan server berjalan pada terminal pertama. Gunakan terminal kedua untuk curl. `node --check` hanya memeriksa sintaks, bukan keberhasilan runtime.

## 7. Memahami setiap bagian source code

### 7.1 `node:http`, `createServer`, dan `listen`

`require('node:http')` memuat built-in HTTP module Node.js. Tidak perlu `npm install`. `http.createServer()` membuat HTTP server dan mendaftarkan callback sebagai request handler. Kernel menyediakan transport socket; Node.js menangani HTTP parsing di user space. Saat request line dan header section selesai diproses, runtime dapat memanggil handler meskipun body masih datang.

| Object / field | Fungsi |
|---|---|
| `req` | `IncomingMessage`, representasi request dan Readable Stream untuk body |
| `res` | `ServerResponse`, membentuk dan mengirim response |
| `server.listen(PORT, HOST)` | Meminta server mulai mendengarkan koneksi pada alamat dan port |
| `process.pid` | PID process Node.js, bukan nilai input client |

`127.0.0.1` membatasi listener pada loopback IPv4. Jangan menggantinya menjadi `0.0.0.0` untuk server inspeksi ini karena dapat membuka akses dari interface lain.

### 7.2 `new URL(req.url, 'http://localhost')`

HTTP parser menyediakan `req.url` sebagai string request target. `new URL()` mem-parsing string tersebut menggunakan base URL ketika target relatif.

```javascript
const url = new URL('/products?id=10&category=computer', 'http://localhost');
console.log(url.pathname);                    // /products
console.log(url.searchParams.get('id'));      // "10" (string)
console.log(url.searchParams.get('category')); // "computer"
```

Base URL tersebut hanya membantu parsing, bukan destination baru. Tidak terjadi DNS lookup, TCP connection, atau HTTP request akibat pemanggilan `new URL()` sendiri. Ia juga bukan mekanisme untuk memverifikasi Host header atau memastikan URL aman. Detail normalisasi path dan encoding dipelajari pada sesi berikutnya.

`[...url.searchParams.entries()]` mengubah iterator pasangan key/value menjadi array. Pendekatan ini juga mempertahankan parameter dengan nama sama, sehingga tidak menyembunyikan informasi saat inspeksi.

### 7.3 Stream, chunk, Buffer, dan decoding

*Stream* adalah abstraksi pemrosesan data bertahap. *Chunk* adalah bagian data yang diberikan kepada consumer stream. *Buffer* adalah representasi byte di Node.js.

```text
Network / TCP byte stream
       |
       v
Node.js HTTP parser (framing)
       |
       v
Readable Stream (req)
       | chunk 1: {"product_
       | chunk 2: id":10,
       | chunk 3: "quantity":2}
       v
Buffer.concat(chunks) -> 30 bytes
       |
       | toString('utf8')
       v
JSON text -> JSON.parse() -> JavaScript object
```

Batas chunk hanya ilustrasi. Chunk tidak harus sama dengan satu TCP packet, satu field JSON, atau satu HTTP chunk dalam transfer coding. Runtime dan OS melakukan buffering. Parser HTTP telah menangani message framing sebelum body diberikan pada aplikasi; body tersebut bukan salinan semua byte HTTP message.

`for await` menunggu data stream secara asynchronous, tidak berarti seluruh body tersedia sekaligus. `chunk.length` di sini adalah jumlah byte Buffer. `MAX_BODY_SIZE = 64 * 1024` membatasi body yang dikumpulkan menjadi 65.536 byte (64 KiB). Ketika batas dilampaui, lab mencoba mengembalikan 413. Tanpa pembatasan, pengumpulan body tanpa batas dapat menghabiskan memory. Production juga membutuhkan timeout, batas concurrency, dan strategi streaming.

`Buffer.concat()` menggabungkan byte. `toString('utf8')` melakukan decoding byte menjadi string (byte UTF-8 tidak valid dapat menjadi replacement character). `JSON.parse()` menginterpretasikan sintaks JSON menjadi value, tidak selalu object: hasil juga dapat berupa array, string, number, boolean, atau null.

### 7.4 Content-Type dan JSON parse error

`req.headers['content-type']` membaca header yang diterima. `split(';')[0].trim().toLowerCase()` mengambil media type dan mengabaikan parameter seperti `charset=utf-8` untuk pemilihan parser sederhana. Bila media type `application/json`, kita memanggil `JSON.parse()`.

`parsedJson` dan `jsonParseError` sengaja disimpan terpisah. JSON literal `null` adalah hasil parsing yang sah bila error tetap `null`; jangan menyimpulkan parsing gagal hanya karena value hasilnya null. Bila media type bukan JSON, parser tidak dipanggil sama sekali.

Server inspeksi mengembalikan 200 untuk menampilkan hasil observasi meskipun JSON invalid. API bisnis biasa perlu menolak JSON invalid (umumnya 400) dan dapat memakai 415 untuk content type yang tidak didukung.

### 7.5 `req.headers` vs `req.rawHeaders`

| Field | Bentuk | Fungsi |
|---|---|---|
| `req.headers` | Object | Nama header lowercase dan nilai yang diproses menurut aturan Node.js |
| `req.rawHeaders` | Array bergantian nama dan nilai | Mengamati urutan dan kapitalisasi nama header yang dipertahankan parser |

Contoh: `['Host', '127.0.0.1:9400', 'X-Lab', 'demo']`. `rawHeaders` bukan raw packet atau salinan byte seluruh HTTP request. Header duplikat dapat ditangani berbeda oleh representasi `headers`; detail tersebut akan dibahas saat HTTP headers dan framing.

### 7.6 Socket metadata dan response

`req.socket.remoteAddress` dan `remotePort` menunjukkan peer TCP langsung; `localAddress` dan `localPort` menunjukkan endpoint lokal yang menerima koneksi. Dengan proxy, peer langsung biasanya proxy. Nilai `X-Forwarded-For` adalah bagian HTTP message, bukan metadata TCP.

`res.writeHead(200, ...)` menetapkan status dan headers. `res.end()` mengakhiri pengiriman response. `JSON.stringify()` melakukan serialisasi JavaScript value menjadi JSON text; ini bukan encryption. `Cache-Control: no-store` meminta HTTP cache agar tidak menyimpan response. Lab mencetak dan mengembalikan seluruh input agar mudah diamati; jangan memasukkan credential asli.

## 8. Experiment 1 — GET request dan URL parsing

Di terminal kedua:

```bash
curl -v 'http://127.0.0.1:9400/products?id=10&category=computer'
```

URL diberi quote agar shell tidak menginterpretasikan `&` sebagai operator shell. `-v` menampilkan informasi koneksi dan HTTP message dari perspektif curl. Baris dengan awalan `>` adalah data request, sedangkan `<` adalah response headers; penanda itu bukan byte HTTP yang dikirim.

Contoh request (disederhanakan):

```http
GET /products?id=10&category=computer HTTP/1.1
Host: 127.0.0.1:9400
User-Agent: curl/...
Accept: */*
```

Potongan response yang diharapkan:

```json
{
  "request": {
    "method": "GET",
    "target": "/products?id=10&category=computer",
    "httpVersion": "1.1",
    "pathname": "/products",
    "query": [["id", "10"], ["category", "computer"]]
  }
}
```

**Observation:** query parameter `id` adalah string `"10"`, bukan number `10`. HTTP dan URL parser tidak mengetahui tipe data yang diperlukan oleh aplikasi. Jika handler membutuhkan integer, handler perlu melakukan konversi serta memeriksa format dan rentang nilai.

Coba prediksi sebelum melakukan perubahan: apakah mengubah `id=10` menjadi `id=20` mengubah PID server, path, atau hanya query value? Buktikan menggunakan response dan log. Tidak ada database pada lab ini sehingga perubahan `id` tidak berarti data produk benar-benar diakses.

## 9. Experiment 2 — POST request dan JSON body

```bash
curl -v http://127.0.0.1:9400/orders \
  -H 'Content-Type: application/json' \
  -d '{"product_id":10,"quantity":2}'
```

`-H` menambahkan header. `-d` memberikan data body dan, pada contoh ini, membuat curl menggunakan POST secara default. curl menghitung panjang body; kita tidak perlu menentukan `Content-Length` sendiri.

Expected request (headers lain dihilangkan):

```http
POST /orders HTTP/1.1
Host: 127.0.0.1:9400
Content-Type: application/json
Content-Length: 30

{"product_id":10,"quantity":2}
```

Potongan response yang diharapkan:

```json
{
  "body": {
    "length": 30,
    "text": "{\"product_id\":10,\"quantity\":2}",
    "parsedJson": {"product_id":10,"quantity":2},
    "jsonParseError": null
  }
}
```

`body.text` adalah string JSON; backslash pada output di atas adalah escaping saat string direpresentasikan dalam JSON response. `body.parsedJson` berisi value hasil parsing. Field `product_id` dan `quantity` sekarang memiliki tipe number karena sintaks JSON menyatakan keduanya sebagai number.

### Failure experiment A — Content-Type bukan bukti validitas

```bash
curl -i http://127.0.0.1:9400/orders \
  -H 'Content-Type: application/json' \
  -d 'hello'
```

Expected: HTTP 200 (khusus server inspeksi), `body.length = 5`, `body.text = "hello"`, `body.parsedJson = null`, dan `jsonParseError` berisi pesan error. Pesan spesifik bergantung pada versi Node.js.

HTTP parser menerima request yang valid secara sintaks HTTP, tetapi JSON parser menolak content. Keduanya memeriksa struktur yang berbeda.

### Failure experiment B — JSON valid, nilai bisnis tidak valid

```bash
curl -s http://127.0.0.1:9400/orders \
  -H 'Content-Type: application/json' \
  -d '{"quantity":-10}'
```

Expected: `parsedJson.quantity` bernilai `-10` dan `jsonParseError` bernilai null. Server belum menerapkan business validation. Tidak ada order sungguhan yang dibuat; status 200 bukan bukti bahwa jumlah negatif boleh digunakan pada aplikasi toko.

### Observation tambahan — deklarasi representasi menentukan parser

Kirim JSON text yang sama dengan media type `text/plain`:

```bash
curl -s http://127.0.0.1:9400/orders \
  -H 'Content-Type: text/plain' \
  -d '{"quantity":2}'
```

Expected: body masih diterima, tetapi parser JSON pada lab tidak dijalankan. `parsedJson` dan `jsonParseError` keduanya null. HTTP tidak memilih JSON parser secara otomatis; kode aplikasi kita yang membuat keputusan tersebut.

### Failure experiment C — batas ukuran body

Opsional, hanya terhadap listener lokal lab:

```bash
node -e "process.stdout.write('a'.repeat(65537))" \
  | curl -i http://127.0.0.1:9400/orders \
      -H 'Content-Type: text/plain' --data-binary @-
```

`--data-binary @-` membaca byte dari stdin tanpa menghapus newline. Generator Node.js menghasilkan 65.537 byte, satu byte lebih besar dari batas 64 KiB. Expected: `413 Content Too Large` (reason phrase dapat berbeda) dan koneksi ditutup. Ini adalah pembatasan body pada lab, bukan simulasi load test atau DoS.

## 10. Experiment 3 — Client-controlled headers

Bandingkan request normal:

```bash
curl -s http://127.0.0.1:9400/products
```

Dengan request yang membawa custom headers:

```bash
curl -s http://127.0.0.1:9400/products \
  -H 'X-User-Role: admin' \
  -H 'X-Forwarded-For: 10.0.0.50'
```

Potongan response yang diharapkan (header dan socket field lain tidak ditampilkan):

```json
{
  "headers": {
    "host": "127.0.0.1:9400",
    "x-user-role": "admin",
    "x-forwarded-for": "10.0.0.50"
  },
  "socket": {
    "remoteAddress": "127.0.0.1"
  }
}
```

```text
HTTP header: X-Forwarded-For = 10.0.0.50   [claim in message]
TCP socket:  remoteAddress  = 127.0.0.1  [immediate transport peer]
```

Mengubah header tidak mengubah source IP koneksi TCP. Pada lab reverse proxy sebelumnya, backend melihat peer proxy. Proxy yang tepercaya dapat memberikan forwarding metadata, tetapi backend harus memiliki kebijakan trust yang benar: siapa proxy yang dipercaya, siapa yang dapat mengakses backend, dan bagaimana header dari client dihapus atau ditimpa di trust boundary.

Begitu juga `X-User-Role: admin` bukan bukti authorization. Lab hanya memantulkan data; tidak ada fitur admin atau resource terlindungi yang dapat diakses. Mengubah header saja tidak membuktikan vulnerability.

## 11. Experiment 4 — HTTP message pada network layer

Pada terminal ketiga:

```bash
sudo tcpdump -i lo -nn -A 'tcp port 9400'
```

| Argument | Fungsi |
|---|---|
| `-i lo` | Mengamati loopback interface |
| `-nn` | Menampilkan IP dan port numerik tanpa name resolution |
| `-A` | Menampilkan representasi ASCII byte packet |
| `tcp port 9400` | Filter traffic TCP dengan source atau destination port 9400 |

Kirim request dari terminal kedua:

```bash
curl -i 'http://127.0.0.1:9400/products?id=10'
```

Cari informasi berikut pada capture (ilustrasi, bukan output aktual):

```http
GET /products?id=10 HTTP/1.1
Host: 127.0.0.1:9400
User-Agent: curl/...
Accept: */*
```

`tcpdump -A` menampilkan packet, bukan HTTP stream yang selalu sudah direassembly. Message dapat terpotong pada beberapa packet. Karena menggunakan HTTP tanpa TLS, sebagian atau seluruh HTTP text dapat terbaca langsung. Jika menggunakan HTTPS, application data tidak terlihat sebagai HTTP plaintext pada capture jaringan biasa.

Bandingkan representasi data:

| Observation point | Data yang terlihat |
|---|---|
| `curl -v` | Request/response dari perspektif client |
| `tcpdump` | Byte pada network interface dan TCP metadata |
| `req.method`, `req.url`, `req.headers` | Hasil parsing Node.js |
| `url.pathname`, `url.searchParams` | Hasil URL parsing pada application code |
| `body.text`, `body.parsedJson` | Hasil decoding dan JSON parsing bila relevan |

Hentikan packet capture menggunakan `Ctrl+C`. Alternatif tanpa root permission:

```bash
curl --trace-ascii - 'http://127.0.0.1:9400/products?id=10'
```

`--trace-ascii -` menampilkan trace curl ke stdout, bukan capture packet dari interface. Trace dapat memuat secret jika request membawa credential; gunakan dummy data saja.

## 12. End-to-end lifecycle

```text
CLIENT
  | construct HTTP message
  v
TCP byte stream
  |
  v
Operating system / socket
  | deliver bytes to Node.js
  v
NODE.JS HTTP parser
  | parse request line, headers, framing
  | emit IncomingMessage (req)
  v
APPLICATION handler
  | URL parsing
  | collect body stream into Buffer
  | decode UTF-8
  | parse JSON (if applicable)
  | validate input [not implemented in this inspection lab]
  | authenticate [not implemented]
  | authorize [not implemented]
  | execute business logic [not implemented]
  v
ServerResponse (res)
  | serialize response and write to socket
  v
TCP byte stream -> CLIENT
```

Tahapan aplikasi merupakan model konseptual, bukan urutan universal. Authentication dapat dilakukan sebelum membaca body seluruhnya, dan authorization dapat terjadi berulang pada berbagai resource. Nginx/CDN/WAF dapat mem-parsing request sebelum Node.js, tetapi tidak ada perantara pada lab ini.

## 13. Security Mindset — Data Flow, Trust Boundary & Cybersecurity

```text
Source (client-controlled data)
   -> Parsing / transformations
   -> Security checks
   -> Application logic
   -> Sink (operation consuming the data)
```

*Source* adalah asal data yang sedang dianalisis; *sink* adalah operasi yang menggunakan data, misalnya SQL query, filesystem access, atau HTTP client. Tidak semua sink berbahaya. Risiko muncul ketika aliran data dan mekanisme perlindungan gagal menegakkan aturan keamanan.

| Konsep saat ini | Hubungan dengan materi selanjutnya |
|---|---|
| Request target dan URL parsing | Routing, input normalization, path security |
| Client-controlled headers | Proxy trust, identity claims |
| Query dan body parsing | Input validation, injection prevention |
| Cookies | Authentication dan session management |
| Message framing | Konsistensi interpretasi antar HTTP implementation |
| Socket metadata | Network trust dan internal service communication |

Pertanyaan research: siapa yang menentukan input, siapa yang menginterpretasikannya, aturan apa yang seharusnya berlaku, apa bukti aturan tersebut ditegakkan, dan apa dampaknya bila tidak? Kemampuan mengubah nilai parameter, status code berbeda, atau response dari server inspeksi belum cukup untuk menyimpulkan vulnerability.

Tidak perlu mendalami semua topik pada tabel sekaligus. Main Track adalah Web & Application Engineering; Cybersecurity menjadi Supporting Track yang diperdalam saat diperlukan. Security mindset diterapkan pada kedua jalur, bukan sebagai kategori materi tersendiri. Pentesting dan bug bounty adalah bentuk penerapan kemampuan, bukan tujuan setiap lab. Seluruh security testing hanya dilakukan pada lab lokal atau scope yang secara eksplisit mengizinkan pengujian, dengan mengikuti program policy.

## 14. Troubleshooting berdasarkan layer

| Gejala | Layer / kemungkinan penyebab | Diagnosis dan solusi |
|---|---|---|
| `EADDRINUSE` saat `node app.js` | Socket bind, port telah digunakan | `ss -ltnp '( sport = :9400 )'`; identifikasi process atau gunakan port lab lain secara konsisten |
| `Connection refused` | TCP listener tidak tersedia pada endpoint | Periksa terminal Node.js, alamat dan port, serta `ss` |
| curl URL terpotong setelah `&` | Shell parsing | Gunakan quote di seluruh URL |
| HTTP 400 sebelum JSON inspeksi | HTTP syntax/framing atau handler error | Periksa `curl -v`, server log; bedakan HTTP parser dan JSON parser |
| HTTP 200 dengan `jsonParseError` | Content bukan JSON valid | Periksa `body.text` dan Content-Type; 200 sengaja dipakai oleh inspection server |
| `parsedJson: null`, error null | JSON literal null atau parser tidak dijalankan | Periksa body.text dan Content-Type |
| 413 | Body melebihi batas lab | Periksa panjang byte, bukan sekadar jumlah karakter |
| tcpdump tidak menampilkan HTTP text | Salah interface/filter, pesan tersebar, atau koneksi terenkripsi | Gunakan interface `lo`, port 9400, HTTP lokal; bandingkan dengan curl trace |

```bash
node --check app.js
sudo ss -ltnp '( sport = :9400 )'
curl -v http://127.0.0.1:9400/products
```

Jangan menyimpulkan penyebab dari status code saja. Periksa bukti pada layer yang relevan.

## 15. Local vs Production dan cleanup

| Lab | Production |
|---|---|
| HTTP loopback | Umumnya HTTPS, sering melalui proxy/CDN/WAF |
| Seluruh input dikembalikan dan dicetak | Redaction, logging policy, minimal disclosure |
| 64 KiB body dikumpulkan di memory | Batas ukuran, concurrency, timeout, streaming dan resource management |
| Tidak ada autentikasi atau authorization | Pemeriksaan identity dan resource access sesuai kebijakan |
| Parser sederhana untuk inspeksi | Schema validation, error handling, media type handling |
| Satu Node.js process | Deployment sesuai kebutuhan security dan reliability |

Jangan gunakan server inspeksi sebagai public endpoint. Jangan kirim token, password, session cookie, atau data pengguna asli. `Cache-Control: no-store` tidak menghapus data yang sudah dicetak ke terminal atau log.

Cleanup: hentikan `tcpdump` dan Node.js dengan `Ctrl+C` pada terminal masing-masing. Periksa listener kembali:

```bash
sudo ss -ltnp '( sport = :9400 )'
```

Tidak perlu mengubah atau menghentikan Nginx, menghapus certificate, atau menghentikan lab sebelumnya.

## 16. Understanding Check

Jawab dengan bahasa sendiri sebelum membuka kunci jawaban. Tidak perlu menambah materi jika konsep berikut belum jelas.

1. Apakah client mengirim JavaScript object secara langsung kepada Node.js? Jelaskan representasi data yang sebenarnya dikirim.
2. Apakah JSON yang berhasil diparsing pasti aman digunakan? Berikan contoh.
3. Jika `X-User-Role: admin` dikirim oleh client, apakah client otomatis menjadi administrator? Mengapa?
4. Apakah `new URL(req.url, 'http://localhost')` membuat DNS lookup atau koneksi HTTP baru? Apa fungsi base URL?
5. Apakah mengubah `X-Forwarded-For` otomatis mengubah TCP peer address? Apa yang berubah?

<details>
<summary>Kunci jawaban</summary>

1. Tidak. Client mengirim byte HTTP message, Node.js membentuk representasi request, kemudian aplikasi dapat mem-parsing content menjadi JavaScript value.
2. Tidak. Parsing memeriksa struktur; nilai seperti quantity negatif dapat valid sebagai JSON tetapi melanggar aturan bisnis. Authorization juga harus dilakukan terpisah.
3. Tidak. Header tersebut adalah klaim client, bukan hasil pemeriksaan identitas atau hak akses oleh server.
4. Tidak. `new URL()` hanya mem-parsing string; base URL dipakai untuk menyelesaikan target relatif.
5. Tidak. Header HTTP berubah, sedangkan metadata peer TCP berasal dari socket yang digunakan.

</details>

### Mastery checklist

- [ ] Saya dapat menjelaskan struktur request dan response tanpa menghafal command.
- [ ] Saya dapat membedakan HTTP parser, URL parser, body collection, decoding, JSON parser, dan validation.
- [ ] Saya dapat menelusuri asal header, query, body, socket metadata, dan PID.
- [ ] Saya dapat memprediksi hasil perubahan input sebelum mengirim request.
- [ ] Saya dapat menjelaskan hasil eksperimen dari log dan response, termasuk failure experiment.
- [ ] Saya dapat menjelaskan trust boundary dan mengapa HTTPS atau parsing tidak otomatis membuat input tepercaya.
- [ ] Saya dapat menjalankan dan menghentikan lab secara mandiri.

Status: materi telah diberikan. Checklist tidak otomatis menandai eksperimen selesai. Progres lab dicatat berdasarkan bukti pengamatan sendiri.

## 17. Referensi resmi

- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html) — message format, parsing, framing.
- [Node.js HTTP](https://nodejs.org/api/http.html) — IncomingMessage, ServerResponse, headers.
- [Node.js URL](https://nodejs.org/api/url.html) — WHATWG URL dan URLSearchParams.
- [Node.js Streams](https://nodejs.org/api/stream.html) — Readable Stream dan iterator.
- [Node.js Buffer](https://nodejs.org/api/buffer.html) — byte dan encoding.
- [curl manual](https://curl.se/docs/manpage.html) — verbose, trace, headers dan body.

Referensi ini adalah rujukan untuk belajar lebih lanjut; halaman eksternal tidak diperiksa ulang untuk penyusunan dokumen ini.

## 18. Verifikasi implementasi pada environment terisolasi

Source code `app.js` diekstrak dari dokumen ini dan dijalankan pada Node.js v22.16.0 dengan listener loopback port 9400. Pengujian menggunakan HTTP client Python untuk assertion dan curl untuk trace; process pengujian dihentikan setelah selesai.

| Pemeriksaan aktual | Hasil |
|---|---|
| `node --check` | Lulus |
| GET dan query parsing | Lulus: nilai query berupa string |
| POST JSON | Lulus: body 30 byte, field JSON number |
| JSON invalid | Lulus: parse error tercatat |
| Quantity negatif | Lulus: JSON valid, belum ada business validation |
| Content-Type `text/plain` | Lulus: JSON parser tidak dijalankan |
| Custom header dan socket metadata | Lulus: nilai header berubah, peer tetap loopback |
| Body 65.537 byte | Lulus: HTTP 413 |
| `curl --trace-ascii` | Lulus: request line teramati |

Packet capture dengan tcpdump belum dijalankan karena tool tersebut tidak tersedia pada environment pengujian. Eksperimen pada laptop pengguna tetap perlu dilakukan sendiri; contoh output dalam lab adalah expected output yang disederhanakan. Tidak ada klaim bahwa lab pengguna telah selesai.

## 19. Posisi materi dalam roadmap

Urutan berikut menunjukkan posisi historis materi dalam WEB-01. Roadmap aktif sekarang berada pada WEB-01.04 — HTTP Headers & Cookies; status penguasaan dan penyelesaian lab mandiri menunggu konfirmasi.

```text
WEB-01 — HTTP Deep Dive
├── HTTP Message & Request Processing     <- current lesson
├── URL, Path & Query String              <- next lesson
├── Encoding, Decoding & Normalization
├── HTTP Headers & Cookies
├── Content-Type & Body Parsing
├── HTTP Methods & Semantics
├── HTTP Message Framing
├── HTTP Connection Reuse
└── HTTP Proxy & Request Inspection
```

Materi setelah dokumen ini adalah URL, Path, Query String, dan URL Parsing: bagaimana URL diuraikan, bagian mana digunakan oleh DNS, TCP, TLS, HTTP, browser, dan aplikasi, serta mengapa perbedaan interpretasi dapat memengaruhi security. Browser DevTools dan Burp Suite diperkenalkan setelah memahami request dasar.

**Mental model:** Client mengirim data. Parser menginterpretasikan data. Application logic menentukan penggunaannya. Security controls menentukan apakah penggunaan tersebut diperbolehkan.

# WEB-01.02 — URL, Path, Query String & URL Parsing

> Main Track: Web & Application Engineering | Supporting Track: Cybersecurity  
> WEB-01: HTTP Deep Dive  
> Security Mindset: diterapkan pada setiap materi melalui analisis data flow, trust boundary, asumsi, dan bukti.  
> Prasyarat: [HTTP Message & Request Processing](http-request-processing.md), Networking Fundamentals, dan Web Infrastructure.  
> Prinsip: **Depth over breadth. Mechanism over tools. Evidence over assumptions.**

## 1. Tujuan pembelajaran

Pertanyaan utama: **ketika client mengakses sebuah URL, apakah seluruh URL dikirim kepada server? Siapa yang memproses setiap bagiannya, dan bagaimana aplikasi menentukan resource yang diminta?**

Pada materi sebelumnya, kita memahami bahwa client mengirim byte, HTTP parser menginterpretasikan HTTP message, dan application logic menentukan penggunaan data. Sekarang kita memperdalam salah satu input tersebut: URL dan HTTP request target.

Setelah materi ini, targetnya bukan menghafal semua bentuk URL atau vulnerability, melainkan mampu:

- Menjelaskan asal, fungsi, dan pihak yang menggunakan setiap bagian URL.
- Membedakan URL lengkap, request target, path, route, query parameter, dan filesystem path.
- Memprediksi hasil parsing, membuktikannya dengan Node.js dan curl, serta menjelaskan perbedaan raw input dengan parsed input.
- Menjelaskan mengapa parsing tidak sama dengan validation atau authorization, serta mengapa interpretasi yang konsisten penting bagi keamanan.

Lab ini menggunakan HTTP/1.1 langsung ke Node.js pada loopback. HTTPS, reverse proxy, dan browser dibahas secara konseptual; kita tidak perlu memasang infrastruktur baru. Pembahasan vulnerability hanya untuk memahami hubungan konsep, bukan untuk menguji sistem pihak lain.

## 2. Apa sebenarnya URL?

**URL (Uniform Resource Locator)** merupakan identifier yang menyediakan cara atau lokasi untuk mengakses resource.

| Istilah | Arti literal | Arti teknis |
|---|---|---|
| Uniform | Seragam | Mengikuti struktur dan aturan yang terstandardisasi |
| Resource | Sumber daya | Sesuatu yang dapat diidentifikasi, misalnya dokumen, halaman, atau layanan |
| Locator | Penunjuk lokasi | Memberikan informasi cara atau lokasi mengakses resource |

URI (*Uniform Resource Identifier*) adalah istilah yang lebih umum dalam RFC 3986 untuk identifier resource. URL merupakan kategori URI yang menyediakan cara menemukan resource. WHATWG URL Standard mendefinisikan model dan algoritma URL yang digunakan browser dan API `URL` modern. Fokus kita adalah URL HTTP(S), bukan seluruh jenis URI.

Contoh:

```text
https://shop.lab.test:443/products/10?category=computer#reviews
  │          │        │       │                │          │
  │          │        │       │                │          └─ Fragment
  │          │        │       │                └─ Query
  │          │        │       └─ Path
  │          │        └─ Explicit port
  │          └─ Hostname
  └─ Scheme
```

| Bagian | Nilai | Fungsi |
|---|---|---|
| Scheme | `https` | Menentukan skema akses resource |
| Hostname | `shop.lab.test` | Mengidentifikasi host tujuan |
| Port | `443` | Port layanan tujuan; default HTTPS jika tidak ditulis |
| Path | `/products/10` | Mengidentifikasi resource dalam konteks URL |
| Query | `category=computer` | Bagian non-hierarkis yang dapat digunakan aplikasi untuk memilih atau memproses resource |
| Fragment | `reviews` | Referensi bagian resource, digunakan pada sisi client |

Karakter `:`, `//`, `/`, `?`, dan `#` memiliki fungsi sintaks. Bukan berarti setiap URL memiliki seluruh komponen di atas. Dalam HTTP(S), path kosong biasanya diserialisasi sebagai `/`. Query dan fragment opsional; port bisa tersirat oleh scheme.

URL bukan HTTP request, bukan DNS record, dan bukan lokasi filesystem. URL memberikan informasi yang kemudian digunakan oleh beberapa komponen berbeda.

## 3. Siapa yang menggunakan setiap bagian URL?

Gunakan mental model berikut untuk sebuah koneksi HTTPS baru melalui TCP:

```text
Client input: https://shop.lab.test:443/products/10?category=computer#reviews
        |
        v
URL parser ---------------------> fragment disimpan pada sisi client
        |
        +-- hostname: shop.lab.test --> DNS resolver --> destination IP
        |
        +-- destination IP + effective port 443 --> TCP connection
        |
        +-- hostname + TLS configuration --> TLS handshake
        |
        +-- path + query + authority --> HTTP client
                                             |
                       GET /products/10?category=computer HTTP/1.1
                       Host: shop.lab.test
                                             |
                                             v
                                      TLS-protected data
                                             |
                                             v
                              TLS endpoint / HTTP server
                                             |
                                    HTTP parser / router
                                             |
                                     Application handler
                                             |
                                  Validation / authorization
                                             |
                                   Resource / database (optional)
                                             |
                                      HTTP response
                                             |
                                             v
                                 Browser renders resource
                                 and may interpret #reviews
```

Diagram menunjukkan tanggung jawab dan aliran data, bukan urutan eksekusi yang selalu wajib. Client dapat menggunakan DNS cache, koneksi yang sudah tersedia, proxy, atau HTTP/3 melalui QUIC, bukan TCP.

| Komponen | Data yang digunakan | Yang tidak menjadi tanggung jawabnya |
|---|---|---|
| URL parser | URL/reference dan base URL jika perlu | Tidak melakukan network request hanya karena parsing |
| DNS resolver | Hostname, misalnya `shop.lab.test` | Tidak mencari path, produk, atau query aplikasi |
| IP routing | Destination IP | Tidak memilih application route |
| TCP | IP dan port | Tidak memahami HTTP path atau query |
| TLS | Identitas peer, security parameters; hostname dapat dipakai untuk SNI dan verifikasi sertifikat | Tidak memvalidasi business input |
| HTTP client | Method, authority, path, query, header, body | Tidak menentukan hak akses pengguna |
| Application router | Method dan path, sesuai desain router | Tidak otomatis membuktikan ownership resource |
| Application logic | Parameter dan data yang relevan | Harus memvalidasi dan memeriksa akses menurut policy |
| Browser | URL, response, dan fragment | Fragment tidak otomatis dikirim sebagai request target |

**Mengapa DNS tidak membutuhkan port dan path?** DNS resolution pada contoh ini mencari alamat IP untuk hostname. Port dipilih client berdasarkan URL/scheme; path menentukan target pada application layer. Ada jenis record DNS lain yang dapat membawa informasi layanan, tetapi itu bukan mekanisme lookup HTTP(S) biasa yang sedang kita pelajari.

**Mengapa TLS membutuhkan hostname?** Client biasanya memverifikasi sertifikat terhadap hostname yang ingin diakses, dan dapat menggunakan SNI untuk membantu server memilih konfigurasi TLS. Ini berbeda dari pemilihan virtual host berdasarkan HTTP `Host` atau `:authority` setelah komunikasi HTTP dimulai. SNI tidak selalu tersedia, misalnya pada koneksi tertentu menggunakan IP literal.

HTTPS melindungi data HTTP dalam transit antara TLS endpoints. Itu tidak membuat path atau parameter yang berasal dari client menjadi tepercaya secara bisnis.

## 4. Hostname, Host, Authority, dan Origin

Gunakan URL `https://shop.lab.test:8443/products/10`.

| Istilah | Nilai | Konteks |
|---|---|---|
| Scheme | `https` | URL scheme |
| Hostname | `shop.lab.test` | Nama host (dalam API URL, dapat pula berupa IP literal) |
| Host | `shop.lab.test:8443` | Properti `url.host` pada WHATWG URL API: hostname dan non-default port jika ada |
| Authority | `shop.lab.test:8443` | Bagian authority dalam sintaks URL; secara umum dapat mencakup userinfo, host, dan port |
| Port | `8443` | Port eksplisit non-default |
| Origin | `https://shop.lab.test:8443` | Identitas origin untuk HTTP(S) |

Istilah *host* dapat memiliki arti berbeda menurut konteks. Dalam tabel ini, `url.host` merujuk khusus pada WHATWG URL API, bukan definisi generik host dalam RFC atau sebuah mesin fisik. HTTP `Host` header membawa host dan port jika relevan, bukan userinfo.

### 4.1 Browser origin dan Same-Origin Policy

Origin secara literal berarti asal. Dalam browser security model, origin HTTP(S) ditentukan oleh kombinasi **scheme + host + effective port**. Origin menjadi dasar bagi banyak aturan isolasi antar-resource web.

Bandingkan dengan origin `https://shop.lab.test` (effective port 443):

| URL | Same origin? | Alasan |
|---|---|---|
| `https://shop.lab.test/products` | Ya | Path berbeda, origin sama |
| `https://shop.lab.test/orders?status=paid` | Ya | Query tidak termasuk origin |
| `https://shop.lab.test:443` | Ya | Effective port sama |
| `https://shop.lab.test:8443` | Tidak | Port berbeda |
| `http://shop.lab.test` | Tidak | Scheme berbeda |
| `https://api.lab.test` | Tidak | Host berbeda |

Dua hostname dapat menunjuk IP yang sama tetapi tetap memiliki origin berbeda. Sebaliknya, IP yang berubah karena load balancing tidak otomatis mengubah origin URL.

Same-Origin Policy (SOP) adalah mekanisme browser yang membatasi interaksi lintas origin tertentu. CORS memungkinkan server menyatakan izin pembacaan response lintas origin oleh browser dalam kondisi tertentu. Keduanya bukan pengganti server-side authorization. Kita akan membahasnya pada WEB-02.

**Jangan tertukar:** origin dalam browser security model adalah identitas keamanan; origin server dalam arsitektur CDN adalah backend/source yang menyediakan konten untuk edge.

## 5. URL lengkap vs HTTP Request Target

Untuk URL:

```text
https://shop.lab.test:443/products/10?category=computer#reviews
```

Request HTTP/1.1 langsung ke server biasanya berbentuk:

```http
GET /products/10?category=computer HTTP/1.1
Host: shop.lab.test
Accept: */*

```

| Data | Di mana digunakan |
|---|---|
| `https` dan effective port `443` | Konteks pembangunan koneksi HTTPS |
| `shop.lab.test` | DNS, TLS identity, HTTP authority/Host |
| `/products/10?category=computer` | HTTP request target |
| `#reviews` | Tetap pada sisi client; tidak dikirim dalam request normal |

URL lengkap adalah input yang digunakan client untuk mengidentifikasi dan mengakses resource. *Request target* adalah bagian request yang menunjukkan target permintaan. RFC 9112 mendefinisikan empat bentuk request target HTTP/1.1:

| Form | Contoh | Penggunaan |
|---|---|---|
| Origin-form | `/products?id=10` | Request langsung yang umum |
| Absolute-form | `http://shop.lab.test/products` | Umumnya ke HTTP forward proxy |
| Authority-form | `shop.lab.test:443` | CONNECT untuk tunnel |
| Asterisk-form | `*` | `OPTIONS *` untuk server secara keseluruhan |

Fokus lab: origin-form. Pada HTTP/2, informasi request normal dibawa melalui pseudo-header `:method`, `:scheme`, `:authority`, dan `:path`; tidak melalui request line tekstual HTTP/1.1. CONNECT memiliki aturan khusus. HTTP/3 juga menggunakan pseudo-header, tetapi transportnya berbeda.

Fragment diproses oleh client, misalnya browser mencari elemen halaman dengan ID `reviews`. JavaScript pada browser dapat membaca `location.hash` dan secara eksplisit mengirim nilainya dalam request lain. Itu bukan perilaku otomatis HTTP request awal.

## 6. Memahami Path, Route, dan Filesystem Path

*Path* berarti jalur. URL path mengidentifikasi resource dalam konteks URL. Misalnya `/products/10/reviews` mempunyai tiga segment yang tidak kosong: `products`, `10`, dan `reviews`.

HTTP tidak mengetahui apakah `products` berarti tabel database, `10` berarti product ID, atau `reviews` berarti kumpulan ulasan. Makna tersebut ditetapkan oleh konfigurasi server atau application code.

```text
Static file handling                   Dynamic routing
GET /images/logo.png                   GET /products/10
        |                                      |
        v                                      v
Web server mapping                     Application router
        |                                      |
        v                                      v
/var/www/html/images/logo.png          Route: /products/:id
                                               |
                                               v
                                       getProduct(id = "10")
                                               |
                                               v
                                       Database (if needed)
```

Pemetaan static file hanya contoh; root/alias konfigurasi server dapat berbeda. URL path bukan filesystem path. Tidak diperlukan direktori `/products/10` agar dynamic route itu berfungsi.

| Istilah | Contoh | Fungsi |
|---|---|---|
| URL path | `/products/10` | Bagian path dari URL |
| Route | `/products/:id` | Pola yang didefinisikan aplikasi |
| Path parameter | `id = "10"` | Nilai yang diekstrak dari route yang cocok |
| Route handler | `getProduct()` | Fungsi pemroses request |
| Filesystem path | `/var/www/products.json` | Lokasi file pada filesystem |

### 6.1 Route matching tanpa framework

```javascript
const pathname = '/products/10';
const match = pathname.match(/^\/products\/(\d+)$/);

if (match) {
    const productId = match[1];
    console.log(productId);
}
```

Expected output: `10` (tipe string).

- `^` dan `$` membatasi kecocokan dari awal hingga akhir string.
- `\/` mencocokkan karakter slash literal pada regular expression JavaScript.
- `(\d+)` menangkap satu atau lebih digit.
- `match[1]` berisi hasil capture group pertama; bukan hasil lookup database.

Notasi `:id` pada framework seperti Express merupakan konvensi routing, bukan sintaks HTTP. Route matching belum berarti parameter memenuhi aturan bisnis atau pengguna diizinkan mengakses resource.

## 7. Query String dan Query Parameter

*Query* berarti permintaan atau pertanyaan; *string* berarti rangkaian karakter. Query adalah bagian URL setelah pemisah `?` dan sebelum fragment `#`, jika ada.

```text
/products?category=computer&limit=10&page=2
          |               |        |
          v               v        v
      category          limit     page
      computer           10        2
```

Dalam konvensi yang dipakai `URLSearchParams`, `&` memisahkan pasangan parameter dan `=` memisahkan nama dengan nilai. Sintaks generic URI tidak mengharuskan semua query memakai format key-value tersebut.

| Key | Value setelah URLSearchParams | Tipe |
|---|---|---|
| `category` | `"computer"` | string |
| `limit` | `"10"` | string |
| `page` | `"2"` | string |

HTTP tidak mendefinisikan `limit` sebagai integer atau `page` sebagai nomor halaman. Application code perlu mengonversi tipe dan memvalidasi range sesuai kebutuhan. Query juga tidak otomatis berarti filter atau pagination; itu keputusan desain aplikasi.

### 7.1 Path parameter vs query parameter

`/products/10?currency=IDR` dapat dipakai untuk memilih produk melalui path parameter dan mata uang melalui query parameter. `/products?id=10&currency=IDR` dapat dirancang dengan tujuan yang sama.

Memindahkan ID dari query ke path tidak meningkatkan keamanan dengan sendirinya. Keduanya client-controlled. HTTPS melindungi komunikasi, tetapi client sendiri tetap dapat menentukan nilai parameter.

### 7.2 Query string bukan SQL query

```text
/products?id=10
        |
        v
URL parser --> id = "10"
        |
        v
Application logic --> validation + authorization
        |
        v
Database query (optional)
```

SQL query dibuat oleh application code jika aplikasi menggunakan database SQL. URL tidak otomatis menghasilkan perintah SQL. Perbedaan ini akan penting ketika mempelajari SQL Injection. Untuk sekarang, fokusnya adalah asal data, transformasi, dan lokasi pengambilan keputusan.

## 8. URL Parsing dengan Node.js

*Parsing* adalah proses menginterpretasikan data sesuai aturan sintaks menjadi representasi terstruktur. Node.js menyediakan WHATWG URL API melalui class global `URL` (juga tersedia dari `node:url`). `URLSearchParams` adalah API untuk membaca dan memanipulasi pasangan query parameter.

```javascript
const url = new URL(
    'https://shop.lab.test:8443/products/10?category=computer#reviews'
);

console.log(url.protocol);
console.log(url.hostname);
console.log(url.host);
console.log(url.port);
console.log(url.origin);
console.log(url.pathname);
console.log(url.search);
console.log(url.hash);
```

Expected output:

```text
https:
shop.lab.test
shop.lab.test:8443
8443
https://shop.lab.test:8443
/products/10
?category=computer
#reviews
```

| Properti | Fungsi dan batas |
|---|---|
| `protocol` | Scheme dengan `:` |
| `hostname` | Hostname tanpa port |
| `host` | Hostname dengan non-default port jika ada |
| `port` | String port; kosong jika tidak ada explicit non-default port |
| `origin` | Origin HTTP(S) yang diserialisasi; bukan seluruh URL |
| `pathname` | Path hasil parsing, tidak selalu identik dengan path input |
| `search` | Query yang diserialisasi dengan `?` jika tidak kosong |
| `searchParams` | API pasangan query parameter, bukan plain object |
| `hash` | Fragment dengan `#` jika tidak kosong |
| `href` | URL hasil serialisasi, bukan jaminan salinan persis input |

### 8.1 Default port dan effective port

```javascript
const url = new URL('https://shop.lab.test:443/products');
console.log(JSON.stringify(url.port));
console.log(url.href);
```

Expected output:

```text
""
https://shop.lab.test/products
```

Port 443 dihilangkan dalam representasi terstandardisasi URL HTTPS karena merupakan default port. Effective port koneksi HTTPS tetap 443. Port kosong pada properti `url.port` bukan berarti koneksi tidak menggunakan port.

### 8.2 Absolute URL, Relative Reference, Base URL

*Absolute URL* memiliki scheme dan dapat diinterpretasikan tanpa base URL. Untuk contoh HTTP(S), `https://shop.lab.test/products` adalah absolute URL. *Relative reference* membutuhkan base URL untuk resolusi, misalnya `/products` atau `products`.

```javascript
const base = 'https://shop.lab.test/account/settings/';

console.log(new URL('/products', base).href);
console.log(new URL('products', base).href);
console.log(new URL('products', 'https://shop.lab.test/account/settings').href);
```

Expected output:

```text
https://shop.lab.test/products
https://shop.lab.test/account/settings/products
https://shop.lab.test/account/products
```

```text
shop.lab.test/
├── products                    <- /products (root-relative)
└── account/
    ├── products                <- products, base ends with settings
    └── settings/
        └── products            <- products, base ends with settings/
```

Trailing slash pada base menentukan resolusi path-relative. Ini hierarki URL, bukan filesystem. Base bukan mekanisme security containment: sebuah absolute URL dapat memiliki origin lain. Karena itu, destination validation tetap diperlukan ketika URL nantinya digunakan untuk redirect atau network request.

### 8.3 Mengapa server sebelumnya menggunakan `http://localhost`?

```javascript
const url = new URL(req.url, 'http://localhost');
```

Request normal:

```http
GET /products?id=10 HTTP/1.1
Host: shop.lab.test

```

Node.js memberikan `req.url` berupa `/products?id=10`. Karena origin-form adalah relative reference, `new URL()` membutuhkan base untuk menghasilkan URL object. Dengan base di atas, `url.href` menjadi `http://localhost/products?id=10`.

Base tersebut dibuat oleh kita untuk parsing. Ia bukan hostname yang otomatis diperoleh dari client, bukan bukti origin awal, dan tidak menyebabkan DNS lookup atau TCP connection. `new URL()` hanya melakukan operasi terhadap data.

Jika suatu aplikasi membutuhkan origin eksternal yang sebenarnya, desain production harus menggunakan konfigurasi origin yang tepercaya atau metadata proxy yang telah divalidasi. Jangan menganggap `Host` dari client sebagai bukti origin yang tepercaya. Jangan pula menganggap `url.origin` hasil parsing dengan base dummy sebagai origin browser sesungguhnya.

## 9. Lab inti — Observe URL Processing

### Tujuan dan prerequisites

Buktikan hubungan antara URL client, HTTP request target, `req.url`, hasil parsing, dan parameter yang digunakan aplikasi. Gunakan Node.js 22 sebagai versi acuan, curl, serta `app.js` dari [materi sebelumnya](http-request-processing.md). Tidak memerlukan npm package, Nginx, perubahan DNS, atau `/etc/hosts`.

```text
engineering-labs/
├── engineering.md
├── docs/
│   └── web-application/
│       ├── http-request-processing.md
│       └── url-path-query-string.md
└── web-application/
    └── http/
        ├── http-request-processing/
        │   └── app.js                   # HTTP Inspection Server
        └── url-path-query-string/
            └── url-parser.js
```

| File | Siapa membuat / menggunakan | Fungsi |
|---|---|---|
| `app.js` | Kita / Node.js | Menerima HTTP request lokal dan mengembalikan hasil inspeksi |
| `url-parser.js` | Kita / Node.js | Eksperimen URL parsing tanpa network request |
| `.md` | Kita / pembaca | Dokumentasi konsep, eksperimen, dan catatan riset; tidak dibutuhkan runtime |

Tidak ada credential yang diperlukan. Gunakan dummy data; server inspeksi mengembalikan header dan body sehingga tidak boleh diekspos secara publik.

### Persiapan

Dari root repository:

Gunakan kembali `app.js` dari folder `http-request-processing/`. Script URL parsing berada di folder `url-path-query-string/`.

```bash
cd web-application/http/url-path-query-string
node --version
curl --version
sudo ss -ltnp '( sport = :9400 )'
```

Jika server lama masih berjalan pada `127.0.0.1:9400`, gunakan server tersebut. Jika tidak ada listener, jalankan:

```bash
node ../http-request-processing/app.js
```

Expected output:

```text
Listening on http://127.0.0.1:9400
```

Gunakan terminal kedua untuk curl. Untuk menjalankan `url-parser.js`, masuk ke folder `web-application/http/url-path-query-string/` dari root repository. Jangan menghentikan process lain hanya karena port sedang terpakai; identifikasi pemiliknya melalui `ss` terlebih dahulu.

### Arsitektur

```text
Terminal A: Node.js                       Terminal B: curl
127.0.0.1:9400                            URL input
      ^                                        |
      |------------ TCP + HTTP/1.1 ------------|
      |
      v
HTTP parser --> req.url (request target)
      |
      v
new URL(req.url, 'http://localhost')
      |
      +-- pathname
      +-- searchParams.entries()
      |
      v
JSON inspection response ------------------> curl output
```

HTTP server pada materi sebelumnya hanya melakukan inspeksi. Tidak ada routing produk, database, autentikasi, atau otorisasi sesungguhnya. Status 200 berarti server berhasil menampilkan informasi, bukan berarti produk ditemukan atau pengguna diizinkan.

## 10. Experiment 1 — Apakah fragment dikirim ke server?

Prediksi terlebih dahulu: apa request target jika URL memiliki `#reviews`?

```bash
curl -v 'http://127.0.0.1:9400/products?id=10#reviews'
curl -v 'http://127.0.0.1:9400/products?id=10#description'
```

Tanda kutip tunggal menjaga URL sebagai satu argument shell. `-v` menampilkan informasi koneksi dan header request/response. Baris yang diawali `>` merupakan data keluar dari perspektif curl; tanda `>` bukan bagian HTTP message.

Expected outgoing request pada kedua percobaan:

```http
> GET /products?id=10 HTTP/1.1
> Host: 127.0.0.1:9400
```

Potongan expected response (field lain sengaja tidak ditampilkan):

```json
{
  "request": {
    "method": "GET",
    "target": "/products?id=10",
    "httpVersion": "1.1",
    "pathname": "/products",
    "query": [["id", "10"]]
  }
}
```

### Analisis

```text
/products?id=10#reviews      ---+
                                 +--> GET /products?id=10
/products?id=10#description  ---+
```

Fragment dihilangkan ketika client membentuk HTTP request biasa. Server tidak mengetahui fragment tersebut dari request ini. Jika JavaScript browser membaca `location.hash` dan mengirimnya sebagai parameter atau body pada request berikutnya, barulah data tersebut tersedia bagi server.

Security relevance: fragment adalah salah satu kemungkinan source data pada client-side JavaScript. Keberadaannya saja bukan vulnerability; perlu dianalisis bagaimana script menggunakan nilai tersebut.

## 11. Experiment 2 — Duplicate Query Parameters

Kirim dua parameter dengan nama sama:

```bash
curl -sS 'http://127.0.0.1:9400/products?id=10&id=20'
```

`-sS` menghilangkan progress meter tetapi masih menampilkan error. Quoting penting agar `&` tidak diinterpretasikan sebagai operator background oleh shell.

Potongan expected response:

```json
{
  "request": {
    "target": "/products?id=10&id=20",
    "pathname": "/products",
    "query": [["id", "10"], ["id", "20"]]
  }
}
```

Pertanyaan: manakah nilai `id` yang digunakan aplikasi? Tidak ada jawaban universal; tergantung API parser dan application logic.

Buat `url-parser.js`:

```javascript
const url = new URL('/products?id=10&id=20', 'http://localhost');

console.log('All entries:');
console.log([...url.searchParams.entries()]);

console.log('get():');
console.log(url.searchParams.get('id'));

console.log('getAll():');
console.log(url.searchParams.getAll('id'));

console.log('Object.fromEntries():');
console.log(Object.fromEntries(url.searchParams));
```

Jalankan:

```bash
node url-parser.js
```

Expected output:

```text
All entries:
[ [ 'id', '10' ], [ 'id', '20' ] ]
get():
10
getAll():
[ '10', '20' ]
Object.fromEntries():
{ id: '20' }
```

### Mengapa hasilnya berbeda?

| API / operasi | Output | Mekanisme |
|---|---|---|
| `entries()` | Kedua pasangan, secara berurutan | Iterator mempertahankan pasangan query |
| `[...entries()]` | Array pasangan | Spread mengumpulkan hasil iterator |
| `get('id')` | `'10'` | Mengambil nilai pertama |
| `getAll('id')` | `['10', '20']` | Mengambil seluruh nilai dengan nama tersebut |
| `Object.fromEntries()` | `{ id: '20' }` | Properti object dengan nama sama ditimpa oleh nilai berikutnya |

Ubah input menjadi `?id=20&id=10`, prediksi output masing-masing API, lalu jalankan kembali. Perubahan urutan mengubah hasil first-value dan last-value. Tidak ada koneksi jaringan dalam eksperimen script tersebut.

### Security perspective — Parser inconsistency

```text
Same input: id=10&id=20
            |
      URLSearchParams
            |
      +-----+------------------+
      |                        |
      v                        v
First-value interpretation   Last-value interpretation
      |                        |
      v                        v
     10                       20
```

Jika security check dan business logic menggunakan interpretasi berbeda, pemeriksaan bisa tidak sesuai dengan data yang akhirnya dipakai. Konsep ini berhubungan dengan HTTP Parameter Pollution (HPP). Duplicate parameter sendiri bukan vulnerability; beberapa endpoint memang menerima beberapa nilai, misalnya filter kategori.

Untuk endpoint yang menurut kontrak aplikasi hanya menerima satu ID, salah satu desain defensif adalah menolak parameter ambigu, lalu menggunakan nilai yang sama untuk validation, authorization, dan business logic:

```javascript
const ids = url.searchParams.getAll('id');

if (ids.length !== 1) {
    throw new Error('Exactly one id is required');
}

const id = ids[0];
// Lanjutkan type validation dan authorization sesuai policy aplikasi.
```

Kode ini merupakan ilustrasi application validation, bukan perubahan yang wajib diterapkan pada server inspeksi. Ia belum memvalidasi format/range ID dan belum mengimplementasikan access control. Pada API nyata, error input perlu dipetakan menjadi response yang sesuai, misalnya 400. Jika parameter memang multi-valued, validasi setiap nilai sesuai kontrak endpoint.

## 12. Experiment 3 — Missing Value vs Empty Value

Jalankan contoh berikut dengan Node.js REPL (`node`, kemudian masukkan kode; keluar dengan `.exit`) atau simpan sebagai script sementara:

```javascript
const url = new URL(
    '/products?id=&category=computer&debug',
    'http://localhost'
);

console.log(JSON.stringify(url.searchParams.get('id')));
console.log(JSON.stringify(url.searchParams.get('category')));
console.log(JSON.stringify(url.searchParams.get('debug')));
console.log(JSON.stringify(url.searchParams.get('limit')));
console.log(url.searchParams.has('id'));
console.log(url.searchParams.has('limit'));
```

`JSON.stringify()` pada contoh ini membuat string kosong terlihat jelas ketika dicetak; ia tidak mengubah hasil parsing aslinya.

| Expression | Expected result | Makna |
|---|---|---|
| `get('id')` | `""` | Parameter ada, nilai kosong |
| `get('category')` | `"computer"` | Parameter dan nilai tersedia |
| `get('debug')` | `""` | Nama tersedia tanpa nilai eksplisit |
| `get('limit')` | `null` | Parameter tidak tersedia |
| `has('id')` | `true` | Nama parameter ditemukan |
| `has('limit')` | `false` | Nama parameter tidak ditemukan |

Pertanyaan: apakah `debug` otomatis boolean `true`? Tidak. API ini mengembalikan string kosong; application logic menentukan apakah keberadaan parameter bermakna sebagai flag.

Security relevance: missing value dan empty value dapat memerlukan perlakuan berbeda ketika aplikasi menentukan default value. Sebelum mengonversi data, pastikan aturan tentang keberadaan, tipe, dan nilai parameter dipahami.

## 13. Experiment 4 — Raw Path vs Normalized Path

```javascript
const target = '/products/../orders';
const url = new URL(target, 'http://localhost');

console.log('Original:', target);
console.log('Parsed:', url.pathname);
```

Expected output:

```text
Original: /products/../orders
Parsed: /orders
```

WHATWG URL parser memproses dot segments: `..` menghapus segment sebelumnya sesuai algoritma URL. Tidak terjadi DNS lookup, filesystem access, atau HTTP redirect. Hasilnya adalah representasi path yang berbeda.

```text
/products/../orders
     |
     +-- .. removes previous path segment
                       |
                       v
                    /orders
```

### Observasi tambahan — Di layer mana normalization terjadi?

Gunakan server inspeksi yang sama. Bandingkan:

```bash
curl -sS 'http://127.0.0.1:9400/products/../orders'
curl -sS --path-as-is 'http://127.0.0.1:9400/products/../orders'
```

`--path-as-is` meminta curl tidak menghapus dot segments dari path sebelum mengirim request. Ini hanya untuk mengamati dua layer parsing pada lab lokal.

| Request | `req.url` yang diharapkan | `url.pathname` yang diharapkan |
|---|---|---|
| curl default | `/orders` | `/orders` |
| curl `--path-as-is` | `/products/../orders` | `/orders` |

Dengan demikian, client dan application URL parser dapat sama-sama melakukan normalization. `req.url` adalah representasi request target yang diberikan HTTP parser; bukan jaminan salinan seluruh raw HTTP bytes.

Perbedaan representasi tidak otomatis merupakan vulnerability. Normalization berbeda dari validation dan authorization. Kita akan memperdalam encoding, decoding, dan normalization pada WEB-01.03.

## 14. End-to-end lifecycle & Security Mental Model

```text
URL input (client-controlled)
        |
        v
Client URL parser / normalization
        |
        v
HTTP request target + authority
        |
        v
[Optional: CDN / WAF / reverse proxy]
        |
        v
Node.js HTTP parser --> req.url + req.headers
        |
        v
Application URL parser --> pathname + query parameters
        |
        v
Router / validation / identity / access control
        |
        v
Business logic --> resource operation / sink
        |
        v
HTTP response --> browser rendering / fragment handling
```

Diagram konseptual: pemeriksaan identitas, validasi dan routing dapat terjadi dalam urutan berbeda atau pada beberapa tahap. Satu sistem bisa memiliki beberapa trust boundary. Parsing tidak secara otomatis mengubah untrusted data menjadi trusted data.

| Konsep | Hubungan dengan keamanan (materi selanjutnya) |
|---|---|
| Hostname / authority | Host validation, trusted proxy |
| Origin | SOP dan CORS |
| Path / route | Routing dan access control |
| Path parameter | IDOR / object-level authorization |
| Query parameter | Input validation |
| Duplicate parameter | HPP dan consistency of interpretation |
| Relative reference | Redirect destination validation |
| URL parsing | SSRF dan destination validation |
| Path normalization | Path Traversal dan routing consistency |
| Fragment | DOM-based vulnerability dan client-side data flow |

Kita tidak akan mempelajari semua vulnerability di sini. Fokus saat ini: memahami data yang dikirim client, di mana data berubah, dan siapa yang bertanggung jawab memastikan penggunaannya diperbolehkan.

## 15. Local vs Production

| Lab | Production |
|---|---|
| Direct HTTP ke Node.js pada loopback | Sering HTTPS melalui edge/proxy; arsitektur dapat bervariasi |
| Satu HTTP parser dan satu application URL parser di server | Dapat melibatkan CDN/WAF, proxy, router/framework, dan beberapa layanan |
| Base `http://localhost` untuk parsing | External origin yang tepercaya harus ditentukan sesuai konfigurasi dan proxy policy |
| Mengembalikan request inspection | Hindari pengungkapan URL sensitif, cookie, token, atau data pribadi pada response/log |
| Tidak ada database atau access control | Authentication dan authorization sesuai kebutuhan endpoint |
| Input kecil untuk eksperimen | Batas ukuran, waktu, resource, dan kontrak parameter perlu ditentukan |

Setiap komponen dapat memakai parser dan aturan normalization yang berbeda. Desain security control harus konsisten dengan representasi yang akhirnya digunakan oleh aplikasi. Gunakan parser yang sesuai, tetapkan kontrak parameter, dan uji interpretasi antarlayer. Jangan memercayai client-supplied authority atau forwarding header tanpa trust policy yang jelas.

URL query dapat tersimpan di history browser, server log, atau sistem observability. Jangan menempatkan secret di query tanpa memahami konsekuensinya. HTTPS tidak mencegah endpoint atau logging system melihat URL yang diprosesnya.

## 16. Troubleshooting & Cleanup

| Gejala | Layer / kemungkinan penyebab | Diagnosis dan tindakan |
|---|---|---|
| `curl: (7) Failed to connect` / connection refused | TCP: tidak ada listener atau salah alamat/port | Periksa `ss -ltnp`, terminal Node.js, dan URL |
| `EADDRINUSE` ketika `node ../http-request-processing/app.js` | Port sudah digunakan | Identifikasi process pemilik port; gunakan server lama jika memang lab ini |
| `ERR_INVALID_URL` | URL parser: input/base tidak sesuai sintaks atau tidak dapat di-resolve | Cetak input dan base, gunakan URL valid untuk eksperimen |
| Port kosong setelah parsing | Default port atau port tidak ditulis | Bandingkan `url.protocol`, `url.port`, dan `url.href` |
| Fragment hilang pada server | Client tidak memasukkannya ke request target normal | Bandingkan input URL dan `curl -v` |
| Query hanya terbaca sebagian | Shell memproses `&`, URL tidak dikutip | Gunakan single quotes untuk seluruh URL |
| Duplicate parameter hanya terlihat satu | Konversi data menjadi object atau pemilihan satu nilai | Bandingkan `entries()`, `get()`, `getAll()`, `Object.fromEntries()` |
| `null` atau string kosong | Parameter tidak ada atau nilainya kosong | Gunakan `has()` dan `JSON.stringify()` untuk membedakan |
| Path hasil parsing berbeda | Normalization client atau parser URL | Bandingkan `curl -v`, `req.url`, `url.pathname` pada lab lokal |
| Response bukan JSON inspeksi | Port mungkin digunakan oleh service lain | Periksa process, header response, dan log server |

Jika server masih berjalan, hentikan dengan `Ctrl+C` pada terminal yang menjalankannya. Periksa port jika perlu:

```bash
sudo ss -ltnp '( sport = :9400 )'
```

Tidak ada file Nginx, DNS, firewall, atau systemd yang harus diubah atau dibersihkan. Simpan script dan dokumen untuk materi berikutnya. Jangan menghapus source code atau file lab sebelumnya.

## 17. Understanding Check

Jawab dengan bahasa sendiri sebelum membaca jawaban:

1. Ketika browser mengakses `/products?id=10#reviews`, apakah fragment dikirim dalam HTTP request biasa? Mengapa?
2. Apakah URL path `/products/10` mengharuskan direktori `/products/10` tersedia pada server?
3. Jika dua website menggunakan IP sama, apakah origin keduanya pasti sama?
4. Untuk `?id=10&id=20`, apa hasil `get('id')`, `getAll('id')`, dan `Object.fromEntries()`? Mengapa berbeda?
5. Apakah `new URL('/products', 'http://localhost')` membuka TCP connection?
6. Apakah parsing berhasil berarti parameter aman dan pengguna memiliki izin?
7. Mengapa `/products/../orders` berubah menjadi `/orders`? Apakah itu redirect?

<details>
<summary>Kunci jawaban dan mekanisme</summary>

1. Tidak. Fragment diproses di client dan bukan bagian request target HTTP normal.
2. Tidak. URL path dapat dipetakan ke static file atau route handler dinamis. Pemetaan ditentukan konfigurasi dan aplikasi.
3. Tidak. Origin HTTP(S) ditentukan oleh scheme, host, dan effective port, bukan IP semata.
4. `get()` mengambil `'10'`; `getAll()` menghasilkan `['10', '20']`; `Object.fromEntries()` menghasilkan `{ id: '20' }` karena key yang sama ditimpa.
5. Tidak. `new URL()` menginterpretasikan data berdasarkan base. Tidak melakukan network I/O.
6. Tidak. Parsing berbeda dari validation, authentication, dan authorization.
7. URL parser menerapkan dot-segment normalization. Tidak ada HTTP redirect hanya karena parsing.

</details>

### Mastery checklist (isi setelah eksperimen mandiri)

- [ ] Saya dapat menjelaskan komponen URL dan pihak yang memprosesnya.
- [ ] Saya dapat membedakan URL lengkap, origin, request target, route, dan filesystem path.
- [ ] Saya dapat memprediksi hasil duplicate, missing, dan empty parameter.
- [ ] Saya dapat membuktikan bahwa fragment tidak dikirim pada request normal.
- [ ] Saya dapat menunjukkan perbedaan raw request target dan hasil URL parsing.
- [ ] Saya dapat menjelaskan mengapa parsing tidak membuktikan keamanan input atau hak akses.
- [ ] Saya dapat menerapkan security mindset pada URL processing tanpa menganggap setiap input yang dapat diubah sebagai vulnerability.

Hasil kuis di chat sebelumnya: **7/7 benar** berdasarkan pilihan yang telah dikirim. Ini mengukur pemahaman pertanyaan tersebut, bukan bukti semua lab telah selesai. Checklist praktik tetap terbuka hingga eksperimen dikonfirmasi.

## 18. Referensi resmi

- [WHATWG URL Standard](https://url.spec.whatwg.org/) — model URL, parsing, serialization, dot segments, URLSearchParams.
- [RFC 3986 — URI Generic Syntax](https://www.rfc-editor.org/rfc/rfc3986.html) — terminologi URI, komponen, relative reference.
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) — HTTP semantics dan identifikasi target resource.
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html) — request-target forms, Host, message syntax.
- [RFC 9113 — HTTP/2](https://www.rfc-editor.org/rfc/rfc9113.html) — pseudo-header HTTP/2.
- [Node.js URL API](https://nodejs.org/api/url.html) — URL, URLSearchParams.
- [Node.js HTTP API](https://nodejs.org/api/http.html) — IncomingMessage dan req.url.
- [curl man page](https://curl.se/docs/manpage.html) — verbose output dan `--path-as-is`.
- [HTML Standard — Origins](https://html.spec.whatwg.org/multipage/browsers.html#concept-origin) — origin pada browser security model.

## 19. Verifikasi pada environment terisolasi

Contoh JavaScript mandiri dijalankan menggunakan Node.js v22.16.0. Eksperimen HTTP dijalankan menggunakan curl 8.10.1 dan `app.js` yang diambil dari dokumentasi `http-request-processing.md`, pada port loopback 9400. Process pengujian dihentikan setelah selesai.

| Pengujian | Hasil aktual |
|---|---|
| Route matching | Menghasilkan string `10` |
| Properti WHATWG URL | Sesuai expected output pada bagian 8 |
| Default port HTTPS | `url.port` kosong dan `url.href` tidak memuat `:443` |
| Relative reference | Ketiga hasil sesuai bagian 8.2 |
| Duplicate parameter di JavaScript | First value `10`, last value `20`, semua nilai `['10', '20']` |
| Missing dan empty value | String kosong berbeda dari `null`; `has()` sesuai keberadaan parameter |
| Dot segments pada parser | `/products/../orders` menjadi `/orders` |
| Fragment pada HTTP request (dua request) | Kedua target `/products?id=10` |
| Duplicate parameter pada HTTP request | Kedua pasangan ID dipertahankan dalam response inspeksi |
| Curl default vs `--path-as-is` | Target berbeda; keduanya menghasilkan pathname `/orders` |

Pengujian di atas membuktikan perilaku contoh pada versi tersebut, bukan semua implementasi parser. Browser rendering, HTTP/2, TLS, proxy/CDN, dan environment laptop pengguna tidak diuji dalam sesi ini. Referensi resmi dicantumkan sebagai rujukan lanjutan dan tidak diperiksa ulang secara online dalam pembuatan dokumen ini. Tidak ada klaim lab mandiri telah diselesaikan oleh pengguna.

## 20. Posisi materi dalam roadmap

Urutan berikut menunjukkan posisi historis materi dalam WEB-01. Roadmap aktif sekarang berada pada WEB-01.04 — HTTP Headers & Cookies; status penguasaan dan penyelesaian lab mandiri menunggu konfirmasi.

```text
MAIN TRACK — Web & Application Engineering
└── WEB-01 — HTTP Deep Dive
    ├── 01. HTTP Message & Request Processing      (materi diberikan)
    ├── 02. URL, Path & Query String               (materi sekarang)
    ├── 03. Encoding, Decoding & Normalization     (berikutnya)
    ├── 04. HTTP Headers & Cookies
    ├── 05. Content-Type & Body Parsing
    ├── 06. HTTP Methods & Semantics
    ├── 07. HTTP Message Framing
    ├── 08. HTTP Connection Reuse
    └── 09. HTTP Proxy & Request Inspection
```

Materi setelah dokumen ini membahas mengapa suatu data dapat direpresentasikan dengan cara berbeda, siapa yang melakukan encoding dan decoding, perbedaan encoding dengan encryption, serta bagaimana normalization berhubungan dengan interpretasi input.

Contoh konteks berikutnya: `hello world`, `hello%20world`, dan `hello+world`. Makna `+` sebagai spasi bergantung pada konteks parsing, misalnya konvensi form URL encoding, bukan aturan universal seluruh URL.

**Mental model:** The data received by a system is not necessarily the same as the data interpreted by the system. Data yang diterima sistem belum tentu identik dengan representasi dan interpretasi yang akhirnya digunakan oleh sistem.

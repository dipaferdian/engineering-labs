# WEB-01.03 — Encoding, Decoding & Normalization

> Main Track: Web & Application Engineering | Supporting Track: Cybersecurity  
> WEB-01: HTTP Deep Dive  
> Security Mindset: diterapkan pada setiap materi melalui analisis data flow, trust boundary, asumsi, dan bukti.  
> Prasyarat: [HTTP Message & Request Processing](http-request-processing.md) dan [URL, Path, Query String & URL Parsing](url-path-query-string.md).  
> Prinsip: **Depth over breadth. Mechanism over tools. Evidence over assumptions.**

## 1. Tujuan pembelajaran

**Mengapa `hello world`, `hello%20world`, dan `hello+world` dapat merepresentasikan nilai yang sama, meskipun karakter dan byte yang dikirim berbeda?**

Pada materi sebelumnya, kita melihat bahwa HTTP parser menghasilkan `req.url`, kemudian URL parser menguraikan request target menjadi pathname dan query parameters. Sekarang kita fokus pada perubahan representasi data di sepanjang proses tersebut.

Target pemahaman:

- Membedakan character, code point, byte, dan representasi bilangan.
- Menjelaskan siapa yang melakukan encoding, decoding, dan normalization, kapan dan di mana operasi tersebut terjadi.
- Memprediksi hasil parsing berdasarkan format dan API yang digunakan, bukan sekadar menghafal daftar encoded characters.
- Menjelaskan perbedaan representasi, makna, dan kepercayaan terhadap data.
- Membuktikan perilaku tersebut melalui eksperimen Node.js dan curl pada server sendiri.

Lab menggunakan kembali HTTP Inspection Server `app.js` pada `127.0.0.1:9400`. Tidak perlu memasang dependency npm, Nginx, atau mengubah DNS. Kita membahas relevansi vulnerability sebagai mental model, bukan menguji sistem yang tidak memberikan izin.

## 2. Mengapa encoding dibutuhkan?

**Encoding**, secara literal, berarti mengubah informasi ke dalam suatu bentuk representasi berdasarkan aturan tertentu. Secara teknis, encoding memungkinkan data disimpan, ditransmisikan, atau diproses menggunakan format yang dipahami oleh pihak yang menghasilkannya dan pihak yang membacanya.

Misalnya, kita ingin mengirim huruf `A` melalui jaringan. Yang dikirim bukan gambar huruf A, tetapi data yang direpresentasikan sebagai bit dan byte.

```text
Character: A
    |
    v  UTF-8 character encoding
Byte value: 65 (decimal)
    |          = 0x41 (hexadecimal)
    |          = 01000001 (binary)
    v  UTF-8 character decoding
Character: A
```

Ketiga notasi bilangan tersebut menunjukkan nilai byte yang sama, bukan tiga jenis byte berbeda. Satu byte berisi delapan bit. Nilai byte 10 (decimal), misalnya, adalah `0A` (hex) atau `00001010` (binary). Nilai itu sudah dapat dikirim tanpa encoding tambahan apabila pengirim dan penerima memang menyepakati format binary tersebut. Namun, bila yang ingin dikirim adalah teks `10`, UTF-8 menghasilkan dua byte `31 30` (hex). Jika byte `0A` ditafsirkan sebagai UTF-8, hasilnya adalah Line Feed (`\n`), bukan teks `10`. Jadi encoding dibutuhkan untuk menyepakati arti dan format data, bukan untuk membuat byte dapat dikirim secara fisik.

**Binary bukan encryption.** Tidak ada secret key yang dibutuhkan untuk menafsirkan byte `0x41` sebagai `A` dalam UTF-8. Karena itu, data jaringan yang sudah berbentuk binary tetap memerlukan TLS jika kita membutuhkan perlindungan komunikasi. TLS menyediakan confidentiality dan integrity terhadap traffic, serta autentikasi peer sesuai konfigurasi dan protocol; encoding sendiri tidak memberikan perlindungan itu.

## 3. Character, Code Point, Unicode, ASCII, dan UTF-8

| Istilah | Arti dan fungsi |
|---|---|
| Character | Unit abstrak teks, misalnya `A` atau `é`. Satu karakter yang dirasakan pengguna dapat terdiri dari beberapa code point. |
| Code point | Nomor dalam ruang kode Unicode, misalnya `U+0041`. |
| Unicode | Standar yang menentukan repertoire karakter, code point, properti, dan aturan terkait teks. |
| ASCII | Standar 7-bit yang memiliki 128 nilai, termasuk karakter kontrol. |
| UTF-8 | Unicode Transformation Format 8-bit; merepresentasikan Unicode scalar value dengan 1–4 byte. |
| UTF-16 | Encoding yang menggunakan satu atau dua code unit 16-bit untuk Unicode scalar value. |
| Byte | Unit data berisi delapan bit. |
| Hexadecimal | Sistem bilangan basis 16, sering digunakan untuk membaca byte dengan dua digit per byte. |

Representasi byte ASCII kompatibel dengan UTF-8: nilai `0x00` sampai `0x7F` memiliki representasi byte yang sama. Unicode menentukan identitas karakter; UTF-8 menentukan cara merepresentasikannya sebagai byte.

Contoh `é`:

```text
Character: é
    |
    v  Unicode code point
U+00E9 = 233 (decimal)
    |
    v  UTF-8 encoding
C3 A9 (hex)
11000011 10101001 (binary)
```

Mengapa bukan byte `E9`? UTF-8 menggunakan pola bit tertentu untuk menentukan panjang sequence. Untuk code point `U+0080` sampai `U+07FF`, formatnya `110xxxxx 10xxxxxx`. Nilai `U+00E9` mengisi bit payload pola tersebut sehingga menghasilkan `C3 A9`.

| Character | Code point | UTF-8 hex | Byte |
|---|---|---|---:|
| A | U+0041 | `41` | 1 |
| Space | U+0020 | `20` | 1 |
| é | U+00E9 | `C3 A9` | 2 |
| 中 | U+4E2D | `E4 B8 AD` | 3 |
| 😀 | U+1F600 | `F0 9F 98 80` | 4 |

### Character length bukan byte length

JavaScript `String.length` menghitung UTF-16 code units. Iterasi string (`[...value]`) menghitung code points untuk contoh string Unicode yang valid. Keduanya belum tentu sama dengan jumlah grapheme clusters (karakter visual yang dirasakan pengguna).

`Buffer.from(value, 'utf8').length` menghitung byte hasil encoding. `Buffer.byteLength(value, 'utf8')` juga memberikan jumlah byte tanpa harus membuat Buffer eksplisit untuk pengukuran tersebut.

Dalam HTTP, `Content-Length`, ketika digunakan untuk menyatakan panjang content, dihitung dalam octet (byte), bukan jumlah character atau UTF-16 code units. Contoh `é` sebagai UTF-8 content memiliki panjang dua byte, bukan satu. HTTP framing akan diperdalam pada materi berikutnya.

## 4. Encoding, Decoding, Encryption, Hashing, dan Compression

| Mekanisme | Tujuan | Reversibility | Key |
|---|---|---|---|
| Encoding | Mengubah representasi | Bisa dibalik untuk format lossless dengan decoder yang sesuai | Tidak perlu secret key |
| Decoding | Menginterpretasikan representasi | Menghasilkan data asal jika input valid dan encoding lossless | Tidak perlu secret key |
| Encryption | Menjaga kerahasiaan | Dapat didekripsi dengan key yang sesuai | Key kriptografi; tidak semua key bersifat private |
| Hashing | Menghasilkan digest | Tidak dirancang untuk dibalik | Hash biasa tidak menggunakan key; HMAC berbeda |
| Normalization | Menyeragamkan representasi | Tidak selalu dapat dikembalikan ke bentuk awal | Tidak |
| Compression | Mengurangi ukuran data | Bisa dibalik jika lossless | Tidak perlu secret key |

### Base64

Base64 merepresentasikan byte dengan alfabet 64 karakter teks. Secara konseptual tiga byte (24 bit) dibagi menjadi empat kelompok 6 bit, masing-masing dipetakan ke alfabet Base64. Padding `=` digunakan dalam bentuk Base64 standar jika input akhir tidak lengkap tiga byte. Ukuran hasil umumnya lebih besar daripada byte asli.

```javascript
const original = 'hello';
const encoded = Buffer.from(original, 'utf8').toString('base64');
const decoded = Buffer.from(encoded, 'base64').toString('utf8');
console.log(encoded);
console.log(decoded);
```

Expected output:

```text
aGVsbG8=
hello
```

`Buffer.from(original, 'utf8')` menghasilkan byte teks. `.toString('base64')` merepresentasikan byte tersebut sebagai teks Base64. Sebaliknya `Buffer.from(encoded, 'base64')` menghasilkan byte hasil decoding, lalu `.toString('utf8')` menginterpretasikannya sebagai teks UTF-8.

Base64URL adalah varian yang menggunakan `-` dan `_` sebagai pengganti `+` dan `/`; beberapa format, termasuk JWT, menggunakan Base64URL tanpa padding. Base64 tidak memberikan confidentiality, authentication, ataupun integrity. JWT akan dipelajari dalam konteks identity dan cryptography nanti.

## 5. Percent-Encoding pada URL

**Percent-encoding** merepresentasikan byte sebagai `%` diikuti dua digit hexadecimal.

Mengapa diperlukan? Karena karakter tertentu dapat menjadi bagian dari struktur URL atau menjadi bagian dari data.

```text
/search?q=keyboard&mouse
                  |
                  +-- delimiter dalam query parameter convention

/search?q=keyboard%26mouse
                  |
                  +-- encoded ampersand sebagai nilai q
```

Dengan `URLSearchParams`, bentuk pertama menghasilkan pasangan `q=keyboard` dan `mouse` dengan nilai kosong, sedangkan bentuk kedua menghasilkan satu nilai `q=keyboard&mouse`.

```text
& -> Unicode U+0026 -> UTF-8 byte 0x26
  -> binary 00100110 -> percent-encoded %26
```

`26` pada `%26` adalah hexadecimal, bernilai 38 dalam decimal. `%26` sendiri, sebagai teks ASCII yang dikirim dalam request target, terdiri dari tiga byte: `25 32 36`. Decoder kemudian menghasilkan byte `26` untuk karakter `&`. Jangan menyamakan byte representasi yang dikirim dengan byte hasil decoding.

Untuk `é` yang memiliki byte UTF-8 `C3 A9`, hasil percent-encoding adalah `%C3%A9`, bukan `%E9`.

### Reserved characters dan delimiter

RFC 3986 membedakan reserved characters (gen-delims dan sub-delims) dan unreserved characters (`A-Z`, `a-z`, `0-9`, `-`, `.`, `_`, `~`). Space bukan reserved character RFC 3986, dan `%` merupakan marker percent-encoding, bukan anggota daftar reserved. Tabel berikut mengelompokkan karakter yang sering perlu diperhatikan, tidak semuanya merupakan reserved characters secara formal.

| Character | Hex | Percent-encoded | Fungsi/konteks |
|---|---|---|---|
| Space | `20` | `%20` | Whitespace; tidak boleh muncul mentah dalam request target HTTP/1.1 |
| `/` | `2F` | `%2F` | Path separator |
| `?` | `3F` | `%3F` | Query delimiter |
| `&` | `26` | `%26` | Query parameter separator pada form parsing |
| `=` | `3D` | `%3D` | Key-value separator pada form parsing |
| `#` | `23` | `%23` | Fragment delimiter |
| `+` | `2B` | `%2B` | Literal plus atau representasi space dalam form encoding |
| `%` | `25` | `%25` | Percent-encoding marker |
| `:` | `3A` | `%3A` | Scheme atau port delimiter |

Tidak semua karakter harus selalu diencode. Aturannya bergantung pada komponen URL, format serialisasi, dan peran karakter sebagai delimiter atau data.

## 6. Siapa yang melakukan encoding dan decoding?

```text
User input: hello world
   |
   v  Client URL construction (mis. encodeURIComponent)
hello%20world
   |
   v  HTTP client membentuk request
GET /search?q=hello%20world HTTP/1.1
Host: 127.0.0.1:9400
   |
   v  TCP byte stream (TLS jika HTTPS)
Node.js HTTP parser
   |
   v  req.url = '/search?q=hello%20world'
Application URL parser / URLSearchParams
   |
   v  q = 'hello world'
Validation / Authorization (sesuai kebutuhan)
   |
   v  Application logic: search('hello world')
```

Browser, curl, dan application HTTP client dapat melakukan encoding ketika membentuk URL. Tidak setiap client menggunakan bentuk serialisasi yang sama; form browser atau `URLSearchParams` bisa memilih `+` untuk spasi.

Node.js HTTP parser menginterpretasikan struktur HTTP message dan memberikan request target. Pada origin-form normal, `req.url` masih mempertahankan percent-encoded data yang diterima. URL parser dan `URLSearchParams` kemudian menginterpretasikan komponen dan parameter.

```javascript
const url = new URL('/search?q=hello%20world', 'http://localhost');
console.log(url.searchParams.get('q')); // hello world
```

Base URL `http://localhost` dipakai untuk parsing target relatif; operasi ini tidak melakukan DNS lookup atau network request.

## 7. Space: `%20` vs `+`

`%20` adalah percent-encoding dari byte ASCII space. Format `application/x-www-form-urlencoded` menggunakan `+` ketika melakukan serialisasi space. Pada parsing format tersebut, `+` diubah menjadi space sebelum percent-decoding. `URLSearchParams` menggunakan aturan ini untuk query parameters.

Tanda `+` tidak selalu berarti space. Pada URL path atau `decodeURIComponent()`, tanda plus literal tidak otomatis diubah menjadi space.

| JavaScript API | Fungsi dan batasan |
|---|---|
| `encodeURI()` | Encoding string URI dengan mempertahankan banyak delimiter; bukan pilihan untuk menyisipkan nilai parameter sembarang. |
| `encodeURIComponent()` | Encoding nilai komponen, misalnya query value; space menjadi `%20`. |
| `decodeURI()` | Decoding URI tetapi mempertahankan percent-encoding dari karakter reserved tertentu. |
| `decodeURIComponent()` | Decoding percent-encoded component; tidak mengubah `+` menjadi space. |
| `URLSearchParams` | Parsing dan serialisasi query dengan aturan form encoding; mempertahankan pasangan berulang. |
| `new URL()` | Parsing, resolution, dan normalization URL; tidak mendecode seluruh pathname. |

Contoh:

```javascript
const value = 'hello world';
console.log(encodeURIComponent(value));
console.log(new URLSearchParams({ q: value }).toString());
console.log(decodeURIComponent('hello+world'));
console.log(new URLSearchParams('q=hello+world').get('q'));
```

Expected output:

```text
hello%20world
q=hello+world
hello+world
hello world
```

Gunakan API yang memahami struktur data, bukan menggabungkan nilai ke URL secara manual:

```javascript
const url = new URL('http://127.0.0.1:9400/search');
url.searchParams.set('q', 'C++ & kopi é');
console.log(url.href);
```

Expected output:

```text
http://127.0.0.1:9400/search?q=C%2B%2B+%26+kopi+%C3%A9
```

Input untuk `set()` adalah nilai asli, bukan nilai yang telah di-percent-encode. API tersebut melakukan serialisasi sendiri.

## 8. Lab — Observe Encoding & Decoding

### Prerequisites, arsitektur, dan directory structure

- Linux, Node.js (contoh diuji pada Node.js 22), curl; `jq` opsional untuk memfilter JSON.
- `app.js` dari [HTTP Request Processing](http-request-processing.md). Jika belum ada, buat dari source code lengkap dalam dokumen tersebut.
- Terminal pertama untuk server; terminal kedua untuk eksperimen.

```text
engineering-labs/
├── engineering.md
├── docs/
│   └── web-application/
│       ├── http-request-processing.md
│       ├── url-path-query-string.md
│       └── encoding-decoding-normalization.md
└── web-application/
    └── http/
        ├── http-request-processing/
        │   └── app.js                   # HTTP Inspection Server
        └── encoding-decoding-normalization/
            ├── decode-uri-component.js
            ├── unicode.js
            ├── encoding.js              # Dibuat pada Experiment 1
            └── double-encoding.js
```

```text
curl (HTTP client)
      |
      | HTTP/1.1 over TCP (untuk eksperimen HTTP)
      v
127.0.0.1:9400 / app.js
      |
      +-- req.url (request target)
      +-- new URL(req.url, 'http://localhost')
      +-- url.pathname / url.searchParams.entries()
      v
JSON inspection response
```

Script `encoding.js` dan `double-encoding.js` dijalankan terpisah sebagai eksperimen lokal atas string dan byte. Keduanya tidak membuat koneksi ke server.

Dari root repository:

```bash
cd web-application/http/encoding-decoding-normalization
node --version
curl --version
sudo ss -ltnp '( sport = :9400 )'
```

Jika server belum berjalan dan port tersedia, jalankan `node ../http-request-processing/app.js` di terminal pertama. Jika sudah ada listener, pastikan listener tersebut memang server lab yang dimaksud. Jangan menghentikan service lain secara sembarangan.

Jalankan script eksperimen di folder `encoding-decoding-normalization/` pada terminal kedua. Dari root repository, gunakan `cd web-application/http/encoding-decoding-normalization`.

### Experiment 1 — Character dan byte

Buat file `encoding.js`:

```javascript
const values = ['A', 'é', '😀'];

for (const value of values) {
    const bytes = Buffer.from(value, 'utf8');

    console.log({
        value,
        stringLength: value.length,
        codePoints: [...value].length,
        byteLength: bytes.length,
        hex: bytes.toString('hex'),
        decoded: bytes.toString('utf8')
    });
}
```

Jalankan `node encoding.js`.

Expected output (format tampilan object dapat berbeda):

```text
{ value: 'A', stringLength: 1, codePoints: 1, byteLength: 1, hex: '41', decoded: 'A' }
{ value: 'é', stringLength: 1, codePoints: 1, byteLength: 2, hex: 'c3a9', decoded: 'é' }
{ value: '😀', stringLength: 2, codePoints: 1, byteLength: 4, hex: 'f09f9880', decoded: '😀' }
```

Observation: `😀` menggunakan dua UTF-16 code units, satu code point, dan empat UTF-8 bytes. Tidak ada encryption dalam eksperimen ini. `Buffer` adalah byte container; encoding digunakan saat mengonversi antara teks dan byte.

### Experiment 2 — Raw request target vs parsed query value

```bash
curl -sS 'http://127.0.0.1:9400/search?q=hello%20world' | jq '.request'
```

Jika `jq` tidak tersedia, hilangkan `| jq '.request'` untuk melihat JSON lengkap. `-sS` menyembunyikan progress meter tetapi menampilkan error curl. Tanda petik tunggal melindungi URL dari interpretasi shell, termasuk `&` dan karakter khusus lain.

Expected output bagian request:

```json
{
  "method": "GET",
  "target": "/search?q=hello%20world",
  "httpVersion": "1.1",
  "pathname": "/search",
  "query": [["q", "hello world"]]
}
```

Bandingkan `target` dengan `query[0][1]`. Representasi encoded tetap terlihat pada request target, sementara nilai parameter telah didecode.

Untuk melihat data dari perspektif client:

```bash
curl --trace-ascii - 'http://127.0.0.1:9400/search?q=hello%20world'
```

Trace curl bukan packet capture. Ia menunjukkan data yang dikirim/diterima oleh curl. Jika ingin mengamati plaintext pada loopback, opsional jalankan `sudo tcpdump -i lo -nn -A 'tcp port 9400'` di terminal terpisah. Batas packet tidak identik dengan batas HTTP message.

### Experiment 3 — Literal plus dan form encoding

```bash
curl -sS 'http://127.0.0.1:9400/search?q=C++' | jq '.request'
curl -sS 'http://127.0.0.1:9400/search?q=C%2B%2B' | jq '.request'
curl -sS -G http://127.0.0.1:9400/search --data-urlencode 'q=C++' | jq '.request'
```

| Request | Parsed q |
|---|---|
| `q=C++` | `"C  "` (dua spasi) |
| `q=C%2B%2B` | `"C++"` |
| `--data-urlencode 'q=C++'` | `"C++"` |

`-G` memindahkan data dari opsi data ke query string untuk GET pada contoh ini. `--data-urlencode` melakukan encoding terhadap nilai sehingga plus literal tidak disalahartikan sebagai spasi. `jq '.request'` membatasi JSON output pada field request.

Eksperimen tambahan untuk membedakan struktur dan data:

```bash
curl -sS 'http://127.0.0.1:9400/search?q=keyboard&mouse' | jq '.request.query'
curl -sS 'http://127.0.0.1:9400/search?q=keyboard%26mouse' | jq '.request.query'
```

Expected: request pertama mempunyai dua pasangan parameter, request kedua hanya satu. Parser memisahkan parameter berdasarkan struktur sebelum melakukan decoding nilai.

## 9. Double Encoding dan Double Decoding

Double encoding terjadi saat hasil encoding diproses kembali oleh encoder. Contoh space:

```text
hello world
    | encodeURIComponent
    v
hello%20world
    | encodeURIComponent
    v
hello%2520world
    | decodeURIComponent
    v
hello%20world
    | decodeURIComponent
    v
hello world
```

Pada encoding kedua, `%` menjadi `%25` karena diperlakukan sebagai data literal. Decoder tidak otomatis mengulangi operasi sampai seluruh percent-encoding hilang.

### Experiment 4 — Decoding bertahap

Buat `double-encoding.js`:

```javascript
const original = 'hello world';
const encodedOnce = encodeURIComponent(original);
const encodedTwice = encodeURIComponent(encodedOnce);
const decodedOnce = decodeURIComponent(encodedTwice);
const decodedTwice = decodeURIComponent(decodedOnce);

console.log('Original      :', original);
console.log('Encoded once  :', encodedOnce);
console.log('Encoded twice :', encodedTwice);
console.log('Decoded once  :', decodedOnce);
console.log('Decoded twice :', decodedTwice);
```

Jalankan `node double-encoding.js`.

```text
Original      : hello world
Encoded once  : hello%20world
Encoded twice : hello%2520world
Decoded once  : hello%20world
Decoded twice : hello world
```

Buktikan pada HTTP Inspection Server:

```bash
curl -sS 'http://127.0.0.1:9400/search?q=hello%2520world' | jq '.request'
```

Expected: target mengandung `hello%2520world`, nilai `q` menjadi `hello%20world`.

```javascript
const url = new URL('/search?q=hello%2520world', 'http://localhost');
const value = url.searchParams.get('q');
console.log(value);                        // hello%20world
console.log(decodeURIComponent(value));   // hello world
```

### Mengapa hal ini relevan dengan security?

```text
Incoming value: hello%2520world
          |
          v
Component A decodes: hello%20world
          |
          v
Security validation checks this representation
          |
          v
Component B decodes again: hello world
          |
          v
Application uses a different representation
```

Masalah bukan sekadar terdapat dua decoder. Nested encoding bisa sah jika protocol memang mendefinisikannya. Masalah muncul ketika data yang diperiksa dan data yang digunakan memiliki interpretasi yang tidak konsisten sehingga aturan keamanan dilanggar.

Jangan otomatis memanggil `decodeURIComponent()` pada nilai dari `URLSearchParams`, atau membuat loop decoding sampai string tidak berubah. Tentukan format yang diharapkan, decode sesuai aturan pada setiap boundary, lalu validasi makna akhir sesuai operasi. RFC 3986 bagian 2.4 memperingatkan tentang repeated percent-encoding/decoding pada string yang sama.

## 10. Normalization — menyeragamkan representasi

Secara literal, *normalization* berarti menyesuaikan sesuatu ke bentuk yang dianggap standar. Secara teknis, normalization merupakan transformasi berdasarkan aturan kesetaraan atau konsistensi tertentu agar data lebih mudah dibandingkan, diproses, atau disimpan. *Canonicalization* sering digunakan untuk menyebut pemilihan representasi baku dari beberapa bentuk yang dianggap setara menurut aturan tertentu.

| Input | Mekanisme | Output |
|---|---|---|
| `hello%20world` | Percent-decoding | `hello world` |
| `aGVsbG8=` | Base64 decoding | `hello` |
| `SHOP.LAB.TEST` | Hostname normalization | `shop.lab.test` |
| `/products/../orders` | URL dot-segment normalization | `/orders` |
| `https://shop.lab.test:443` | Default port normalization | `https://shop.lab.test/` |

Decoding menginterpretasikan representasi encoded. Normalization menyeragamkan representasi berdasarkan aturan suatu konteks. Parser dapat melakukan kedua operasi pada bagian data yang berbeda. Normalization tidak otomatis membuktikan bahwa input aman, dan tidak semua transformasi dapat dibalik ke representasi asli.

### Experiment 5 — URL normalization dan delimiter

Jalankan potongan kode berikut menggunakan Node.js REPL (`node`, keluar dengan `.exit`) atau file JavaScript terpisah:

```javascript
const url = new URL('HTTPS://SHOP.LAB.TEST:443/products/../orders');
console.log(url.href);
```

Expected output:

```text
https://shop.lab.test/orders
```

```text
HTTPS              -> https                (scheme)
SHOP.LAB.TEST      -> shop.lab.test        (hostname)
:443               -> omitted              (default port)
/products/../orders -> /orders             (dot segments)
```

`new URL()` melakukan operasi ini tanpa DNS lookup, network request, atau filesystem access. Effective port tetap 443. Tidak ada satu aturan normalization yang tepat untuk seluruh URL: DNS hostname tidak case-sensitive, sedangkan `/Products` dan `/products` dapat mengidentifikasi resource berbeda menurut implementasi aplikasi. Jangan otomatis mengubah seluruh URL menjadi lowercase.

Apakah URL parser mendecode seluruh path?

```javascript
const url = new URL('/files/a%2Fb', 'http://localhost');
console.log(url.pathname);
console.log(decodeURIComponent(url.pathname));
```

Expected output:

```text
/files/a%2Fb
/files/a/b
```

`%2F` tetap dipertahankan dalam `url.pathname`. Pemanggilan decoder secara eksplisit menghasilkan slash literal yang dapat ditafsirkan sebagai pemisah path segment. URL path yang mempunyai encoded slash dan path yang mempunyai slash literal tidak otomatis mempunyai semantik routing yang sama. Jangan mendecode seluruh URL sebelum memisahkan komponennya; delimiter dapat berubah fungsi dari data menjadi struktur.

Pengamatan pada HTTP Inspection Server:

```bash
curl -sS 'http://127.0.0.1:9400/files/a%2Fb' | jq '.request'
curl -sS 'http://127.0.0.1:9400/products/../orders' | jq '.request'
curl -sS --path-as-is 'http://127.0.0.1:9400/products/../orders' | jq '.request'
```

| Percobaan | Expected `target` | Expected `pathname` |
|---|---|---|
| Encoded slash | `/files/a%2Fb` | `/files/a%2Fb` |
| Curl default | `/orders` | `/orders` |
| Curl `--path-as-is` | `/products/../orders` | `/orders` |

`--path-as-is` meminta curl mempertahankan dot segments saat mengirim path; application URL parser tetap menerapkan normalization. Perbedaan ini menunjukkan lokasi transformasi, bukan bukti path traversal atau akses filesystem. Lab tidak membaca file berdasarkan path.

## 11. Unicode normalization

Dua string dapat terlihat identik tetapi memiliki code points dan byte berbeda. Contoh canonical equivalence:

```text
Composed:   é  (U+00E9)             -> C3 A9    (2 bytes)
Decomposed: é  (U+0065 + U+0301)    -> 65 CC 81 (3 bytes)
                     |
                     v NFC normalization
                  U+00E9
```

Unicode mendefinisikan normalization forms. NFC (*Normalization Form Canonical Composition*) menggunakan canonical decomposition lalu composition sesuai aturan. NFD menggunakan canonical decomposition. NFKC dan NFKD juga mempertimbangkan compatibility equivalence, sehingga dapat menghilangkan perbedaan yang penting pada konteks tertentu.

### Experiment 6 — Visual equality vs string equality

```javascript
const a = '\u00E9';
const b = 'e\u0301';

console.log(a);
console.log(b);
console.log(a === b);
console.log(Buffer.from(a, 'utf8').toString('hex'));
console.log(Buffer.from(b, 'utf8').toString('hex'));
console.log(a.normalize('NFC') === b.normalize('NFC'));
```

Expected output:

```text
é
é
false
c3a9
65cc81
true
```

`\u00E9` adalah Unicode escape dalam source code JavaScript, bukan percent-encoding. `\u0301` merupakan combining acute accent. JavaScript membandingkan string berdasarkan urutan code units; kesamaan tampilan glyph tidak membuktikan kesamaan representasi. Setelah NFC, kedua contoh ini memiliki representasi yang sama.

**Mengapa penting?** Username, identifier, text search, dan deduplication dapat bergantung pada aturan perbandingan. Jika sistem menerima representasi berbeda, tentukan kontrak perbandingan dan penyimpanan secara konsisten. Unicode normalization tidak menyelesaikan semua karakter yang terlihat mirip, misalnya karakter dari alfabet berbeda yang tidak canonically equivalent. Jangan menerapkan normalization sembarangan terhadap password, signed bytes, atau binary data; ikuti protocol dan kebijakan data yang berlaku.

## 12. Failure experiment — Invalid encoding dan error handling

`%ZZ` bukan triplet percent-encoding yang valid. `%C3%28` memakai dua triplet valid tetapi hasil byte `C3 28` bukan UTF-8 yang valid: byte `28` bukan continuation byte.

```javascript
for (const value of ['hello%20world', 'hello+world', '%ZZ', '%C3%28']) {
    let strict;
    try {
        strict = decodeURIComponent(value);
    } catch (error) {
        strict = error.name;
    }
    const forgiving = new URLSearchParams(`q=${value}`).get('q');
    console.log(JSON.stringify({ value, strict, forgiving }));
}
```

| Input | `decodeURIComponent()` | `URLSearchParams` |
|---|---|---|
| `hello%20world` | `hello world` | `hello world` |
| `hello+world` | `hello+world` | `hello world` |
| `%ZZ` | `URIError` | `%ZZ` |
| `%C3%28` | `URIError` | `�(` |

`decodeURIComponent()` bersifat strict terhadap malformed percent-encoding dan UTF-8 invalid. `URLSearchParams` menggunakan aturan form parsing yang forgiving: triplet yang tidak valid dapat tetap berupa karakter literal dan UTF-8 invalid dapat menghasilkan replacement character `U+FFFD`.

Perbedaan ini tidak berarti salah satu API selalu lebih aman. Pilih API sesuai kontrak data, kemudian pastikan validation dan penggunaan data konsisten. Jika aturan aplikasi mengharuskan representasi valid tanpa replacement, lakukan pemeriksaan yang sesuai sebelum kehilangan informasi tentang byte asli. Jangan menyimpulkan validitas hanya dari fakta parser menghasilkan output.

## 13. Security Mindset — memahami perubahan makna data

| Konsep atau kondisi | Hubungan dengan mekanisme saat ini |
|---|---|
| Path Traversal | Perbedaan interpretasi URL path dan filesystem path |
| XSS | Perbedaan konteks URL, HTML, dan JavaScript |
| Open Redirect | URL parsing dan destination validation |
| SSRF | Interpretasi URL oleh application HTTP client |
| Cache Poisoning | Perbedaan normalization cache dan backend |
| Broken Access Control | Ketidakkonsistenan interpretasi route dan resource |
| HTTP Parameter Pollution | Perbedaan parsing parameter dan pemilihan nilai |
| WAF inspection | Konsistensi data yang diperiksa dengan data yang digunakan |

Nama vulnerability di atas hanya memberi konteks penerapan. Tidak perlu mempelajarinya semua sekarang. Pertanyaan utamanya: siapa mengendalikan input, siapa melakukan transformasi, di mana trust boundary, representasi mana yang diperiksa, dan representasi mana yang akhirnya digunakan? Kemampuan mengubah representasi tidak membuktikan vulnerability. Harus ada bukti pelanggaran aturan keamanan yang relevan. Seluruh eksperimen terbatas pada lab sendiri atau sistem dengan izin eksplisit.

### Encoding bukan sanitization, validation, atau authorization

| Mekanisme | Tanggung jawab |
|---|---|
| Parsing | Menguraikan struktur data berdasarkan sintaks |
| Decoding | Menginterpretasikan representasi encoded |
| Normalization | Menyeragamkan representasi sesuai kontrak |
| Validation | Menentukan apakah data memenuhi aturan |
| Sanitization | Mengubah atau menghapus bagian data sesuai kebijakan tertentu |
| Escaping | Merepresentasikan karakter khusus sebagai data pada konteks tertentu |
| Authentication | Memverifikasi identitas pihak yang berinteraksi |
| Authorization | Menentukan apakah operasi terhadap resource diizinkan |

URL encoding tidak menggantikan HTML escaping, parameterized SQL query, maupun authorization. Masing-masing bekerja pada konteks dan tanggung jawab berbeda. Data valid secara sintaks masih dapat melanggar aturan bisnis atau hak akses.

## 14. End-to-end lifecycle

```text
CLIENT
  User input: C++ & kopi é
      |
      v  UTF-8 character encoding
  43 2B 2B 20 26 20 6B 6F 70 69 20 C3 A9
      |
      v  URL component serialization (encodeURIComponent)
  C%2B%2B%20%26%20kopi%20%C3%A9
      |
      v  HTTP message construction
  GET /search?q=C%2B%2B%20%26%20kopi%20%C3%A9 HTTP/1.1
      |
      v  TCP byte stream (TLS if HTTPS)
  [Optional: CDN / WAF / reverse proxy]
      |
      v  Node.js HTTP parser
  req.url (encoded request target)
      |
      v  Application URL parser + URLSearchParams
  q = 'C++ & kopi é'
      |
      v  Normalization if required by data contract
  Validation / authentication / authorization as appropriate
      |
      v  Application logic
  Search products (illustrative operation)
      |
      v  HTTP response
```

Alur ini konseptual. API client dapat melakukan UTF-8 dan percent-encoding sebagai satu operasi; form serializer dapat memakai `+` untuk spasi. Normalization tidak selalu terjadi setelah decoding: suatu parser dapat melakukan normalization sebelum atau selama pemrosesan komponen. Authentication dan authorization juga tidak selalu berada pada urutan yang ditunjukkan. Server inspeksi hanya memantulkan data, bukan mengimplementasikan search, identity, atau access control yang sesungguhnya.

## 15. Local vs Production

| Lab lokal | Production |
|---|---|
| Curl langsung ke Node.js loopback | Dapat melewati CDN, WAF, reverse proxy, TLS endpoint, dan beberapa service |
| HTTP parser dan URL parser dapat diamati | Beberapa parser dapat melakukan transformasi berbeda |
| Dummy input dipantulkan ke response | Hindari pengungkapan credential, PII, dan URL sensitif pada log/response |
| Contoh kecil, pembatasan body dari lab sebelumnya | Perlu batas ukuran, timeout, resource management, dan kontrak input |
| Tidak ada operasi bisnis | Perlu validation, identity, access control, dan encoding sesuai sink |

Periksa representasi yang diterima, diperiksa, dan diteruskan tiap komponen. Jangan berasumsi WAF melakukan normalization yang sama dengan backend. Gunakan observability yang tidak mengungkap data sensitif. Encoding bukan pengganti TLS. TLS tidak membuat input client otomatis tepercaya.

## 16. Verification, troubleshooting, dan cleanup

| Gejala | Diagnosis dan tindakan |
|---|---|
| `%20` masih terlihat pada `req.url` | Normal untuk request target encoded; bandingkan dengan `searchParams` |
| `+` menjadi spasi | Periksa aturan form URL encoding; encode literal plus sebagai `%2B` |
| `%2520` menjadi `%20` | Terjadi decoding satu tingkat; tentukan apakah format memang nested |
| `URIError` | Periksa malformed triplet atau UTF-8 invalid; jangan mengulang decoding tanpa alasan |
| String terlihat sama tetapi `===` false | Bandingkan code points, hex bytes, dan normalization policy |
| `String.length` berbeda dari byte length | Bandingkan UTF-16 code units dengan `Buffer.byteLength(value, 'utf8')` |
| Path berubah | Bandingkan curl trace, `req.url`, dan `url.pathname` |
| `curl: (7)` / connection refused | Periksa alamat, port, listener, dan terminal Node.js |
| `jq: command not found` | Jalankan curl tanpa pipe `jq`; filter JSON hanya untuk kenyamanan |

```bash
sudo ss -ltnp '( sport = :9400 )'
curl --trace-ascii - 'http://127.0.0.1:9400/search?q=hello%20world'
```

Hentikan server milik lab dan tcpdump (jika dijalankan) menggunakan `Ctrl+C` pada terminal masing-masing. Tidak ada konfigurasi DNS, Nginx, firewall, systemd, atau `/etc/hosts` yang harus diubah. Simpan file JavaScript dan Markdown untuk materi selanjutnya. Jangan mengirim credential asli ke server inspeksi atau mengekspose listener ke jaringan publik.

## 17. Understanding Check

Jawab dengan bahasa sendiri sebelum membuka kunci jawaban:

1. Mengapa byte `0A` berbeda makna dari teks `10`? Apakah binary representation merupakan encryption?
2. Mengapa `é` menjadi `%C3%A9`, bukan `%E9`, dalam UTF-8 percent-encoding?
3. Mengapa `decodeURIComponent('hello+world')` berbeda dari `new URLSearchParams('q=hello+world').get('q')`?
4. Apa hasil decoding satu kali dari `hello%2520world`? Mengapa?
5. Mengapa `req.url` berbeda dari nilai `URLSearchParams.get()`?
6. Mengapa dua string yang terlihat sama dapat memiliki byte berbeda? Apa peran NFC?
7. Apakah encoding dapat menggantikan authorization? Jelaskan tanggung jawab keduanya.
8. Kapan perbedaan interpretasi input dapat menjadi masalah keamanan? Bukti apa yang dibutuhkan?

<details>
<summary>Kunci jawaban dan mekanisme</summary>

1. `0A` adalah satu byte bernilai 10 decimal dan bermakna Line Feed jika ditafsirkan sebagai UTF-8. Teks `10` terdiri dari byte `31 30` (hex). Binary hanya representasi nilai, bukan encryption.
2. UTF-8 menghasilkan byte `C3 A9` untuk U+00E9; percent-encoding merepresentasikan setiap byte secara terpisah.
3. `decodeURIComponent()` tidak menerapkan aturan plus-as-space; `URLSearchParams` mengikuti aturan form parsing.
4. `hello%20world`, karena `%25` menjadi `%` dalam satu operasi decoding.
5. HTTP parser mempertahankan request target encoded; query parser menginterpretasikan nilai parameter sesuai format.
6. Contoh composed dan decomposed Unicode menggunakan urutan code point berbeda. NFC dapat menyeragamkan keduanya jika canonically equivalent.
7. Tidak. Encoding mengubah representasi; authorization memeriksa apakah operasi terhadap resource diizinkan.
8. Ketika data yang diperiksa dan digunakan mempunyai makna berbeda sehingga policy atau security boundary dilanggar. Perlu bukti tentang aturan yang seharusnya berlaku, interpretasi aktual, dan dampaknya; sekadar perubahan string bukan bukti vulnerability.

</details>

### Mastery checklist

- [ ] Saya dapat membedakan character, code point, UTF-16 code unit, dan byte UTF-8.
- [ ] Saya dapat menjelaskan mengapa encoding dibutuhkan meski byte sudah bisa dikirim.
- [ ] Saya dapat memprediksi hasil percent-encoding, form encoding, dan decoding tanpa menghafal payload.
- [ ] Saya dapat membuktikan perbedaan request target dengan nilai query hasil parsing.
- [ ] Saya dapat menjelaskan kapan double decoding terjadi dan mengapa konsistensi diperlukan.
- [ ] Saya dapat membedakan URL normalization dan Unicode normalization.
- [ ] Saya dapat menjelaskan perbedaan strict dan forgiving parser berdasarkan eksperimen.
- [ ] Saya dapat membedakan representasi, makna, dan kepercayaan terhadap data.

Checklist ini tidak menandakan lab selesai. Isi setelah melakukan eksperimen mandiri dan mampu menjelaskan hasilnya. Tidak ada target jumlah materi atau batas waktu.

## 18. Referensi resmi

- [RFC 3986 — URI Generic Syntax](https://www.rfc-editor.org/rfc/rfc3986.html), khususnya bagian 2 (characters), 2.4 (when to encode or decode), dan 6 (normalization).
- [RFC 3629 — UTF-8](https://www.rfc-editor.org/rfc/rfc3629.html) — representasi byte dan validitas sequence UTF-8.
- [RFC 4648 — Base Encodings](https://www.rfc-editor.org/rfc/rfc4648.html) — Base64 dan Base64URL.
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) — Content-Length dan semantik HTTP.
- [WHATWG URL Standard](https://url.spec.whatwg.org/) — URL parsing, percent-encoding, form-url-encoded parsing dan serialisasi.
- [Unicode Standard Annex #15](https://unicode.org/reports/tr15/) — Unicode normalization forms.
- [Node.js Buffer API](https://nodejs.org/api/buffer.html) — Buffer dan encoding.
- [Node.js URL API](https://nodejs.org/api/url.html) — URL dan URLSearchParams.
- [curl manual](https://curl.se/docs/manpage.html) — `--data-urlencode`, `--get`, `--path-as-is`, dan trace.

Referensi dicantumkan untuk pendalaman dan tidak diperiksa ulang secara online dalam revisi ini.

## 19. Verifikasi aktual pada environment terisolasi

Seluruh 11 blok JavaScript dalam dokumen dijalankan secara terpisah menggunakan Node.js v22.16.0. Pemeriksaan tambahan menggunakan `node:assert/strict` untuk membandingkan nilai aktual dengan nilai yang diharapkan. Source code `app.js` diekstrak tanpa perubahan dari `http-request-processing.md` versi terbaru, diperiksa sintaksnya, lalu dijalankan sementara pada `127.0.0.1:9400`. Pengujian HTTP menggunakan curl 8.10.1; JSON response diperiksa melalui assertion Python. Server pengujian dihentikan setelah selesai.

| Pemeriksaan | Hasil aktual |
|---|---|
| Character, UTF-16 code units, UTF-8 bytes | Lulus: A, é, dan 😀 sesuai tabel |
| Base64 round-trip | Lulus: `hello` → `aGVsbG8=` → `hello` |
| Percent-encoding dan form encoding | Lulus: `%C3%A9`, `%20`, dan `+` sesuai konteks |
| Raw HTTP request target vs parsed query | Lulus: `hello%20world` → `hello world` |
| Literal plus dan curl `--data-urlencode` | Lulus: `C++` mentah menjadi C dan dua spasi; encoded plus menjadi `C++` |
| Delimiter `&` vs `%26` | Lulus: dua pasangan vs satu pasangan parameter |
| Double encoding/decoding | Lulus: hasil per tahap sesuai contoh, termasuk HTTP query |
| URL normalization | Lulus: scheme, hostname, default port, dot segments |
| Encoded slash dan curl `--path-as-is` | Lulus: perbedaan target dan pathname sesuai tabel |
| Unicode normalization | Lulus: composed/decomposed berbeda sebelum NFC, sama setelah NFC |
| Invalid percent-encoding dan UTF-8 | Lulus: strict decoder menolak, form parser menghasilkan nilai sesuai tabel |
| Curl trace | Lulus: request line yang diharapkan teramati |

Packet capture menggunakan tcpdump, browser, TLS, Nginx/CDN/WAF, dan environment laptop pengguna tidak diuji dalam revisi ini. Pengujian membuktikan contoh pada implementasi dan versi tersebut, bukan semua parser. Pengujian lokal di atas tidak berarti pengguna telah menyelesaikan lab mandiri.

## 20. Posisi roadmap berikutnya

```text
MAIN TRACK — WEB & APPLICATION ENGINEERING
└── WEB-01 — HTTP Deep Dive
    ├── 01. HTTP Message & Request Processing      (materi diberikan)
    ├── 02. URL, Path & Query String               (materi diberikan)
    ├── 03. Encoding, Decoding & Normalization     (materi sekarang)
    ├── 04. HTTP Headers & Cookies                 (berikutnya)
    ├── 05. Content-Type & Body Parsing
    ├── 06. HTTP Methods & Semantics
    ├── 07. HTTP Message Framing
    ├── 08. HTTP Connection Reuse
    └── 09. HTTP Proxy & Request Inspection

SUPPORTING TRACK — CYBERSECURITY
SECURITY MINDSET — diterapkan pada kedua jalur
```

Materi berikutnya: **WEB-01.04 — HTTP Headers & Cookies**. Kita mulai dari pertanyaan siapa yang membuat header, siapa yang memprosesnya, dan bagaimana server membedakan klaim client dari informasi tepercaya. Setelah itu, pelajari bagaimana browser menyimpan cookie dan bagaimana aplikasi membangun session di atas HTTP.

**Mental model:** Representasi data, makna data, dan kepercayaan terhadap data merupakan tiga hal berbeda. Client mengirim representasi; parser menginterpretasikan data; aplikasi menentukan makna dan menegakkan aturan penggunaan data. Ukuran kemajuan adalah kemampuan menjelaskan dan membuktikan mekanisme, bukan banyaknya topik yang diselesaikan.

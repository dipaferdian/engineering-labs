# HTTP Status Codes

> Engineering Labs — Tahap 8: HTTP Deep Dive, submateri 10.

## 1. Pengertian

HTTP Status Code adalah kode tiga digit yang menyampaikan hasil pemrosesan HTTP request kepada client melalui HTTP response.

```http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 15

{"status":"ok"}
```

`200` adalah status code, `OK` adalah reason phrase pada HTTP/1.1, dan JSON merupakan response body. Client dapat mengetahui semantik hasil request tanpa membaca body. HTTP/2 dan HTTP/3 menggunakan pseudo-header `:status`, tanpa reason phrase.

## 2. Tujuan dan klasifikasi

Status code menyediakan semantik standar agar client dapat menentukan tindakan berikutnya secara programmatic. Digit pertama menentukan kelas response.

| Kelas | Nama | Makna |
|---|---|---|
| 1xx | Informational | Informasi sementara |
| 2xx | Successful | Request berhasil diterima, dipahami, dan diterima secara semantik |
| 3xx | Redirection | Tindakan lanjutan diperlukan atau cache dapat digunakan |
| 4xx | Client Error | Request dianggap bermasalah atau tidak dapat dipenuhi |
| 5xx | Server Error | Server gagal memenuhi request |

### Status code yang umum

| Code | Makna |
|---|---|
| 100 Continue | Client dapat melanjutkan pengiriman request |
| 101 Switching Protocols | Beralih protocol pada HTTP/1.1 |
| 200 OK | Request berhasil |
| 201 Created | Resource berhasil dibuat |
| 204 No Content | Berhasil tanpa response body |
| 301 Moved Permanently | Resource berpindah permanen |
| 302 Found | Redirect sementara |
| 304 Not Modified | Representasi cache masih dapat digunakan setelah validasi |
| 400 Bad Request | Request dianggap bermasalah |
| 401 Unauthorized | Membutuhkan authentication yang valid |
| 403 Forbidden | Server memahami tetapi menolak memenuhi request |
| 404 Not Found | Resource tidak ditemukan atau keberadaannya tidak diungkapkan |
| 405 Method Not Allowed | Method tidak didukung target resource |
| 429 Too Many Requests | Terlalu banyak request |
| 500 Internal Server Error | Kondisi internal tak terduga menghalangi pemenuhan request |
| 502 Bad Gateway | Gateway menerima response upstream yang tidak valid |
| 503 Service Unavailable | Service sementara tidak mampu menangani request |
| 504 Gateway Timeout | Gateway tidak memperoleh response upstream tepat waktu |

Utamakan pemahaman kategori dan semantik, bukan hafalan seluruh kode.

## 3. Siapa yang menghasilkan status code?

Status code tidak selalu berasal dari backend application. Komponen perantara yang memproses HTTP juga dapat menghasilkan response sendiri.

```text
Browser / Client
       |
       v
CDN / WAF             -> 403 / 429 (contoh)
       |
       v
Nginx / Reverse Proxy -> 502 / 504 (contoh)
       |
       v
Backend Application   -> 200 / 404 / 500 (contoh)
```

Jika WAF menghasilkan `403`, request mungkin tidak mencapai backend. Jika reverse proxy menghasilkan `504`, backend mungkin masih berjalan tetapi tidak memberikan response tepat waktu.

Dalam troubleshooting, status code adalah petunjuk, bukan bukti tunggal root cause. Periksa logs dan kondisi upstream untuk mengetahui komponen yang menghasilkan response dan penyebab kegagalan.

## 4. HTTP Error vs Network Error

| Kondisi | HTTP status code yang diterima client |
|---|---|
| DNS resolution gagal | Tidak ada jika belum menerima HTTP response |
| TCP connection refused | Tidak ada jika belum menerima HTTP response |
| TLS handshake gagal | Tidak ada jika belum menerima HTTP response |
| Resource tidak ditemukan | Bisa 404 |
| Backend mengalami exception | Bisa 500 |
| Gateway gagal memperoleh response upstream yang valid | Bisa 502 |

```text
DNS Resolution -> TCP Connection -> TLS Handshake (HTTPS)
    -> HTTP Request -> HTTP Response -> Status Code
```

Alur ini menggambarkan HTTPS melalui TCP dengan koneksi baru. Jika client menerima `500`, komunikasi HTTP dengan suatu komponen telah terjadi. Namun, hal tersebut tidak membuktikan bahwa semua dependency atau koneksi upstream berhasil. Proxy dapat mengubah kegagalan jaringan upstream menjadi HTTP error bagi client.

## 5. Status Code vs Response Body

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"success":false,"error":"User not found"}
```

Status code menyatakan keberhasilan pada level HTTP, sedangkan body menyatakan kegagalan pada level aplikasi. HTTP tidak otomatis memvalidasi kesesuaian keduanya.

Jika request bertujuan mengambil resource yang tidak ditemukan, response yang lebih tepat adalah:

```http
HTTP/1.1 404 Not Found
Content-Type: application/json

{"success":false,"error":"User not found"}
```

Kedua contoh merupakan ilustrasi semantik; message framing tidak ditampilkan secara lengkap.

## 6. Perilaku fetch() pada Node.js

```javascript
try {
  const response = await fetch('http://127.0.0.1:8080/users/123');

  console.log(response.status);
  console.log(response.ok);

  if (!response.ok) {
    console.log('HTTP Error:', response.status);
  }
} catch (error) {
  console.log('Request failed:', error.message);
}
```

`response.ok` bernilai `true` untuk status 200–299. `fetch()` tidak otomatis menolak promise ketika menerima 404 atau 500. Network error seperti connection refused dapat menyebabkan promise ditolak.

## 7. Lab opsional — Observasi status code

Simpan sebagai `server.js`:

```javascript
const http = require('node:http');

http.createServer((req, res) => {
  if (req.url === '/') {
    res.writeHead(200);
    return res.end('Success');
  }

  if (req.url === '/error') {
    res.writeHead(500);
    return res.end('Internal Server Error');
  }

  res.writeHead(404);
  res.end('Not Found');
}).listen(8080, '127.0.0.1');
```

Jalankan `node server.js`, kemudian dari terminal lain:

```bash
curl -i http://127.0.0.1:8080/
curl -i http://127.0.0.1:8080/unknown
curl -i http://127.0.0.1:8080/error
```

Ekspektasi: masing-masing menghasilkan status 200, 404, dan 500. Hentikan server dengan Ctrl+C, lalu ulangi request pertama. Jika tidak ada service lain pada port tersebut, koneksi akan gagal tanpa HTTP status code.

Bandingkan HTTP error dengan connection error. Lab ini belum dijalankan atau diverifikasi.

## 8. Mental model dan indikator pemahaman

HTTP Status Code merupakan standardized response semantics, bukan mekanisme untuk mendeteksi seluruh kegagalan sistem.

- Status code ditentukan oleh komponen yang menghasilkan response.
- HTTP error berbeda dengan network error.
- Status code menyampaikan semantik HTTP; body dapat memberikan detail aplikasi.
- Status code membantu client menentukan tindakan selanjutnya dan menjadi titik awal troubleshooting.

Indikator pemahaman: mampu menjelaskan mengapa client dapat menerima 502 atau 504 meskipun backend tidak menghasilkan HTTP response, serta mengapa fetch() tidak otomatis melempar exception ketika menerima 404.

## Referensi dan kelanjutan

- [RFC 9110 — Section 15: Status Codes](https://www.rfc-editor.org/rfc/rfc9110.html#section-15)
- Materi berikutnya: **11. Content Negotiation**.

# 9. HTTP Methods & Semantics

## 1. HTTP Method

HTTP Method mendefinisikan maksud operasi yang diminta client terhadap target resource.

```http
GET /users/42 HTTP/1.1
Host: example.com
```

- `GET`: operasi yang diminta.
- `/users/42`: target resource.
- `HTTP/1.1`: versi protocol.

Resource yang sama dapat menerima method berbeda. HTTP semantics merupakan kontrak komunikasi yang dipahami client, server, proxy, dan cache, bukan aturan implementasi database.

## 2. Method Semantics

| Method | Semantics |
|---|---|
| GET | Mengambil representasi resource |
| HEAD | Seperti GET, tetapi tanpa response content |
| POST | Meminta target resource memproses data sesuai semantics resource tersebut |
| PUT | Membuat atau mengganti state target resource dengan representasi yang dikirim |
| PATCH | Menerapkan instruksi perubahan terhadap resource |
| DELETE | Menghapus asosiasi target URI dengan fungsionalitas resource saat ini |
| OPTIONS | Mengetahui opsi komunikasi yang tersedia |
| CONNECT | Membentuk tunnel |
| TRACE | Melakukan diagnostic loopback request |

POST tidak selalu berarti membuat data. DELETE tidak selalu berarti menghapus data secara fisik dari database.

## 3. Safe Methods

Safe Method adalah method yang secara semantics tidak meminta perubahan state pada server: GET, HEAD, OPTIONS, dan TRACE.

```http
GET /users/42
```

Server tetap boleh melakukan access logging, metrics, dan aktivitas internal lainnya. Safe tidak berarti tidak ada side effect sama sekali.

Browser, crawler, dan cache dapat melakukan automated request atau prefetching berdasarkan semantics tersebut. Endpoint seperti `GET /users/42/delete` yang benar-benar menghapus user melanggar semantics GET.

## 4. Idempotency

Idempotency berarti efek yang dimaksudkan dari beberapa request identik sama dengan efek satu request tersebut, dengan asumsi tidak ada operasi lain yang mengubah state.

### PUT — menetapkan nilai

```http
PUT /accounts/1/balance
Content-Type: application/json

{"balance": 200}
```

```text
Initial     PUT 1     PUT 2     PUT 3
  100   -->  200  -->  200  -->  200
```

### POST — menambahkan nilai

```http
POST /accounts/1/deposits
Content-Type: application/json

{"amount": 100}
```

```text
Initial     POST 1    POST 2    POST 3
  100   -->  200  -->  300  -->  400
```

### DELETE — response dapat berbeda

| Request | Contoh response | State resource |
|---|---|---|
| Pertama | 204 No Content | Tidak tersedia |
| Kedua | 404 Not Found | Tidak tersedia |
| Ketiga | 404 Not Found | Tidak tersedia |

Idempotency berkaitan dengan efek yang dimaksudkan, bukan kesamaan response. Logging atau riwayat revisi masih dapat bertambah.

## 5. Method Properties

| Method | Safe | Idempotent | Cacheable response |
|---|---|---|---|
| GET | Ya | Ya | Ya |
| HEAD | Ya | Ya | Ya |
| POST | Tidak | Tidak | Bersyarat |
| PUT | Tidak | Ya | Tidak |
| PATCH | Tidak | Tidak | Bersyarat |
| DELETE | Tidak | Ya | Tidak |
| OPTIONS | Ya | Ya | Tidak |
| CONNECT | Tidak | Tidak | Tidak |
| TRACE | Ya | Ya | Tidak |

Semua safe method bersifat idempotent, tetapi tidak sebaliknya. POST dan PATCH dapat dirancang idempotent pada level aplikasi, tetapi bukan properti yang dijamin oleh method semantics.

Cacheable bukan berarti setiap response otomatis disimpan. Aturan caching, status code, dan headers tetap berlaku. POST dan PATCH memiliki persyaratan khusus, termasuk explicit freshness information dan Content-Location yang sesuai; response tersimpan dapat digunakan untuk GET atau HEAD sesuai aturan masing-masing, bukan untuk melewati operasi POST atau PATCH berikutnya.

## 6. Idempotency dalam Networking

```text
Client                         Server
  |---- POST /payments --------->|
  |                              | Payment processed
  |<------- response -------X----|
  | Timeout                      |
  |---- Retry? ----------------->|
```

Network failure dapat terjadi setelah server memproses request tetapi sebelum client menerima response. Client tidak mengetahui apakah operasi berhasil. Retry terhadap operasi non-idempotent dapat menyebabkan payment diproses dua kali.

Idempotent method memungkinkan retry yang lebih aman terhadap communication failure. Untuk operasi seperti payment, aplikasi dapat menerapkan **Idempotency Key** untuk mengenali request berulang dan mencegah duplikasi operasi bisnis. Key saja tidak cukup tanpa implementasi deduplication yang benar di server.

Konsep terkait: retry mechanism, fault tolerance, distributed systems.

## 7. PUT vs PATCH

Resource awal:

```json
{"name":"Alice","email":"alice@example.com","age":25}
```

PUT mengirim representasi pengganti:

```http
PUT /users/42
Content-Type: application/json

{"name":"Alice","email":"alice@example.com","age":26}
```

PATCH mengirim instruksi perubahan:

```http
PATCH /users/42
Content-Type: application/merge-patch+json

{"age":26}
```

PATCH tidak selalu idempotent; efeknya bergantung pada format dan operasi patch. Menetapkan age ke 26 berbeda dengan menambahkan nilai atau memasukkan item baru ke array setiap kali request dijalankan.

## 8. HTTP Method vs CRUD

| CRUD | HTTP Method yang umum digunakan |
|---|---|
| Create | POST / PUT |
| Read | GET |
| Update | PUT / PATCH |
| Delete | DELETE |

Mapping ini bukan aturan wajib HTTP.

```text
HTTP Method       -> Protocol semantics
Application Logic -> Business operation
CRUD              -> Data operation
Database          -> Persistence
```

Contoh `POST /orders/42/cancel` merupakan business operation yang mungkin melibatkan beberapa database operation sekaligus.

## 9. Lab — Observing Method Semantics

Tujuan: mengamati perbedaan safe, idempotent, dan non-idempotent operation menggunakan Node.js built-in module.

Buat `server.js`:

```javascript
const http = require('node:http');

let counter = 0;

http.createServer(async (req, res) => {
  let body = '';

  for await (const chunk of req) {
    body += chunk;
  }

  switch (req.method) {
    case 'GET':
      break;
    case 'PUT':
      counter = Number(body);
      break;
    case 'POST':
      counter += Number(body);
      break;
    default:
      res.writeHead(405, { Allow: 'GET, PUT, POST' });
      return res.end();
  }

  res.setHeader('Content-Type', 'application/json');
  res.end(JSON.stringify({ counter }));
}).listen(3000, '127.0.0.1');
```

Jalankan:

```bash
node server.js
```

### Eksperimen 1 — GET

```bash
curl localhost:3000
curl localhost:3000
curl localhost:3000
```

### Eksperimen 2 — PUT

```bash
curl -X PUT -H 'Content-Type: text/plain' -d '10' localhost:3000
curl -X PUT -H 'Content-Type: text/plain' -d '10' localhost:3000
curl -X PUT -H 'Content-Type: text/plain' -d '10' localhost:3000
```

### Eksperimen 3 — POST

```bash
curl -X POST -H 'Content-Type: text/plain' -d '10' localhost:3000
curl -X POST -H 'Content-Type: text/plain' -d '10' localhost:3000
curl -X POST -H 'Content-Type: text/plain' -d '10' localhost:3000
```

### Expected behavior

| Method | Request 1 | Request 2 | Request 3 |
|---|---:|---:|---:|
| GET | 0 | 0 | 0 |
| PUT | 10 | 10 | 10 |
| POST | 20 | 30 | 40 |

Hasil tersebut merupakan prediksi jika eksperimen dijalankan berurutan dari server baru, bukan hasil eksekusi aktual. Server sengaja minimal, tanpa validation dan persistence, serta hanya mendengarkan loopback interface.

Amati perubahan counter. Nama method saja tidak memaksa server mengikuti semantics; application logic bertanggung jawab memenuhinya.

## 10. Mental Model

```text
HTTP Request
    |-- Method  : Apa yang ingin dilakukan?
    |-- URI     : Resource mana?
    |-- Headers : Metadata dan kontrol
    |-- Body    : Data yang dikirim
    v
Application Logic
    v
Resource State
```

- **Method:** maksud operasi.
- **Safe:** client tidak meminta perubahan state.
- **Idempotent:** efek yang dimaksudkan tetap sama ketika request identik diulang.
- **Cacheable:** response dapat disimpan dan digunakan kembali sesuai aturan HTTP.
- **Implementation:** bertanggung jawab memenuhi kontrak semantics.

HTTP semantics berlaku pada HTTP/1.1, HTTP/2, dan HTTP/3 meskipun transport dan message framing berbeda.

## Referensi

- [RFC 9110 — HTTP Semantics, Section 9](https://www.rfc-editor.org/rfc/rfc9110.html#section-9)
- [RFC 9110 — Common Method Properties](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2)
- [RFC 9111 — HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html)
- [RFC 5789 — PATCH Method for HTTP](https://www.rfc-editor.org/rfc/rfc5789.html)
- [RFC 7396 — JSON Merge Patch](https://www.rfc-editor.org/rfc/rfc7396.html)

## Materi Berikutnya

10. HTTP Status Codes & Response Semantics

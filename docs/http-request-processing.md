# WEB-01.01 — HTTP Message & Request Processing

> Main Track: Web & Application Engineering | Supporting Track: Cybersecurity
>
> Progressive Disclosure — konsep dahulu, pendalaman sesuai kebutuhan.

## Konsep inti
HTTP adalah protocol pertukaran pesan antara client dan server. Request menyampaikan permintaan; response menyampaikan hasil. HTTP tidak menentukan business logic aplikasi.

```http
POST /orders HTTP/1.1
Host: shop.lab.test
Content-Type: application/json
Content-Length: 14

{"quantity":2}
```

Request line berisi method, target, dan versi. Headers membawa metadata; baris kosong memisahkan headers dari body. Content-Length menyatakan panjang body dalam byte pada contoh ini. Response memiliki status line, headers, dan body jika diizinkan.

## Cara kerja
```text
Client → HTTP bytes → HTTP parser → req
    → URL / body parsing → Security checks → Business logic → Response
```

Node.js menyediakan `req.method`, `req.url`, `req.headers` dan body sebagai stream. Aplikasi dapat mengumpulkan body, mendecode teks dan menjalankan `JSON.parse()`.

| Mekanisme | Pertanyaan |
|---|---|
| Parsing | Apakah struktur dapat diinterpretasikan? |
| Validation | Apakah nilai memenuhi aturan? |
| Authentication | Siapa pengguna? |
| Authorization | Apakah operasi diizinkan? |

JSON `{"quantity":-10}` valid secara sintaks, tetapi belum tentu valid secara bisnis. Header `X-User-Role: admin` juga hanya klaim client. HTTPS tidak menjadikan input otomatis tepercaya.

## Observasi opsional
Jalankan inspection server `app.js` dari referensi lengkap pada port 9400, lalu:

```bash
curl -s 'http://127.0.0.1:9400/products?id=10'
curl -s http://127.0.0.1:9400/orders -H 'Content-Type: application/json' -d '{"quantity":2}'
```

Amati bahwa query `id` berupa string, sedangkan quantity hasil JSON parsing berupa number. Server hanya melakukan inspeksi, bukan membuat order. Gunakan data dummy dan hentikan server dengan Ctrl+C setelah selesai.

## Mental model
Client mengirim data; parser menginterpretasikan; aplikasi menentukan tindakan; security controls menentukan apakah tindakan diizinkan.

Pertanyaan pemahaman: apakah JSON valid otomatis aman? Mengapa header role tidak membuktikan hak akses?

**Berikutnya:** URL, Path & Query String.

## Pendalaman dan referensi

[Materi lengkap, source code, eksperimen, troubleshooting dan catatan verifikasi](reference/http-request-processing.md).

- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html) — message format, parsing, framing.
- [Node.js HTTP](https://nodejs.org/api/http.html) — IncomingMessage, ServerResponse, headers.
- [Node.js URL](https://nodejs.org/api/url.html) — WHATWG URL dan URLSearchParams.
- [Node.js Streams](https://nodejs.org/api/stream.html) — Readable Stream dan iterator.
- [Node.js Buffer](https://nodejs.org/api/buffer.html) — byte dan encoding.
- [curl manual](https://curl.se/docs/manpage.html) — verbose, trace, headers dan body.

Status: materi tersedia; penyelesaian lab mandiri belum dikonfirmasi. Contoh observasi adalah expected behavior, tidak diuji ulang dalam revisi ini.

# WEB-01.02 — URL, Path, Query String & URL Parsing

> Main Track: Web & Application Engineering | Supporting Track: Cybersecurity
>
> Progressive Disclosure — konsep dahulu, pendalaman sesuai kebutuhan.

## Konsep inti
URL (Uniform Resource Locator) adalah alamat resource sekaligus informasi cara mengaksesnya.

```text
https://shop.example.com:443/products?id=10#reviews
  scheme      hostname   port   path   query fragment
```

| Bagian | Fungsi |
|---|---|
| Scheme | Menentukan skema akses, misalnya HTTPS |
| Hostname | Nama host untuk resolusi dan identifikasi tujuan |
| Port | Endpoint transport tujuan |
| Path | Mengidentifikasi resource menurut aplikasi |
| Query | Data tambahan dalam URL |
| Fragment | Referensi lokal pada client; tidak dikirim sebagai bagian request HTTP biasa |

Origin adalah kombinasi scheme, host dan effective port. Path bukan otomatis filesystem path; route adalah aturan aplikasi yang menghubungkan request dengan handler.

## Cara kerja
```text
URL → Browser / HTTP client
    → DNS dan koneksi ke host:port (jika diperlukan)
    → GET /products?id=10 HTTP/1.1
    → HTTP parser → URL parser → Route / handler
```

Pada HTTP/1.1 origin-form, request target berisi path dan query; Host dikirim sebagai header. URL lengkap dan request target bukan hal yang sama.

## Observasi opsional
Jalankan pada Node.js REPL (`node`):

```javascript
const url = new URL('https://shop.example.com/products?id=10#reviews');
console.log(url.pathname, url.searchParams.get('id'), url.hash);
console.log(typeof url.searchParams.get('id'));
```

Expected: `/products 10 #reviews` dan `string`. Parsing URL tidak membuat koneksi jaringan. Query dapat memiliki nama berulang; `get()` mengambil nilai pertama, `getAll()` mengambil semua nilai. Aplikasi harus menentukan aturan yang diharapkan.

## Security mindset dan mental model
URL menentukan tujuan dan membawa input, bukan bukti bahwa pengguna boleh mengakses resource. Routing, parsing, dan authorization memiliki tanggung jawab berbeda.

Pertanyaan pemahaman: apakah `/files/report` pasti menunjuk file di disk? Apakah fragment dikirim ke server?

**Berikutnya:** Encoding, Decoding & Normalization.

## Pendalaman dan referensi

[Materi lengkap, source code, eksperimen, troubleshooting dan catatan verifikasi](reference/url-path-query-string.md).

- [WHATWG URL Standard](https://url.spec.whatwg.org/) — model URL, parsing, serialization, dot segments, URLSearchParams.
- [RFC 3986 — URI Generic Syntax](https://www.rfc-editor.org/rfc/rfc3986.html) — terminologi URI, komponen, relative reference.
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) — HTTP semantics dan identifikasi target resource.
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html) — request-target forms, Host, message syntax.
- [RFC 9113 — HTTP/2](https://www.rfc-editor.org/rfc/rfc9113.html) — pseudo-header HTTP/2.
- [Node.js URL API](https://nodejs.org/api/url.html) — URL, URLSearchParams.
- [Node.js HTTP API](https://nodejs.org/api/http.html) — IncomingMessage dan req.url.
- [curl man page](https://curl.se/docs/manpage.html) — verbose output dan `--path-as-is`.
- [HTML Standard — Origins](https://html.spec.whatwg.org/multipage/browsers.html#concept-origin) — origin pada browser security model.

Status: materi tersedia; penyelesaian lab mandiri belum dikonfirmasi. Contoh observasi adalah expected behavior, tidak diuji ulang dalam revisi ini.

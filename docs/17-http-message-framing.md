# HTTP Message Framing

> Tahap 8 — HTTP Deep Dive | Engineering Labs
>
> Sebelumnya: [HTTP Headers & Cookies](http-headers-cookies.md)

## 1. What — Apa itu Message Framing?

HTTP Message Framing adalah mekanisme untuk menentukan batas sebuah HTTP message: di mana pesan dimulai, di mana headers berakhir, dan kapan body selesai.

Framing bukan format data seperti JSON, bukan encryption, dan bukan mekanisme TCP. Framing merupakan bagian dari aturan protokol HTTP.

## 2. Why — Mengapa dibutuhkan?

TCP menyediakan **byte stream** yang berurutan, bukan kumpulan HTTP message yang sudah terpisah. Satu message dapat diterima dalam beberapa bagian, dan beberapa message dapat diterima dalam satu pembacaan stream.

```text
TCP byte stream:
[ headers A ][ body A ][ headers B ][ body B ]
             ^        ^
             HTTP parser menentukan batas pesan
```

Tanpa framing, penerima tidak dapat menentukan secara konsisten kapan body pertama selesai dan message berikutnya dimulai, terutama ketika koneksi digunakan kembali.

## 3. How — Bagaimana HTTP/1.1 menentukan batas message?

```http
POST /users HTTP/1.1
Host: localhost
Content-Type: text/plain
Content-Length: 5

Alice
```

HTTP parser membaca request line dan headers. Baris kosong (`\r\n\r\n` pada wire) menandai akhir header section. `Content-Length: 5` menyatakan bahwa body terdiri dari lima byte, yaitu `Alice` tanpa newline tambahan.

Setelah lima byte diterima, parser mengetahui bahwa body selesai. Byte selanjutnya, jika ada, dapat menjadi awal message berikutnya.

| Mekanisme | Cara menentukan akhir body |
|---|---|
| `Content-Length` | Membaca sejumlah byte yang dinyatakan |
| `Transfer-Encoding: chunked` | Membaca chunk berukuran tertentu hingga terminal zero-size chunk dan akhir trailer section |
| Connection close | Pada response tertentu, akhir koneksi menandai akhir body |
| No body | Aturan HTTP menentukan bahwa message tidak memiliki body |

Tabel ini adalah mental model, bukan urutan prioritas lengkap aturan framing. Misalnya, response terhadap HEAD serta response 204 dan 304 tidak memiliki message body. Request tanpa Content-Length maupun Transfer-Encoding tidak memiliki body menurut framing HTTP/1.1. Connection close bukan mekanisme framing body request.

### Content-Length vs chunked

Content-Length cocok ketika panjang body sudah diketahui. Chunked transfer coding memungkinkan pengirim mulai mengirim body sebelum panjang akhirnya diketahui.

Contoh body chunked pada wire (setiap baris diakhiri CRLF, termasuk baris kosong terakhir):

```text
5
Hello
5
World
0

```

Angka `5` adalah ukuran chunk dalam hexadecimal. HTTP parser menghilangkan metadata chunked sehingga aplikasi menerima content `HelloWorld`.

## 4. Relationship — Hubungan dengan TCP, parser, dan aplikasi

```text
TCP byte stream
      |
      v
HTTP parser (message framing)
      |
      v
Body stream
      |
      v
Application parser (JSON, text, form)
      |
      v
Business logic
```

TCP mengirim byte secara berurutan. HTTP parser menentukan batas message. Application parser menginterpretasikan isi body. Ketiganya memiliki tanggung jawab berbeda.

`Content-Length` menghitung byte, bukan jumlah karakter JavaScript. Misalnya `Buffer.byteLength('é', 'utf8')` menghasilkan 2.

HTTP/2 dan HTTP/3 menggunakan binary frames dan stream untuk membawa message. Keduanya tidak menggunakan chunked transfer coding HTTP/1.1.

## 5. Lab opsional — Mengamati framing dengan Node.js

Tujuan: melihat bahwa HTTP parser menangani framing sebelum body diberikan kepada aplikasi. Gunakan Node.js dan curl tanpa dependency tambahan.

Buat `server.mjs`:

```javascript
import http from 'node:http';

http.createServer((req, res) => {
  console.log('Request:', req.method, req.url, req.headers);
  req.on('data', chunk => console.log('Body:', chunk.length, chunk.toString()));
  req.on('end', () => {
    console.log('Complete:', req.complete);
    res.end('OK');
  });
}).listen(9080, '127.0.0.1');
```

Jalankan `node server.mjs`, lalu dari terminal lain:

```bash
curl --http1.1 -v -d 'Alice' http://127.0.0.1:9080/users

printf 'HelloWorld' | curl --http1.1 -v \
  -H 'Transfer-Encoding: chunked' --data-binary @- \
  http://127.0.0.1:9080/users
```

Yang diharapkan: request pertama membawa Content-Length 5, request kedua menggunakan chunked transfer coding. Aplikasi menerima masing-masing lima dan sepuluh byte content secara keseluruhan, tanpa metadata framing chunked. Jumlah event `data` dapat berbeda; batas event bukan batas TCP packet maupun HTTP chunk.

Amati headers, jumlah byte body, dan `Complete: true`. Hentikan server dengan Ctrl+C. Jika port terpakai, pilih port lain secara konsisten. Gunakan dummy data saja; server inspeksi ini bukan server production.

Contoh ini belum dijalankan ulang pada revisi dokumen ini. Hasil di atas merupakan expected behavior, bukan catatan observasi aktual pengguna.

## 6. Security mindset

Reverse proxy dan backend harus memiliki interpretasi framing yang konsisten. Perbedaan interpretasi batas message dapat menimbulkan HTTP Request Smuggling. Keberadaan header yang ambigu saja bukan bukti vulnerability.

Detail aturan prioritas framing, malformed messages, parser internals, dan mitigasi production dapat dipelajari ketika dibutuhkan.

## 7. Mental model

> TCP mengirim byte. HTTP framing menentukan batas pesan. HTTP parser memproses struktur pesan. Aplikasi menentukan makna content.

Pertanyaan pemahaman: jika dua HTTP request datang melalui satu koneksi TCP, bagaimana server mengetahui kapan request pertama selesai?

## 8. Referensi dan kelanjutan

- [RFC 9112 — HTTP/1.1, Message Body Length dan Transfer Coding](https://www.rfc-editor.org/rfc/rfc9112.html)
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)
- [Node.js HTTP API](https://nodejs.org/api/http.html)

Materi berikutnya: **HTTP Connection Management & Connection Reuse** — mengapa satu koneksi dapat digunakan untuk beberapa HTTP message dan bagaimana keep-alive berhubungan dengan framing.

Status: materi tersedia; lab mandiri belum dikonfirmasi selesai.

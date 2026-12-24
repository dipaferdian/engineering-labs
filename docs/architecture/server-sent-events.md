# Server-Sent Events (SSE)

## 1. Pengertian

Server-Sent Events (SSE) adalah mekanisme komunikasi satu arah yang memungkinkan server mengirimkan event kepada client secara bertahap melalui HTTP response yang tetap terbuka.

SSE bukan protokol transport baru. SSE menggunakan HTTP/HTTPS dengan format pesan `text/event-stream`.

## 2. Apa itu event?

Event adalah unit pesan yang dikirimkan server kepada client. Event dapat merepresentasikan suatu kejadian, perubahan state, atau pembaruan informasi.

Contoh:

- Pesan baru diterima.
- Status pembayaran berubah.
- CPU usage meningkat.
- Proses download selesai.
- Potongan respons AI tersedia.

Event tidak harus berasal dari kejadian eksternal. Server juga dapat menghasilkan event secara periodik, misalnya informasi waktu setiap detik.

## 3. Cara kerja SSE

```text
Client                         Server
  |                               |
  |------ GET /events ----------->|
  |<----- 200 OK -----------------|
  |       text/event-stream       |
  |                               |
  |<----- Event 1 ----------------|
  |<----- Event 2 ----------------|
  |<----- Event 3 ----------------|
  |                               |
  |     Response tetap terbuka    |
```

Client mengirimkan satu HTTP request. Server mengirimkan response header, kemudian menulis event secara bertahap tanpa langsung mengakhiri response.

Berbeda dengan polling, client tidak perlu mengirim request baru untuk setiap pembaruan. Jika koneksi terputus, browser melalui `EventSource` umumnya mencoba melakukan reconnect secara otomatis.

## 4. Format event SSE

SSE menggunakan format plain text UTF-8.

```text
event: cpu_update
id: 1
data: {"usage":20}

event: cpu_update
id: 2
data: {"usage":35}

event: cpu_update
id: 3
data: {"usage":42}

```

Setiap pesan diakhiri dengan baris kosong (`\n\n`).

| Field | Fungsi |
| --- | --- |
| `event` | Nama atau tipe event. Default: `message`. |
| `data` | Payload event. Dapat berupa plain text atau JSON. |
| `id` | Identifier event, dapat digunakan untuk melanjutkan stream setelah reconnect. |
| `retry` | Interval reconnect dalam milidetik. |

Field `event`, `id`, dan `retry` bersifat opsional. Contoh pesan paling sederhana:

```text
data: Hello World

```

JSON bukan bagian wajib dari format SSE. JSON hanyalah salah satu format payload yang dapat digunakan.

## 5. Lab: SSE dengan Node.js

### Tujuan

Mengamati bagaimana satu HTTP request dapat menerima banyak event tanpa mengakhiri response.

### Server

Buat file `server.js` menggunakan built-in module `node:http`.

```javascript
const http = require('node:http');

const server = http.createServer((req, res) => {
  if (req.url === '/events') {
    res.writeHead(200, {
      'Content-Type': 'text/event-stream',
      'Cache-Control': 'no-cache'
    });

    res.flushHeaders();

    const interval = setInterval(() => {
      const data = {
        time: new Date().toISOString()
      };

      res.write('event: time_update\n');
      res.write(`data: ${JSON.stringify(data)}\n\n`);
    }, 1000);

    res.on('close', () => {
      clearInterval(interval);
    });

    return;
  }

  res.writeHead(404);
  res.end();
});

server.listen(3000);
```

- `res.flushHeaders()` mengirimkan response header segera.
- `res.write()` menulis data ke response stream.
- Tidak memanggil `res.end()` pada endpoint SSE membuat response tetap terbuka.
- `clearInterval()` menghentikan timer ketika response ditutup.

### Observasi menggunakan curl

Jalankan server:

```bash
node server.js
```

Pada terminal lain:

```bash
curl -i -N http://localhost:3000/events
```

Opsi `-i` menampilkan response header, sedangkan `-N` menonaktifkan output buffering pada curl.

Contoh ilustrasi response body (bukan hasil eksperimen aktual):

```text
event: time_update
data: {"time":"2026-12-23T00:00:01.000Z"}

event: time_update
data: {"time":"2026-12-23T00:00:02.000Z"}

event: time_update
data: {"time":"2026-12-23T00:00:03.000Z"}

```

Amati bahwa event terus diterima setiap detik tanpa request baru. Tekan `Ctrl+C` untuk menghentikan curl.

### Browser client

Browser menyediakan built-in API `EventSource`. Jalankan kode berikut melalui browser console pada halaman dengan origin `http://localhost:3000` (misalnya setelah membuka alamat tersebut).

```javascript
const source = new EventSource('/events');

source.addEventListener('time_update', (event) => {
  const data = JSON.parse(event.data);
  console.log(data.time);
});
```

Browser membaca stream, memisahkan pesan berdasarkan format SSE, kemudian menjalankan callback untuk setiap event lengkap yang diterima.

Untuk menghentikan stream dan mencegah reconnect:

```javascript
source.close();
```

## 6. Hubungan dengan teknologi lain

| Teknologi | Kategori | Fungsi |
| --- | --- | --- |
| SSE | Communication mechanism | Streaming event dari server ke client. |
| HTTP | Application protocol | Membawa request dan response SSE. |
| EventSource | Browser API | Menerima dan memproses SSE. |
| Event listener | Programming mechanism | Menjalankan callback saat event diterima. |
| Polling | Communication mechanism | Mengambil pembaruan melalui request berulang. |
| WebSocket | Application protocol | Komunikasi dua arah antara client dan server. |
| SSG, SSR, CSR, ISR | Rendering strategy | Menentukan bagaimana dan kapan halaman dihasilkan. |

SSE dapat berjalan melalui HTTP/1.1, HTTP/2, maupun HTTP/3. Transport yang digunakan mengikuti versi HTTP tersebut.

SSE bersifat satu arah pada stream-nya. Client tetap dapat mengirim data kepada server melalui HTTP request terpisah.

## 7. Mental model

```text
Server-side occurrence / timer
             |
             v
     Generate SSE message
             |
             v
     HTTP response stream
             |
             v
      Browser EventSource
             |
             v
    Event listener / callback
             |
             v
          Update UI
```

Intinya, event adalah pesan, SSE adalah mekanisme pengiriman pesan, HTTP adalah protokol yang membawanya, dan EventSource adalah API yang memprosesnya di browser.

## 8. SSE dan versi HTTP

SSE tidak terikat pada satu versi HTTP. Format `text/event-stream` tetap sama, tetapi mekanisme pengiriman data mengikuti versi HTTP yang digunakan.

| Karakteristik | HTTP/1.1 | HTTP/2 | HTTP/3 |
| --- | --- | --- | --- |
| Transport | TCP | TCP | QUIC di atas UDP |
| Streaming response | Umumnya Chunked Transfer Encoding | DATA frames | DATA frames |
| Multiplexing stream | Tidak | Ya | Ya |
| Content-Type SSE | `text/event-stream` | `text/event-stream` | `text/event-stream` |

Lab pada bagian 5 menggunakan HTTP/1.1 karena server dibuat dengan `node:http` dan curl menggunakan HTTP/1.1 secara default untuk request HTTP biasa tersebut.

Versi HTTP dapat diamati melalui response status line pada `curl -i -N http://localhost:3000/events` atau dari server melalui `console.log(req.httpVersion)` (output yang diharapkan: `1.1`).

## 9. Mengapa SSE dapat mengirim event tanpa request baru?

### Core: lifecycle HTTP response dan TCP connection

TCP menyediakan reliable, ordered byte stream yang dapat digunakan untuk mengirim data selama koneksi masih tersedia. HTTP memungkinkan response body dikirim bertahap. SSE memanfaatkan kemampuan tersebut untuk mengirim pesan dengan format event tertentu.

```text
Client                                  Server
  |-------- TCP handshake -----------------|
  |-------- GET /events ------------------>|
  |<------- HTTP/1.1 200 OK + headers ------|
  |<------- data: Event 1\n\n -------------|
  |                (idle)                   |
  |<------- data: Event 2\n\n -------------|
  |<------- data: Event 3\n\n -------------|
  |                                         |
  |    HTTP response masih belum selesai    |
  |    TCP connection tetap established    |
```

Pada Node.js, `res.write()` menulis data ke response, sedangkan `res.end()` menandai akhir response. Selama server belum mengakhiri response dan koneksi masih tersedia, server dapat terus menulis data.

Pada HTTP/1.1, jika panjang response tidak ditentukan dengan `Content-Length`, Node.js umumnya menggunakan `Transfer-Encoding: chunked` untuk response streaming. Client dapat membaca body secara bertahap. Chunk terakhir berukuran nol menandai akhir chunked response, bukan akhir TCP connection.

HTTP keep-alive tidak diperlukan untuk membuat satu response dapat berlangsung lama. HTTP keep-alive memungkinkan koneksi digunakan kembali setelah response selesai. TCP keepalive adalah mekanisme transport yang berbeda, untuk membantu mendeteksi peer yang tidak lagi dapat dijangkau.

### Siapa yang menentukan kapan event dikirim?

Application logic menentukan kapan terjadi event. TCP tidak mengetahui makna event, dan HTTP tidak menentukan kapan perubahan state aplikasi terjadi.

Contoh ilustrasi handler SSE yang bereaksi terhadap event internal aplikasi:

```javascript
const { EventEmitter } = require('node:events');
const emitter = new EventEmitter();

// Panggil fungsi ini dari HTTP request handler untuk endpoint SSE.
function subscribe(req, res) {
  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache'
  });
  res.flushHeaders();

  function onPaymentSuccess(data) {
    res.write(`event: payment_success\ndata: ${JSON.stringify(data)}\n\n`);
  }

  emitter.on('payment_success', onPaymentSuccess);
  res.on('close', () => {
    emitter.off('payment_success', onPaymentSuccess);
  });
}

// Contoh event dari application logic setelah pembayaran berhasil.
// Emit ketika sudah ada subscriber yang terhubung.
emitter.emit('payment_success', { orderId: 123 });
```

`EventEmitter` bukan persyaratan SSE. Timer, database notification, message broker, atau mekanisme lain juga dapat menjadi sumber event. Contoh ini hanya menunjukkan hubungan antara internal application event dan SSE message, bukan program server lengkap.

SSE tidak menjamin koneksi selalu terbuka. Network failure, timeout, proxy, server shutdown, atau client disconnect dapat memutus stream. Browser `EventSource` biasanya melakukan reconnect otomatis; pengiriman ulang event yang terlewat memerlukan dukungan application logic di server.

## 10. Apakah `res.write()` merupakan system call OS?

Tidak. `res.write()` merupakan Node.js HTTP API. Untuk mengirim data melalui network socket, implementasi Node.js menggunakan native code dan dapat meminta layanan OS kernel melalui system call.

```text
Application logic
        |
        v
res.write(data)             Node.js HTTP API
        |
        v
HTTP serialization / buffering
        |
        v
net.Socket                  Networking abstraction
        |
        v
Native bindings / libuv
        |
        v
write / writev / send*      System call (Linux)
--------------------------- User space / Kernel space
        |
        v
Socket send buffer
        |
        v
TCP -> IP -> Network interface / loopback
```

Diagram ini merupakan penyederhanaan untuk HTTP/1.1 tanpa TLS. Detail implementasi dan system call yang digunakan dapat berbeda menurut versi Node.js, OS, dan kondisi runtime. Pada HTTPS terdapat tambahan pemrosesan TLS.

| Operasi | Kategori |
| --- | --- |
| `res.write()` | Node.js HTTP API |
| `socket.write()` | Node.js networking API |
| `uv_write()` | libuv API |
| `write()`, `writev()`, `sendto()`, `sendmsg()` | Linux system call |

Tidak ada hubungan satu banding satu antara application write, system call, dan network packet:

- Beberapa `res.write()` dapat digabungkan atau di-buffer sebelum dikirim ke kernel.
- Satu system call dapat menghasilkan beberapa TCP segment, atau data dapat digabung dengan data lain.
- Satu SSE event dapat tersebar pada beberapa TCP segment; beberapa event juga dapat dibawa bersama.

TCP membawa byte stream, bukan batas pesan SSE. Browser memproses batas event berdasarkan format SSE, seperti baris kosong `\n\n`.

## 11. Apakah `res.end()` menutup TCP connection?

Tidak selalu. `res.end()` menandai akhir HTTP response. Node.js menyelesaikan pengiriman data yang masih tertunda; method ini tidak secara langsung berarti TCP connection harus ditutup.

### HTTP persistent connection (keep-alive)

HTTP/1.1 menggunakan persistent connection secara default, selama tidak ada kondisi yang mengharuskan koneksi ditutup. Satu TCP connection dapat membawa beberapa request dan response secara berurutan.

```text
Client                                  Server
  |-------- TCP handshake -----------------|
  |-------- GET /first ------------------->|
  |<------- Response 1 (res.end()) --------|
  |                                         |
  |         TCP tetap established           |
  |                                         |
  |-------- GET /second ------------------>|
  |<------- Response 2 (res.end()) --------|
  |                                         |
  |         TCP dapat digunakan lagi        |
```

Apabila server mengirim header `Connection: close` pada HTTP/1.1, koneksi tidak digunakan kembali setelah response selesai.

```javascript
res.writeHead(200, { 'Connection': 'close' });
res.end('Hello World');
```

Dalam kondisi normal, Node.js menyelesaikan pengiriman response lalu mengakhiri socket. OS kernel menangani TCP termination melalui FIN dan ACK. Penutupan dapat pula terjadi akibat timeout atau error.

| Method | Fungsi |
| --- | --- |
| `res.write()` | Menulis data ke HTTP response. |
| `res.end()` | Menandai akhir HTTP response. |
| `socket.write()` | Menulis data ke socket. |
| `socket.end()` | Mengakhiri sisi pengiriman socket secara graceful setelah data tertunda dikirim. |
| `socket.destroy()` | Menghentikan socket; data tertunda mungkin tidak terkirim. |

| Kondisi | HTTP response | TCP connection (HTTP/1.1) |
| --- | --- | --- |
| SSE sedang berjalan | Belum selesai | Established |
| `res.end()` dengan keep-alive | Selesai | Dapat tetap established |
| `res.end()` dengan `Connection: close` | Selesai | Ditutup setelah pengiriman |
| Network failure | Dapat terputus sebelum selesai | Dapat gagal atau terputus; deteksi tidak selalu langsung |

Pada HTTP/2, akhir satu response stream tidak berarti seluruh TCP connection ditutup. HTTP/3 menggunakan QUIC, sehingga tidak terdapat TCP connection pada hop tersebut.

## 12. Practice: mengamati lifecycle dari application hingga TCP

### Problem

Bagaimana membuktikan bahwa akhir HTTP response dan akhir TCP connection adalah dua hal berbeda?

Gunakan server yang sudah dibuat pada bagian 5. Endpoint `/events` menghasilkan stream SSE; endpoint lain menghasilkan response 404 yang langsung diakhiri dengan `res.end()`.

Jalankan server dengan `strace` (Linux):

```bash
strace -f -yy -e trace=write,writev,sendto,sendmsg,shutdown,close node server.js
```

Pada terminal lain, mulai packet capture sebelum melakukan request:

```bash
sudo tcpdump -i lo -nn 'tcp port 3000'
```

Kemudian jalankan client:

```bash
curl -4 -i -N http://localhost:3000/events
```

Saat SSE berjalan, periksa state socket dari terminal lain:

```bash
ss -tnp 'sport = :3000 or dport = :3000'
```

Hentikan curl dengan `Ctrl+C`, lalu bandingkan dengan dua request biasa dalam satu proses curl:

```bash
curl -4 -v http://localhost:3000/first http://localhost:3000/second
```

Terakhir, bandingkan dengan request yang meminta koneksi ditutup:

```bash
curl -4 -v -H 'Connection: close' http://localhost:3000/first http://localhost:3000/second
```

Observasi yang diharapkan (belum merupakan hasil eksperimen aktual):

- SSE: socket `ESTAB`, data dikirim berkala tanpa TCP handshake baru untuk setiap event.
- `strace`: system call pada TCP socket ketika data diserahkan ke kernel. Jenis dan jumlah syscall dapat berbeda.
- Dua request biasa: curl dapat menampilkan `Re-using existing connection` atau pesan serupa; packet capture dapat menunjukkan kedua request menggunakan koneksi yang sama.
- `Connection: close`: koneksi pertama ditutup dan request kedua menggunakan koneksi baru.

Curl dapat menutup koneksi ketika proses berakhir. Karena itu, bedakan penutupan setelah response pertama dengan penutupan ketika seluruh proses curl selesai. Gunakan kombinasi source/destination IP dan port serta flag TCP untuk mengikuti setiap koneksi.

| Tool | Layer / observasi |
| --- | --- |
| `console.log(req.httpVersion)` | HTTP version di server |
| `curl -v` | HTTP message dan connection reuse dari sisi client |
| `strace` | System call antara user space dan kernel space |
| `ss` | Socket dan TCP connection state |
| `tcpdump` | TCP segment, flags, dan packet flow |

## 13. Ringkasan mental model tambahan

- Application logic menentukan kapan event dihasilkan.
- SSE menentukan format event yang dikirim melalui HTTP response stream.
- `res.write()` adalah API untuk menulis response, bukan system call OS.
- `res.end()` menyelesaikan response, bukan selalu menutup TCP connection.
- TCP menyediakan reliable byte stream; HTTP/3 menggunakan QUIC sebagai transport.
- HTTP keep-alive berkaitan dengan penggunaan kembali koneksi; SSE berkaitan dengan response streaming.

### Pertanyaan recall (untuk sesi berikutnya setelah diskusi materi)

1. Mengapa server dapat mengirim event kedua tanpa HTTP request baru?
2. Mengapa tiga pemanggilan `res.write()` belum tentu menghasilkan tiga system call atau tiga TCP segment?
3. Bagaimana membuktikan bahwa `res.end()` tidak selalu menutup TCP connection?

## Referensi

- [WHATWG HTML Standard — Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html)
- [MDN — Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
- [Node.js — HTTP](https://nodejs.org/api/http.html)
- [Node.js — Net](https://nodejs.org/api/net.html)
- [Node.js — Events](https://nodejs.org/api/events.html)
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112)
- [RFC 9113 — HTTP/2](https://www.rfc-editor.org/rfc/rfc9113)
- [RFC 9114 — HTTP/3](https://www.rfc-editor.org/rfc/rfc9114)
- [RFC 9293 — TCP](https://www.rfc-editor.org/rfc/rfc9293)

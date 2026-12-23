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

## Referensi

- [WHATWG HTML Standard — Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html)
- [MDN — Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
- [Node.js — HTTP](https://nodejs.org/api/http.html)

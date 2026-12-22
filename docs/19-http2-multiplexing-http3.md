# 7. HTTP/2 Multiplexing & HTTP/3

## 1. Masalah pada HTTP/1.1

Connection Reuse memungkinkan beberapa HTTP request menggunakan kembali koneksi TCP. Namun, reuse tidak sama dengan multiplexing.

Pada penggunaan HTTP/1.1 yang umum, request berikutnya pada koneksi yang sama menunggu response sebelumnya selesai.

```text
Client                  Server
  |------ Request A ------>|
  |<----- Response A ------|
  |------ Request B ------>|
  |<----- Response B ------|
```

HTTP/1.1 mendukung pipelining: beberapa request dapat dikirim tanpa menunggu response sebelumnya. Namun, response harus dikirim sesuai urutan request. Jika response A lambat, response B yang sudah siap tetap harus menunggu. Ini disebut HTTP-level Head-of-Line (HOL) Blocking.

Browser biasanya menggunakan beberapa koneksi TCP secara paralel untuk mengurangi masalah ini, dengan konsekuensi tambahan connection setup dan resource.

## 2. HTTP/2 Multiplexing

Multiplexing memungkinkan beberapa request-response berjalan secara concurrent dalam satu koneksi TCP. Response tidak harus selesai sesuai urutan request.

```text
Client                  Server
  |------ Request A ------>|
  |------ Request B ------>|
  |------ Request C ------>|
  |<----- Response B ------|
  |<----- Response C ------|
  |<----- Response A ------|
```

Concurrent tidak berarti server pasti memproses semuanya secara paralel. Multiplexing memungkinkan beberapa exchange aktif bersamaan dan data masing-masing exchange dikirim secara berselang-seling.

## 3. Stream, Message, dan Frame

| Istilah | Pengertian |
|---|---|
| Connection | Jalur komunikasi yang digunakan bersama. |
| Stream | Jalur komunikasi logis dalam koneksi HTTP/2. |
| Message | HTTP request atau response. |
| Frame | Unit komunikasi pada binary framing layer HTTP/2. |

HTTP message direpresentasikan menggunakan frame, misalnya HEADERS dan DATA. Frame yang terkait dengan stream membawa Stream ID. Frame untuk kontrol koneksi tertentu menggunakan Stream ID 0.

```text
Stream 1: HEADERS ---- DATA
Stream 3: HEADERS ---- DATA
Stream 5: HEADERS ---- DATA
             |
             v
TCP byte stream:
[H:1][H:3][D:1][H:5][D:3][D:5]
```

H = HEADERS, D = DATA. Diagram merupakan ilustrasi interleaving, bukan batas TCP segment.

Multiplexing menggabungkan frame dari beberapa stream; demultiplexing memisahkannya kembali berdasarkan Stream ID. Stream bukan koneksi TCP baru. Stream yang diinisiasi client menggunakan ID ganjil.

## 4. HTTP Message Representation

HTTP semantics tetap sama: method, path, status code, headers, dan body. Yang berubah adalah representasi dan mekanisme pengiriman.

HTTP/1.1:

```http
GET /users HTTP/1.1
Host: example.com
Accept: application/json

```

HTTP/2 (representasi logis, bukan wire format):

```text
:method     GET
:scheme     https
:authority  example.com
:path       /users
accept      application/json
```

Field dengan awalan `:` disebut pseudo-header fields. HTTP/2 menggunakan binary framing dan HPACK untuk header compression. Message boundary ditentukan oleh framing dan stream state, bukan chunked transfer encoding HTTP/1.1.

## 5. Transport-Level Head-of-Line Blocking

HTTP/2 mengatasi kewajiban mengirim response secara berurutan, tetapi TCP tetap menyediakan satu reliable, ordered byte stream.

```text
TCP byte sequence:
[Received][Missing][Buffered][Buffered]
               ^
         loss recovery
```

Jika byte hilang, TCP dapat menerima dan menyimpan byte berikutnya, tetapi tidak menyerahkannya secara berurutan ke application layer sebelum gap dipulihkan. Karena TCP tidak mengetahui HTTP/2 Stream ID, beberapa stream dapat terhambat sekaligus.

## 6. HTTP/3 dan QUIC

HTTP/3 menggunakan QUIC, sebuah transport protocol yang berjalan di atas UDP.

```text
HTTPS/1.1       HTTPS/2         HTTP/3
HTTP/1.1        HTTP/2          HTTP/3
TLS             TLS             QUIC (TLS 1.3 integrated)
TCP             TCP             UDP
IP              IP              IP
```

UDP tidak menyediakan reliable delivery atau ordered byte stream. QUIC menyediakan reliability untuk stream, loss recovery, congestion control, flow control, stream multiplexing, dan keamanan berbasis TLS 1.3.

HTTP/3 bukan unreliable hanya karena menggunakan UDP: reliability disediakan oleh QUIC.

## 7. Independent Stream Delivery

Pada HTTP/2, stream dikelola oleh HTTP layer di atas satu TCP byte stream. Pada HTTP/3, stream dikelola oleh QUIC transport layer.

```text
HTTP/2 over TCP:
  Stream A --+
  Stream B --+--> TCP ordered byte stream (gap) --> blocked
  Stream C --+

HTTP/3 over QUIC:
  Stream A --> continue
  Stream B --> recovering missing data
  Stream C --> continue
  (all within one QUIC connection)
```

QUIC menyediakan ordered delivery secara independen per stream. Stream lain dapat melanjutkan delivery jika datanya tersedia. Packet loss masih dapat memengaruhi beberapa stream jika packet membawa data beberapa stream, atau melalui shared congestion control. QPACK juga dapat menimbulkan blocking karena dependensi header compression. Jadi, HTTP/3 tidak menghilangkan semua bentuk blocking.

QUIC juga mendukung connection migration, misalnya ketika perangkat berpindah dari Wi-Fi ke jaringan seluler, jika kondisi dan konfigurasi mendukungnya.

## 8. Perbandingan HTTP Versions

| Karakteristik | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---|---|---|---|
| Transport | TCP | TCP | QUIC over UDP |
| Connection Reuse | Ya | Ya | Ya |
| Stream Multiplexing | Tidak | Ya | Ya |
| Binary Framing | Tidak | Ya | Ya |
| Header Compression | Tidak secara native | HPACK | QPACK |
| Response ordering HOL | Ada | Diatasi | Diatasi |
| TCP HOL Blocking | Ada | Ada | Tidak menggunakan TCP |
| TLS | Opsional | Opsional secara spesifikasi | Terintegrasi dalam QUIC |
| Connection Migration | Tidak secara native | Tidak secara native | Didukung |

## 9. Lab: Observasi HTTP Versions

### Periksa dukungan curl

```bash
curl -V
```

Perhatikan `HTTP2` dan `HTTP3` pada bagian Features.

```bash
curl -v --http1.1 https://www.cloudflare.com/ -o /dev/null
curl -v --http2 https://www.cloudflare.com/ -o /dev/null
curl -v --http3-only https://www.cloudflare.com/ -o /dev/null
```

Perhatikan protocol yang benar-benar digunakan. `--http2` pada HTTPS dapat fallback ke HTTP/1.1 jika negosiasi tidak menghasilkan HTTP/2. `--http3-only` tidak melakukan fallback dan membutuhkan dukungan HTTP/3 pada curl serta jaringan yang mengizinkan QUIC.

ALPN (Application-Layer Protocol Negotiation) menegosiasikan application protocol melalui TLS, termasuk TLS yang terintegrasi dalam QUIC.

| ALPN identifier | Protocol |
|---|---|
| `http/1.1` | HTTP/1.1 |
| `h2` | HTTP/2 |
| `h3` | HTTP/3 |

## 10. Lab: Observasi HTTP/2 Multiplexing

```bash
curl -sSv --http2 \
  --trace-ids \
  --parallel \
  --parallel-max 3 \
  -o /dev/null https://www.cloudflare.com/ \
  -o /dev/null https://www.cloudflare.com/robots.txt \
  -o /dev/null https://www.cloudflare.com/favicon.ico \
  2>&1 | grep -Ei 'connection|stream|multiplex'
```

`--trace-ids` tersedia sejak curl 8.2.0. Jika tidak didukung, hapus opsi tersebut dan amati verbose output biasa.

Cari pesan connection reuse atau multiplexing, serta baris `OPENED stream`. Contoh ilustrasi (bukan hasil eksperimen aktual):

```text
* [0-0] [HTTP/2] [1] OPENED stream for https://www.cloudflare.com/
* [1-0] [HTTP/2] [3] OPENED stream for https://www.cloudflare.com/robots.txt
* [2-0] [HTTP/2] [5] OPENED stream for https://www.cloudflare.com/favicon.ico
```

Prefix `--trace-ids` menggunakan format `[transfer-id-connection-id]`. Angka setelah `[HTTP/2]` adalah Stream ID.

| Transfer ID | Connection ID | Stream ID |
|---|---|---|
| 0 | 0 | 1 |
| 1 | 0 | 3 |
| 2 | 0 | 5 |

```text
TCP Connection #0
  |-- HTTP/2 Stream #1 -> /
  |-- HTTP/2 Stream #3 -> /robots.txt
  `-- HTTP/2 Stream #5 -> /favicon.ico
```

Connection ID sama dan Stream ID berbeda menunjukkan beberapa exchange menggunakan koneksi yang sama. Untuk membuktikan multiplexing secara concurrent, pastikan stream berikutnya dibuka sebelum stream sebelumnya selesai. Gunakan output lengkap tanpa `grep` dan tambahkan `--trace-time` untuk membantu melihat urutan event. Jika output tidak cukup menunjukkan overlap, jangan menyimpulkan concurrency hanya dari ID.

Jika Connection ID berbeda, transfer menggunakan koneksi berbeda. Hal ini dapat terjadi karena scheduling curl, dukungan server, atau kondisi jaringan. Format log juga dapat berbeda antarversi curl.

**Status lab:** belum dikonfirmasi selesai. Contoh output hanya ilustrasi.

## 11. Mental Model

```text
HTTP/1.1 : reuse connection, exchange umumnya sequential
HTTP/2   : multiplex HTTP frames over one TCP byte stream
HTTP/3   : multiplex independent streams over QUIC
```

Connection adalah jalur komunikasi; stream adalah jalur logis di dalam connection; message adalah request atau response; frame adalah unit framing protocol. Evolusi HTTP terutama mengubah bagaimana message direpresentasikan dan ditransmisikan, bukan semantics dasarnya.

## Referensi

- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110)
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112)
- [RFC 9113 — HTTP/2](https://www.rfc-editor.org/rfc/rfc9113)
- [RFC 9114 — HTTP/3](https://www.rfc-editor.org/rfc/rfc9114)
- [RFC 9000 — QUIC](https://www.rfc-editor.org/rfc/rfc9000)
- [RFC 9204 — QPACK](https://www.rfc-editor.org/rfc/rfc9204)
- [curl manual](https://curl.se/docs/manpage.html)

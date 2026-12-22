# 6. Connection Reuse & Keep-Alive

## 1. Connection Reuse

Connection Reuse adalah mekanisme menggunakan kembali koneksi yang sudah terbentuk untuk beberapa HTTP request-response, tanpa membuat koneksi baru setiap kali.

HTTP/1.1 menggunakan **persistent connection** secara default: koneksi dapat tetap terbuka setelah request-response selesai.

## 2. Mengapa dibutuhkan?

Membuat koneksi baru membutuhkan TCP handshake, TLS handshake jika menggunakan HTTPS, network latency, serta resource client dan server. Reuse mengurangi biaya tersebut.

```text
Tanpa reuse:
Connection 1: GET HTML -> Response -> Close
Connection 2: GET CSS  -> Response -> Close
Connection 3: GET JS   -> Response -> Close

Dengan reuse:
Connection 1: GET HTML -> Response
              GET CSS  -> Response
              GET JS   -> Response -> Idle
```

Satu koneksi dapat membawa beberapa HTTP message tanpa mengulangi connection setup.

## 3. HTTP Keep-Alive

Pada HTTP/1.0, koneksi persistent bukan perilaku default. Client dapat meminta persistence melalui header berikut jika peer mendukungnya:

```http
Connection: keep-alive
```

Pada HTTP/1.1, persistence merupakan perilaku default sehingga header tersebut tidak wajib. Client atau server dapat meminta penutupan koneksi setelah pertukaran message saat ini melalui:

```http
Connection: close
```

Persistent connection tidak berarti koneksi terbuka selamanya. Server maupun client dapat menutup koneksi karena idle timeout, keterbatasan resource, atau kondisi jaringan.

Header `Connection` bersifat hop-by-hop: pada arsitektur proxy, persistence antara client dan proxy dapat berbeda dari persistence antara proxy dan upstream server.

## 4. Connection Lifecycle

```text
Establish connection
        |
        v
Send request / Receive response
        |
        v
Idle connection
        |
        +-- New request --> Reuse connection
        |                         |
        |                         +--> Send request / Receive response
        |
        +-- Timeout / Close --> Connection closed
```

Idle connection adalah koneksi yang masih terbuka tetapi sedang tidak digunakan. Jika masih tersedia, client dapat menggunakannya untuk request berikutnya.

## 5. Connection Pooling

HTTP client, browser, dan reverse proxy dapat mengelola sekumpulan koneksi dalam **connection pool**.

```text
HTTP Client
    |
    v
Connection Pool
    |-- Connection 1 (in use) --+
    |-- Connection 2 (idle) -----+--> Server
    +-- Connection 3 (idle) -----+
```

Ketika ada request baru, client dapat memilih koneksi idle yang sesuai dengan tujuan request. Jika tidak tersedia, client dapat membuat koneksi baru atau menunggu, tergantung kebijakan pool.

Connection Pooling merupakan mekanisme pengelolaan koneksi pada implementation, bukan fitur yang diwajibkan HTTP protocol.

## 6. Perbedaan istilah

| Istilah | Fungsi |
|---|---|
| Persistent Connection | Mempertahankan koneksi setelah request-response selesai. |
| Connection Reuse | Menggunakan kembali koneksi yang sudah terbentuk. |
| Connection Pooling | Mengelola sekumpulan koneksi. |
| Keep-Alive Timeout | Membatasi durasi koneksi berada dalam kondisi idle. |
| TCP Keepalive | Mekanisme transport layer yang menggunakan probe untuk membantu mendeteksi peer atau jalur komunikasi yang tidak lagi responsif. |

**HTTP Keep-Alive berbeda dengan TCP Keepalive.** HTTP Keep-Alive berkaitan dengan persistence untuk HTTP message, sedangkan TCP Keepalive berkaitan dengan pemeriksaan koneksi pada transport layer. TCP Keepalive tidak menjamin aplikasi di sisi peer masih sehat.

## 7. Lab: Observasi menggunakan curl

### Eksperimen A — Connection Reuse

```bash
curl -v --http1.1 \
  https://example.com/ \
  https://example.com/
```

Perhatikan verbose output. Jika reuse terjadi, curl dapat menampilkan pesan seperti:

```text
Re-using existing connection
```

Amati apakah request kedua menggunakan koneksi yang sama tanpa TCP dan TLS handshake baru.

### Eksperimen B — Connection Close

```bash
curl -v --http1.1 \
  -H 'Connection: close' \
  https://example.com/ \
  https://example.com/
```

Bandingkan pembentukan dan penutupan koneksi dengan eksperimen A. Perhatikan bahwa TLS session resumption, jika terjadi, berbeda dari reuse koneksi TCP yang sama.

### Expected observation

| Eksperimen | Perilaku yang diharapkan |
|---|---|
| A | Request kedua dapat menggunakan koneksi pertama. |
| B | Request kedua membutuhkan koneksi baru. |

Kedua URL diberikan dalam satu proses curl agar connection cache dapat digunakan kembali. Hasil aktual bergantung pada versi curl, server, proxy, dan kondisi jaringan. Eksperimen ini belum dijalankan atau diverifikasi dalam dokumentasi ini.

## 8. Hubungan dengan HTTP Message Framing

TCP menyediakan byte stream, bukan HTTP message boundary.

```text
TCP Byte Stream
------------------------------------------------
[ HTTP Response 1 ][ HTTP Response 2 ]
------------------------------------------------
```

Jika koneksi tetap terbuka setelah response pertama, client harus mengetahui kapan response tersebut berakhir tanpa menunggu koneksi ditutup.

HTTP Message Framing menyediakan batas message, misalnya melalui `Content-Length`, `Transfer-Encoding: chunked`, atau aturan response tanpa body. Response yang menggunakan connection-close framing tidak memungkinkan reuse koneksi tersebut.

Agar koneksi dapat digunakan kembali dengan aman, message sebelumnya harus selesai dibaca sesuai aturan framing.

## 9. Keterbatasan HTTP/1.1

Connection Reuse tidak otomatis membuat beberapa request berjalan secara concurrent dalam satu koneksi.

Dalam penggunaan HTTP/1.1 yang umum:

```text
Client                  Server
  |--- Request A -------->|
  |<-- Response A --------|
  |--- Request B -------->|
  |<-- Response B --------|
```

HTTP/1.1 mendukung pipelining, yaitu mengirim request berikutnya tanpa menunggu response sebelumnya. Namun, response tetap harus dikirim sesuai urutan request. Response yang lambat dapat menahan response berikutnya (HTTP-level head-of-line blocking).

Keterbatasan ini menjadi salah satu alasan hadirnya HTTP/2 Multiplexing.

## 10. Mental Model

**Koneksi adalah jalur komunikasi, sedangkan HTTP message adalah data yang melewati jalur tersebut. Selesainya sebuah HTTP message tidak berarti koneksinya harus ditutup.**

```text
Message Framing -> Persistent Connection -> Connection Reuse
                                         -> Connection Pooling
```

## Referensi

- [RFC 9112 — HTTP/1.1, Section 9: Connection Management](https://www.rfc-editor.org/rfc/rfc9112.html#section-9)
- [RFC 9112 — Message Body Length](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3)
- [RFC 9110 — Connection](https://www.rfc-editor.org/rfc/rfc9110.html#section-7.6.1)
- [curl documentation — Connection reuse](https://everything.curl.dev/transfers/conn/reuse.html)

## Topik berikutnya

7. HTTP/2 Multiplexing & HTTP/3

# TCP Internals, Connection Lifecycle dan Diagnostics


> **Referensi:** gunakan saat problem membutuhkan detail ini; tidak wajib dibaca atau dihafal berurutan.


> Pendalaman opsional. Prerequisite: [0.14-tcp.md](../0.14-tcp.md).
> Pendalaman sequence, acknowledgement, connection identity, NAT, teardown dan diagnostics; nomor section mengikuti catatan asal.

## 5. Apa sebenarnya TCP connection?

TCP connection adalah hubungan komunikasi logis antara dua endpoint yang **menyimpan state**, misalnya sequence number, acknowledgment, buffer, dan status koneksi.

```text
Client TCP stack                         Server TCP stack
      │                                       │
      │         TCP connection state          │
      │ ◄───────────────────────────────────► │
      │                                       │
      └───────── IP network underneath ──────┘
```

**Perbedaan penting:**

- `Listening socket`: server siap menerima permintaan koneksi pada alamat/port tertentu.
- `Established connection`: koneksi client-server sudah terbentuk.
- Satu listening port bisa melayani banyak connection sekaligus.

Mengetahui destination IP dan port belum berarti koneksi sudah established.

## 6. TCP three-way handshake

Untuk memulai koneksi TCP, kedua pihak biasanya melakukan **three-way handshake**:

```text
Client                                    Server
  │                                          │
  │  1. SYN ──────────────────────────────►  │
  │                                          │
  │  ◄────────────────────────── 2. SYN-ACK  │
  │                                          │
  │  3. ACK ──────────────────────────────►  │
  │                                          │
  │          TCP CONNECTION ESTABLISHED      │
  │                                          │
```

### Tahap 1 — SYN

Client memulai permintaan koneksi dengan mengirim TCP segment ber-flag `SYN`.

Mental model: **"Saya ingin membuat koneksi, ini informasi awal sequence saya."**

### Tahap 2 — SYN-ACK

Server mengirim `SYN-ACK` apabila siap menerima permintaan dan kondisi memungkinkan.

Mental model: **"Saya menerima SYN kamu, dan ini informasi awal sequence saya."**

### Tahap 3 — ACK

Client mengakui SYN server dengan mengirim `ACK`.

Mental model: **"Saya menerima SYN kamu juga."**

Pada tahap ini client menganggap koneksi established; server menganggapnya established setelah menerima ACK terakhir. Setelah itu data aplikasi dapat dikirim. Dalam implementasi TCP, data kadang dapat menyertai segmen tertentu; untuk mental model awal, pisahkan handshake dan data aplikasi.

## 7. Mengapa SYN, SYN-ACK, dan ACK dibutuhkan?

Proses ini bukan sekadar tiga kali "halo". Tujuannya meliputi **sinkronisasi nomor urut awal** dan **konfirmasi bahwa SYN kedua arah diterima**.

Istilah dasarnya:

| Istilah | Makna praktis |
|---|---|
| `SYN` | Memulai koneksi dan menyinkronkan initial sequence number |
| `ACK` | Mengonfirmasi penerimaan byte/segmen yang relevan |
| Sequence number | Membantu menandai posisi byte dalam stream TCP |
| Acknowledgment number | Menunjukkan byte berikutnya yang diharapkan diterima |

Pada tahap awal, cukup pahami hubungan tersebut; belum perlu menghitung sequence number secara manual.

## 8. Apa yang dilakukan TCP setelah connected?

TCP bukan hanya handshake. Setelah koneksi established, TCP mengelola pengiriman data:

```text
Application generates bytes
          ↓
TCP sends segments
          ↓
IP carries the segments as payload
          ↓
Receiver TCP reorders/reassembles bytes
          ↓
Application receives ordered byte stream
```

Kemampuan kunci TCP:

1. **Reliability:** menggunakan acknowledgment dan retransmission untuk menangani kehilangan data.
2. **Ordering:** aplikasi penerima melihat byte stream yang terurut, walaupun paket jaringan mungkin tiba tidak berurutan.
3. **Flow control:** menyesuaikan pengiriman dengan kapasitas penerima.
4. **Congestion control:** menyesuaikan laju pengiriman terhadap keadaan/kepadatan jaringan.

TCP memberikan **byte stream**, bukan batas pesan HTTP. Jika aplikasi mengirim dua kali, penerima tidak dijamin membaca data dalam dua operasi baca yang sama persis. Protokol di atas TCP (misalnya HTTP) menentukan cara memisahkan/memahami pesan.

TCP pun tidak bisa menjamin keberhasilan koneksi jika jaringan benar-benar terputus; koneksi dapat timeout atau gagal.

## 9. Bagaimana banyak perangkat mengakses port 443 yang sama?

Satu web server dapat menerima banyak client ke destination yang sama:

```text
Laptop A                         Web Server
192.168.8.100:52341 ───────────► 192.0.2.10:443

Laptop B                         Web Server
192.168.8.101:54001 ───────────► 192.0.2.10:443
```

Destination IP dan destination port memang sama, tetapi **source IP/port berbeda**. Karena itu, connection bisa dibedakan.

Bahkan satu laptop dapat membuka beberapa connection ke server/port yang sama dengan memakai source port yang berbeda.

**Kesimpulan:** Port `443` tidak "habis dipakai" oleh satu pengunjung. Batas jumlah koneksi ditentukan resource dan konfigurasi OS/server/aplikasi, bukan bahwa satu port hanya boleh dipakai satu client.


## 10. TCP, IP routing, NAT, TLS, dan HTTP

Komponen ini saling berkaitan tetapi punya tugas berbeda:

```text
Browser: https://example.com
           │
           ▼
DNS resolution
"What IP addresses are available?"
           │
           ▼
IP routing
"Which interface / next hop should carry packets?"
           │
           ▼
TCP (to destination IP:443)
"Establish reliable byte-stream communication"
           │
           ▼
TLS
"Authenticate peer and protect exchanged data"
           │
           ▼
HTTP
"Send request and receive response"
```

### NAT tidak sama dengan TCP

Pada jaringan rumah, laptop bisa memakai private IP, tetapi router melakukan NAT sebelum mengirim paket ke Internet:

```text
Laptop before NAT
Source:      192.168.8.100:52341
Destination: 192.0.2.10:443
           ↓
      Router / NAT
           ↓
After NAT (illustration)
Source:      198.51.100.20:61000
Destination: 192.0.2.10:443
```

Port sumber **dapat ikut berubah** karena NAT. `198.51.100.20` adalah alamat contoh dokumentasi. NAT tidak otomatis terjadi pada semua jaringan atau semua rute.

### TCP tidak sama dengan TLS

- TCP menyediakan koneksi dan transport byte yang andal.
- TLS mengamankan komunikasi, misalnya menyediakan autentikasi server dan kerahasiaan data.
- HTTP mendefinisikan request/response aplikasi.

Untuk `http://` biasa, TLS umumnya tidak digunakan. Untuk `https://` berbasis TCP, TLS berlangsung setelah TCP dibentuk (dengan pengecualian teknis tertentu di implementasi modern).

## 11. Listening port, established connection, dan connection error

Bayangkan server menunggu koneksi pada `127.0.0.1:8000`:

```text
Server process
    ↓
Bind to 127.0.0.1:8000
    ↓
Listen for TCP connections
    ↓
Client attempts to connect
    ↓
Handshake succeeds → ESTABLISHED
```

Kondisi dan error umum:

| Kondisi | Penjelasan |
|---|---|
| `LISTEN` | Socket server siap menerima permintaan koneksi |
| `ESTABLISHED` | TCP connection sudah terbentuk |
| `Connection refused` | Permintaan ditolak, sering karena tidak ada service listening atau ada penolakan aktif (RST) |
| `Connection timed out` | Percobaan koneksi tidak memperoleh hasil yang diperlukan sebelum batas waktu; misalnya paket diblokir atau hilang |
| `Network is unreachable` | OS tidak memiliki jalur yang dapat digunakan menuju network tujuan |

Jangan langsung menyimpulkan "server mati" dari satu error: firewall, routing, kebijakan akses, atau kondisi jaringan juga dapat memengaruhi hasil.

## 12. Bagaimana TCP connection ditutup?

Selesai mengirim HTTP response **tidak selalu** berarti TCP connection langsung ditutup. HTTP dapat menggunakan koneksi yang sama untuk permintaan lain (*keep-alive*/connection reuse).

Jika connection diakhiri secara normal, TCP memakai flag `FIN` dan acknowledgment untuk menutup arah pengiriman; kedua arah komunikasi ditutup secara terkoordinasi. `RST` dapat digunakan untuk mengakhiri atau menolak koneksi secara lebih mendadak.

```text
Established connection
         ↓
Exchange application data
         ↓
Connection no longer needed
         ↓
FIN / ACK exchange (normal close)
         ↓
Closed
```

Tidak perlu menghafal setiap state TCP (`FIN_WAIT_1`, `TIME_WAIT`, dan sebagainya) pada tahap awal. Kenali dulu `LISTEN`, `ESTABLISHED`, `FIN`, dan `RST`.


## 14. Perintah untuk investigasi TCP

```bash
# Show currently established TCP connections
ss -tn state established

# Show listening TCP ports and owning processes
sudo ss -ltnp

# Show TCP connections, including listening sockets
ss -tan

# Display numeric destination and connection details
curl -v --http1.1 https://example.com/

# Check the chosen IP route to an example destination
ip route get 1.1.1.1
```

Cara membaca `ss` secara sederhana:

```text
Local Address:Port          Peer Address:Port
127.0.0.1:52341             127.0.0.1:8000
    ↑                             ↑
Client endpoint              Server endpoint
```

Koneksi yang sangat singkat mungkin tidak terlihat saat `ss` dijalankan, sebab output hanyalah potret keadaan saat itu.

**Catatan:** `curl -v https://...` juga memperlihatkan detail TLS/HTTP, bukan hanya TCP; jangan mencampurkan ketiga lapisan tersebut.

## 15. TCP vs UDP dan pengecualian HTTP/3

| TCP | UDP |
|---|---|
| Connection-oriented | Tidak mempunyai three-way handshake TCP |
| Reliable, ordered byte stream | Datagram; reliabilitas/urutan bukan jaminan bawaan UDP |
| Umum untuk HTTP/1.1 dan HTTP/2 | Digunakan QUIC untuk HTTP/3 |

**Alur HTTPS yang kita pelajari bukan satu-satunya alur:**

```text
HTTP/1.1 or HTTP/2 over HTTPS
DNS → IP → TCP → TLS → HTTP

HTTP/3 over HTTPS
DNS → IP → UDP/QUIC (integrates TLS 1.3) → HTTP/3
```

Jadi pernyataan "semua HTTPS memakai TCP" **tidak tepat**. TCP tetap fondasi penting karena HTTP/1.1 dan HTTP/2 sering menggunakannya.

## 16. Kesalahan konsep yang sering terjadi

| Kesalahpahaman | Koreksi |
|---|---|
| "DNS sudah memberikan IP, berarti terhubung." | DNS memperoleh informasi alamat; TCP connection belum tentu dibentuk. |
| "IP menunjukkan aplikasi." | IP menunjukkan addressing jaringan; port membantu menentukan transport endpoint. |
| "Port 443 hanya bisa dipakai satu client." | Satu listening socket dapat menerima banyak connection yang dibedakan oleh tuple endpoint. |
| "TCP connection adalah jalur fisik tetap." | TCP connection adalah state komunikasi logis di endpoint. |
| "TCP mengirim satu HTTP message per TCP segment." | TCP adalah byte stream; batas pesan aplikasi tidak sama dengan batas segment. |
| "TCP menjamin jaringan tidak akan terputus." | TCP berusaha memberi reliabilitas, tetapi koneksi tetap dapat gagal/timeout. |
| "HTTPS selalu TCP." | HTTP/3 memakai QUIC di atas UDP. |
| "TCP sama dengan TLS." | TCP = transport; TLS = keamanan komunikasi. |

## 17. Ringkasan dan latihan pemahaman


### Latihan

**A.** Jika koneksinya `192.168.8.100:52341 → 192.0.2.10:443`, port mana yang merupakan *source port*?  
**Jawaban:** `52341`.

**B.** Jika dua laptop mengakses `192.0.2.10:443`, apakah koneksinya pasti sama?  
**Jawaban:** Tidak. Source IP/port dapat berbeda, sehingga tuple koneksinya berbeda.

**C.** Apakah `ESTABLISHED` berarti HTTP request sudah dikirim?  
**Jawaban:** Tidak. Ini berarti TCP connection telah dibuat; TLS dan/atau HTTP dapat berlangsung sesudahnya.

**D.** Apakah ketika membuka HTTP/3 browser membuat TCP three-way handshake untuk koneksi HTTP/3 itu?  
**Jawaban:** Tidak. HTTP/3 menggunakan QUIC/UDP.

**E.** Apakah `connection refused` dan `connection timed out` selalu berarti hal yang sama?  
**Jawaban:** Tidak. *Refused* menunjukkan penolakan aktif, sedangkan *timeout* menunjukkan tidak tercapainya hasil yang ditunggu sampai batas waktu.

---

**Kelanjutan roadmap:** `TCP Connection` → `TLS Handshake` → `HTTP Request` → `HTTP Response` → `Web Server` → `Virtual Host` → `Reverse Proxy` → `Load Balancer`.

## Referensi resmi

- [RFC 9293 — Transmission Control Protocol](https://www.rfc-editor.org/rfc/rfc9293.html)
- [RFC 5681 — TCP Congestion Control](https://www.rfc-editor.org/rfc/rfc5681.html)
- [tcp(7)](https://man7.org/linux/man-pages/man7/tcp.7.html)
- [Node.js — HTTP](https://nodejs.org/api/http.html)

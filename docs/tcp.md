# TCP Connection — Konsep, Mental Model, dan Praktik Ubuntu

> Catatan belajar networking sebagai fondasi **Web Bug Bounty**. Fokus pada fungsi setiap komponen, hubungan TCP dengan DNS/IP/TLS/HTTP, dan cara mengamati TCP menggunakan Ubuntu.
>
> **Privasi:** Seluruh IP, hostname, dan port pada contoh adalah ilustrasi. `192.0.2.10` berasal dari blok alamat dokumentasi; `192.168.8.100` hanya contoh private IP laptop. Tidak ada nama Wi-Fi, perusahaan, atau konfigurasi pribadi di catatan ini.

## Daftar isi

1. [Posisi TCP ketika membuka website](#1-posisi-tcp-ketika-membuka-website)
2. [Masalah apa yang diselesaikan TCP?](#2-masalah-apa-yang-diselesaikan-tcp)
3. [IP Address vs Port](#3-ip-address-vs-port)
4. [Client port, server port, dan endpoint](#4-client-port-server-port-dan-endpoint)
5. [Apa sebenarnya TCP connection?](#5-apa-sebenarnya-tcp-connection)
6. [TCP three-way handshake](#6-tcp-three-way-handshake)
7. [Mengapa SYN, SYN-ACK, dan ACK dibutuhkan?](#7-mengapa-syn-syn-ack-dan-ack-dibutuhkan)
8. [Apa yang dilakukan TCP setelah connected?](#8-apa-yang-dilakukan-tcp-setelah-connected)
9. [Bagaimana banyak perangkat mengakses port 443 yang sama?](#9-bagaimana-banyak-perangkat-mengakses-port-443-yang-sama)
10. [TCP, IP routing, NAT, TLS, dan HTTP](#10-tcp-ip-routing-nat-tls-dan-http)
11. [Listening port, established connection, dan connection error](#11-listening-port-established-connection-dan-connection-error)
12. [Bagaimana TCP connection ditutup?](#12-bagaimana-tcp-connection-ditutup)
13. [Praktik Ubuntu: amati TCP secara lokal](#13-praktik-ubuntu-amati-tcp-secara-lokal)
14. [Perintah untuk investigasi TCP](#14-perintah-untuk-investigasi-tcp)
15. [TCP vs UDP dan pengecualian HTTP/3](#15-tcp-vs-udp-dan-pengecualian-http3)
16. [Relevansi terhadap Web Bug Bounty](#16-relevansi-terhadap-web-bug-bounty)
17. [Kesalahan konsep yang sering terjadi](#17-kesalahan-konsep-yang-sering-terjadi)
18. [Ringkasan dan latihan pemahaman](#18-ringkasan-dan-latihan-pemahaman)

---

## 1. Posisi TCP ketika membuka website

Alur umum untuk HTTPS melalui TCP (HTTP/1.1 atau HTTP/2):

```text
Hostname
   ↓
DNS Resolution
   ↓
Destination IP Address
   ↓
IP Routing: choose interface and next hop
   ↓
TCP Connection                    ← fokus catatan ini
   ↓
TLS Handshake
   ↓
HTTP Request
   ↓
HTTP Response
```

Contoh: pengguna membuka `https://example.com`.

- DNS membantu menemukan alamat IP tujuan.
- Sistem operasi menggunakan routing table untuk memilih jalur menuju IP tersebut.
- Browser membuat **TCP connection** ke endpoint server, umumnya port `443` untuk HTTPS berbasis TCP.
- Setelah TCP established, **TLS** mengamankan komunikasi, kemudian **HTTP** digunakan untuk request/response.

**Penting:** Routing/IP dan TCP bukan dua perjalanan yang sepenuhnya terpisah. Paket-paket TCP (termasuk handshake) dikirim melalui IP dan terus menggunakan mekanisme routing.

## 2. Masalah apa yang diselesaikan TCP?

**TCP (Transmission Control Protocol)** adalah protokol transport **connection-oriented** yang menyediakan **reliable, ordered byte stream** antardua endpoint.

Dalam bahasa sederhana:

```text
TCP
 ├── Establish a connection
 ├── Transfer a stream of bytes
 ├── Track acknowledgments
 ├── Retransmit missing data when needed
 ├── Deliver bytes in order to the application
 └── Manage connection termination
```

**Mengapa dibutuhkan?** IP mengirim paket menuju alamat tujuan, tetapi IP sendiri tidak menjamin seluruh data tiba, tiba tepat sekali, atau diterima dalam urutan semula. TCP menyediakan mekanisme di atas IP untuk menangani kebutuhan tersebut.

Analogi terbatas:

- IP: mengetahui **ke alamat mana** paket dikirim.
- TCP: mengelola **percakapan data yang berurutan dan andal** antara dua endpoint.

TCP bukan jalur kabel khusus yang dipesan untuk satu client. *Connection* adalah keadaan (*state*) yang dikelola sistem operasi pada kedua endpoint.

## 3. IP Address vs Port

Sebuah server dengan satu IP bisa mempunyai berbagai service:

```text
Server: 192.0.2.10
    │
    ├── TCP :22    → SSH (common default)
    ├── TCP :80    → HTTP (common default)
    ├── TCP :443   → HTTPS (common default)
    └── TCP :5432  → PostgreSQL (common default)
```

**IP Address** mengidentifikasi tujuan di network layer; **port** membantu membedakan endpoint transport/service.

```text
192.0.2.10:443
│          │
│          └── Destination TCP port
└───────────── Destination IP address
```

Angka port tersebut adalah **konvensi umum**, bukan jaminan bahwa service tertentu benar-benar ada atau berjalan pada port itu.

## 4. Client port, server port, dan endpoint

Misalnya laptop terhubung ke web server:

```text
Client                             Server
192.168.8.100:52341  ───────────→  192.0.2.10:443
```

| Informasi | Contoh | Fungsi |
|---|---|---|
| Source IP | `192.168.8.100` | Alamat sumber pada paket awal dari laptop |
| Source port | `52341` | Port lokal yang dipilih OS untuk koneksi ini |
| Destination IP | `192.0.2.10` | Alamat IP server yang ingin dituju |
| Destination port | `443` | Endpoint service HTTPS berbasis TCP |

Port client seperti `52341` disebut **ephemeral port** (port sementara). Nilainya bisa berbeda pada koneksi berikutnya.

Sebuah TCP connection lazim diidentifikasi dengan **4-tuple**:

```text
(source IP, source port, destination IP, destination port)
```

Dengan protokol TCP sebagai konteks, kombinasi tersebut membantu OS membedakan koneksi-koneksi yang berlangsung bersamaan.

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

Untuk Web Bug Bounty, cukup pahami hubungan tersebut; belum perlu menghitung sequence number secara manual.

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

## 13. Praktik Ubuntu: amati TCP secara lokal

Praktik ini berlangsung **di laptop sendiri** dan tidak membutuhkan Wi-Fi atau Internet.

### Terminal 1 — jalankan HTTP server lokal

```bash
# Start a local web server on TCP port 8000
python3 -m http.server 8000 --bind 127.0.0.1
```

Ini membuat sebuah HTTP server sederhana yang menerima koneksi dari laptop yang sama (`127.0.0.1`). Jalankan di direktori lab yang aman untuk dibagikan secara lokal karena file di direktori tersebut dapat dilayani oleh server.

### Terminal 2 — cek listening socket

```bash
# Show a TCP listener using port 8000
ss -ltnp '( sport = :8000 )'
```

Contoh output ringkas:

```text
LISTEN 0 5 127.0.0.1:8000 0.0.0.0:* users:(("python3",pid=1234,fd=3))
```

`127.0.0.1:8000` adalah endpoint server lokal; prosesnya menerima TCP connection di port `8000`.

### Terminal 2 — lakukan request

```bash
# Make an HTTP/1.1 request over TCP and inspect connection details
curl --http1.1 -v http://127.0.0.1:8000/
```

`curl` akan membuat koneksi TCP ke `127.0.0.1:8000`, mengirim HTTP request, lalu menampilkan HTTP response.

### Opsional — amati handshake dengan tcpdump

Buka **Terminal 3 terlebih dahulu**:

```bash
# Observe TCP traffic on loopback port 8000
sudo tcpdump -i lo -nn 'tcp port 8000'
```

Lalu ulangi perintah `curl` dari Terminal 2. Kamu dapat melihat paket TCP dengan flag seperti `[S]`, `[S.]`, dan `[.]` yang berkaitan dengan SYN, SYN-ACK, dan ACK. `tcpdump` mungkin perlu dipasang jika belum tersedia.

Ketika selesai, hentikan `tcpdump` dan HTTP server dengan `Ctrl+C`.

### Mental model dari lab

```text
curl (client)
127.0.0.1:<ephemeral-port>
         │
         │ SYN → SYN-ACK → ACK
         ▼
Python HTTP server
127.0.0.1:8000
         │
         ├── Receive HTTP request
         └── Send HTTP response
```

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

## 16. Relevansi terhadap Web Bug Bounty

TCP membantu memahami beberapa istilah saat melakukan investigasi pada sistem **yang termasuk ruang lingkup pengujian yang diizinkan**:

- **Open vs closed port:** apakah ada endpoint transport yang menerima koneksi.
- **Timeout vs connection refused:** membedakan kemungkinan masalah jaringan, firewall, dan service.
- **Reverse proxy / load balancer:** client TCP connection dapat berakhir pada proxy, kemudian proxy membuat koneksi lain menuju backend.
- **IP, port, dan virtual hosting:** beberapa domain/aplikasi bisa dilayani melalui IP/port yang sama; penentuan aplikasi dapat melibatkan SNI pada TLS dan `Host` pada HTTP.
- **TLS vs HTTP vulnerability:** masalah sertifikat/TLS berbeda dari bug autentikasi, otorisasi, cookie, atau input pada aplikasi web.

Untuk Web Bug Bounty, pahami TCP sampai bisa menjawab:

1. Apa perbedaan IP dan port?
2. Mengapa butuh three-way handshake?
3. Apa arti `LISTEN`, `ESTABLISHED`, `refused`, dan `timeout`?
4. Mengapa banyak client dapat membuka website yang sama?
5. Di mana TCP berakhir dan TLS/HTTP dimulai?

Belum perlu membedah semua TCP flags, checksum, congestion algorithms, atau packet crafting secara mendalam.

## 17. Kesalahan konsep yang sering terjadi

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

## 18. Ringkasan dan latihan pemahaman

### Satu diagram yang perlu diingat

```text
User opens https://example.com
             │
             ▼
Hostname → DNS → Destination IP
             │
             ▼
OS routing selects interface / next hop
             │
             ▼
TCP client endpoint: source IP + ephemeral port
             │
             ▼
TCP server endpoint: destination IP + port 443
             │
             ▼
        SYN → SYN-ACK → ACK
             │
             ▼
        TCP ESTABLISHED
             │
             ▼
        TLS Handshake
             │
             ▼
     HTTP Request/Response
```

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

**Kelanjutan roadmap:** `TCP Connection` → `TLS Handshake` → `HTTP Request` → `HTTP Response` → `Authentication / Authorization / Sessions` → `Web Security Testing`.

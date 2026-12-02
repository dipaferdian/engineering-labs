# Web Server — Konsep, Mental Model, dan Praktik Ubuntu

> Fokus: memahami fungsi web server, hubungannya dengan networking dan aplikasi backend, serta bagaimana HTTP request dilayani menjadi HTTP response.

## 1. Posisi Web Server dalam Komunikasi Web

Pada materi sebelumnya, kita mempelajari bagaimana client mencapai server. Sekarang kita mempelajari komponen yang menerima dan melayani HTTP request.

```text
Hostname
    ↓
DNS Resolution
    ↓
IP Address & Routing
    ↓
TCP Connection
    ↓
TLS Handshake (HTTPS)
    ↓
HTTP Request
    ↓
Web Server
    ↓
HTTP Response
    ↓
Client
```

Alur ini merupakan mental model untuk koneksi HTTPS baru berbasis TCP, seperti HTTP/1.1 dan HTTP/2. Koneksi dapat digunakan kembali; HTTP/3 menggunakan QUIC di atas UDP.

## 2. Apa itu Web Server?

**Web Server** adalah software yang menerima HTTP request dari client dan mengembalikan HTTP response.

Contoh software web server:

- Nginx
- Apache HTTP Server

Istilah web server juga kadang digunakan untuk menyebut mesin tempat software tersebut berjalan. Dalam catatan ini, fokusnya adalah peran software.

```text
Client / Browser
    │
    │ HTTP Request: GET /
    ▼
Web Server
    │
    │ Process Request
    │
    │ HTTP Response
    ▼
Client / Browser
```

Mental model:

```text
Web Server
    ↓
Receive HTTP Request
    ↓
Determine How to Serve the Request
    ↓
Return HTTP Response
```

Web server bukan DNS server, router, atau TCP. Masing-masing memiliki tanggung jawab berbeda.

## 3. Mengapa Web Server Dibutuhkan?

Misalnya kita mempunyai file HTML di filesystem:

```text
website/
    └── index.html
```

Isi `index.html`:

```html
<h1>Hello World</h1>
```

File tersebut belum otomatis tersedia melalui HTTP. Web server dapat menerima permintaan client, membaca file sesuai konfigurasinya, lalu mengirimkan isi file sebagai HTTP response.

```text
Browser
    ↓
GET /index.html
    ↓
Web Server
    ↓
Read File from Filesystem
    ↓
index.html
    ↓
Web Server
    ↓
HTTP 200 OK + HTML Content
    ↓
Browser
```

Web server menjembatani HTTP request dengan resource yang diminta. Resource tidak selalu berupa file HTML; bisa berupa gambar, CSS, JavaScript, JSON, atau response yang dihasilkan aplikasi.

## 4. Hubungan Web Server dengan IP Address dan Port

Misalnya sebuah mesin memiliki IP `192.0.2.10` dan menjalankan Nginx pada TCP port `80`.

```text
Server Machine
192.0.2.10
    │
    └── Nginx Process
           └── TCP Port 80
```

Client mencoba membuat koneksi ke endpoint `192.0.2.10:80`.

| Komponen | Fungsi |
|---|---|
| IP Address | Menentukan alamat tujuan jaringan |
| TCP Port | Menentukan endpoint transport yang dihubungi |
| TCP | Menyediakan koneksi transport yang andal |
| TLS | Melindungi komunikasi HTTPS |
| HTTP | Mendefinisikan format dan makna request/response |
| Web Server | Menerima dan melayani HTTP request |

IP `192.0.2.10` adalah alamat dokumentasi untuk ilustrasi, bukan alamat server aktual. Port `80` dan `443` merupakan konvensi umum HTTP dan HTTPS, bukan jaminan bahwa protokol tersebut benar-benar tersedia pada suatu endpoint.

## 5. Bind, Listen, dan Accept

Agar dapat menerima koneksi TCP, web server menggunakan socket yang dikelola oleh sistem operasi.

```text
Web Server Process
    ↓
Bind to Local IP:Port
    ↓
Listen for TCP Connections
    ↓
Accept Connection
    ↓
Receive HTTP Request
    ↓
Send HTTP Response
```

- **Bind:** mengaitkan socket dengan alamat lokal dan port tertentu.
- **Listen:** menjadikan socket siap menerima permintaan koneksi TCP.
- **Accept:** menerima koneksi client sehingga komunikasi dapat dilakukan melalui socket koneksi tersebut.

### Listening Address

| Alamat bind | Makna |
|---|---|
| `127.0.0.1:8080` | Menerima koneksi IPv4 melalui loopback pada port 8080 |
| `192.168.8.100:80` | Menerima koneksi pada alamat IPv4 lokal tersebut, jika dikonfigurasi pada mesin |
| `0.0.0.0:80` | Wildcard bind: menerima koneksi pada semua alamat IPv4 lokal yang sesuai pada port 80 |

`0.0.0.0` dalam konteks bind bukan alamat IP aktual yang diberikan kepada mesin.

Listening pada sebuah alamat tidak otomatis membuat service dapat diakses dari Internet. Routing, firewall, NAT, dan konfigurasi jaringan dapat menentukan apakah client bisa menjangkaunya.

Port TCP yang terbuka juga tidak otomatis berarti website tertentu tersedia atau request HTTP akan berhasil.

## 6. Static Content dan Dynamic Content

Web server dapat melayani request melalui beberapa cara, termasuk membaca file langsung atau meneruskan request kepada aplikasi backend.

### Static Content

Static content adalah resource yang sudah tersedia, misalnya file HTML, CSS, JavaScript, atau gambar.

Contoh request HTTP/1.1:

```http
GET /logo.png HTTP/1.1
Host: example.com
```

```text
Browser
    ↓
GET /logo.png
    ↓
Web Server (Nginx)
    ↓
Filesystem
    ↓
logo.png
    ↓
HTTP Response
    ↓
Browser
```

Web server dapat mengembalikan file tersebut tanpa memerlukan aplikasi backend.

### Dynamic Content

Dynamic content adalah response yang dihasilkan melalui pemrosesan aplikasi, misalnya data produk, hasil pencarian, atau informasi akun.

```http
GET /api/products HTTP/1.1
Host: example.com
```

```text
Browser
    ↓
GET /api/products
    ↓
Web Server (Nginx)
    ↓
Backend Application
    ↓
Database (if needed)
    ↓
Backend Application
    ↓
Web Server (Nginx)
    ↓
HTTP Response
    ↓
Browser
```

Backend dapat ditulis menggunakan Python, Node.js, Go, Java, PHP, atau teknologi lain. Backend tidak selalu membutuhkan database untuk menghasilkan response.

Dalam contoh ini Nginx bertindak sebagai reverse proxy saat meneruskan request kepada backend.

## 7. Web Server vs Backend Application

Contoh arsitektur:

```text
Browser
    ↓
Nginx
    ↓
Node.js Application
    ↓
Database
```

| Web Server / Nginx | Backend Application |
|---|---|
| Menerima HTTP request | Menjalankan logika aplikasi |
| Melayani file statis | Memproses data pengguna |
| Memilih konfigurasi website | Mengakses database jika diperlukan |
| Dapat menjadi reverse proxy | Menghasilkan response dinamis |
| Dapat menangani TLS | Menjalankan business logic |

Pembagian ini menggambarkan peran dalam salah satu arsitektur, bukan aturan yang selalu wajib. Aplikasi Node.js, Go, atau framework lain juga dapat menerima HTTP request secara langsung tanpa Nginx atau Apache.

```text
Architecture A
Client → Nginx → Backend Application

Architecture B
Client → Application with HTTP Server
```

## 8. Satu Web Server, Banyak Website

Satu web server dapat melayani beberapa hostname melalui IP dan port yang sama.

```text
blog.example.com  ───┐
                     │
shop.example.com  ───┼──→ 192.0.2.10:443
                     │           ↓
admin.example.com ───┘         Nginx
                                 ↓
                         Website Selection
```

Bagaimana web server mengetahui website yang diinginkan client?

Salah satu informasi penting adalah HTTP `Host` header (pada HTTP/1.1):

```http
GET / HTTP/1.1
Host: shop.example.com
```

Web server dapat memilih konfigurasi website berdasarkan hostname tersebut.

Konsep ini disebut **Virtual Host (VHost)**. Pada HTTPS, TLS SNI juga dapat berperan dalam memilih konfigurasi TLS dan sertifikat sebelum HTTP request diproses. Pada HTTP/2 dan HTTP/3, informasi authority umumnya dibawa melalui `:authority`.

## 9. Praktik Sederhana di Ubuntu

Lab ini menggunakan web server bawaan Python untuk mengamati konsep HTTP server tanpa harus menginstal Nginx. Semua komunikasi dilakukan melalui loopback, sehingga tidak membutuhkan Wi-Fi atau Internet.

### Terminal 1 — Buat resource dan jalankan web server

```bash
mkdir -p ~/web-server-lab
cd ~/web-server-lab
printf '<h1>Hello from Web Server</h1>\n' > index.html

# Start a local HTTP server
python3 -m http.server 8000 --bind 127.0.0.1
```

Gunakan direktori lab khusus karena Python HTTP server dapat melayani file di direktori tersebut.

### Terminal 2 — Amati listening socket dan kirim request

```bash
# Show the listening TCP socket
ss -ltnp '( sport = :8000 )'

# Send an HTTP request and inspect the response
curl -i http://127.0.0.1:8000/
```

Contoh response yang disederhanakan:

```http
HTTP/1.0 200 OK
Content-type: text/html

<h1>Hello from Web Server</h1>
```

Output aktual dapat memuat header tambahan.

### Mental model lab

```text
curl (Client)
    │
    │ TCP Connection to 127.0.0.1:8000
    │ HTTP Request: GET /
    ▼
Python HTTP Server
    │
    │ Read index.html
    │ HTTP Response: 200 OK + HTML
    ▼
curl (Client)
```

Tekan `Ctrl+C` pada terminal yang menjalankan server untuk menghentikannya. Python HTTP server ini digunakan untuk lab sederhana, bukan untuk deployment production.

## 10. Mental Model End-to-End

```text
User / Client
    ↓
Hostname
    ↓
DNS Resolution
    ↓
IP Address & Routing
    ↓
TCP Connection
    ↓
TLS Handshake (HTTPS)
    ↓
HTTP Request
    ↓
WEB SERVER
    │
    ├── Serve Static Files
    │       └── HTML / CSS / JS / Images
    │
    └── Forward to Backend
            └── Application Logic
                    └── Database (if needed)
    ↓
HTTP Response
    ↓
Client
```

Diagram ini menggambarkan dua kemungkinan cara web server melayani request. Tidak setiap request harus mencapai backend atau database, dan fungsi-fungsi tersebut tidak harus berjalan pada mesin terpisah.

## 11. Ringkasan Konsep

```text
IP Address
    → Alamat jaringan tujuan

TCP Port
    → Endpoint transport yang dihubungi

TCP
    → Koneksi dan pengiriman byte yang andal

TLS
    → Perlindungan komunikasi

HTTP
    → Bahasa request dan response

Web Server
    → Menerima dan melayani HTTP request

Backend Application
    → Menjalankan logika aplikasi
```

**Inti pembelajaran:** Web server adalah software yang menerima dan melayani HTTP request. Ia dapat menyajikan resource langsung atau berinteraksi dengan aplikasi backend untuk menghasilkan response.

## 12. Topik Berikutnya

```text
[1] Web Server
        ↓
[2] Virtual Host (VHost) ← Next
        ↓
[3] Reverse Proxy
        ↓
[4] Load Balancer
        ↓
[5] TLS Termination
        ↓
[6] CDN, WAF, and Caching
        ↓
[7] Service Discovery, Health Checks, and Failover
```

Pertanyaan utama materi berikutnya: bagaimana satu IP address dan satu port dapat melayani banyak website berbeda berdasarkan hostname yang diminta client?

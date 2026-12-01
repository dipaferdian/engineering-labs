# Hostname → DNS → IP → TCP → TLS → HTTP

> **Tujuan:** memahami konsep, fungsi, dan hubungan setiap komponen saat browser membuka website. Catatan ini sengaja berfokus pada **mental model**, bukan perintah terminal, konfigurasi, atau detail protokol tingkat rendah.
>
> **Ruang lingkup:** contoh utama menggunakan **HTTPS melalui TCP** (umumnya HTTP/1.1 atau HTTP/2). HTTP/3 menggunakan QUIC di atas UDP, sehingga alur transport-nya berbeda.

## 1. Gambaran besar: apa yang sebenarnya terjadi?

Bayangkan kita membuka:

```text
https://example.com/products
```

Browser harus menyelesaikan beberapa masalah yang berbeda:

```text
Browser ingin membuka website
             │
             ▼
Hostname: example.com
"Website mana yang ingin saya tuju?"
             │
             ▼
DNS Resolution
"Alamat IP untuk hostname tersebut apa?"
             │
             ▼
Destination IP: 203.0.113.10
"Alamat jaringan tujuan sudah diketahui."
             │
             ▼
IP & Routing
"Ke mana paket perlu dikirim berikutnya?"
             │
             ▼
TCP Connection: 203.0.113.10:443
"Buat koneksi transport yang andal."
             │
             ▼
TLS Handshake
"Verifikasi server dan amankan komunikasi."
             │
             ▼
HTTP Request
"Saya ingin resource /products."
             │
             ▼
Web Server / Application
"Proses permintaan itu."
             │
             ▼
HTTP Response
"Ini hasilnya: status, metadata, dan konten."
             │
             ▼
Browser
"Tampilkan atau proses hasilnya."
```

`203.0.113.10` hanyalah **IP ilustrasi**, bukan klaim IP aktual `example.com`.

**Prinsip utama:** setiap komponen menyelesaikan pertanyaan yang *berbeda*. Mereka saling melengkapi, bukan saling menggantikan.

---

## 2. Hostname — nama tujuan yang dipahami manusia

**Hostname** adalah nama yang digunakan untuk merujuk pada suatu host atau layanan dalam konteks jaringan. Dalam URL `https://example.com/products`, hostname-nya adalah `example.com`.

Mental model:

```text
Manusia / Browser
      │
      ▼
example.com
      │
      └── Nama tujuan, belum menunjukkan jalur pengiriman paket
```

Hostname berguna karena pengguna tidak perlu mengingat alamat IP. Nama layanan dapat tetap sama walaupun infrastruktur atau IP server berubah.

**Jangan disamakan:**

- `example.com` → hostname dalam URL.
- `/products` → path resource yang diminta melalui HTTP.
- `https` → skema URL yang menunjukkan HTTP melalui koneksi aman.

---

## 3. DNS — menemukan informasi alamat dari nama

**DNS (Domain Name System)** adalah sistem penamaan terdistribusi yang menyimpan dan menyediakan informasi melalui DNS records. Salah satu kegunaannya adalah membantu menemukan IP Address untuk hostname.

Mental model:

```text
Hostname
example.com
      │
      ▼
DNS Resolution
      │
      ▼
DNS answer (misalnya A atau AAAA)
      │
      ▼
Destination IP
```

DNS menjawab pertanyaan seperti **"Alamat IP apa yang terkait dengan hostname ini?"** melalui A record (IPv4) atau AAAA record (IPv6). DNS juga memiliki jenis record lain dengan fungsi berbeda.

DNS **bukan** jalur yang membawa HTTP Request sampai ke web server. Setelah informasi tujuan ditemukan, komunikasi aplikasi berlangsung melalui stack jaringan.

Satu hostname bisa memiliki lebih dari satu IP, dan beberapa hostname bisa menuju IP yang sama. Hasil DNS juga bisa diperoleh dari cache; tidak selalu perlu bertanya ke server DNS setiap kali membuka halaman.

---

## 4. IP Address — alamat untuk pengiriman paket antarnetwork

**IP Address** adalah alamat logis pada network layer yang digunakan dalam pengiriman IP packet.

Bayangkan:

```text
Laptop                         Server
Source IP                      Destination IP
192.0.2.20  ─── IP packet ───→ 203.0.113.10
```

Mental model:

```text
Destination IP
       │
       ▼
OS consults routing information
       │
       ▼
Select outgoing interface / next hop
       │
       ▼
Routers forward packet toward destination network
```

**Peran konsep terkait:**

- **Source IP**: alamat sumber dalam IP packet.
- **Destination IP**: alamat tujuan akhir dalam IP packet.
- **Network prefix/subnet**: membantu menentukan kelompok alamat IP dalam suatu network.
- **Routing**: menentukan ke mana packet diteruskan berikutnya.
- **Default gateway**: next hop yang digunakan jika tidak ada route tujuan yang lebih spesifik.

Perhatikan perbedaannya: **destination IP tidak sama dengan next hop**. Untuk mencapai server di Internet, laptop mungkin mengirim frame pertama ke router lokal, sementara destination IP pada paket tetap menunjuk ke server. NAT, jika ada, dapat menerjemahkan alamat di tengah perjalanan.

IP membantu mengantarkan paket, tetapi **belum menentukan service aplikasi mana yang ingin dihubungi**. Untuk itu kita membutuhkan konsep transport seperti port.

---

## 5. TCP — membangun komunikasi transport yang andal

**TCP (Transmission Control Protocol)** menyediakan koneksi transport berupa aliran byte (*byte stream*) yang andal dan berurutan antara dua endpoint.

Misalnya browser ingin menghubungi layanan HTTPS berbasis TCP:

```text
Client endpoint                    Server endpoint
192.0.2.20:52341 ───────────────→ 203.0.113.10:443
          │                                  │
    Temporary source port              HTTPS service port
```

- **IP Address** membantu menentukan host/interface yang dituju.
- **Port** membantu menentukan endpoint komunikasi pada host tersebut.
- **TCP** mengelola pembentukan koneksi, pengiriman data, pengakuan penerimaan, retransmisi, urutan data, dan penutupan koneksi.

### TCP Three-Way Handshake

```text
Client                             Server
  │                                   │
  │ ------------ SYN ---------------> │
  │ <--------- SYN-ACK -------------- │
  │ ------------ ACK ---------------> │
  │                                   │
  │       TCP Connection Established  │
  │                                   │
```

Mental model handshake:

```text
SYN       → Memulai dan menyinkronkan informasi awal TCP
SYN-ACK   → Server mengakui SYN client dan mengirim SYN server
ACK       → Client mengakui SYN server
                     ↓
             Koneksi TCP siap
```

**Batas TCP:** koneksi TCP yang berhasil **belum berarti** komunikasi terenkripsi. TCP menyediakan transport yang andal, bukan keamanan HTTPS.

---

## 6. TLS — mengamankan koneksi sebelum HTTP dikirim

**TLS (Transport Layer Security)** adalah protokol keamanan yang melindungi komunikasi antara client dan endpoint TLS.

TLS memberikan tiga properti penting:

1. **Confidentiality**: isi komunikasi terlindung dari pembacaan pihak tanpa kunci.
2. **Integrity**: modifikasi data dalam perjalanan dapat dideteksi.
3. **Authentication**: browser dapat memverifikasi identitas server, biasanya melalui sertifikat.

### Mental model TLS Handshake (TLS 1.3)

```text
Browser                              Server
   │                                    │
   │ -------- ClientHello ----------->  │
   │ <------- ServerHello ------------  │
   │ <--- Certificate / proof --------  │
   │ <------- Server Finished --------  │
   │ -------- Client Finished ------->  │
   │                                    │
   │   Encrypted Application Data       │
   │ <================================> │
```

Ini diagram **disederhanakan**; beberapa pesan TLS 1.3 tambahan tidak ditampilkan, dan pesan setelah ServerHello sudah menggunakan perlindungan kunci handshake.

**Apa yang terjadi secara konsep?**

```text
Agree on supported security parameters
                    ↓
Establish shared keying material
                    ↓
Authenticate server identity
                    ↓
Confirm handshake integrity
                    ↓
Use derived keys to protect application data
```

### Peran certificate

Sertifikat membantu browser menjawab **"Apakah saya benar-benar berkomunikasi dengan server yang sah untuk hostname ini?"**. Browser memeriksa antara lain nama domain, masa berlaku, dan rantai kepercayaan sertifikat, serta bukti kriptografis dari server.

**Batas TLS:** TLS melindungi data *selama perjalanan antara endpoint TLS*. TLS tidak otomatis membuat aplikasi kebal dari IDOR, XSS, SQL Injection, atau bug logika bisnis. Informasi jaringan seperti IP tujuan juga tidak otomatis tersembunyi oleh TLS.

---

## 7. HTTP — bahasa permintaan dan jawaban aplikasi web

**HTTP (Hypertext Transfer Protocol)** adalah protokol aplikasi yang menentukan bagaimana client menyampaikan request dan server memberikan response.

Mental model:

```text
Browser                            Web Application
   │                                      │
   │ ----- HTTP Request ----------------> │
   │      "Saya ingin /products"          │
   │                                      │
   │ <---- HTTP Response ---------------- │
   │      "Berikut hasilnya"              │
```

### HTTP Request: apa yang diinginkan client?

Contoh bentuk HTTP/1.1:

```http
GET /products HTTP/1.1
Host: example.com
Accept: text/html
```

Fungsi bagian-bagiannya:

- **Method** (`GET`): tindakan yang diminta.
- **Path** (`/products`): resource yang dituju dalam aplikasi.
- **Headers**: informasi tambahan bagi server.
- **Body** (jika ada): data yang dikirim ke server.

### HTTP Response: apa hasil dari server?

Contoh bentuk HTTP/1.1:

```http
HTTP/1.1 200 OK
Content-Type: text/html

<h1>Products</h1>
```

- **Status code** (`200`): hasil umum pemrosesan request.
- **Headers**: metadata response.
- **Body**: konten hasil pemrosesan, jika ada.

**Batas HTTP:** HTTP menentukan makna request dan response. HTTP tidak menentukan bagaimana DNS mencari IP, bagaimana TCP mengirim byte, atau bagaimana TLS membuat enkripsi.

---

## 8. Hubungan keenam konsep dalam satu pandangan

| Komponen | Pertanyaan yang dijawab | Hasil / fungsi |
|---|---|---|
| **Hostname** | Website/layanan mana yang ingin saya akses? | Nama tujuan seperti `example.com` |
| **DNS** | Alamat jaringan untuk nama itu apa? | Informasi DNS, misalnya destination IP |
| **IP** | Ke mana paket ditujukan dan diarahkan? | Source/destination addressing serta routing |
| **TCP** | Bagaimana membuat komunikasi byte-stream yang andal ke service? | Koneksi ke pasangan IP:port |
| **TLS** | Bagaimana memverifikasi server dan melindungi data? | Kanal komunikasi yang dilindungi kriptografi |
| **HTTP** | Apa yang diminta client dan apa jawaban server? | Request dan response aplikasi web |

### Mental model satu kalimat per tahap

```text
Hostname  → "Saya ingin membuka website ini."
DNS       → "Di mana alamat IP untuk nama tersebut?"
IP        → "Bagaimana paket ditujukan dan diarahkan ke sana?"
TCP       → "Bangun koneksi transport yang andal ke port layanan."
TLS       → "Verifikasi endpoint dan lindungi komunikasi."
HTTP      → "Kirim permintaan aplikasi, terima hasilnya."
```

### Yang sering tertukar

```text
Hostname ≠ IP Address
  Nama tujuan bukan alamat jaringan itu sendiri.

DNS ≠ HTTP
  DNS mencari informasi nama; HTTP meminta resource aplikasi.

IP ≠ TCP
  IP menangani addressing/routing; TCP menangani transport andal.

TCP ≠ TLS
  TCP established tidak otomatis berarti terenkripsi.

TLS ≠ HTTP
  TLS melindungi channel; HTTP menentukan makna pesannya.

TCP port 443 ≠ jaminan HTTPS
  Port adalah konvensi layanan; protokol aktual tetap harus dilihat.
```

---

## 9. Bayangkan satu request dari awal sampai selesai

Kamu mengetik `https://example.com/products`.

1. **Hostname**: browser membaca bahwa tujuan yang diminta adalah `example.com`.
2. **DNS**: browser/OS memperoleh alamat IP yang sesuai (bisa dari cache atau melalui resolver).
3. **IP**: OS menentukan bagaimana mencapai alamat tujuan menggunakan routing.
4. **TCP**: browser membentuk koneksi transport ke IP tujuan pada port yang sesuai, biasanya `443` untuk HTTPS berbasis TCP.
5. **TLS**: browser dan server melakukan handshake, memverifikasi identitas server, lalu menyiapkan perlindungan komunikasi.
6. **HTTP Request**: browser meminta `/products`.
7. **HTTP Response**: server memberikan status, headers, dan konten; browser memproses hasilnya.

**Penting:** ini adalah **alur konseptual untuk koneksi baru**, bukan janji bahwa setiap request selalu melewati seluruh tahap dari awal. Browser dapat menggunakan DNS cache dan memakai kembali koneksi TCP/TLS. HTTP/2 juga dapat mengirim beberapa request pada satu koneksi.

---

## 10. Relevansi mental model untuk Web Bug Bounty

```text
Network foundation
   │
   ├── Hostname / DNS → mengenali target dan relasi nama-layanan
   ├── IP / TCP       → memahami reachability, port, dan koneksi
   └── TLS            → memahami batas perlindungan HTTPS
                             │
                             ▼
HTTP Request / Response
                             │
                             ▼
Web Application Behavior
                             │
                 ┌───────────┴───────────┐
                 ▼                       ▼
           Authentication          Authorization
                 │                       │
                 └───────────┬───────────┘
                             ▼
                  Application Security
```

Untuk memulai Web Bug Bounty, cukup pahami peran dan hubungan hostname, DNS, IP, TCP, serta TLS. Pendalaman berikutnya paling banyak bernilai pada **HTTP, cookies, sessions, authentication, authorization, dan logika aplikasi**.

---

## Kesimpulan

**Hostname memberikan nama, DNS membantu menemukan alamat, IP memungkinkan paket diarahkan, TCP menyediakan transport andal, TLS mengamankan komunikasi, dan HTTP membawa makna permintaan serta jawaban aplikasi.**

```text
NAME → FIND ADDRESS → ROUTE → CONNECT → SECURE → REQUEST → RESPOND
```

Itulah mental model utama komunikasi web berbasis HTTPS melalui TCP.

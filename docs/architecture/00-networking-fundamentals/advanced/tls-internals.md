# TLS Internals — Handshake, PKI dan Cryptography


> **Referensi:** gunakan saat problem membutuhkan detail ini; tidak wajib dibaca atau dihafal berurutan.


> Pendalaman opsional. Prerequisite: [0.15-tls.md](../0.15-tls.md).
> Pendalaman full certificate-based TLS 1.3, key exchange, cipher suite, record, forward secrecy dan session resumption. Nomor section mengikuti sumber awal.

## 6. TLS Handshake

Handshake secara literal berarti berjabat tangan. Secara teknis, ini adalah proses pertukaran pesan untuk menyepakati parameter, membentuk kunci, dan mengautentikasi peer.

### 6.1 Full handshake TLS 1.3

Asumsi: client pertama kali mengakses server, menggunakan certificate server, ECDHE, tanpa mTLS, PSK atau HelloRetryRequest.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as TLS Server
    C->>S: ClientHello (versions, cipher suites, key_share, SNI, ALPN)
    S-->>C: ServerHello (selected parameters, key_share)
    Note over C,S: Derive handshake traffic keys
    S-->>C: EncryptedExtensions
    S-->>C: Certificate
    S-->>C: CertificateVerify
    S-->>C: Server Finished
    Note over C: Validate certificate chain, hostname, signature, Finished
    C->>S: Client Finished
    Note over C,S: Use application traffic keys
    C->>S: Encrypted HTTP request
    S-->>C: Encrypted HTTP response
    S-->>C: NewSessionTicket (optional, post-handshake)
```

| Pesan | Pengirim → penerima | Isi dan alasan |
| --- | --- | --- |
| ClientHello | Client → server | Random, versi yang didukung, cipher suites, supported groups, key shares, signature algorithms, extension seperti SNI/ALPN |
| ServerHello | Server → client | Parameter pilihan dan key share server; kedua pihak dapat membentuk handshake keys |
| EncryptedExtensions | Server → client | Hasil negosiasi extension tambahan, misalnya ALPN |
| Certificate | Server → client | Identitas dan public key dalam leaf certificate beserta intermediate certificates yang diperlukan |
| CertificateVerify | Server → client | Signature atas handshake transcript yang membuktikan kepemilikan private key certificate |
| Server Finished | Server → client | Authentication value dari transcript dan keying material untuk memeriksa integritas handshake |
| Client Finished | Client → server | Konfirmasi kriptografis handshake dari client |
| Application data | Kedua arah | Data aplikasi yang dilindungi menggunakan traffic keys masing-masing arah |

Pada TLS 1.3 normal, ClientHello dan ServerHello dapat dilihat pada jaringan; pesan handshake setelah ServerHello umumnya sudah dilindungi handshake keys. Certificate server tidak dikirim dalam plaintext pada full handshake TLS 1.3, berbeda dari TLS 1.2 tradisional. ClientHello bagian dalam juga dapat dilindungi dengan ECH jika didukung.

Application traffic secrets awal diturunkan menggunakan transcript sampai server Finished; server dapat mengirim application data sesudah Finished miliknya sebelum menerima client Finished sesuai batasan protokol. Diagram menyederhanakan alur request HTTPS biasa.

**Jika gagal:** tidak ada versi/cipher/group yang cocok, certificate tidak valid, signature tidak cocok, atau Finished gagal diverifikasi, maka handshake tidak dapat digunakan untuk request HTTPS normal. Alert dapat dikirim dan koneksi dihentikan. `HelloRetryRequest` dapat meminta client mengirim key share atau parameter lain yang sesuai sebelum melanjutkan; bukan otomatis kegagalan permanen.

### 6.2 Apa yang diperoleh setelah handshake?

- Parameter protokol dan algoritma yang disepakati.
- Identitas server yang sudah divalidasi (pada certificate-based HTTPS).
- Traffic secrets dan keys yang berbeda berdasarkan arah dan fase komunikasi.
- State untuk melindungi dan memverifikasi data berikutnya.

Handshake bukan proses mengenkripsi semua HTTP data sekaligus. Perlindungan setiap record dilakukan oleh record layer selama koneksi digunakan.

## 7. PKI, certificate dan digital signature

### 7.1 Mengapa butuh certificate dan CA?

Public key dapat digunakan untuk memverifikasi signature, tetapi bagaimana client tahu bahwa public key tersebut benar-benar milik `app.example.com`?

PKI (Public Key Infrastructure) adalah ekosistem pengelolaan identitas dan kepercayaan yang mencakup CA, certificate, private key, kebijakan issuance, trust store, renewal dan revocation. CA (Certificate Authority) menandatangani certificate setelah memvalidasi permintaan sesuai kebijakan penerbitan.

X.509 certificate mengikat public key dengan identitas dan atribut seperti masa berlaku, SAN, issuer, key usage, dan signature CA. Untuk HTTPS, identitas hostname modern diperiksa melalui SAN (Subject Alternative Name).

### 7.2 Certificate chain dan trust store

```mermaid
flowchart TD
    R[Root CA certificate: trust anchor di client]
    I[Intermediate CA certificate]
    L[Leaf / server certificate]
    R -->|Root CA private key signs intermediate| I
    I -->|Intermediate private key signs leaf| L
    L -.->|Validation path| I
    I -.->|Validation path| R
```

Root CA dipercaya karena dimasukkan ke trust store melalui mekanisme tepercaya, bukan hanya karena certificate root self-signed. Client menerima leaf dan biasanya intermediate certificates dari server, lalu membangun chain ke trust anchor lokal. Root umumnya tidak perlu dikirim oleh server. Pada lab sederhana, private root dapat langsung menandatangani leaf.

| File | Asal/isi | Siapa membuat dan memakai | Sifat |
| --- | --- | --- | --- |
| `rootCA.key` | Private key root CA | CA membuat dan memakai untuk signing; simpan terisolasi | Rahasia; tidak diperlukan oleh web server/client saat handshake |
| `rootCA.crt` | Root certificate, berisi public key CA | CA menerbitkan; client memasangnya sebagai trust anchor | Public, tetapi distribusi harus autentik |
| `intermediate.crt` | Certificate intermediate yang ditandatangani CA di atasnya | CA menerbitkan; server mengirim dan client memvalidasi | Public; diperlukan jika chain memakai intermediate |
| `server.key` | Private key identitas server | Operator atau managed service membuat; TLS endpoint memakai untuk proof of possession | Rahasia; diperlukan pada full certificate handshake |
| `server.csr` | Certificate Signing Request: public key, requested identity/extensions, signature pemohon | Pemilik key membuat; CA memeriksa | Bukan private key; tidak dipakai dalam handshake |
| `server.crt` | Leaf certificate yang diterbitkan CA | CA menerbitkan; server mengirim, client memvalidasi | Public |
| `fullchain.pem` | Leaf diikuti intermediate certificate yang diperlukan | Operator/ACME client merangkai; TLS endpoint menyajikan chain | Public; dibutuhkan sesuai chain |
| `client.key`, `client.crt` | Key dan certificate identitas client | Client/CA membuat; client membuktikan identitas saat mTLS | Key rahasia, certificate public |

Ekstensi `.crt`, `.pem`, `.key` adalah konvensi penamaan; periksa isi dan encoding. Certificate bukan private key. PEM adalah format tekstual dengan delimiter dan base64; DER adalah encoding biner. CSR tidak otomatis menjadi certificate yang dipercaya.

### 7.3 Dari mana server.crt berasal?

```mermaid
flowchart TD
    K[Generate server.key] --> P[Derive public key]
    K -->|Sign CSR| Q[server.csr]
    P --> Q
    Q --> CA[CA verifies CSR and identity authorization]
    CA -->|Sign certificate using CA private key| CRT[server.crt]
    CRT --> N[TLS endpoint presents certificate]
    K --> N
    CRT --> V[Client validates chain and identity]
    T[Trusted CA public key / chain] --> V
```

1. Operator menghasilkan `server.key` dan public key yang berpasangan secara matematis.
2. Operator membuat CSR yang memuat public key dan informasi identitas yang diminta, lalu menandatanganinya dengan `server.key`.
3. CA memeriksa signature CSR dan memvalidasi hak pemohon atas identitas. CSR sendiri tidak membuktikan kepemilikan domain.
4. CA membentuk certificate dan menandatangani bagian data certificate menggunakan private key CA penerbit. Hasilnya `server.crt`.
5. TLS endpoint memuat `server.crt`/chain dan `server.key`. CSR tidak diperlukan lagi untuk menjalankan koneksi.
6. Client menerima chain, memeriksa signature, masa berlaku, SAN/hostname, constraints, penggunaan key, trust anchor dan kebijakan lain yang berlaku.

### 7.4 Signature itu tanda tangan atau validasi?

**Signature adalah tanda tangan digital. Signing adalah proses membuatnya. Verification adalah proses memeriksanya.**

Digital signature menggunakan private key untuk menghasilkan bukti kriptografis atas data tertentu. Public key yang sesuai digunakan untuk memeriksa apakah signature valid untuk data itu. Signature bukan mekanisme menyembunyikan isi data. Hindari mental model bahwa signature selalu berarti "mengenkripsi hash menggunakan private key"; detail berbeda antar algoritma seperti RSA-PSS, ECDSA, dan EdDSA.

| Jenis signature | Dibuat kapan | Signing key | Verification key | Tujuan |
| --- | --- | --- | --- | --- |
| CSR signature | Saat meminta certificate | `server.key` | Public key dalam CSR | Bukti pemohon memiliki key |
| Certificate signature | Saat issuance | Private key CA penerbit | Public key CA penerbit | Mengikat data certificate ke issuer |
| CertificateVerify | Saat full TLS handshake | `server.key` | Public key dalam `server.crt` | Mengikat identitas server pada handshake saat ini |

```mermaid
sequenceDiagram
    participant CA as Certificate Authority
    participant S as Server
    participant C as Client
    S->>CA: CSR signed with server private key
    CA-->>S: Certificate signed with CA private key
    Note over S: Stores certificate and server private key
    C->>S: ClientHello
    S-->>C: Certificate and CertificateVerify
    Note over C: Verify CA signature using issuer public key
    Note over C: Verify handshake signature using server public key
```

Certificate Signature menjawab: apakah certificate diterbitkan oleh pihak tepercaya dan data certificate tetap autentik? CertificateVerify menjawab: apakah peer sekarang memiliki private key yang sesuai dan mengikatnya pada handshake? Keduanya penting untuk full certificate handshake. Certificate dapat disalin oleh siapa pun, tetapi private key harus tetap rahasia.

Finished berbeda dari digital signature tersebut: Finished menggunakan keying material handshake dan transcript untuk konfirmasi kriptografis, bukan CA signing key.

## 8. Key Exchange, Key Derivation dan Cipher Suite

### 8.1 Key Exchange

**Key Exchange** secara literal berarti pertukaran kunci. Tujuannya adalah membuat shared secret yang hanya diketahui kedua endpoint, meskipun sebagian informasi pertukaran dikirim melalui jaringan publik. Pada full handshake TLS 1.3, ECDHE (Elliptic Curve Diffie-Hellman Ephemeral) merupakan salah satu mekanisme umum.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    Note over C: Generate ephemeral private A and public A
    Note over S: Generate ephemeral private B and public B
    C->>S: Public key share A
    S-->>C: Public key share B
    Note over C: Compute secret using private A and public B
    Note over S: Compute secret using private B and public A
    Note over C,S: Both derive same shared secret without sending it
```

Private key ECDHE berbeda dengan `server.key`. ECDHE membentuk shared secret, sedangkan `server.key` mengautentikasi handshake. Tanpa autentikasi, penyerang aktif dapat mencoba menempatkan dirinya di tengah pertukaran kunci; karena itu kedua mekanisme perlu bekerja bersama.

### 8.2 Key Derivation

Shared secret bukan langsung dipakai sebagai satu key untuk seluruh koneksi. TLS 1.3 menggunakan HKDF (HMAC-based Key Derivation Function) untuk menurunkan secrets dan keys secara terstruktur, menggunakan input keying material serta konteks handshake. Berikut mental model yang disederhanakan:

```mermaid
flowchart TD
    X[ECDHE shared secret / optional PSK] --> H[HKDF key schedule and transcript]
    H --> CH[Client handshake traffic secret]
    H --> SH[Server handshake traffic secret]
    H --> CA[Client application traffic secret]
    H --> SA[Server application traffic secret]
    CA --> CK[Client write key and IV]
    SA --> SK[Server write key and IV]
```

Client write key digunakan client untuk mengirim dan server untuk menerima; server write key berlaku sebaliknya. TLS juga menurunkan material untuk Finished, exporter dan resumption sesuai tahap dan kebutuhan. Diagram bukan representasi lengkap HKDF key schedule; lihat RFC untuk urutan derivasi persis.

### 8.3 Symmetric vs asymmetric cryptography

| Mekanisme | Contoh | Peran dalam TLS |
| --- | --- | --- |
| Digital Signature | RSA-PSS, ECDSA | Autentikasi identitas dan handshake |
| Key Agreement | ECDHE | Membentuk shared secret |
| Key Derivation | HKDF | Menghasilkan keying material terpisah |
| Authenticated symmetric encryption | AES-GCM, ChaCha20-Poly1305 | Melindungi record selama komunikasi |

Symmetric encryption efisien untuk volume data besar. Pada TLS 1.3, `server.key` tidak dipakai untuk mengenkripsi seluruh HTTP request atau mendekripsi shared secret yang dikirim client.

### 8.4 Cipher Suite

Cipher suite adalah kombinasi algoritma kriptografi untuk perlindungan TLS. Contoh TLS 1.3:

```text
TLS_AES_256_GCM_SHA384
```

- `AES_256`: algoritma symmetric encryption dengan key 256 bit.
- `GCM`: mode authenticated encryption (AEAD).
- `SHA384`: hash untuk HKDF dan handshake transcript terkait.

Pada TLS 1.3, key exchange group dan signature algorithm dinegosiasikan secara terpisah. Nama cipher suite TLS 1.2 memiliki struktur berbeda dan dapat mencakup key exchange serta authentication algorithm.

### 8.5 Forward Secrecy (PFS)

Forward secrecy adalah sifat keamanan yang melindungi sesi lama dari dampak kebocoran long-term authentication key di kemudian hari. Misalnya traffic direkam sekarang dan `server.key` dicuri kemudian. Jika koneksi menggunakan ephemeral Diffie-Hellman dengan benar dan ephemeral secrets/traffic keys tidak ikut bocor, server certificate key saja tidak cukup untuk mendekripsi traffic lama.

```text
Connection A -> ephemeral secret A -> traffic keys A
Connection B -> ephemeral secret B -> traffic keys B
Connection C -> ephemeral secret C -> traffic keys C

Long-term server.key -> authenticates the handshakes
```

Forward secrecy bukan jaminan terhadap semua bentuk kompromi; kebocoran traffic keys atau endpoint selama sesi tetap berbahaya. PSK-only mode dan early data memiliki sifat keamanan berbeda. Forward secrecy adalah security property, bukan langkah handshake tambahan atau fitur performance.

## 9. TLS Record dan Alert

### 9.1 TLS Record Protocol

Handshake membentuk keamanan; record layer menerapkan perlindungan pada data selama koneksi berlangsung. Record adalah unit framing TLS, bukan HTTP request atau TCP packet.

```mermaid
flowchart TD
    H[HTTP bytes] --> F[Fragment and form TLS inner plaintext]
    F --> E[AEAD encrypt and authenticate using traffic key]
    E --> R[TLS record header and protected content with tag]
    R --> TCP[TCP byte stream]
    TCP --> B[Peer reconstructs complete record]
    B --> V[Verify authentication and decrypt]
    V --> A[Deliver application bytes to HTTP parser]
```

TLS 1.3 menggunakan AEAD (Authenticated Encryption with Associated Data), yaitu perlindungan kerahasiaan dan integritas secara bersamaan. Nonce dibentuk antara lain dari IV dan record sequence number; header record terkait dilindungi integritas sebagai associated data. Authentication tag digunakan untuk mendeteksi manipulasi. Pada protected TLS 1.3 records, outer content type biasanya `application_data`, sedangkan tipe sebenarnya berada di bagian dalam yang terenkripsi.

```text
[ TLS record header ][ protected inner plaintext + authentication tag ]
                       ^ HTTP bytes, actual content type, optional padding
```

Record layer membawa handshake messages, alerts, dan application data. Receiver memverifikasi perlindungan record sebelum menyerahkan plaintext untuk diproses. Jika verifikasi gagal, koneksi tidak boleh terus menggunakan data yang tidak autentik.

### 9.2 TLS Alert

Alert adalah pesan protokol untuk melaporkan masalah atau penutupan. Pesan alert tidak selalu terlihat pada packet capture karena dapat ikut terenkripsi.

| Alert | Contoh kondisi |
| --- | --- |
| `handshake_failure` | Parameter keamanan tidak dapat disepakati |
| `protocol_version` | Versi protokol tidak dapat diterima |
| `unknown_ca` | Certificate chain tidak berakhir pada CA yang dipercaya |
| `certificate_expired` | Certificate sudah tidak berlaku |
| `bad_certificate` | Certificate tidak dapat diterima |
| `bad_record_mac` | Perlindungan record gagal diverifikasi |
| `close_notify` | Pengirim menyatakan tidak akan mengirim data TLS lagi |

Nama error di curl, OpenSSL, Node.js, dan Nginx tidak selalu sama dengan alert di wire. Tidak semua error menghasilkan alert yang dapat diamati oleh peer. `close_notify` berbeda dengan TCP FIN: yang pertama menandai penutupan arah pengiriman TLS, yang kedua berada pada transport TCP. Penutupan TCP mendadak tanpa pemberitahuan TLS dapat mengindikasikan truncation, bergantung protokol aplikasi dan implementasi.

### 9.3 KeyUpdate

TLS 1.3 memungkinkan endpoint memperbarui application traffic keys pada koneksi yang sudah terbentuk melalui pesan `KeyUpdate`. Pihak pengirim mengganti sending key, peer memperbarui receiving key terkait. Ini bukan full handshake baru dan tidak sama dengan renewal certificate. Tujuannya antara lain membatasi penggunaan key sesuai batas keamanan algoritma.

## 10. Session Resumption, Connection Reuse dan 0-RTT

Full handshake melibatkan pertukaran pesan dan operasi kriptografi. Biaya itu dapat dikurangi dengan menggunakan koneksi yang masih ada, atau melakukan resumption saat membutuhkan koneksi baru.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: TCP + full TLS handshake
    C->>S: HTTP request A
    S-->>C: HTTP response A + optional session ticket
    C->>S: HTTP request B on existing connection
    S-->>C: HTTP response B
    Note over C,S: Existing connection closes
    C->>S: New TCP connection + ClientHello with PSK identity/binder
    S-->>C: Resumed handshake if accepted
    C->>S: HTTP request C
```

### 10.1 Connection Reuse

Client mengirim request lain melalui koneksi TCP/TLS yang masih terbuka. Tidak ada TCP handshake atau TLS handshake baru untuk request tersebut. Pada HTTP/1.1 persistent connections, request dapat dikirim berurutan; HTTP/2 mendukung multiplexing beberapa stream pada satu koneksi. Reverse proxy juga dapat memiliki pool koneksi upstream sendiri, terpisah dari koneksi client.

### 10.2 TLS Session Resumption

Jika koneksi lama sudah ditutup, server dapat menggunakan PSK (Pre-Shared Key) yang berkaitan dengan state koneksi sebelumnya. Pada TLS 1.3, server dapat mengirim `NewSessionTicket` setelah handshake. Client menyimpan ticket dan material yang diperlukan; saat koneksi baru, client mengirim PSK identity dan binder. Server dapat menerima atau menolak resumption berdasarkan state, expiry dan kebijakan. Jika diterima, handshake dapat menghindari pengiriman certificate dan signature server ulang; fresh traffic keys tetap dihasilkan. PSK dapat dikombinasikan dengan ephemeral Diffie-Hellman untuk forward secrecy.

| Mekanisme | TCP baru? | TLS handshake baru? | Tujuan |
| --- | --- | --- | --- |
| Full connection | Ya | Full handshake | Membentuk koneksi baru |
| Session resumption | Ya | Resumed handshake | Mengurangi biaya pembentukan TLS baru |
| Connection reuse | Tidak | Tidak | Menghindari pembentukan koneksi baru |

Full handshake TLS 1.3 biasa dan resumption tanpa early data umumnya sama-sama memerlukan satu round trip TLS; resumption tetap mengurangi certificate processing dan operasi autentikasi.

### 10.3 0-RTT / Early Data

RTT (Round-Trip Time) adalah waktu pengiriman pesan hingga respons kembali. Dalam kondisi tertentu, TLS 1.3 memungkinkan client memakai PSK untuk mengirim application data sebelum handshake baru selesai. Ini disebut 0-RTT karena data dikirim tanpa menunggu round trip tambahan TLS, bukan karena jaringan tidak membutuhkan waktu.

Early data memiliki risiko replay: request dapat diproses lebih dari sekali dalam kondisi tertentu. Jangan gunakan sembarangan untuk pembayaran, perubahan saldo, atau operasi dengan efek samping. Server dapat menolak early data dan aplikasi harus menangani retry secara aman. Mekanisme ini opsional dan berbeda dari session resumption biasa.


## 19. Referensi

- [RFC 9846 — The Transport Layer Security (TLS) Protocol Version 1.3](https://www.rfc-editor.org/info/rfc9846/) — spesifikasi TLS 1.3 yang menggantikan RFC 8446.
- [RFC 8446 — TLS 1.3 (referensi historis)](https://www.rfc-editor.org/info/rfc8446/)
- [RFC 9325 — Recommendations for Secure Use of TLS and DTLS](https://www.rfc-editor.org/info/rfc9325/)
- [RFC 5280 — X.509 PKI Certificate and CRL Profile](https://www.rfc-editor.org/info/rfc5280/)
- [RFC 9525 — Service Identity in TLS](https://www.rfc-editor.org/info/rfc9525/)
- [RFC 6066 — TLS Extensions (termasuk SNI)](https://www.rfc-editor.org/info/rfc6066/)
- [RFC 7301 — ALPN](https://www.rfc-editor.org/info/rfc7301/)
- [RFC 9001 — Using TLS to Secure QUIC](https://www.rfc-editor.org/info/rfc9001/)
- [RFC 8555 — ACME](https://www.rfc-editor.org/info/rfc8555/)
- [NGINX — Configuring HTTPS servers](https://nginx.org/en/docs/http/configuring_https_servers.html)
- [NGINX — HTTP SSL module](https://nginx.org/en/docs/http/ngx_http_ssl_module.html)
- [NGINX — HTTP proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [NGINX — Stream proxy module](https://nginx.org/en/docs/stream/ngx_stream_proxy_module.html)
- [NGINX — Stream SSL preread module](https://nginx.org/en/docs/stream/ngx_stream_ssl_preread_module.html)
- [OpenSSL — s_client](https://docs.openssl.org/3.0/man1/openssl-s_client/)
- [Node.js — TLS](https://nodejs.org/api/tls.html), [HTTPS](https://nodejs.org/api/https.html), [HTTP](https://nodejs.org/api/http.html)
- [Let's Encrypt — Challenge Types](https://letsencrypt.org/docs/challenge-types/)

---

Teach me how things work, not just how to make things work.

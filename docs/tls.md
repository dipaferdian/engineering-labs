# TLS — Transport Layer Security

> Engineering Labs | Networking, Web Server, Reverse Proxy & Security
>
> Fokus: memahami bagaimana TLS bekerja, mengapa setiap mekanisme dibutuhkan, dan bagaimana semuanya saling berhubungan dalam HTTPS, dari fundamental sampai production.

## Daftar isi

- [1. Overview dan learning objectives](#1-overview-dan-learning-objectives)
- [2. Peta konsep TLS](#2-peta-konsep-tls)
- [3. Kenapa TLS dibutuhkan?](#3-kenapa-tls-dibutuhkan)
- [4. Posisi TLS dalam network stack](#4-posisi-tls-dalam-network-stack)
- [5. TCP Handshake vs TLS Handshake](#5-tcp-handshake-vs-tls-handshake)
- [6. TLS Handshake](#6-tls-handshake)
- [7. PKI, certificate dan digital signature](#7-pki-certificate-dan-digital-signature)
- [8. Key Exchange, Key Derivation dan Cipher Suite](#8-key-exchange-key-derivation-dan-cipher-suite)
- [9. TLS Record dan Alert](#9-tls-record-dan-alert)
- [10. Session Resumption, Connection Reuse dan 0-RTT](#10-session-resumption-connection-reuse-dan-0-rtt)
- [11. TLS Termination, Offloading, Passthrough dan Re-encryption](#11-tls-termination-offloading-passthrough-dan-re-encryption)
- [12. Mutual TLS](#12-mutual-tls)
- [13. SNI, ALPN dan TLS Version](#13-sni-alpn-dan-tls-version)
- [14. End-to-end HTTPS lifecycle](#14-end-to-end-https-lifecycle)
- [15. Hands-on lab](#15-hands-on-lab)
- [16. Troubleshooting](#16-troubleshooting)
- [17. Local vs production](#17-local-vs-production)
- [18. Kesimpulan dan roadmap](#18-kesimpulan-dan-roadmap)
- [19. Referensi](#19-referensi)

## 1. Overview dan learning objectives

**TLS (Transport Layer Security)** adalah protokol yang menyediakan kerahasiaan, integritas, dan autentikasi untuk komunikasi jaringan. HTTPS merupakan HTTP yang dilindungi TLS (untuk HTTP/3, TLS terintegrasi dalam QUIC). TLS juga digunakan oleh banyak protokol lain, misalnya SMTP, IMAP, dan koneksi database.

Istilah TLS Handshake, TLS Termination, TLS Passthrough, mTLS, dan sebagainya bukan versi TLS yang berbeda. Istilah tersebut menjelaskan aspek yang berbeda dari protokol atau cara implementasinya.

Setelah mempelajari dokumen ini, diharapkan kita dapat:

- Menjelaskan alasan encryption saja tidak cukup tanpa authentication dan integrity.
- Membedakan TCP connection, TLS connection, dan HTTP request.
- Menjelaskan asal, fungsi, dan hubungan private key, CSR, certificate, dan CA.
- Mengikuti urutan full handshake TLS 1.3 serta memahami key establishment dan perlindungan record.
- Membedakan arsitektur termination, passthrough, re-encryption, dan offloading.
- Menjelaskan mTLS, SNI, ALPN, session resumption, connection reuse, dan forward secrecy.
- Membuktikan mekanisme TLS menggunakan Nginx, Node.js, OpenSSL, curl, ss, dan tcpdump.

**Scope:** contoh utama menggunakan HTTPS melalui TCP (HTTP/1.1 dan HTTP/2), full certificate-based handshake TLS 1.3 dengan ECDHE, Linux, Nginx, dan Node.js built-in modules. Mekanisme PSK, HelloRetryRequest, mTLS, QUIC, dan early data dibahas sebagai variasi, bukan langkah wajib pada setiap koneksi. Contoh output lab adalah ekspektasi, bukan hasil pengujian pada mesin pembaca. Saat dokumen dibuat, generation dan verification certificate, syntax konfigurasi Nginx Lab A, serta request HTTPS melalui reverse proxy ke Node.js HTTP telah diuji pada environment terisolasi dengan port alternatif; backend melaporkan `encrypted:false`. Source code HTTPS juga lolos `node --check`. Lab B–D, packet capture, dan session resumption belum diuji end-to-end dalam environment tersebut.

## 2. Peta konsep TLS

```mermaid
flowchart TD
    TLS[Transport Layer Security]
    TLS --> P[Protocol mechanisms]
    TLS --> S[Security mechanisms]
    TLS --> A[Infrastructure architecture]
    TLS --> O[Extensions and optimization]
    P --> P1[Handshake]
    P --> P2[Record]
    P --> P3[Alert and closure]
    S --> S1[PKI and Certificate]
    S --> S2[Digital Signature]
    S --> S3[Key Exchange and Derivation]
    S --> S4[One-way TLS and mTLS]
    S --> S5[Authenticated Encryption]
    A --> A1[Termination and Offloading]
    A --> A2[Passthrough]
    A --> A3[Re-encryption]
    O --> O1[SNI and ALPN]
    O --> O2[Session Resumption and 0-RTT]
    O --> O3[KeyUpdate]
```

| Kelompok | Pertanyaan yang dijawab |
| --- | --- |
| Protocol mechanisms | Bagaimana koneksi aman dibentuk, digunakan, dan ditutup? |
| Security mechanisms | Bagaimana identitas, kunci, kerahasiaan, dan integritas dijamin? |
| Architecture | Komponen mana yang menjadi TLS endpoint? |
| Extensions and optimization | Bagaimana parameter tambahan dinegosiasikan dan biaya koneksi dikurangi? |
| Certificate management (PKI/ACME) | Bagaimana identitas diterbitkan, dipercaya, diperbarui, dan dicabut? |

Pengelompokan ini adalah mental model untuk belajar, bukan klasifikasi resmi RFC. Contohnya, SNI merupakan extension handshake, sedangkan termination adalah keputusan arsitektur yang menentukan siapa yang menjalankan handshake. Connection reuse berkaitan dengan efisiensi koneksi HTTP, bukan pesan TLS.

## 3. Kenapa TLS dibutuhkan?

Bayangkan client mengirim request login melalui HTTP:

```http
POST /login HTTP/1.1
Host: app.example.com
Content-Type: application/json

{"username":"admin","password":"example-only"}
```

Tanpa TLS, perangkat atau pihak yang dapat mengamati traffic di jalur komunikasi berpotensi membaca data tersebut. Pihak yang dapat memodifikasi traffic juga bisa mengubah request/response atau menyamar sebagai server.

```mermaid
flowchart LR
    C[Client] -->|HTTP plaintext| N[Network] -->|HTTP plaintext| S[Server]
    N -.->|Data dapat terbaca| E[Observer]
```

Dengan TLS:

```mermaid
flowchart LR
    C[Client TLS endpoint] -->|TLS ciphertext| N[Network] -->|TLS ciphertext| S[Server TLS endpoint]
    N -.->|Ciphertext dan metadata| E[Observer]
```

| Security property | Fungsi | Risiko tanpa perlindungan |
| --- | --- | --- |
| Confidentiality | Kerahasiaan data | Data dapat dibaca pihak lain |
| Integrity | Mendeteksi perubahan data | Isi request/response dapat dimodifikasi |
| Authentication | Memastikan identitas peer sesuai yang diharapkan | Client dapat berkomunikasi dengan server palsu |

**Kenapa encryption saja tidak cukup?** Jika client membuat koneksi terenkripsi dengan server palsu, server palsu tetap dapat mendekripsi data sebagai endpoint. Karena itu client perlu memvalidasi identitas server, bukan hanya mengetahui bahwa channel menggunakan encryption.

TLS melindungi data **in transit** antar TLS endpoint, bukan otomatis data at rest, memori aplikasi, log, atau database. IP address, ukuran dan timing traffic, serta sebagian informasi handshake dapat tetap terlihat. TLS tidak menjamin bahwa aplikasi aman, server tidak diretas, atau user memiliki izin melakukan suatu operasi.

## 4. Posisi TLS dalam network stack

```mermaid
flowchart TD
    H[Application: HTTP request and response] --> T[Security: TLS records]
    T --> TCP[Transport: TCP byte stream]
    TCP --> IP[Network: IP packets]
    IP --> L[Data link: Ethernet or Wi-Fi]
```

| Komponen | Tanggung jawab |
| --- | --- |
| HTTP | Makna request, method, headers, body, status response |
| TLS | Autentikasi peer dan perlindungan byte yang dikirim |
| TCP | Reliable, ordered byte stream, retransmission, flow/congestion control |
| IP | Addressing dan routing paket |
| Ethernet/Wi-Fi | Pengiriman frame pada link lokal |

Pada penerima, pemrosesan berjalan dengan arah sebaliknya. TLS record bukan TCP segment; satu record dapat melintasi beberapa segment, dan satu segment dapat membawa sebagian atau beberapa record.

HTTPS melalui TCP biasanya menggunakan port 443. Port tersebut adalah konvensi, bukan sesuatu yang membuat data otomatis terenkripsi. TLS juga dapat berjalan pada port 8443, misalnya.

HTTP/3 menggunakan QUIC di atas UDP. QUIC memakai handshake TLS 1.3 untuk autentikasi dan key establishment, tetapi menggunakan packet protection QUIC, bukan TLS Record Protocol di atas TCP.

## 5. TCP Handshake vs TLS Handshake

| Aspek | TCP Handshake | TLS Handshake |
| --- | --- | --- |
| Tujuan | Membentuk koneksi TCP | Membentuk konteks komunikasi aman |
| Data | SYN, SYN-ACK, ACK | Hello, key share, authentication, Finished |
| Autentikasi server | Tidak | Ya pada HTTPS standar |
| Traffic encryption keys | Tidak | Ya |
| Urutan pada HTTPS/TCP | Pertama | Sesudah TCP terbentuk |

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server :443
    C->>S: SYN
    S-->>C: SYN-ACK
    C->>S: ACK
    Note over C,S: TCP connection established
    C->>S: ClientHello
    S-->>C: ServerHello + protected handshake messages
    C->>S: Client Finished
    Note over C,S: TLS connection ready
    C->>S: Protected HTTP request
    S-->>C: Protected HTTP response
```

TCP menyediakan jalur pengiriman byte. TLS menggunakan jalur itu untuk handshake dan komunikasi aman. Tidak ada keharusan melakukan handshake baru untuk setiap HTTP request jika koneksi yang ada masih bisa digunakan.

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

## 11. TLS Termination, Offloading, Passthrough dan Re-encryption

Bagian ini bukan langkah protokol. Ini menjawab pertanyaan arsitektur: **siapa yang menjadi TLS endpoint dan di mana plaintext tersedia?**

### 11.1 TLS Termination

Termination berarti mengakhiri cakupan satu koneksi TLS di sebuah endpoint. Pada reverse proxy, Nginx menerima koneksi HTTPS, menjalankan handshake, memverifikasi dan mendekripsi record, membaca HTTP, kemudian meneruskan request ke backend.

```mermaid
flowchart LR
    C[Browser] <-->|HTTPS / TCP 443| N[Nginx TLS endpoint]
    N <-->|HTTP / TCP 3000| B[Node.js backend]
    K[server.crt + server.key] --> N
```

```nginx
server {
    listen 443 ssl;
    server_name tls-lab.local;
    ssl_certificate /etc/nginx/tls/tls-lab/server.crt;
    ssl_certificate_key /etc/nginx/tls/tls-lab/server.key;
    ssl_protocols TLSv1.2 TLSv1.3;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Nginx menjadi TLS server; Node.js menjadi HTTP server tanpa certificate untuk hop internal ini. Nginx dapat melakukan path-based routing, HTTP header modification, caching, WAF integration, dan authentication policy sesuai konfigurasi.

**Kenapa dibutuhkan?** Memusatkan certificate management dan kebijakan TLS serta mengurangi tanggung jawab backend. **Trade-off:** jalur HTTP upstream tidak dilindungi TLS, sehingga pilihan ini harus sesuai threat model. Loopback bukan jaminan perlindungan dari proses lokal yang sudah berbahaya.

Termination tidak berarti koneksi client langsung ditutup. Nginx dapat mempertahankan koneksi tersebut untuk request berikutnya.

### 11.2 TLS Offloading

Offloading berarti memindahkan pekerjaan dari satu komponen ke komponen lain. Sebelumnya backend menangani TLS sendiri; setelah offloading, reverse proxy, load balancer, atau accelerator mengambil alih pekerjaan tersebut.

```text
Before: Browser === HTTPS === Backend (TLS processing)
After : Browser === HTTPS === Nginx (TLS processing) --- HTTP --- Backend
```

| Istilah | Fokus |
| --- | --- |
| Termination | Di mana TLS berakhir? |
| Offloading | Siapa yang menangani pekerjaan TLS yang sebelumnya dibebankan ke komponen lain? |

Dalam topologi di atas Nginx melakukan keduanya. Dalam praktik, kedua istilah sering digunakan bergantian; offloading tidak harus berarti perangkat hardware khusus.

### 11.3 TLS Passthrough

Passthrough berarti meneruskan byte TLS tanpa menjadi TLS endpoint untuk koneksi tersebut.

```mermaid
flowchart LR
    C[Browser] <-->|TLS bytes / TCP 443| N[Nginx TCP proxy]
    N <-->|Same TLS byte stream / TCP 3443| B[Node.js HTTPS backend]
    K[Certificate + key] --> B
```

```nginx
# Main context, di luar http {}. Memerlukan stream module.
stream {
    server {
        listen 443;
        proxy_pass 127.0.0.1:3443;
    }
}
```

Satu koneksi TLS tetap membentang antara client dan backend. Namun TCP proxy Nginx biasanya membuat dua koneksi TCP: client–proxy dan proxy–backend. Jadi satu koneksi TLS tidak berarti hanya satu TCP connection.

Nginx tidak memperoleh plaintext HTTP, sehingga tidak dapat melakukan routing berdasarkan path atau cookie. `ssl_preread` dapat membaca metadata ClientHello seperti SNI/ALPN yang tersedia tanpa mendekripsi application data. ECH dapat menyembunyikan hostname bagian dalam; jangan mengasumsikan nama asli selalu dapat dibaca.

**Kenapa dibutuhkan?** Jika hanya backend yang boleh mendekripsi request atau memvalidasi certificate client asli pada mTLS. **Trade-off:** fitur Layer 7 di proxy terbatas, backend harus menjalankan TLS dan mengelola certificate.

### 11.4 TLS Re-encryption (TLS bridging)

Re-encryption berarti proxy mengakhiri TLS client-facing, membaca HTTP, kemudian melindungi komunikasi ke backend melalui koneksi TLS lain.

```mermaid
flowchart LR
    C[Browser] <-->|TLS A / TCP 443| N[Nginx decrypt - inspect - encrypt]
    N <-->|TLS B / TCP 3443| B[Node.js HTTPS backend]
    F[Frontend certificate + key] --> N
    G[Backend certificate + key] --> B
    T[Backend CA trust] --> N
```

```nginx
location / {
    proxy_pass https://127.0.0.1:3443;
    proxy_ssl_verify on;
    proxy_ssl_trusted_certificate /etc/nginx/tls/tls-lab/rootCA.crt;
    proxy_ssl_server_name on;
    proxy_ssl_name backend.internal;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Nginx adalah TLS server pada koneksi A, dan TLS client pada koneksi B. Kedua koneksi memiliki handshake dan traffic keys masing-masing. Certificate backend perlu cocok dengan `backend.internal`, walaupun koneksi TCP diarahkan ke `127.0.0.1`.

`proxy_ssl_verify` default-nya `off`, dan `proxy_ssl_server_name` juga default `off`; aktifkan keduanya jika diperlukan seperti contoh. Mengenkripsi hop internal tanpa memvalidasi identitas upstream tidak memberikan jaminan autentikasi server yang diharapkan.

**Kenapa dibutuhkan?** Menjaga confidentiality/integrity pada kedua hop dan mempertahankan kemampuan HTTP proxy. **Trade-off:** tambahan pengelolaan certificate, verifikasi upstream, dan pekerjaan TLS. Plaintext tetap tersedia di proxy. Ini bukan satu koneksi TLS end-to-end antara client dan backend.

### 11.5 Perbandingan arsitektur

| Aspek | Termination + HTTP upstream | Passthrough | Re-encryption |
| --- | --- | --- | --- |
| Client-facing TLS endpoint | Nginx | Backend | Nginx |
| Backend hop | HTTP | TLS bytes yang sama | HTTPS dengan TLS baru |
| TLS connections untuk satu jalur baru | Satu | Satu | Dua (dapat di-reuse) |
| Proxy membaca HTTP? | Ya | Tidak | Ya |
| Backend certificate/key | Tidak | Ya | Ya |
| Proxy certificate/key | Ya | Tidak untuk forwarding TLS ini | Ya |
| Upstream CA trust pada Nginx | Tidak | Tidak untuk forwarding TLS ini | Ya |
| Plaintext tersedia di proxy | Ya | Tidak | Ya |
| HTTP path routing | Ya | Tidak | Ya |

```text
Legend: === TLS protected ===     --- HTTP plaintext ---

Termination : Client === TLS A === Nginx --- HTTP --- Backend
Passthrough : Client === TLS A === Nginx === TLS A === Backend
Re-encrypt  : Client === TLS A === Nginx === TLS B === Backend
```

## 12. Mutual TLS

Mutual berarti timbal balik. Pada HTTPS biasa, client memvalidasi identitas server menggunakan certificate; pada mTLS (Mutual TLS), server juga memvalidasi identitas client dengan certificate dan bukti kepemilikan key.

```mermaid
sequenceDiagram
    participant C as Client (client key + cert)
    participant S as Server (server key + cert)
    C->>S: ClientHello
    S-->>C: ServerHello
    S-->>C: EncryptedExtensions + CertificateRequest
    S-->>C: Server Certificate + CertificateVerify + Finished
    Note over C: Validate server certificate and proof
    C->>S: Client Certificate + CertificateVerify + Finished
    Note over S: Validate client certificate and proof
    C->>S: Protected request
```

Untuk mTLS berbasis certificate di full handshake TLS 1.3, `CertificateRequest` menginstruksikan client untuk menyajikan certificate sesuai kebijakan. Kedua pihak memerlukan key dan certificate identitasnya serta trust anchor untuk memvalidasi peer. CA server dan CA client dapat berbeda.

```nginx
ssl_client_certificate /etc/nginx/tls/tls-lab/rootCA.crt;
ssl_verify_client on;
```

`ssl_client_certificate` menunjuk CA yang dipercaya untuk certificate client; bukan client leaf certificate. `ssl_verify_client on` meminta certificate dan memerlukan verifikasi yang berhasil untuk request HTTPS yang diterima. Nginx default-nya `off`. Penolakan dapat terlihat sebagai TLS alert atau HTTP error dari Nginx, tergantung perilaku implementasi.

| Aspek | One-way TLS (HTTPS biasa) | mTLS |
| --- | --- | --- |
| Client memverifikasi server | Ya | Ya |
| Server memverifikasi certificate client | Tidak | Ya |
| Encryption dua arah | Ya | Ya |
| Client private key/certificate | Tidak diperlukan | Diperlukan pada full certificate handshake |
| Contoh | Public website | Service-to-service, private APIs |

One-way TLS berarti arah autentikasi certificate, bukan arah encryption. Kedua arah traffic tetap terenkripsi.

Authentication berbeda dari authorization. Certificate client yang valid membuktikan identitas sesuai trust policy, tetapi aplikasi tetap harus menentukan operasi yang boleh dijalankan identitas tersebut. Jika proxy melakukan mTLS termination, backend tidak otomatis mendapatkan proof asli client; ia memerlukan mekanisme identity propagation yang terpercaya atau koneksi mTLS terpisah. Jangan percaya client-supplied identity headers begitu saja.

## 13. SNI, ALPN dan TLS Version

### 13.1 SNI — Server Name Indication

Beberapa hostname dapat berbagi IP address dan port 443. TLS handshake terjadi sebelum HTTP request, sehingga proxy belum dapat membaca HTTP `Host` ketika memilih certificate.

```mermaid
flowchart TD
    C[ClientHello: SNI api.example.com] --> N[Nginx IP:443]
    N --> A[app.example.com certificate]
    N --> B[api.example.com certificate]
    N --> D[admin.example.com certificate]
    style B fill:#d1fae5,stroke:#047857,color:#111
```

SNI adalah extension ClientHello yang membawa hostname tujuan, memungkinkan TLS virtual hosting dan certificate selection. Certificate selection bukan verification: client masih harus memvalidasi identitas certificate berdasarkan hostname yang memang ingin diakses.

| Aspek | SNI | HTTP Host / :authority |
| --- | --- | --- |
| Layer | TLS | HTTP |
| Dikirim | ClientHello | HTTP request |
| Fungsi | TLS virtual host dan certificate selection | HTTP routing |
| Visibilitas | Biasanya dapat diamati tanpa ECH | Terenkripsi di dalam TLS |

### 13.2 ALPN — Application-Layer Protocol Negotiation

ALPN memungkinkan client dan server menyepakati application protocol selama handshake TLS, misalnya `h2` untuk HTTP/2 atau `http/1.1`.

```text
ClientHello: ALPN offers h2, http/1.1
Server EncryptedExtensions: selected h2
Application data: HTTP/2 frames
```

SNI memilih nama tujuan TLS; ALPN memilih protokol aplikasi. Keduanya extension TLS dan tidak menggantikan certificate validation. Jika tidak ada ALPN yang cocok, koneksi dapat gagal atau menggunakan fallback yang sesuai konteks protokol/implementasi. Contoh lab Nginx tidak mengaktifkan HTTP/2; jangan mengharapkan `h2` tanpa konfigurasi dan dukungan yang sesuai.

### 13.3 TLS Version

| Versi | Catatan |
| --- | --- |
| SSL 2.0/3.0 | Usang, jangan digunakan |
| TLS 1.0/1.1 | Deprecated |
| TLS 1.2 | Masih relevan jika dikonfigurasi aman |
| TLS 1.3 | Pilihan modern yang diutamakan |

```nginx
ssl_protocols TLSv1.2 TLSv1.3;
```

Directive Nginx memakai prefix `ssl_` secara historis; konfigurasi tersebut tidak mengaktifkan SSL lama. Dukungan versi bergantung build Nginx dan library TLS. Konfigurasi eksplisit di lab menghindari ketergantungan pada default versi paket yang digunakan.

## 14. End-to-end HTTPS lifecycle

Asumsi: koneksi baru dengan certificate-based TLS 1.3, HTTPS ke Nginx dan HTTP ke Node.js. DNS/cache dan connection reuse dapat membuat beberapa tahapan tidak perlu dijalankan ulang.

```mermaid
sequenceDiagram
    participant C as Browser / curl
    participant D as DNS or local resolver
    participant N as Nginx :443
    participant B as Node.js :3000
    C->>D: Resolve tls-lab.local
    D-->>C: IP address (example 127.0.0.1)
    C->>N: TCP SYN
    N-->>C: SYN-ACK
    C->>N: ACK
    C->>N: ClientHello with SNI, ALPN, key_share
    N-->>C: ServerHello + protected server handshake
    Note over C,N: Derive keys and validate identity / handshake
    C->>N: Client Finished
    C->>N: Encrypted HTTP request (TLS record)
    Note over N: Authenticate record, decrypt, parse and route HTTP
    N->>B: HTTP request over upstream TCP connection
    Note over B: Business logic
    B-->>N: HTTP response plaintext
    N-->>C: Encrypted HTTP response (TLS record)
    Note over C: Verify and decrypt response
    opt More requests on existing connection
        C->>N: Protected request
        N->>B: HTTP request (may reuse upstream)
        B-->>N: HTTP response
        N-->>C: Protected response
    end
    opt Normal TLS shutdown
        C->>N: close_notify
        N-->>C: close_notify (its sending direction)
        Note over C,N: TCP closure as appropriate
    end
```

| Tahap | Mekanisme dan lokasi |
| --- | --- |
| 1. Name resolution | Client mendapatkan address dari resolver/cache/hosts file |
| 2. TCP connection | Client membuka TCP connection ke Nginx |
| 3. TLS negotiation | Client dan Nginx menyepakati parameter (SNI/ALPN/version/cipher/group) |
| 4. Key establishment | Kedua pihak membentuk keying material |
| 5. Authentication | Client memvalidasi certificate chain, hostname, signature dan handshake |
| 6. Finished | Konfirmasi integritas handshake |
| 7. Request protection | Client menghasilkan TLS records menggunakan application keys |
| 8. TLS endpoint | Nginx memverifikasi dan mendekripsi request |
| 9. Reverse proxy | Nginx membuka/menggunakan upstream connection dan meneruskan HTTP |
| 10. Backend processing | Node.js menjalankan business logic |
| 11. Response | Nginx melindungi response dengan TLS; client memverifikasi dan membaca |
| 12. Reuse / closure | Koneksi dapat dipakai kembali, ditutup, atau kemudian di-resume pada koneksi baru |

**Penting:** termination adalah pilihan endpoint, bukan pesan handshake atau langkah tambahan di wire. PKI issuance berlangsung sebelum koneksi. Verification terjadi saat handshake. Record protection berlangsung selama koneksi. SNI/ALPN adalah extension, sedangkan mTLS/resumption adalah variasi; tidak semuanya wajib dilakukan pada setiap request.

## 15. Hands-on lab

### 15.1 Tujuan dan prerequisites

Lab ini membuktikan bahwa lokasi TLS endpoint menentukan di mana certificate digunakan dan di mana HTTP plaintext tersedia. Gunakan Linux, Nginx dengan HTTP SSL support, Node.js, OpenSSL (contoh command OpenSSL 3.x), curl, ss, dan tcpdump. Untuk passthrough diperlukan Nginx stream module; untuk inspeksi SNI diperlukan stream ssl_preread module.

```bash
node --version
openssl version
nginx -V 2>&1
curl --version
sudo ss -ltnp | grep -E ':(8443|3000|3443)\b' || true
```

Jika port sudah dipakai, pilih port lain dan sesuaikan seluruh command/config; jangan menghentikan service yang tidak berkaitan dengan lab.

**Keputusan lab:** contoh arsitektur sebelumnya menggunakan port 443 dan konfigurasi sistem `/etc/nginx`. Praktik di bawah memakai port 8443 pada loopback dengan instance Nginx terpisah, supaya tidak mengganggu service Nginx yang sudah berjalan. Certificate yang sebelumnya dibuat di `/home/dipaferdian/works/personal/engineering-labs/web-server/certs` tetap dapat digunakan jika key, SAN, CA dan masa berlaku sesuai. Kita menggunakan certificate baru di direktori terisolasi agar tidak menimpa file lama. Tidak perlu memasang private root CA secara global; curl dan OpenSSL menerima trust anchor per command.

```bash
# Pilih folder baru; jangan timpa folder lab yang sudah ada.
cd ~/works/personal/engineering-labs/web-server
mkdir tls-mechanisms-lab
cd tls-mechanisms-lab
mkdir -p certs logs
export LAB_DIR="$PWD"
```

Jalankan command selanjutnya dari direktori tersebut. Pada terminal baru, masuk kembali ke folder dan set `LAB_DIR="$PWD"` bila diperlukan.

```text
tls-mechanisms-lab/
├── certs/
│   ├── rootCA.key
│   ├── rootCA.crt
│   ├── rootCA.srl
│   ├── server.key
│   ├── server.csr
│   ├── server.ext
│   ├── server.crt
│   ├── backend.key / backend.csr / backend.ext / backend.crt
│   └── client.key / client.csr / client.ext / client.crt (mTLS)
├── backend-http.js
├── backend-https.js
├── nginx.conf
└── logs/
```

### 15.2 Generate private CA dan certificate server

Lewati pembuatan file yang sudah tersedia dan valid hanya jika kamu memahami chain dan identitasnya. Command berikut diasumsikan berjalan pada direktori baru. Private keys di lab tidak diberi passphrase agar service mudah dijalankan; perlindungan file tetap wajib dan pendekatan ini bukan desain penyimpanan private root CA untuk production.

```bash
umask 077

# 1. Root CA private key
openssl genpkey -algorithm RSA \
  -pkeyopt rsa_keygen_bits:3072 -out certs/rootCA.key

# 2. Self-signed Root CA certificate
openssl req -x509 -new -key certs/rootCA.key -sha256 -days 3650 \
  -subj '/CN=Engineering Labs Root CA' \
  -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
  -addext 'keyUsage=critical,keyCertSign,cRLSign' \
  -out certs/rootCA.crt

# 3. Server private key
openssl genpkey -algorithm RSA \
  -pkeyopt rsa_keygen_bits:2048 -out certs/server.key

# 4. CSR, signed with server private key
openssl req -new -key certs/server.key \
  -subj '/CN=tls-lab.local' \
  -addext 'subjectAltName=DNS:tls-lab.local' \
  -out certs/server.csr

# 5. Extensions dipilih oleh CA, bukan dipercaya begitu saja dari CSR
cat > certs/server.ext <<'EXT'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=DNS:tls-lab.local
EXT

# 6. Issue leaf certificate using the CA private key
openssl x509 -req -in certs/server.csr \
  -CA certs/rootCA.crt -CAkey certs/rootCA.key -CAcreateserial \
  -days 90 -sha256 -extfile certs/server.ext \
  -out certs/server.crt

# Public certificate dapat dibaca; private key tetap terbatas
chmod 644 certs/rootCA.crt certs/server.crt
chmod 600 certs/rootCA.key certs/server.key
```

| Command / argument | Fungsi |
| --- | --- |
| `genpkey` | Menghasilkan private key; public key dapat diturunkan darinya |
| `req -x509 -new` | Membentuk root certificate self-signed menggunakan key CA |
| `req -new` | Membuat CSR yang ditandatangani key pemohon |
| `-subj` | Mengatur subject; CN di sini bukan pengganti SAN |
| `-addext`, `-extfile` | Menentukan extension yang diminta atau yang dipilih ketika certificate diterbitkan |
| `CA:TRUE` / `CA:FALSE` | Menandai peran CA vs leaf; pathlen:0 membatasi subordinate CA dalam lab |
| `extendedKeyUsage=serverAuth` | Menunjukkan penggunaan certificate sebagai identitas server |
| `x509 -req -CA -CAkey` | Membentuk certificate dari CSR dan menandatangani dengan key CA |
| `-CAcreateserial` | Membuat/mengelola serial file CA pada issuance contoh ini |
| `-days` | Masa berlaku certificate dalam hari |
| `umask 077`, `chmod 600` | Membatasi permission file rahasia untuk pemilik |

`rootCA.srl` menyimpan serial issuance OpenSSL sederhana; ini bukan database CA production. `server.ext` adalah input kebijakan extension CA dalam lab, bukan file yang dibaca TLS runtime. CA private key tidak perlu disalin ke Nginx atau Node.js. Dalam lab, CA dan server sengaja berada di host yang sama; production harus memisahkan tanggung jawab dan melindungi CA key.

Verifikasi certificate dan CSR:

```bash
openssl req -in certs/server.csr -noout -verify -text
openssl x509 -in certs/server.crt -noout -subject -issuer -dates -text
openssl verify -CAfile certs/rootCA.crt \
  -purpose sslserver -verify_hostname tls-lab.local certs/server.crt
```

Expected: `certs/server.crt: OK` untuk command terakhir, dengan SAN `DNS:tls-lab.local`. Bandingkan public key dari private key dan certificate:

```bash
openssl pkey -in certs/server.key -pubout -outform DER | openssl dgst -sha256
openssl x509 -in certs/server.crt -pubkey -noout | \
  openssl pkey -pubin -outform DER | openssl dgst -sha256
```

Kedua digest harus sama. Ini membuktikan public key yang berpasangan, bukan membuktikan chain trust. Verifikasi chain dilakukan dengan `openssl verify`.

### 15.3 Lab A — TLS Termination

```text
curl (client) -> HTTPS 127.0.0.1:8443 -> Nginx
Nginx         -> HTTP  127.0.0.1:3000 -> Node.js
```

Buat `backend-http.js`:

```javascript
const http = require('node:http');

const server = http.createServer((req, res) => {
  const data = {
    backend: 'http',
    encrypted: Boolean(req.socket.encrypted),
    remoteAddress: req.socket.remoteAddress,
    forwardedProto: req.headers['x-forwarded-proto'] ?? null,
    path: req.url
  };
  console.log(data);
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify(data) + '\n');
});

server.listen(3000, '127.0.0.1', () => {
  console.log('HTTP backend listening at 127.0.0.1:3000');
});
```

Jalankan pada terminal A:

```bash
node backend-http.js
```

`http.createServer()` membuat HTTP server, bukan HTTPS server. `listen(3000, '127.0.0.1')` mengikat listening socket ke loopback. `req.socket.encrypted` membantu membedakan socket TLS dari socket HTTP biasa pada backend. `X-Forwarded-Proto` adalah metadata yang diteruskan proxy, bukan bukti encryption hop backend.

Buat `nginx.conf` pada direktori lab (bukan `/etc/nginx/nginx.conf`):

```nginx
worker_processes 1;
pid logs/nginx.pid;
error_log logs/error.log info;

events {
    worker_connections 128;
}

http {
    access_log logs/access.log;
    server {
        listen 127.0.0.1:8443 ssl;
        server_name tls-lab.local;
        ssl_certificate certs/server.crt;
        ssl_certificate_key certs/server.key;
        ssl_protocols TLSv1.2 TLSv1.3;

        location / {
            proxy_pass http://127.0.0.1:3000;
            proxy_set_header Host $host;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
}
```

| Directive | Fungsi dan dampak |
| --- | --- |
| `listen 127.0.0.1:8443 ssl` | Menerima TLS di loopback port 8443; tanpa `ssl`, listener ini tidak dikonfigurasi sebagai HTTPS |
| `server_name` | Mengidentifikasi virtual server, membantu pemilihan berdasarkan SNI/HTTP hostname |
| `ssl_certificate` | Certificate publik/chain yang akan disajikan Nginx |
| `ssl_certificate_key` | Key untuk membuktikan identitas; salah/tidak cocok dapat membuat config gagal dimuat |
| `ssl_protocols` | Menetapkan versi TLS yang diizinkan; tidak menentukan HTTP/2 |
| `proxy_pass http://...` | Memilih upstream dan HTTP plaintext untuk hop tersebut |
| `proxy_set_header Host $host` | Meneruskan hostname HTTP yang dinormalisasi; tanpa override, default Host dari proxy module memakai `$proxy_host` |
| `proxy_set_header X-Forwarded-Proto $scheme` | Memberi backend metadata scheme yang diterima proxy; bukan header autentikasi |
| `pid` dan `error_log` | Memisahkan state/log instance lab dari instance sistem |

Jalankan dari terminal B pada direktori lab:

```bash
nginx -p "$LAB_DIR/" -c nginx.conf -t
nginx -p "$LAB_DIR/" -c nginx.conf
ss -ltnp | grep -E ':(8443|3000)\b'
```

`-p` mengatur prefix instance untuk path relatif; `-c` memilih file config; `-t` memeriksa syntax dan file yang dirujuk. Pastikan `LAB_DIR` benar. Port 8443 memungkinkan menjalankan instance lab sebagai user biasa. `nginx -t` tidak menjamin upstream dapat dijangkau atau semua runtime condition berhasil.

Request HTTPS:

```bash
curl -v --noproxy '*' --cacert certs/rootCA.crt \
  --resolve tls-lab.local:8443:127.0.0.1 \
  https://tls-lab.local:8443/hello
```

- `--resolve` memasukkan mapping hostname/port ke IP untuk curl, tanpa mengubah `/etc/hosts`. Hostname URL tetap digunakan untuk SNI dan certificate verification.
- `--cacert` memberikan CA yang dipercaya khusus untuk request ini; tidak memodifikasi OS trust store.
- `--noproxy '*'` menghindari proxy dari environment untuk eksperimen lokal.
- `-v` memperlihatkan informasi koneksi, TLS, dan HTTP.

Expected response (ilustrasi):

```json
{"backend":"http","encrypted":false,"remoteAddress":"127.0.0.1","forwardedProto":"https","path":"/hello"}
```

`encrypted:false` berarti socket yang diterima Node.js bukan TLS, meskipun browser/curl menggunakan HTTPS terhadap Nginx. Inilah bukti pemisahan hop. `forwardedProto:https` hanya memberi tahu scheme frontend.

### 15.4 Observasi Handshake, Certificate, SNI dan ALPN

```bash
openssl s_client -connect 127.0.0.1:8443 \
  -servername tls-lab.local \
  -CAfile certs/rootCA.crt -verify_hostname tls-lab.local \
  -verify_return_error -tls1_3 -alpn http/1.1 -msg -state
```

| Flag | Fungsi |
| --- | --- |
| `-connect` | Alamat dan port TCP tujuan |
| `-servername` | SNI yang dikirim dalam handshake |
| `-CAfile` | Trust anchor untuk certificate verification |
| `-verify_hostname` | Memeriksa identitas server yang diharapkan; berbeda dengan hanya mengirim SNI |
| `-verify_return_error` | Membuat verifikasi yang gagal menghentikan koneksi test |
| `-tls1_3` | Memaksa TLS 1.3 untuk eksperimen |
| `-alpn` | Menawarkan application protocol |
| `-msg -state` | Menampilkan pesan dan state handshake dari sudut pandang endpoint |

Cari `ClientHello`, `ServerHello`, `Certificate`, `CertificateVerify`, `Finished`, dan verification success. Nama/format output dapat berbeda antar versi OpenSSL. `s_client -msg` dapat menampilkan handshake message setelah endpoint mendekripsinya; ini tidak membuktikan bahwa pesan tersebut terlihat sebagai plaintext pada jaringan.

Setelah handshake, tekan Ctrl+C untuk keluar dari sesi interaktif. Untuk melihat chain yang disajikan server gunakan `-showcerts` sebagai tambahan.

### 15.5 Observasi TLS Record dengan tcpdump

Buka dua terminal observasi:

```bash
# Terminal C: traffic client -> Nginx
sudo tcpdump -i lo -nn -s 0 -X 'tcp port 8443'
```

```bash
# Terminal D: traffic Nginx -> backend
sudo tcpdump -i lo -nn -s 0 -A 'tcp port 3000'
```

Ulangi request curl ke `/hello`. Hasil yang diharapkan:

| Interface/port | Observasi | Makna |
| --- | --- | --- |
| `lo:8443` | TCP dan TLS records, application data tidak terbaca sebagai HTTP | TLS melindungi hop client–Nginx |
| `lo:3000` | HTTP request/response, method, path dan headers dapat muncul dalam ASCII | TLS sudah diakhiri Nginx, hop upstream plaintext |

`-i lo` memilih loopback; `-nn` mencegah resolusi nama alamat/port; `-s 0` menangkap paket tanpa batas snaplen pendek; `-X` menampilkan hex dan ASCII; `-A` menampilkan ASCII. TCP segmentation dapat memecah request menjadi beberapa paket. Jangan menggunakan credential nyata pada lab; packet capture dan log dapat menyimpan data sensitif. Hentikan tcpdump dengan Ctrl+C setelah eksperimen.

### 15.6 Observasi Connection Reuse dan Session Resumption

Connection reuse: jalankan dua URL dalam satu proses curl agar pool koneksi dapat digunakan.

```bash
curl -v --http1.1 --noproxy '*' --cacert certs/rootCA.crt \
  --resolve tls-lab.local:8443:127.0.0.1 \
  https://tls-lab.local:8443/first \
  https://tls-lab.local:8443/second
```

Jika Nginx mempertahankan koneksi, curl dapat menampilkan pesan reuse dan tidak melakukan handshake baru untuk URL kedua. Bandingkan dengan dua proses curl yang terpisah. Capture TCP SYN untuk membuktikan apakah koneksi baru dibentuk.

Session resumption: simpan TLS 1.3 session ticket menggunakan OpenSSL. Ini memerlukan server yang mengirim ticket dan memberi waktu client menerimanya. Jalankan:

```bash
openssl s_client -connect 127.0.0.1:8443 \
  -servername tls-lab.local -CAfile certs/rootCA.crt \
  -verify_hostname tls-lab.local -verify_return_error \
  -tls1_3 -sess_out certs/session.pem
```

Tunggu hingga muncul indikasi post-handshake session ticket (jika server mengirimkannya). Kemudian keluar, periksa file, dan buka koneksi baru:

```bash
ls -l certs/session.pem
openssl s_client -connect 127.0.0.1:8443 \
  -servername tls-lab.local -CAfile certs/rootCA.crt \
  -verify_hostname tls-lab.local -verify_return_error \
  -tls1_3 -sess_in certs/session.pem
```

Cari indikasi `Reused, TLSv1.3` atau sejenisnya. Jika tidak ada ticket/file, atau koneksi ditandai `New`, resumption tidak terjadi; periksa konfigurasi session tickets, masa berlaku dan log. Session file dapat berisi sensitive resumption material; jangan commit atau membagikannya. Jika ingin menghapusnya setelah eksperimen: `rm -f certs/session.pem`.

### 15.7 Lab B — TLS Passthrough

Buat `backend-https.js` yang dapat dipakai pada dua arsitektur berikutnya:

```javascript
const https = require('node:https');
const fs = require('node:fs');
const path = require('node:path');

const certName = process.env.CERT_NAME || 'server';
const certPath = name => path.join(__dirname, 'certs', name);

const server = https.createServer({
  key: fs.readFileSync(certPath(`${certName}.key`)),
  cert: fs.readFileSync(certPath(`${certName}.crt`)),
  minVersion: 'TLSv1.2'
}, (req, res) => {
  const data = {
    backend: 'https',
    encrypted: Boolean(req.socket.encrypted),
    protocol: req.socket.getProtocol(),
    remoteAddress: req.socket.remoteAddress,
    path: req.url
  };
  console.log(data);
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify(data) + '\n');
});

server.listen(3443, '127.0.0.1', () => {
  console.log('HTTPS backend listening at 127.0.0.1:3443');
});
```

`https.createServer()` menggunakan TLS stack Node.js. Private key dan certificate sekarang dimuat oleh Node.js. `getProtocol()` membaca versi TLS socket yang diterima. Jalankan di terminal lain:

```bash
CERT_NAME=server node backend-https.js
```

Simpan konfigurasi termination dan hentikan hanya instance lab:

```bash
cp nginx.conf nginx-termination.conf
nginx -p "$LAB_DIR/" -c nginx.conf -s quit
```

Tunggu listener lab sebelumnya berhenti (`ss -ltnp`). Ganti `nginx.conf` dengan:

```nginx
worker_processes 1;
pid logs/nginx.pid;
error_log logs/error.log info;

events { worker_connections 128; }

stream {
    server {
        listen 127.0.0.1:8443;
        proxy_pass 127.0.0.1:3443;
    }
}
```

**Module prerequisite:** `stream` mungkin dibangun statis atau dikemas sebagai dynamic module. Jika `nginx -t` melaporkan `unknown directive "stream"`, periksa `nginx -V` dan module distribution. Pada distro Debian/Ubuntu, paket module stream dan file load module dari paket mungkin perlu dipasang/dirujuk menggunakan `load_module` dengan path absolut yang benar di main context. Jangan menebak path atau memasukkan `stream {}` di dalam `http {}`. Jangan mengubah service sistem untuk menyelesaikan eksperimen ini tanpa memahami dampaknya.

```bash
nginx -p "$LAB_DIR/" -c nginx.conf -t
nginx -p "$LAB_DIR/" -c nginx.conf
curl -v --noproxy '*' --cacert certs/rootCA.crt \
  --resolve tls-lab.local:8443:127.0.0.1 \
  https://tls-lab.local:8443/passthrough
```

Expected: `backend: https`, `encrypted: true`. Capture port 8443 dan 3443; kedua hop membawa TLS bytes. Nginx tidak mengatur `ssl_certificate` di config passthrough tersebut. Bandingkan handshake `s_client` melalui port 8443 dan langsung ke port 3443; leaf certificate berasal dari Node.js. Dua socket TCP dapat diamati dengan `ss -tnp` saat koneksi masih aktif.

Opsional: jika module `ssl_preread` tersedia, tambahkan `ssl_preread on;` di stream server untuk memungkinkan pembacaan metadata ClientHello. Ini bukan decryption application data.

### 15.8 Lab C — TLS Re-encryption

Buat identitas backend yang berbeda untuk memperjelas bahwa TLS frontend dan upstream merupakan dua koneksi berbeda:

```bash
umask 077
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 \
  -out certs/backend.key
openssl req -new -key certs/backend.key \
  -subj '/CN=backend.internal' \
  -addext 'subjectAltName=DNS:backend.internal' -out certs/backend.csr
sed 's/tls-lab\.local/backend.internal/g' certs/server.ext > certs/backend.ext
openssl x509 -req -in certs/backend.csr \
  -CA certs/rootCA.crt -CAkey certs/rootCA.key -CAcreateserial \
  -days 90 -sha256 -extfile certs/backend.ext -out certs/backend.crt
```

Hentikan Node.js HTTPS dari terminal tempat proses berjalan (Ctrl+C), lalu jalankan:

```bash
CERT_NAME=backend node backend-https.js
```

Hentikan instance Nginx lab, tunggu listener selesai, lalu kembalikan konfigurasi HTTP:

```bash
nginx -p "$LAB_DIR/" -c nginx.conf -s quit
cp nginx-termination.conf nginx.conf
```

Di dalam `location /`, ganti dengan blok berikut (ganti blok lama, jangan membuat duplikat):

```nginx
location / {
    proxy_pass https://127.0.0.1:3443;
    proxy_ssl_verify on;
    proxy_ssl_trusted_certificate certs/rootCA.crt;
    proxy_ssl_server_name on;
    proxy_ssl_name backend.internal;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

| Directive upstream | Fungsi |
| --- | --- |
| `proxy_pass https://...` | Memulai TLS ke upstream |
| `proxy_ssl_verify on` | Memvalidasi certificate upstream, default off |
| `proxy_ssl_trusted_certificate` | CA trust Nginx ketika berperan sebagai TLS client |
| `proxy_ssl_server_name on` | Mengirim SNI ke upstream, default off |
| `proxy_ssl_name backend.internal` | Nama yang digunakan untuk certificate verification dan SNI jika diaktifkan; tanpa override umumnya menggunakan host dari proxy_pass |

```bash
nginx -p "$LAB_DIR/" -c nginx.conf -t
nginx -p "$LAB_DIR/" -c nginx.conf
curl -v --noproxy '*' --cacert certs/rootCA.crt \
  --resolve tls-lab.local:8443:127.0.0.1 \
  https://tls-lab.local:8443/reencrypt
```

Expected: Node.js melaporkan `encrypted:true`, tetapi client menerima certificate `tls-lab.local`, bukan `backend.internal`. Verifikasi upstream secara langsung:

```bash
openssl s_client -connect 127.0.0.1:3443 \
  -servername backend.internal -verify_hostname backend.internal \
  -CAfile certs/rootCA.crt -verify_return_error </dev/null
```

Capture kedua port. Keduanya terenkripsi, tetapi ada dua handshake terpisah untuk koneksi baru. Untuk failure experiment, ubah sementara `proxy_ssl_name` menjadi `wrong.internal`, jalankan `nginx -t` dan reload instance lab:

```bash
nginx -p "$LAB_DIR/" -c nginx.conf -t && \
  nginx -p "$LAB_DIR/" -c nginx.conf -s reload
```

Request kemungkinan menghasilkan `502 Bad Gateway`, dan log `logs/error.log` menunjukkan masalah verifikasi nama upstream. Client-facing TLS tetap valid karena kegagalan terjadi pada hop kedua. Kembalikan `proxy_ssl_name backend.internal`, reload, lalu ulangi curl. Jangan memperbaiki mismatch dengan mematikan verification.

### 15.9 Lab D — Mutual TLS

Buat client certificate terpisah yang memiliki EKU `clientAuth`:

```bash
umask 077
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 \
  -out certs/client.key
openssl req -new -key certs/client.key \
  -subj '/CN=engineering-labs-client' -out certs/client.csr
cat > certs/client.ext <<'EXT'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=clientAuth
EXT
openssl x509 -req -in certs/client.csr \
  -CA certs/rootCA.crt -CAkey certs/rootCA.key -CAcreateserial \
  -days 90 -sha256 -extfile certs/client.ext -out certs/client.crt
openssl verify -CAfile certs/rootCA.crt -purpose sslclient certs/client.crt
```

Kembalikan instance ke TLS termination (Lab A); pastikan backend HTTP masih berjalan. Hentikan instance lab, salin konfigurasi termination ke `nginx.conf`, lalu tambahkan directive berikut di dalam HTTPS `server {}`:

```nginx
ssl_client_certificate certs/rootCA.crt;
ssl_verify_client on;
```

Jalankan `nginx -t` dan start kembali dengan prefix lab yang sama. Bandingkan request tanpa dan dengan certificate client:

```bash
# Tanpa client certificate: diharapkan ditolak
curl -v --noproxy '*' --cacert certs/rootCA.crt \
  --resolve tls-lab.local:8443:127.0.0.1 \
  https://tls-lab.local:8443/mtls

# Dengan certificate client dan private key: diharapkan diterima
curl -v --noproxy '*' --cacert certs/rootCA.crt \
  --cert certs/client.crt --key certs/client.key \
  --resolve tls-lab.local:8443:127.0.0.1 \
  https://tls-lab.local:8443/mtls
```

`--cert` menentukan client certificate yang disajikan; `--key` membuktikan kepemilikan key. `--cacert` tetap dipakai untuk memvalidasi server. Kegagalan request pertama dapat tampil sebagai HTTP 400 dari Nginx atau error TLS bergantung implementasi. Gunakan response/log untuk melihat penolakan; curl tanpa `--fail` tidak selalu menghasilkan exit code nonzero untuk HTTP 400.

Pada contoh ini backend masih HTTP; mTLS berakhir di Nginx. Untuk mTLS pada hop upstream, proxy perlu client certificate/key miliknya sendiri (misalnya `proxy_ssl_certificate` dan `proxy_ssl_certificate_key`) dan backend perlu memverifikasi certificate proxy. Itu bukan bukti bahwa backend melakukan handshake langsung dengan client asli.

### 15.10 Cleanup

- Hentikan instance Nginx lab dengan prefix yang benar, bukan `systemctl stop nginx`.
- Hentikan kedua Node.js server dan tcpdump dari terminal tempat masing-masing dijalankan dengan Ctrl+C.
- Verifikasi tidak ada listener lab yang tertinggal.

```bash
nginx -p "$LAB_DIR/" -c nginx.conf -s quit
ss -ltnp | grep -E ':(8443|3000|3443)\b' || true
```

Simpan dokumentasi dan source code yang diperlukan. Jangan commit private keys, session material, dan logs yang sensitif. Contoh `.gitignore` untuk direktori lab:

```gitignore
certs/*.key
certs/session.pem
certs/*.srl
logs/
```

Jika tidak membutuhkan CA/key lab lagi, hapus hanya file lab yang telah diidentifikasi setelah memastikan tidak ada service lain yang bergantung padanya. Tidak ada perubahan OS trust store dalam alur ini, sehingga tidak ada global CA yang harus dicabut.

## 16. Troubleshooting

Diagnosis berdasarkan layer, bukan langsung mengubah konfigurasi secara acak.

```mermaid
flowchart TD
    A[HTTPS request fails] --> B{Name and IP correct?}
    B -->|No| DNS[Inspect DNS / hosts / resolve]
    B -->|Yes| C{TCP reachable?}
    C -->|No| NET[Inspect listener, bind address, firewall]
    C -->|Yes| D{TLS handshake and identity valid?}
    D -->|No| TLS[Inspect version, SAN, trust, key, chain, ALPN]
    D -->|Yes| E{HTTP response successful?}
    E -->|No| HTTP[Inspect proxy, upstream TLS/HTTP, backend logs]
    E -->|Yes| OK[Inspect application behavior]
```

| Symptom | Layer / kemungkinan penyebab | Diagnosis | Solusi yang relevan |
| --- | --- | --- | --- |
| `Could not resolve host` | DNS/name resolution | `getent ahosts HOST`, curl `--resolve` | Perbaiki mapping/DNS |
| `Connection refused` | TCP; tidak ada listener yang menerima | `ss -ltnp`, cek address/port | Jalankan service atau perbaiki bind/port |
| `Address already in use` | Bind socket pada address/port konflik | `ss -ltnp`, `nginx -t`, log | Identifikasi pemilik socket; pilih port lain atau ubah konfigurasi yang tepat |
| `wrong version number` | TLS client menghubungi plaintext service atau protocol mismatch | `curl -v`, cek listener dan upstream scheme | Gunakan protocol/port yang benar |
| `unable to get local issuer certificate` | Chain/trust tidak lengkap | `s_client -showcerts`, `openssl verify` | Sajikan intermediate atau gunakan trust anchor yang benar |
| Hostname mismatch | SAN tidak cocok dengan reference hostname | `openssl x509 -text`, `-verify_hostname` | Gunakan nama yang benar atau terbitkan ulang certificate |
| Expired certificate | Validity period atau clock salah | `openssl x509 -dates`, `date -u` | Perbarui certificate atau perbaiki waktu |
| Key values mismatch / permission denied | File key salah/tidak dapat dibaca | `nginx -t`, digest public key, `namei -l PATH` | Pasangkan key yang benar, perbaiki akses secara minimal |
| `502 Bad Gateway` | Proxy tidak memperoleh upstream response yang valid | `tail logs/error.log`, cek socket dan tes upstream langsung | Perbaiki service upstream, scheme, atau trust/name verification |
| mTLS request rejected | Certificate client tidak ada/tidak valid | `curl -v`, `openssl verify -purpose sslclient`, log | Sediakan client identity dan CA trust yang benar |

**Contoh failure experiment certificate trust:** gunakan Lab A dan lakukan request tanpa `--cacert` (dengan asumsi CA lab belum dipercaya secara global). Curl semestinya menolak chain. Ulangi dengan `--cacert certs/rootCA.crt` untuk membuktikan trust anchor menyelesaikan masalah. Jangan menggunakan `curl -k` sebagai solusi production; opsi tersebut melewati verifikasi identitas server.

**Contoh failure experiment hostname:**

```bash
curl -v --noproxy '*' --cacert certs/rootCA.crt \
  --resolve wrong.local:8443:127.0.0.1 \
  https://wrong.local:8443/
```

Certificate diterbitkan untuk `tls-lab.local`, bukan `wrong.local`. CA trust benar tidak menjamin hostname benar. Verifikasi perbaikan dengan mengembalikan URL ke hostname yang sesuai.

Untuk instance lab, gunakan `tail -f logs/error.log`. Jika mendiagnosis Nginx sistem yang dikelola systemd, gunakan `sudo nginx -t`, `systemctl status nginx`, dan `journalctl -u nginx` sesuai kebutuhan. Jangan mencampur pid, config, dan log kedua instance.

## 17. Local vs production

### 17.1 Siapa yang menyediakan komponen TLS?

| Komponen | Local lab | Public website production |
| --- | --- | --- |
| Root CA | Kita buat sendiri untuk mempelajari trust | Public trust anchor umumnya sudah didistribusikan OS/browser/trust program |
| CA private key | Kita buat dan simpan terpisah di lab | CA/provider mengelola; pemilik website tidak membutuhkannya |
| Server private key | Generate sendiri dengan OpenSSL | Generate sendiri, ACME client, atau managed certificate service sesuai arsitektur |
| CSR | Buat manual | Biasanya otomatis melalui ACME/managed service |
| Server certificate | Private CA menandatangani | Public CA menerbitkan setelah validasi domain/identitas sesuai kebijakan |
| Chain | Root langsung menandatangani leaf dalam lab | Umumnya leaf + intermediate certificates |
| Trust store | `--cacert`, atau konfigurasi private trust yang disengaja | Client biasanya sudah memiliki public trust store |
| TLS stack | OpenSSL/Node.js/Nginx | Nginx, load balancer, CDN, ingress, gateway atau aplikasi |
| Renewal | Manual | Otomatis dan dimonitor jika memungkinkan |

### 17.2 Bagaimana website HTTP menjadi HTTPS?

```mermaid
flowchart TD
    A[Choose domain and TLS endpoint] --> B[Configure DNS to endpoint]
    B --> C[Generate or request managed key and certificate]
    C --> D[CA validates domain control]
    D --> E[CA issues certificate and chain]
    E --> F[Install certificate and key / attach managed cert]
    F --> G[Enable HTTPS listener and network access]
    G --> H[Verify TLS and HTTP from external client]
    H --> I[Redirect HTTP to HTTPS when ready]
    I --> J[Automate renewal and monitor expiry]
```

ACME (Automatic Certificate Management Environment) adalah protokol untuk mengotomatisasi certificate issuance dan renewal. CA seperti Let's Encrypt dapat memvalidasi domain menggunakan challenge yang didukung, misalnya HTTP-01 atau DNS-01. ACME bukan mekanisme TLS handshake. CA issuance terjadi sebelum koneksi; renewal memperbarui certificate agar koneksi baru tetap dapat diautentikasi.

Jika menggunakan managed load balancer/CDN, provider bisa mengelola key, certificate dan renewal untuk frontend. Tetap tentukan apakah hop origin menggunakan HTTP atau HTTPS dan bagaimana upstream certificate divalidasi. Public root CA biasanya tidak perlu dibuat sendiri. Internal services dapat menggunakan private PKI atau managed private CA dan mendistribusikan trust dengan kebijakan organisasi.

### 17.3 Security, performance, reliability

- **Security:** pilih versi TLS yang sesuai, verifikasi certificate dan hostname upstream, batasi akses private key, jangan commit key, kelola trust anchor secara autentik. Pertimbangkan mTLS untuk identitas service; authorization tetap diperlukan.
- **Certificate lifecycle:** pantau expiry, lakukan renewal/rotation, reload certificate dengan aman, verifikasi chain setelah deployment. Jika private key bocor, lakukan incident response, ganti key/certificate, dan gunakan revocation sesuai mekanisme CA. Revocation checking (CRL/OCSP) bergantung kebijakan dan implementasi client; tidak otomatis selalu dilakukan oleh semua client.
- **Performance:** manfaatkan connection reuse, HTTP/2 multiplexing, session resumption, dan connection pooling sesuai workload; ukur handshake rate, latency, CPU. Jangan mengaktifkan 0-RTT tanpa memahami replay.
- **Reliability:** monitor handshake failures, expiry, upstream error, dan health check; hindari konfigurasi sertifikat yang berbeda secara tidak sengaja antar instance. Jika menggunakan session tickets lintas node, kelola ticket keys dan masa hidupnya dengan aman.
- **Operational trade-offs:** termination memusatkan operasi; passthrough menjaga TLS endpoint di backend; re-encryption melindungi hop internal sambil mempertahankan HTTP processing di proxy. Pilih berdasarkan trust boundary, threat model, kebutuhan routing, compliance, dan ownership.
- **HTTP security:** redirect HTTP ke HTTPS setelah deployment siap. HSTS dapat membantu browser mewajibkan HTTPS, tetapi aktifkan dengan hati-hati setelah HTTPS stabil dan pahami dampaknya pada subdomain. TLS tidak menggantikan application security atau access control.

## 18. Kesimpulan dan roadmap

| Istilah | Pertanyaan yang dijawab |
| --- | --- |
| TLS | Bagaimana komunikasi diamankan? |
| Handshake | Bagaimana komunikasi aman dibentuk? |
| Certificate dan PKI | Public key ini terkait identitas siapa, dan mengapa dipercaya? |
| Digital Signature | Bagaimana autentisitas dan kepemilikan key dibuktikan? |
| Key Exchange / HKDF | Bagaimana shared secret dan traffic keys dibentuk? |
| Record | Bagaimana data dilindungi selama komunikasi? |
| Alert | Bagaimana error dan penutupan dilaporkan? |
| Termination | Di mana koneksi TLS berakhir? |
| Offloading | Siapa yang mengambil alih pemrosesan TLS? |
| Passthrough | Bagaimana TLS diteruskan tanpa didekripsi oleh proxy? |
| Re-encryption | Bagaimana proxy membangun koneksi TLS lain ke upstream? |
| mTLS | Bagaimana kedua peer saling mengautentikasi dengan certificate? |
| SNI | TLS virtual host / hostname mana yang dimaksud? |
| ALPN | Application protocol apa yang disepakati? |
| Session Resumption | Bagaimana koneksi TLS baru dibuat dengan lebih efisien? |
| Connection Reuse | Bagaimana request berikutnya memakai koneksi yang masih terbuka? |
| 0-RTT | Bagaimana early data dikirim sebelum handshake selesai? |
| Forward Secrecy | Bagaimana sesi lama terlindungi dari kebocoran long-term key? |
| KeyUpdate | Bagaimana traffic keys diperbarui di koneksi yang sama? |
| ACME | Bagaimana issuance dan renewal certificate diotomatisasi? |

Mental model utama: **TLS Handshake adalah proses pembentukan komunikasi aman; certificate dan signature menyediakan autentikasi; key exchange dan derivation membentuk keying material; TLS Record melindungi data; termination, passthrough dan re-encryption menentukan lokasi TLS endpoint.**

Usulan urutan belajar (bukan status kelulusan lab):

- [ ] TLS fundamentals: confidentiality, integrity, authentication.
- [ ] PKI: private key, CSR, CA, chain, signature, verification.
- [ ] Full handshake TLS 1.3.
- [ ] TLS Termination pada Nginx.
- [ ] Observasi OpenSSL, curl, tcpdump, ss.
- [ ] TLS Passthrough dan stream proxy.
- [ ] TLS Re-encryption dan upstream verification.
- [ ] Mutual TLS.
- [ ] TLS Virtual Hosting: SNI dan ALPN.
- [ ] Connection reuse, resumption, early data, forward secrecy.
- [ ] Production TLS: public CA, ACME, renewal/rotation.
- [ ] TLS troubleshooting dan failure experiments.

Checklist hanya ditandai setelah praktik dikonfirmasi. Setelah TLS, konsep ini menjadi prerequisite yang berguna untuk Load Balancer, API Gateway, Kubernetes Ingress, service mesh, dan distributed systems.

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

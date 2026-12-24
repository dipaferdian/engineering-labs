# TLS Architecture — Reverse Proxy dan Mutual TLS


> **Referensi:** gunakan saat problem membutuhkan detail ini; tidak wajib dibaca atau dihafal berurutan.


> Pendalaman opsional. Prerequisite: [0.15-tls.md](../0.15-tls.md).
> Pendalaman reverse proxy, SNI, ALPN, mTLS, production dan HTTPS lifecycle. Nomor section mengikuti sumber awal.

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

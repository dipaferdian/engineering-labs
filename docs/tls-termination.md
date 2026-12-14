# TLS Termination

> Engineering Labs — Web Infrastructure & Server Architecture, Tahap 5
>
> Environment: Ubuntu/Linux, Nginx, JavaScript (Node.js), OpenSSL, curl.

## Daftar isi

- [1. Posisi roadmap dan tujuan](#1-posisi-roadmap-dan-tujuan)
- [2. Konsep TLS Termination](#2-konsep-tls-termination)
- [3. TCP, TLS, dan HTTP](#3-tcp-tls-dan-http)
- [4. Certificate, public key, private key, dan traffic keys](#4-certificate-public-key-private-key-dan-traffic-keys)
- [5. Urutan generate certificate dan fungsi setiap file](#5-urutan-generate-certificate-dan-fungsi-setiap-file)
- [6. Certificate verification, SAN, dan SNI](#6-certificate-verification-san-dan-sni)
- [7. Termination, passthrough, dan re-encryption](#7-termination-passthrough-dan-re-encryption)
- [8. Forwarding headers](#8-forwarding-headers)
- [9. Lab praktik (Lab 1–11)](#9-lab-praktik)
- [10. Connection reuse dan session resumption](#10-connection-reuse-dan-session-resumption)
- [11. TLS re-encryption pada production](#11-tls-re-encryption-pada-production)
- [12. Konfigurasi akhir](#12-konfigurasi-akhir)
- [13. Troubleshooting](#13-troubleshooting)
- [14. Certificate renewal, penyimpanan, dan cleanup](#14-certificate-renewal-penyimpanan-dan-cleanup)
- [15. Struktur project dan mental model](#15-struktur-project-dan-mental-model)
- [16. Checklist dan referensi](#16-checklist-dan-referensi)

## 1. Posisi roadmap dan tujuan

```text
Web Server                           [Discussed]
Virtual Host                         [Discussed]
Reverse Proxy                        [Discussed]
Load Balancer                        [Discussed]
TLS Termination                      <-- Current topic
CDN, WAF, Caching                    <-- Next topic
Service Discovery, Health Checks, Failover
```

Materi ini mengembangkan lab Load Balancer: Nginx menerima HTTPS dari client, kemudian meneruskan HTTP ke tiga instance Node.js. Fokusnya adalah memahami tempat TLS berakhir, bagaimana certificate dibuat dan digunakan, bagaimana client memverifikasi identitas server, dan bagaimana mengamati traffic pada kedua sisi proxy.

Semua endpoint lab menggunakan loopback. Certificate dibuat dengan Local Root CA yang hanya dipercaya oleh client pada eksperimen melalui `--cacert`. Tidak perlu memasang CA ke trust store sistem.

## 2. Konsep TLS Termination

Sebelumnya, seluruh komunikasi menggunakan HTTP tanpa enkripsi:

```text
Client -- HTTP --> Nginx -- HTTP --> Node.js Backend
```

TLS Termination menjadikan Nginx sebagai endpoint koneksi TLS dari client. Nginx mendekripsi data aplikasi, membaca HTTP request, memilih Virtual Host, location dan upstream, lalu meneruskan request ke backend.

```text
Client
  |
  | HTTPS (encrypted)
  v
Nginx :8443
  | TLS termination
  | Decrypt / process HTTP / select backend
  |
  | HTTP (plaintext)
  +---------> Node.js A :9101
  +---------> Node.js B :9102
  +---------> Node.js C :9103
```

Pada response, Nginx menerima HTTP dari backend dan mengenkripsi data ketika mengirimnya ke client melalui koneksi TLS yang sesuai.

Termination bukan berarti koneksi langsung ditutup setelah satu request. Koneksi dapat digunakan kembali. TLS juga bukan pengganti autentikasi pengguna, authorization, ataupun validasi data aplikasi.

Manfaat TLS Termination: pengelolaan certificate terpusat, backend dapat fokus pada application logic, dan Nginx dapat membaca HTTP untuk routing, caching atau pemeriksaan lainnya. Namun HTTP upstream tidak mendapatkan perlindungan TLS; keamanan jaringan internal perlu dipertimbangkan.

## 3. TCP, TLS, dan HTTP

Untuk HTTPS melalui TCP (HTTP/1.1 atau HTTP/2), mental model-nya adalah:

```text
Client                     Nginx                     Backend
  |                          |                          |
  |---- TCP connection 1 --->|                          |
  |<---- TLS handshake ----->|                          |
  |---- Encrypted HTTP ----->|                          |
  |                       Decrypt                       |
  |                          |---- TCP connection 2 --->|
  |                          |---- HTTP request ------->|
  |                          |<--- HTTP response -------|
  |                       Encrypt                       |
  |<--- Encrypted HTTP ------|                          |
```

| Aspect | Client to Nginx | Nginx to backend |
|---|---|---|
| Destination port | 8443 | 9101, 9102, or 9103 |
| TCP | Yes | Yes |
| TLS | Yes | No |
| Application protocol | HTTPS | HTTP |
| Nginx role | TLS/HTTP server | HTTP client |

Kedua koneksi memiliki socket, endpoint dan state masing-masing; koneksi upstream dapat digunakan kembali bergantung konfigurasi. HTTP/3 menggunakan QUIC/UDP, bukan TCP; tidak digunakan dalam lab ini.

## 4. Certificate, public key, private key, dan traffic keys

Certificate dan key adalah hal berbeda. Certificate X.509 merupakan dokumen publik yang mengikat identitas dengan public key dan ditandatangani issuer. Private key adalah material rahasia yang membuktikan kepemilikan key pair tersebut.

```text
Server key pair
  +-- Private key (secret) --> server.key
  +-- Public key (public)  --> embedded in server.csr and server.crt

CA key pair
  +-- Private key (secret) --> root-ca.key
  +-- Public key (public)  --> embedded in root-ca.crt
```

| Component | Function |
|---|---|
| Certificate Authority (CA) | Menandatangani certificate dan membentuk trust chain |
| Server certificate | Mengikat hostname dengan public key server |
| Server private key | Membuktikan kepemilikan key pair server saat handshake |
| CA private key | Menandatangani certificate, bukan memproses HTTPS request |
| CA public key | Memverifikasi signature certificate yang diterbitkan CA |
| Symmetric traffic keys | Mengenkripsi dan mengautentikasi data aplikasi dalam TLS |

### Apakah server.key mengenkripsi semua request?

Tidak pada TLS modern dengan ECDHE. Misalnya pada full handshake TLS 1.3 dengan certificate authentication:

```text
Client and server exchange ephemeral key shares
                     |
                     v
               Shared secret
                     |
                     v
             Derive traffic keys
                     |
                     v
           Encrypt/decrypt TLS records
```

Server juga menandatangani bagian handshake dengan `server.key` untuk membuktikan identitas. Client memverifikasi signature tersebut menggunakan public key dari `server.crt`. Client dan server menghasilkan traffic keys dari key agreement dan konteks handshake. Traffic keys bukan file `server.key`, bukan `root-ca.key`, dan tidak ditulis ke dalam certificate.

TLS 1.2 memiliki variasi mekanisme handshake, termasuk konfigurasi lama dengan RSA key exchange. Fokus lab adalah TLS modern dengan forward secrecy.

## 5. Urutan generate certificate dan fungsi setiap file

### 5.1 Mental model: dua key pair yang berbeda

Kita membuat CA sendiri, kemudian CA menandatangani certificate untuk Nginx. CA dan Nginx memiliki key pair masing-masing.

```text
CA SIDE                                SERVER SIDE
=======                                ===========
1. root-ca.key                         3. server.key
       |                                     |
       | derive CA public key                | derive server public key
       v                                     v
2. root-ca.crt                         4. server.csr
   (self-signed)                             |
       |                                     | 5. server.ext
       |                                     |    (SAN, usage, constraints)
       |                                     v
       +------ root-ca.key signs ------> 6. server.crt
       |                                     |
       +--> Trusted by client                +--> Presented by Nginx
                                             |
                                       server.key stays secret
```

Urutan yang digunakan di lab adalah CA key, CA certificate, server key, CSR, extension file, signing, verification, deployment. Secara teknis, pembuatan server key/CSR independen dari pembuatan CA dan bisa dilakukan lebih awal. Yang wajib adalah semua input tersedia sebelum proses signing.

### 5.2 Langkah demi langkah

| Step | Input | Output | Why |
|---|---|---|---|
| 1. Generate CA key | Randomness from OS | `root-ca.key` | Identitas rahasia CA untuk signing |
| 2. Create Root CA certificate | `root-ca.key` | `root-ca.crt` | Public identity dan trust anchor CA |
| 3. Generate server key | Randomness from OS | `server.key` | Identitas rahasia server |
| 4. Create CSR | `server.key`, server subject | `server.csr` | Permintaan certificate dengan public key server |
| 5. Define extensions | Hostname dan kebijakan certificate | `server.ext` | Menentukan SAN dan tujuan certificate |
| 6. Sign server certificate | `server.csr`, `server.ext`, `root-ca.crt`, `root-ca.key` | `server.crt`, `root-ca.srl` | CA menyetujui identitas dan menandatangani certificate |
| 7. Verify | `server.crt`, `root-ca.crt`, hostname | Verification result | Pastikan certificate dipercaya dan identitas sesuai |
| 8. Deploy | `server.crt`, `server.key` | Nginx TLS configuration | Nginx dapat melayani HTTPS |

### 5.3 root-ca.key — CA private key

Dibuat menggunakan `openssl genpkey`. File ini digunakan untuk membuat self-signed Root CA certificate dan menandatangani server certificate. CA private key tidak sama dengan server private key.

- Dibutuhkan pada saat penerbitan certificate.
- Tidak dibutuhkan Nginx untuk menerima HTTPS.
- Tidak diberikan kepada client maupun Node.js.
- Jika bocor, pihak lain dapat membuat certificate yang dipercaya oleh client yang mempercayai CA tersebut. Hentikan penggunaan CA yang bocor, hapus kepercayaan dan terbitkan ulang certificate dengan CA baru sesuai kebutuhan.

### 5.4 root-ca.crt — Root CA certificate

Dibuat dari CA private key menggunakan `openssl req -x509`. Berisi identitas CA, public key CA, masa berlaku, CA constraints dan self-signature. Self-signed tidak otomatis berarti dipercaya; client harus secara independen mempercayainya.

Dalam lab, file ini diberikan kepada curl dengan:

```bash
curl --cacert "$CERT_DIR/root-ca.crt" https://tls.lab.test:8443/products
```

Client menggunakan public key CA untuk memverifikasi signature server certificate. Root CA certificate boleh didistribusikan, tetapi integritas dan asalnya harus dipastikan sebelum dipercaya. Nginx tidak memerlukan file ini untuk TLS server biasa ketika server certificate ditandatangani langsung oleh Root CA dan client sudah memiliki trust anchor.

### 5.5 server.key — Server private key

Dibuat menggunakan `openssl genpkey`. File ini berisi private key RSA dan informasi yang memungkinkan public key diturunkan. Jangan mengirim atau memasukkannya ke Git.

Kapan digunakan?

1. Saat membuat CSR: OpenSSL menurunkan public key server dan menandatangani CSR menggunakan private key.
2. Saat Nginx dimulai atau reload: Nginx membaca private key yang cocok dengan certificate.
3. Saat full TLS handshake modern: Nginx menggunakan private key untuk menghasilkan signature yang membuktikan kepemilikan identitas server.

`server.key` tidak dikirimkan kepada client. Client menerima certificate yang berisi public key, bukan private key. CA juga tidak memerlukan server private key untuk menandatangani CSR.

Jika `server.key` hilang, certificate yang ada tidak bisa digunakan bersama private key lain yang tidak cocok. Buat key pair baru, CSR baru, dan certificate baru. Jika bocor, rotasi key dan certificate serta lakukan penanganan pencabutan yang sesuai.

### 5.6 server.csr — Certificate Signing Request

Dibuat menggunakan `openssl req -new -key server.key`. Isinya mencakup subject, public key server, atribut yang diminta jika ada, serta signature CSR.

```text
server.key
    |
    +-- Extract public key
    +-- Sign CSR
            |
            v
        server.csr
            |
            v
        CA verifies CSR and identity/policy
```

Signature CSR membuktikan bahwa pembuat CSR menguasai private key terkait, tetapi tidak dengan sendirinya membuktikan hak atas hostname. CA harus menentukan identitas dan kebijakan penerbitan.

CSR bukan certificate yang siap dipasang pada Nginx. CSR tidak mengandung private key. Pada production, biasanya hanya CSR dan informasi yang diperlukan yang dikirim ke CA, bukan server private key.

### 5.7 server.ext — Certificate extensions

File teks ini menyediakan aturan certificate yang akan diterbitkan. Pada lab, SAN ditentukan di file ini ketika signing, bukan di CSR.

```ini
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:tls.lab.test
```

| Extension | Function |
|---|---|
| `basicConstraints=CA:FALSE` | Certificate ini bukan CA |
| `digitalSignature` | Memungkinkan penggunaan key untuk signature |
| `keyEncipherment` | Mengizinkan penggunaan key untuk key encipherment jika relevan dengan protokol |
| `serverAuth` | Mengidentifikasi tujuan certificate untuk TLS server authentication |
| `subjectAltName` | Menentukan identitas DNS atau IP yang tercakup |
| `critical` | Client harus memahami extension yang ditandai critical atau menolak certificate |

File ini hanya digunakan ketika penerbitan certificate. Nginx tidak membaca `server.ext` saat melayani request. Jika mengubah file ini, certificate yang sudah diterbitkan tidak ikut berubah; harus diterbitkan ulang.

### 5.8 server.crt — Server certificate

Dihasilkan setelah CA menandatangani certificate dengan `root-ca.key`. Berisi public key server (dari CSR), subject, issuer, serial number, validity period, SAN, extensions dan CA signature.

```text
server.crt
  +-- Subject: CN=tls.lab.test
  +-- Issuer: CN=Engineering Labs Root CA
  +-- Public key: matches server.key
  +-- SAN: DNS:tls.lab.test
  +-- Validity and serial number
  +-- CA digital signature: signed with root-ca.key
```

Nginx mengirim certificate ini kepada client saat full handshake dengan certificate authentication. Client memverifikasi chain, signature, hostname, validity, dan kebijakan certificate.

Nginx menggunakan dua directive berikut:

```nginx
ssl_certificate /etc/nginx/tls/tls-lab/server.crt;
ssl_certificate_key /etc/nginx/tls/tls-lab/server.key;
```

Pada CA publik yang menggunakan intermediate certificate, file `ssl_certificate` biasanya berisi leaf certificate diikuti intermediate certificate yang diperlukan (full chain). Root CA biasanya tidak perlu disertakan dalam chain yang dikirim server.

### 5.9 root-ca.srl — CA serial file

File ini dibuat oleh OpenSSL saat signing menggunakan `-CAcreateserial` jika belum tersedia. File menyimpan state serial number yang digunakan untuk penerbitan certificate berikutnya melalui mekanisme tersebut. Serial number mengidentifikasi certificate yang diterbitkan oleh CA tertentu.

File ini bukan private key, bukan certificate, dan tidak digunakan dalam TLS handshake. Simpan bersama state CA. Mekanisme `openssl x509 -req` sederhana ini bukan pengganti sistem PKI production dengan database penerbitan, pencabutan dan audit.

### 5.10 Siapa membutuhkan file apa?

| File | Secret? | CA / issuance | Nginx TLS server | Client |
|---|---|---|---|---|
| `root-ca.key` | Yes | Required for signing | No | No |
| `root-ca.crt` | No | CA identity | Not needed for this lab | Trust anchor |
| `server.key` | Yes | Not sent to CA | Required | Never |
| `server.csr` | No | Signing input | No | No |
| `server.ext` | No | Signing input | No | No |
| `server.crt` | No | Signing output | Required | Received in handshake |
| `root-ca.srl` | No | Serial state | No | No |

Backend Node.js HTTP tidak membutuhkan satu pun file TLS tersebut dalam arsitektur termination ini.

### 5.11 Tiga jenis signature yang tidak boleh tertukar

| Signature | Created with | Verified with | Purpose |
|---|---|---|---|
| CSR signature | `server.key` | Public key in CSR | Proof of possession saat meminta certificate |
| Server certificate signature | `root-ca.key` | CA public key in `root-ca.crt` | Memverifikasi bahwa CA menerbitkan certificate |
| TLS handshake signature (modern full handshake) | `server.key` | Server public key in `server.crt` | Membuktikan server menguasai private key |

CA tidak perlu online ketika Nginx melayani TLS handshake biasa. CA telah menandatangani certificate sebelumnya. Client memverifikasinya secara lokal menggunakan trust anchor (mekanisme pencabutan dapat melibatkan layanan tambahan pada PKI production).

### 5.12 Format file: PEM, DER, CRT, KEY, CSR

Ekstensi file bukan jaminan format. Pada command lab ini OpenSSL menggunakan PEM, yaitu encoding berbasis teks dengan marker seperti `BEGIN CERTIFICATE`, `BEGIN PRIVATE KEY` atau `BEGIN CERTIFICATE REQUEST`. DER adalah encoding biner. Nginx menggunakan certificate dan key PEM pada konfigurasi contoh.

Jangan menampilkan isi private key melalui `cat` untuk debugging, screenshot, atau membagikannya ke orang lain. Gunakan pemeriksaan key pair dengan public key fingerprint seperti pada Lab 3.

## 6. Certificate verification, SAN, dan SNI

### Certificate trust chain

```text
Trusted Root CA
      |
      +-- signs Intermediate CA (optional)
                    |
                    +-- signs Server Certificate
```

Pada lab: Root CA langsung menandatangani server certificate. Client memeriksa signature chain, validity, identitas hostname dan penggunaan certificate. Trust anchor diberikan lewat `--cacert`, bukan karena certificate self-signed otomatis dipercaya.

### Subject Alternative Name (SAN)

Certificate lab mencakup `DNS:tls.lab.test`. URL `https://tls.lab.test:8443` cocok, sedangkan `https://127.0.0.1:8443` tidak cocok. Jika menginginkan akses melalui IP, diperlukan SAN bertipe IP yang sesuai, misalnya `IP:127.0.0.1`, dan certificate harus diterbitkan ulang. Common Name saja tidak menjadi pengganti SAN pada client modern. Port bukan bagian dari hostname certificate.

### Server Name Indication (SNI)

```text
TCP Connection
  -> TLS ClientHello (SNI: tls.lab.test)
  -> Nginx selects TLS configuration/certificate
  -> Client verifies certificate and completes handshake
  -> HTTP Host/path becomes readable by Nginx
  -> Virtual Host and location selection
  -> Upstream selection
```

SNI membantu server memilih certificate sebelum HTTP request dapat dibaca. HTTP `Host` atau `:authority` membantu pemilihan konfigurasi HTTP sesudah TLS. Keduanya tidak identik dan bisa berbeda. Mengubah `Host` header saja tidak mengubah SNI maupun hostname verification curl. Gunakan hostname pada URL dengan `--resolve` jika ingin menentukan IP tanpa DNS.

## 7. Termination, passthrough, dan re-encryption

```text
Termination/offloading: Client === TLS === Nginx --- HTTP --- Backend
Passthrough:            Client =========== TLS ============== Backend
                                    Nginx L4 forwards bytes
Re-encryption:          Client === TLS 1 = Nginx === TLS 2 == Backend
```

| Aspect | Termination (HTTP upstream) | Passthrough | Re-encryption |
|---|---|---|---|
| Client TLS endpoint | Nginx | Backend | Nginx |
| Nginx reads HTTP | Yes | No | Yes |
| HTTP path routing at Nginx | Yes | No | Yes |
| Backend TLS certificate | Not required | Required | Required |
| TLS connections along path | One | One | Two separate |

TLS passthrough dapat menggunakan informasi transport dan, dalam konfigurasi tertentu, SNI yang tersedia tanpa mendekripsi HTTP. Re-encryption melindungi kedua jalur tetapi Nginx tetap membaca plaintext di dalam process. Pilih berdasarkan trust boundary dan kebutuhan sistem.

## 8. Forwarding headers

```nginx
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $remote_addr;
proxy_set_header X-Forwarded-Proto $scheme;
```

Dengan HTTPS pada Nginx dan HTTP pada upstream, backend socket tidak terenkripsi tetapi `X-Forwarded-Proto` bernilai `https`. Metadata ini bermanfaat untuk URL generation, redirect dan cookie policy. Pada lab satu proxy, Nginx mengganti nilai header client. Aplikasi hanya boleh memercayai metadata dari proxy tepercaya; request langsung dapat mengirim header palsu.

## 9. Lab praktik

### Target architecture

| Component | Endpoint |
|---|---|
| HTTP redirect | `127.0.0.1:8083` |
| HTTPS Nginx | `127.0.0.1:8443` |
| Hostname | `tls.lab.test` |
| Backend pool | `product_backend` |
| Node.js A/B/C | `127.0.0.1:9101`, `:9102`, `:9103` |
| TLS protocol | TLS 1.2 / TLS 1.3 |
| Certificate source | `/home/dipaferdian/works/personal/engineering-labs/web-server/certs` |
| Nginx certificate deployment | `/etc/nginx/tls/tls-lab` |

### Lab 1 — Persiapan environment

```bash
nginx -v
node --version
openssl version
curl --version
sudo ss -ltnp \
  '( sport = :8083 or sport = :8443 or sport = :9101 or sport = :9102 or sport = :9103 )'
```

Pastikan `8083` dan `8443` tersedia atau sudah digunakan oleh konfigurasi lab yang benar. Port backend boleh sudah digunakan oleh Node.js dari lab sebelumnya. Jangan menghentikan service lain tanpa memeriksa identitasnya.

Periksa upstream aktif:

```bash
sudo nginx -T 2>&1 | grep -A 8 'upstream product_backend'
```

Upstream yang diharapkan:

```nginx
upstream product_backend {
    zone product_backend 64k;
    server 127.0.0.1:9101 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:9102 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:9103 max_fails=1 fail_timeout=10s;
}
```

Jika sudah aktif dalam `load-balancer-lab`, gunakan kembali dan jangan membuat definisi dengan nama sama. Jika belum tersedia, tambahkan satu definisi di konteks `http` (misalnya di awal file `tls-termination-lab`, di luar `server {}`). Pastikan semua backend aktif dengan bobot sama untuk eksperimen Round Robin.

Siapkan variable sesuai direktori certificate milikmu:

```bash
export CERT_DIR=/home/dipaferdian/works/personal/engineering-labs/web-server/certs
mkdir -p "$CERT_DIR"
ls -la "$CERT_DIR"
```

`CERT_DIR` hanya tersedia pada shell yang menetapkannya dan child process. Jalankan kembali perintah `export` pada terminal baru yang menggunakan variable tersebut. Direktori backend di contoh tetap `~/load-balancer-lab` seperti lab sebelumnya; sesuaikan jika kamu menyimpan source code di tempat lain.

**Penting:** kamu sudah menyebut `server.crt` ada di direktori tersebut. Jangan langsung menjalankan ulang command generate karena dapat menimpa key/certificate lama. Periksa dahulu file yang tersedia dan lanjutkan dari langkah yang benar. Jika `server.crt`, `server.key`, dan `root-ca.crt` sudah ada, lakukan verifikasi di Lab 3 sebelum deployment. Jika ingin mengulang dari nol tanpa mengganggu file lama, gunakan direktori baru untuk seluruh key pair dan certificate, lalu sesuaikan `CERT_DIR`.

### Lab 2 — Membuat Local Root CA

Tujuan: membuat trust anchor lokal dan signing key. Jalankan bagian generate ini hanya jika sedang membuat CA baru. Jika CA sebelumnya masih digunakan, gunakan kembali key/certificate yang berpasangan. Jangan mengganti hanya salah satunya.

```bash
cd "$CERT_DIR"
chmod 700 "$CERT_DIR"
umask 077
```

`umask 077` membatasi permission default file baru pada shell ini. Untuk lab ini private key tidak diproteksi passphrase; batasi akses filesystem dan jangan gunakan sebagai CA production. Pada production, CA signing key umumnya diproteksi dengan lebih ketat dan dipisahkan dari runtime server.

**Step 1 — Generate CA private key**

```bash
openssl genpkey \
  -algorithm RSA \
  -pkeyopt rsa_keygen_bits:3072 \
  -out root-ca.key
```

**Step 2 — Generate self-signed Root CA certificate**

```bash
openssl req -x509 -new \
  -key root-ca.key \
  -sha256 -days 365 \
  -out root-ca.crt \
  -subj '/CN=Engineering Labs Root CA' \
  -addext 'basicConstraints=critical,CA:TRUE' \
  -addext 'keyUsage=critical,keyCertSign,cRLSign'
```

`-x509` pada `openssl req` menghasilkan certificate, bukan CSR. `CA:TRUE` memungkinkan certificate dikenali sebagai CA, dan `keyCertSign` mengizinkan penggunaan public key untuk validasi certificate signature.

**Step 3 — Inspect Root CA**

```bash
openssl x509 -in root-ca.crt -noout -subject -issuer -dates
openssl x509 -in root-ca.crt -noout -ext basicConstraints,keyUsage
```

Expected output (simplified):

```text
subject=CN = Engineering Labs Root CA
issuer=CN = Engineering Labs Root CA
X509v3 Basic Constraints: critical
    CA:TRUE
```

### Lab 3 — Membuat dan memverifikasi server certificate

Jika file sudah ada, lewati bagian generate yang tidak diperlukan. Jika menerbitkan certificate baru menggunakan CA lama, pastikan `root-ca.key` dan `root-ca.crt` memang berpasangan dan CA masih valid.

```bash
cd "$CERT_DIR"
umask 077
```

**Step 1 — Generate server private key**

```bash
openssl genpkey \
  -algorithm RSA \
  -pkeyopt rsa_keygen_bits:2048 \
  -out server.key
```

**Step 2 — Create CSR**

```bash
openssl req -new \
  -key server.key \
  -out server.csr \
  -subj '/CN=tls.lab.test'
```

Inspect dan verify signature CSR:

```bash
openssl req -in server.csr -noout -subject -verify
```

Expected: `Certificate request self-signature verify OK` (format pesan bergantung versi OpenSSL).

**Step 3 — Define certificate extensions**

```bash
nano server.ext
```

```ini
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:tls.lab.test
```

**Step 4 — Sign server certificate with Root CA**

```bash
openssl x509 -req \
  -in server.csr \
  -CA root-ca.crt \
  -CAkey root-ca.key \
  -CAcreateserial \
  -out server.crt \
  -days 30 \
  -sha256 \
  -extfile server.ext
```

`-CA` memasukkan identitas CA, sedangkan `-CAkey` menunjuk signing key CA. OpenSSL mengambil public key dari CSR, menerapkan extensions dan membuat certificate yang ditandatangani CA. Pilih masa berlaku yang tidak melampaui masa berlaku CA jika menginginkan certificate dapat dipercaya sepanjang masa berlakunya.

**Step 5 — Inspect server certificate**

```bash
openssl x509 -in server.crt -noout \
  -subject -issuer -serial -dates -ext subjectAltName
```

Expected output (simplified):

```text
subject=CN = tls.lab.test
issuer=CN = Engineering Labs Root CA
X509v3 Subject Alternative Name:
    DNS:tls.lab.test
```

**Step 6 — Verify trust chain, server purpose and hostname**

```bash
openssl verify \
  -CAfile root-ca.crt \
  -purpose sslserver \
  -verify_hostname tls.lab.test \
  server.crt
```

Expected output:

```text
server.crt: OK
```

Jika certificate yang sudah ada diterbitkan CA lain atau self-signed, verification dapat gagal. Jangan mengganti CA atau menonaktifkan verification secara otomatis; identifikasi issuer, SAN, dan file CA yang benar. Untuk mengikuti lab ini, gunakan certificate yang diterbitkan oleh Local Root CA yang dipilih.

**Step 7 — Verify that certificate and private key match**

Kita bandingkan SHA-256 fingerprint public key. Perintah ini tidak menampilkan private key.

```bash
openssl pkey -in server.key -pubout -outform DER \
  | openssl dgst -sha256

openssl x509 -in server.crt -pubkey -noout \
  | openssl pkey -pubin -outform DER \
  | openssl dgst -sha256
```

Jika kedua command berhasil, hash harus sama. Hash tersebut adalah fingerprint public key, bukan fingerprint keseluruhan certificate. Ulangi dengan `root-ca.key` dan `root-ca.crt` bila ingin memeriksa pasangan CA.

**Step 8 — Check permissions**

```bash
chmod 600 root-ca.key server.key
ls -l
```

Jika CA key disimpan terpisah, atur permission pada lokasi sebenarnya; Nginx tidak memerlukannya.

### Lab 4 — Menyiapkan backend JavaScript

Gunakan kembali aplikasi Load Balancer. Tambahkan field untuk mengamati TLS pada backend socket dan forwarding headers. Berikut versi lengkap `app.js`:

```javascript
const http = require('node:http');

const HOST = '127.0.0.1';
const PORT = Number(process.env.PORT || 9101);
const INSTANCE = process.env.INSTANCE || 'backend-a';
const DELAY = Number(process.env.DELAY || 0);

let requestCount = 0;
let activeRequests = 0;

const server = http.createServer((req, res) => {
    requestCount++;
    activeRequests++;

    const currentRequest = requestCount;
    const startTime = Date.now();

    res.once('close', () => {
        activeRequests--;
    });

    console.log(`[${INSTANCE}] ${req.method} ${req.url}`);

    setTimeout(() => {
        if (res.destroyed) return;

        const data = {
            service: 'Product Service',
            instance: INSTANCE,
            pid: process.pid,
            method: req.method,
            path: req.url,
            host: req.headers.host,
            peer_ip: req.socket.remoteAddress,
            peer_port: req.socket.remotePort,
            local_port: req.socket.localPort,
            request_count: currentRequest,
            active_requests: activeRequests,
            processing_time_ms: Date.now() - startTime,
            socket_encrypted: Boolean(req.socket.encrypted),
            backend_protocol: req.socket.encrypted ? 'https' : 'http',
            x_real_ip: req.headers['x-real-ip'] || null,
            x_forwarded_for: req.headers['x-forwarded-for'] || null,
            x_forwarded_proto: req.headers['x-forwarded-proto'] || null
        };

        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify(data, null, 2));
    }, DELAY);
});

server.listen(PORT, HOST, () => {
    console.log(`${INSTANCE} running at http://${HOST}:${PORT}`);
});
```

| Field | Meaning |
|---|---|
| `socket_encrypted` | Apakah backend menerima TLS socket |
| `backend_protocol` | Protokol aktual pada backend |
| `x_forwarded_proto` | Skema request asli menurut proxy |
| `peer_ip`, `peer_port` | TCP peer backend |
| `instance`, `pid` | Identitas backend yang dipilih |

Hentikan instance lama yang menggunakan port tersebut dengan `Ctrl+C` pada terminal masing-masing. Jalankan pada tiga terminal terpisah:

```bash
cd ~/load-balancer-lab
INSTANCE=backend-a PORT=9101 node app.js
```

```bash
cd ~/load-balancer-lab
INSTANCE=backend-b PORT=9102 node app.js
```

```bash
cd ~/load-balancer-lab
INSTANCE=backend-c PORT=9103 node app.js
```

Direct request:

```bash
curl http://127.0.0.1:9101/products
```

Expected response fragment:

```json
{
  "instance": "backend-a",
  "socket_encrypted": false,
  "backend_protocol": "http",
  "x_forwarded_proto": null
}
```

Node.js tetap menggunakan `node:http`, bukan `node:https`.

### Lab 5 — Deploy certificate dan konfigurasi Nginx

Kita pisahkan certificate generation dari certificate deployment.

```text
Project certs/                         /etc/nginx/tls/tls-lab/
  root-ca.key (keep private)
  root-ca.crt (client trust)
  server.csr (issuance)
  server.ext (issuance)
  server.crt --------------------------> server.crt
  server.key --------------------------> server.key
                                              |
                                              v
                                            Nginx
```

**Step 1 — Copy server certificate and private key**

Set `CERT_DIR` terlebih dahulu seperti Lab 1. Pastikan certificate dan key cocok.

```bash
sudo install -d -m 700 /etc/nginx/tls/tls-lab
sudo install -m 644 "$CERT_DIR/server.crt" /etc/nginx/tls/tls-lab/server.crt
sudo install -m 600 "$CERT_DIR/server.key" /etc/nginx/tls/tls-lab/server.key
sudo ls -l /etc/nginx/tls/tls-lab/
```

Nginx master process standar Ubuntu berjalan sebagai root sehingga dapat membaca file tersebut. Deployment non-root membutuhkan penyesuaian owner dan permission yang tepat. Jangan menggunakan `chmod 777` untuk mengatasi error.

Nginx juga dapat menggunakan absolute path di project langsung selama permission dan kebijakan service mengizinkan. Lab memilih salinan di `/etc/nginx/tls/` agar runtime tidak bergantung pada direktori project. Perubahan certificate di project tidak otomatis mengubah salinan deployment.

**Step 2 — Create HTTPS server block**

```bash
sudo nano /etc/nginx/sites-available/tls-termination-lab
```

```nginx
server {
    listen 127.0.0.1:8443 ssl;
    server_name tls.lab.test;

    ssl_certificate /etc/nginx/tls/tls-lab/server.crt;
    ssl_certificate_key /etc/nginx/tls/tls-lab/server.key;
    ssl_protocols TLSv1.2 TLSv1.3;

    ssl_session_cache shared:TLSLAB:10m;
    ssl_session_timeout 10m;

    access_log /var/log/nginx/tls-lab.access.log;
    error_log /var/log/nginx/tls-lab.error.log;

    location / {
        proxy_pass http://product_backend;
        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

| Directive | Function |
|---|---|
| `listen ... ssl` | Mengaktifkan TLS pada listener |
| `ssl_certificate` | Server identity yang disampaikan kepada client |
| `ssl_certificate_key` | Private key untuk membuktikan identitas |
| `ssl_protocols` | Versi TLS yang diizinkan |
| `ssl_session_cache` | Shared cache untuk state TLS session |
| `ssl_session_timeout` | Masa berlaku informasi TLS session |
| `proxy_pass http://...` | HTTP upstream tanpa TLS |

**Step 3 — Enable configuration**

```bash
sudo ln -s /etc/nginx/sites-available/tls-termination-lab \
  /etc/nginx/sites-enabled/tls-termination-lab
```

Lewati jika symlink yang benar sudah tersedia. Ubuntu biasanya menyertakan `sites-enabled/*` di dalam `http {}`. Pastikan `product_backend` tersedia sebelum validasi.

```bash
sudo nginx -t && sudo systemctl reload nginx
sudo ss -ltnp '( sport = :8443 )'
```

Jika service belum berjalan, gunakan `sudo systemctl start nginx` setelah `nginx -t` berhasil. `ss` hanya menunjukkan TCP listener; tidak membuktikan TLS handshake berhasil.

### Lab 6 — Certificate verification dan HTTPS request

**Step 1 — Local name resolution**

Tambahkan baris berikut pada `/etc/hosts` bila belum ada:

```text
127.0.0.1 tls.lab.test
```

```bash
getent hosts tls.lab.test
```

Alternatif tanpa mengubah `/etc/hosts`: gunakan `--resolve tls.lab.test:8443:127.0.0.1` pada curl. Untuk semua command hostname berikutnya, diasumsikan pemetaan `/etc/hosts` sudah tersedia.

**Step 2 — Request tanpa Local Root CA**

```bash
curl -v https://tls.lab.test:8443/products
```

Expected jika CA belum dipercaya: `curl: (60) SSL certificate problem: unable to get local issuer certificate`. Ini berarti verifikasi trust gagal, bukan semata-mata TCP connection gagal.

**Step 3 — Verified HTTPS request**

```bash
curl -v --cacert "$CERT_DIR/root-ca.crt" \
  --resolve tls.lab.test:8443:127.0.0.1 \
  https://tls.lab.test:8443/products
```

Expected response fragment:

```json
{
  "service": "Product Service",
  "instance": "backend-a",
  "socket_encrypted": false,
  "backend_protocol": "http",
  "x_forwarded_proto": "https"
}
```

Instance yang dipilih bisa berbeda. Ini menunjukkan TLS berakhir di Nginx, bukan di Node.js.

**Step 4 — Hostname mismatch**

```bash
curl --cacert "$CERT_DIR/root-ca.crt" \
  https://127.0.0.1:8443/products
```

Expected: hostname/IP verification gagal karena SAN hanya `DNS:tls.lab.test`. Jika certificate milikmu juga memiliki IP SAN tersebut, request bisa berhasil; periksa SAN yang sebenarnya.

**Step 5 — Understand `curl -k`**

`-k` / `--insecure` menonaktifkan pemeriksaan certificate. Traffic masih bisa terenkripsi tetapi client tidak memastikan identitas server. Jangan gunakan sebagai solusi permanen. Pada lab ini gunakan `--cacert` dan hostname yang cocok.

| Method | Encrypted | Server identity verified |
|---|---|---|
| `curl http://...` | No | No |
| `curl -k https://...` | Yes | No |
| `curl --cacert ... https://...` | Yes | Yes, if verification succeeds |

### Lab 7 — Mengamati TLS handshake

```bash
openssl s_client \
  -connect 127.0.0.1:8443 \
  -servername tls.lab.test \
  -CAfile "$CERT_DIR/root-ca.crt" \
  -verify_hostname tls.lab.test \
  -verify_return_error -brief < /dev/null
```

Expected output (example):

```text
CONNECTION ESTABLISHED
Protocol version: TLSv1.3
Ciphersuite: TLS_AES_256_GCM_SHA384
Peer certificate: CN = tls.lab.test
Verification: OK
```

| Option | Function |
|---|---|
| `-connect` | Destination IP and port |
| `-servername` | SNI |
| `-CAfile` | CA trust anchor |
| `-verify_hostname` | Certificate identity check |
| `-verify_return_error` | Fail on verification errors |
| `-brief` | Connection summary |

Force TLS 1.2 or 1.3 (if supported):

```bash
curl -v --tlsv1.2 --tls-max 1.2 \
  --cacert "$CERT_DIR/root-ca.crt" https://tls.lab.test:8443/products

curl -v --tlsv1.3 --tls-max 1.3 \
  --cacert "$CERT_DIR/root-ca.crt" https://tls.lab.test:8443/products
```

### Lab 8 — Mengamati encrypted dan unencrypted traffic

Terminal 1 — client-facing traffic:

```bash
sudo tcpdump -i lo -nn -A 'tcp port 8443'
```

Terminal 2 — upstream traffic:

```bash
sudo tcpdump -i lo -nn -A \
  'tcp port 9101 or tcp port 9102 or tcp port 9103'
```

Terminal 3 — request:

```bash
curl --cacert "$CERT_DIR/root-ca.crt" https://tls.lab.test:8443/products
```

```text
Port 8443: TLS records (binary data)
    |
    v
Nginx: Decrypt and process HTTP
    |
    v
Port 9101/9102/9103: HTTP plaintext
    GET /products HTTP/1.1
    Host: tls.lab.test
    X-Forwarded-Proto: https
```

`tcpdump -A` menampilkan representasi ASCII payload, bukan decoder TLS penuh. Sebagian metadata TLS handshake, seperti SNI biasa, dapat terlihat; HTTP request line, headers dan body tidak seharusnya terlihat dalam plaintext pada jalur TLS. Upstream HTTP dapat terbaca. Capture hanya traffic lab sendiri dan jangan menggunakan credential nyata. Hentikan capture dengan `Ctrl+C`.

### Lab 9 — HTTP to HTTPS redirect

Tambahkan server block berikut di luar HTTPS server block pada `tls-termination-lab`:

```nginx
server {
    listen 127.0.0.1:8083;
    server_name tls.lab.test;
    return 308 https://tls.lab.test:8443$request_uri;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -i http://tls.lab.test:8083/products
```

Expected:

```http
HTTP/1.1 308 Permanent Redirect
Location: https://tls.lab.test:8443/products
```

Follow redirect:

```bash
curl -i -L --cacert "$CERT_DIR/root-ca.crt" \
  http://tls.lab.test:8083/products
```

Jika tanpa `/etc/hosts`, tambahkan `--resolve tls.lab.test:8083:127.0.0.1` dan `--resolve tls.lab.test:8443:127.0.0.1` pada command tersebut.

Redirect bukan upgrade koneksi TCP yang sama. Client membuat request baru ke HTTPS endpoint. Redirect tidak melindungi data yang sudah dikirim melalui HTTP pertama. Status 308 mempertahankan method dan body saat redirect diikuti; gunakan dengan mempertimbangkan perilaku aplikasi.

### Lab 10 — TLS Termination dan Load Balancing

Pastikan ketiga backend aktif dengan bobot sama. Perintah menggunakan `jq` jika tersedia (`sudo apt install jq` jika diperlukan; atau baca JSON lengkap dengan menghilangkan pipe).

```bash
for i in $(seq 1 6); do
    curl -fsS --cacert "$CERT_DIR/root-ca.crt" \
      https://tls.lab.test:8443/products \
      | jq '{instance, local_port, socket_encrypted, backend_protocol, x_forwarded_proto}'
done
```

Expected fragment (instance order may vary):

```json
{
  "instance": "backend-b",
  "local_port": 9102,
  "socket_encrypted": false,
  "backend_protocol": "http",
  "x_forwarded_proto": "https"
}
```

TLS Termination dan Load Balancing berjalan bersamaan: Nginx menangani TLS, memproses HTTP dan memilih instance. Round Robin ideal membagikan request secara merata ketika semua backend sehat; runtime state dan traffic lain pada shared upstream dapat memengaruhi urutannya.

### Lab 11 — Mengamati TLS access log

Buat file pada konteks `http` (Ubuntu standar menyertakan `conf.d/*.conf` di sana):

```bash
sudo nano /etc/nginx/conf.d/tls-lab-log.conf
```

```nginx
log_format tls_lab_log
    '$remote_addr '
    '"$request" '
    'scheme=$scheme '
    'tls=$ssl_protocol '
    'cipher=$ssl_cipher '
    'sni=$ssl_server_name '
    'session_reused=$ssl_session_reused '
    'status=$status '
    'upstream=$upstream_addr '
    'upstream_status=$upstream_status '
    'request_time=$request_time';
```

Ubah `access_log` pada HTTPS server block:

```nginx
access_log /var/log/nginx/tls-lab.access.log tls_lab_log;
```

```bash
sudo nginx -t && sudo systemctl reload nginx
sudo tail -f /var/log/nginx/tls-lab.access.log
```

Kirim request dari terminal lain. Expected output (satu baris aktual):

```text
127.0.0.1 "GET /products HTTP/1.1" scheme=https tls=TLSv1.3 cipher=TLS_AES_256_GCM_SHA384 sni=tls.lab.test session_reused=. status=200 upstream=127.0.0.1:9101 upstream_status=200 request_time=0.002
```

| Variable | Function |
|---|---|
| `$ssl_protocol` | TLS version |
| `$ssl_cipher` | Cipher suite |
| `$ssl_server_name` | Client SNI |
| `$ssl_session_reused` | `r` for resumed session, `.` otherwise |
| `$upstream_addr` | Selected upstream endpoint(s) |
| `$upstream_status` | Upstream response status(es) |
| `$request_time` | Request processing time |

Handshake yang gagal sebelum HTTP request mungkin tidak menghasilkan HTTP access log. Periksa error log dan output `openssl s_client` untuk investigasi TLS.

## 10. Connection reuse dan session resumption

Dua mekanisme ini berbeda:

```text
Connection reuse:
TCP connection + TLS handshake
   |-- HTTP request 1
   |-- HTTP request 2
   +-- HTTP request 3

Session resumption:
TCP connection 1 -> Full TLS handshake -> HTTP -> Close
                         |
                         | Session information / ticket
                         v
TCP connection 2 -> Resumed TLS handshake -> HTTP -> Close
```

| Aspect | Connection reuse | TLS session resumption |
|---|---|---|
| New TCP connection | No | Yes (HTTPS over TCP) |
| New TLS handshake | No | Yes, using resumption |
| Benefit | Avoid opening connection again | Reduce handshake cost |

`ssl_session_cache shared:TLSLAB:10m;` dan `ssl_session_timeout 10m;` berhubungan dengan TLS session state. Session tickets juga dapat digunakan tergantung versi TLS dan konfigurasi.

Eksperimen connection reuse:

```bash
curl -v --cacert "$CERT_DIR/root-ca.crt" \
  https://tls.lab.test:8443/products \
  https://tls.lab.test:8443/products
```

Perhatikan informasi `Re-using existing ... connection` (pesan aktual bisa berbeda). Dua request menggunakan satu koneksi jika server/client mengizinkan reuse. Upstream selection tetap dapat memilih instance berbeda untuk tiap HTTP request.

Untuk melihat contoh session resumption TLS 1.2:

```bash
openssl s_client -connect 127.0.0.1:8443 \
  -servername tls.lab.test -CAfile "$CERT_DIR/root-ca.crt" \
  -verify_hostname tls.lab.test -verify_return_error \
  -tls1_2 -reconnect < /dev/null
```

Perhatikan `New` dan `Reused` pada output. Hasil bergantung dukungan session resumption dari client dan server. Ini membuka koneksi baru; berbeda dari HTTP keep-alive. TLS 1.3 mempunyai mekanisme session tickets/PSK yang berbeda.

## 11. TLS re-encryption pada production

Untuk upstream melalui jaringan yang tidak tepercaya atau ketika kebijakan keamanan membutuhkan enkripsi, Nginx dapat membangun koneksi TLS baru ke backend. Backend harus menjadi HTTPS server, menggunakan misalnya `node:https` untuk JavaScript, dengan certificate dan private key yang sesuai.

Contoh konseptual (bukan konfigurasi yang dapat langsung digunakan pada backend HTTP lab):

```nginx
upstream secure_backend {
    server 10.0.0.11:9443;
    server 10.0.0.12:9443;
}

server {
    # Client-facing HTTPS configuration omitted
    location / {
        proxy_pass https://secure_backend;
        proxy_ssl_server_name on;
        proxy_ssl_name backend.internal;
        proxy_ssl_verify on;
        proxy_ssl_trusted_certificate /etc/nginx/tls/backend-ca.crt;
    }
}
```

Asumsikan certificate tiap backend mencakup `DNS:backend.internal` dan CA chain dapat diverifikasi menggunakan CA file tersebut. Gunakan private key terpisah untuk setiap backend sesuai kebijakan identitas. Sesuaikan chain dan verification depth bila perlu. `proxy_ssl_verify` default-nya off; jangan hanya mengganti `http` menjadi `https` tanpa mengaktifkan verifikasi certificate upstream.

```text
Client verifies Nginx identity           Nginx verifies backend identity
             |                                         |
Client === TLS connection 1 === Nginx === TLS connection 2 === Backend
```

Untuk mutual TLS (mTLS), client juga dapat membuktikan identitas menggunakan certificate miliknya. Itu berbeda dari server-authenticated TLS pada lab ini dan belum dipraktikkan.

## 12. Konfigurasi akhir

File `/etc/nginx/conf.d/tls-lab-log.conf`:

```nginx
log_format tls_lab_log
    '$remote_addr '
    '"$request" '
    'scheme=$scheme '
    'tls=$ssl_protocol '
    'cipher=$ssl_cipher '
    'sni=$ssl_server_name '
    'session_reused=$ssl_session_reused '
    'status=$status '
    'upstream=$upstream_addr '
    'upstream_status=$upstream_status '
    'request_time=$request_time';
```

File `/etc/nginx/sites-available/tls-termination-lab`:

```nginx
# product_backend is defined once in the active load-balancer configuration.

server {
    listen 127.0.0.1:8083;
    server_name tls.lab.test;

    return 308 https://tls.lab.test:8443$request_uri;
}

server {
    listen 127.0.0.1:8443 ssl;
    server_name tls.lab.test;

    ssl_certificate /etc/nginx/tls/tls-lab/server.crt;
    ssl_certificate_key /etc/nginx/tls/tls-lab/server.key;
    ssl_protocols TLSv1.2 TLSv1.3;

    ssl_session_cache shared:TLSLAB:10m;
    ssl_session_timeout 10m;

    access_log /var/log/nginx/tls-lab.access.log tls_lab_log;
    error_log /var/log/nginx/tls-lab.error.log;

    location / {
        proxy_pass http://product_backend;
        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_connect_timeout 2s;
        proxy_read_timeout 30s;
        proxy_next_upstream error timeout;
        proxy_next_upstream_tries 3;
    }
}
```

Jika konfigurasi Load Balancer akan dinonaktifkan, pindahkan definisi `product_backend` ke file konfigurasi bersama dalam konteks `http` (misalnya `conf.d/product-backend.conf`) terlebih dahulu. Pastikan hanya satu definisi aktif. Jangan mendefinisikan nama yang sama di beberapa file.

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -i -L --cacert "$CERT_DIR/root-ca.crt" \
  http://tls.lab.test:8083/products
```

## 13. Troubleshooting

| Error | Likely cause | What to check |
|---|---|---|
| `Could not resolve host` | Name resolution | `/etc/hosts`, `getent`, `--resolve` |
| `Connection refused` | No listener | `ss -ltnp`, service status |
| `Address already in use` | Conflicting bind | Identify listener and config |
| `Unable to get local issuer certificate` | Unknown CA or incomplete chain | `--cacert`, issuer, chain |
| Certificate hostname mismatch | SAN does not match URL hostname/IP | `openssl x509 -ext subjectAltName` |
| `Certificate has expired` | Expired leaf or CA | `openssl x509 -noout -dates` |
| `Permission denied` | Cannot read certificate/key | File and parent directory permissions, service policy |
| `Key values mismatch` | Key and certificate do not match | Compare public key fingerprints |
| `Wrong version number` | HTTPS sent to HTTP listener, or other TLS protocol issue | Endpoint and TLS configuration |
| `502 Bad Gateway` | Upstream connection or response failure | Node.js listener, Nginx error log |
| `504 Gateway Timeout` | Upstream timeout | Backend logs, timeout settings |

Commands:

```bash
sudo nginx -t
sudo nginx -T
sudo systemctl status nginx
sudo journalctl -u nginx -n 30
sudo ss -ltnp '( sport = :8443 or sport = :9101 or sport = :9102 or sport = :9103 )'
sudo tail -n 20 /var/log/nginx/tls-lab.error.log
```

```bash
openssl x509 -in "$CERT_DIR/server.crt" -noout \
  -subject -issuer -dates -ext subjectAltName

openssl verify -CAfile "$CERT_DIR/root-ca.crt" \
  -purpose sslserver -verify_hostname tls.lab.test "$CERT_DIR/server.crt"

openssl s_client -connect 127.0.0.1:8443 \
  -servername tls.lab.test -CAfile "$CERT_DIR/root-ca.crt" \
  -verify_hostname tls.lab.test -verify_return_error -brief < /dev/null
```

Mental model:

```text
Failed request
  |-- Name resolution?        -> getent / --resolve
  |-- TCP connection?         -> ss / tcpdump
  |-- TLS handshake?          -> openssl s_client
  |-- Certificate validation? -> openssl verify / curl -v
  |-- HTTP routing?           -> curl -i / nginx -T
  +-- Upstream failure?       -> nginx error log / Node.js logs
```

Jangan langsung menyimpulkan certificate bermasalah hanya karena HTTPS gagal. Identifikasi layer yang gagal terlebih dahulu. Jangan membagikan output konfigurasi atau log yang mengandung rahasia tanpa menyuntingnya.

## 14. Certificate renewal, penyimpanan, dan cleanup

### 14.1 Jika certificate expired

Pada lab, leaf certificate berlaku 30 hari dan Root CA 365 hari sejak dibuat. Periksa masa berlaku aktual:

```bash
openssl x509 -in "$CERT_DIR/server.crt" -noout -dates
openssl x509 -in "$CERT_DIR/root-ca.crt" -noout -dates
```

Cek apakah leaf akan kedaluwarsa dalam 7 hari (604800 detik):

```bash
openssl x509 -in "$CERT_DIR/server.crt" -noout -checkend 604800
```

Jika CA masih valid dan key server tidak bocor, secara teknis certificate dapat diperbarui menggunakan CSR/key pair yang masih sesuai. Untuk latihan rotasi key, buat key pair baru dan CSR baru; terbitkan leaf baru dengan CA yang sama. Jangan mengganti CA tanpa alasan karena client yang mempercayai CA lama harus memperbarui trust anchor jika CA diganti.

Gunakan direktori staging terpisah supaya certificate lama tidak tertimpa sebelum pasangan baru diverifikasi. Ulangi signing dan verification pada Lab 3 untuk file baru. Pastikan hostname cocok, private key dan certificate berpasangan, serta chain masih valid. Deploy kedua file yang cocok ke `/etc/nginx/tls/tls-lab/` dan jalankan `sudo nginx -t && sudo systemctl reload nginx`. Untuk deployment production, gunakan proses rotasi terkoordinasi/otomatis dengan rollback dan perlindungan key.

### 14.2 Lokasi dan permission

| Location | Purpose |
|---|---|
| Project `web-server/certs/` | Certificate generation and issuance files |
| `/etc/nginx/tls/tls-lab/` | Deployed server certificate and key |
| `/etc/nginx/sites-available/` | Stored Nginx configuration |
| `/etc/nginx/sites-enabled/` | Active configuration selection |

Private key sebaiknya memiliki permission `600`; direktori rahasia dapat menggunakan `700`. Root CA key tidak perlu disalin ke Nginx. Pada production, CA signing key perlu pengelolaan yang jauh lebih ketat daripada contoh lab.

Tambahkan ke `.gitignore` di root repository (jika belum ada):

```gitignore
# TLS private keys and local CA serial state
*.key
*.srl
```

Jangan commit private key dengan nama atau ekstensi lain juga. `.gitignore` hanya berlaku pada file yang belum dilacak. Periksa file tracked:

```bash
cd /home/dipaferdian/works/personal/engineering-labs
git ls-files -- 'web-server/certs/*'
```

Jika key pernah dikomit, sekadar menghapus file atau menambah `.gitignore` tidak menghapusnya dari Git history. Perlakukan key yang telah terpapar sesuai risiko, rotasi key/certificate (dan CA bila CA key terpapar), serta tangani history/remote repository dengan hati-hati.

### 14.3 Menonaktifkan lab tanpa menghapus certificate

Jika sudah selesai, nonaktifkan symlink TLS saja:

```bash
sudo unlink /etc/nginx/sites-enabled/tls-termination-lab
sudo nginx -t && sudo systemctl reload nginx
```

Jalankan `unlink` hanya jika path itu memang symlink lab. File di `sites-available` dan certificate tetap ada. Jangan menonaktifkan upstream bersama bila lab Load Balancer masih memerlukannya. Hentikan process Node.js hanya jika tidak digunakan oleh lab lain. Hapus mapping `/etc/hosts` yang ditambahkan khusus untuk lab jika tidak diperlukan lagi. Root CA tidak dipasang secara global dalam lab ini, sehingga tidak perlu mengubah trust store OS.

## 15. Struktur project dan mental model

```text
/home/dipaferdian/works/personal/engineering-labs/
  web-server/
    certs/
      root-ca.key       # CA secret signing key
      root-ca.crt       # Client trust anchor
      root-ca.srl       # Serial state
      server.key        # Server private key
      server.csr        # Certificate signing request
      server.ext        # Certificate extensions
      server.crt        # Signed server certificate

~/load-balancer-lab/
  app.js                # Node.js HTTP backend

/etc/nginx/
  conf.d/
    tls-lab-log.conf
  tls/tls-lab/
    server.crt
    server.key
  sites-available/
    load-balancer-lab
    tls-termination-lab
  sites-enabled/
    load-balancer-lab -> ../sites-available/load-balancer-lab
    tls-termination-lab -> ../sites-available/tls-termination-lab

/var/log/nginx/
  tls-lab.access.log
  tls-lab.error.log
```

Struktur di atas adalah target lab, bukan hasil inspeksi filesystem laptopmu. File yang sudah ada dan lokasi backend bisa berbeda.

### End-to-end mental model

```text
Client: https://tls.lab.test:8443/products
  |
  v
Name resolution -> 127.0.0.1
  |
TCP connection 1 -> Nginx :8443
  |
TLS handshake
  |-- SNI: tls.lab.test
  |-- Nginx presents server.crt
  |-- Client verifies CA signature using root-ca.crt
  |-- Client verifies hostname and validity
  |-- Nginx proves possession of server.key
  +-- Key agreement derives symmetric traffic keys
  |
Encrypted HTTP request
  |
NGINX TLS TERMINATION
  |-- Decrypt data
  |-- HTTP Virtual Host selection
  |-- Location selection
  |-- Forwarding headers (X-Forwarded-Proto: https)
  +-- Load balancing: select product_backend member
  |
TCP connection 2 -> Node.js :9101 / :9102 / :9103
  |
HTTP request -> Application logic -> HTTP response
  |
Nginx encrypts response using client-facing TLS traffic keys
  |
Client receives HTTPS response
```

Diagram menunjukkan full handshake secara konseptual, bukan urutan semua pesan wire protocol. Koneksi dan session dapat digunakan kembali.

## 16. Checklist dan referensi

- [ ] Lab 1 — Persiapan environment dan upstream
- [ ] Lab 2 — Membuat atau memeriksa Local Root CA
- [ ] Lab 3 — Membuat atau memverifikasi server certificate dan key pair
- [ ] Lab 4 — Menyiapkan Node.js backend
- [ ] Lab 5 — Deploy certificate dan konfigurasi Nginx
- [ ] Lab 6 — Certificate verification dan HTTPS request
- [ ] Lab 7 — Mengamati TLS handshake
- [ ] Lab 8 — Membandingkan encrypted dan plaintext traffic
- [ ] Lab 9 — HTTP to HTTPS redirect
- [ ] Lab 10 — TLS Termination dan Load Balancing
- [ ] Lab 11 — Mengamati TLS access log
- [ ] Memahami fungsi semua file certificate dan kapan masing-masing digunakan
- [ ] Memahami perbedaan certificate signature, CSR signature, dan TLS handshake signature
- [ ] Memahami connection reuse, session resumption, dan re-encryption
- [ ] Memastikan private key tidak ikut Git

### Summary

| Component | Mental model |
|---|---|
| Web Server | How should I serve this request? |
| Virtual Host | Which website configuration should I select? |
| Reverse Proxy | Where should I forward this request? |
| Load Balancer | Which backend instance should I select? |
| TLS Termination | Where does the client-facing TLS connection end? |

```text
root-ca.key -> Signs certificate
root-ca.crt -> Establishes client trust
server.key  -> Proves server identity
server.csr  -> Requests certificate issuance
server.ext  -> Defines certificate extensions
server.crt  -> Presents signed server identity
root-ca.srl -> Tracks certificate serial state
```

Next topic: **CDN, WAF, and Caching**.

### Official documentation

- [Nginx — Configuring HTTPS servers](https://nginx.org/en/docs/http/configuring_https_servers.html)
- [Nginx — HTTP SSL module](https://nginx.org/en/docs/http/ngx_http_ssl_module.html)
- [Nginx — HTTP proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [OpenSSL documentation](https://docs.openssl.org/)
- [OpenSSL — genpkey](https://docs.openssl.org/3.0/man1/openssl-genpkey/)
- [OpenSSL — req](https://docs.openssl.org/3.0/man1/openssl-req/)
- [OpenSSL — x509](https://docs.openssl.org/3.0/man1/openssl-x509/)
- [OpenSSL — verify](https://docs.openssl.org/3.0/man1/openssl-verify/)
- [OpenSSL — X.509 extensions](https://docs.openssl.org/3.0/man5/x509v3_config/)
- [curl — TLS certificate verification](https://curl.se/docs/sslcerts.html)
- [Node.js — HTTP module](https://nodejs.org/api/http.html)
- [RFC 8446 — TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446)

### Lab scope

Lab ini menggunakan Local Root CA, loopback, port nonstandar, dan Node.js tanpa framework. Tidak dimaksudkan sebagai konfigurasi production lengkap. Output yang ditampilkan adalah ilustrasi hasil yang diharapkan; PID, cipher suite, source port, instance order, dan runtime state aktual dapat berbeda. Tidak ada perubahan yang dilakukan pada laptop atau repository pengguna dari dokumen ini.

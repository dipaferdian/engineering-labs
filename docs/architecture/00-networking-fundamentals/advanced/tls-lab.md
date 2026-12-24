# TLS Lab — Nginx, Node.js dan OpenSSL


> **Referensi:** gunakan saat problem membutuhkan detail ini; tidak wajib dibaca atau dihafal berurutan.


> Pendalaman opsional. Prerequisite: [0.15-tls.md](../0.15-tls.md).
> Lab A–D berurutan dan berbagi certificate/configuration; gunakan direktori terisolasi. Tidak perlu menjalankan seluruh lab sekaligus.

## Status verifikasi dari dokumen asal

**Scope:** contoh utama menggunakan HTTPS melalui TCP (HTTP/1.1 dan HTTP/2), full certificate-based handshake TLS 1.3 dengan ECDHE, Linux, Nginx, dan Node.js built-in modules. Mekanisme PSK, HelloRetryRequest, mTLS, QUIC, dan early data dibahas sebagai variasi, bukan langkah wajib pada setiap koneksi. Contoh output lab adalah ekspektasi, bukan hasil pengujian pada mesin pembaca. Saat dokumen dibuat, generation dan verification certificate, syntax konfigurasi Nginx Lab A, serta request HTTPS melalui reverse proxy ke Node.js HTTP telah diuji pada environment terisolasi dengan port alternatif; backend melaporkan `encrypted:false`. Source code HTTPS juga lolos `node --check`. Lab B–D, packet capture, dan session resumption belum diuji end-to-end dalam environment tersebut.

Status tersebut adalah riwayat dari dokumen sumber, bukan pengujian ulang atau konfirmasi pengguna.

Baca [TLS architecture](tls-architecture.md) dan [TLS internals](tls-internals.md) sebelum lab.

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

**Keputusan lab:** contoh arsitektur sebelumnya menggunakan port 443 dan konfigurasi sistem `/etc/nginx`. Praktik di bawah memakai port 8443 pada loopback dengan instance Nginx terpisah, supaya tidak mengganggu service Nginx yang sudah berjalan. Certificate yang sebelumnya dibuat di `systems-infrastructure/web-server/certs` tetap dapat digunakan jika key, SAN, CA dan masa berlaku sesuai. Kita menggunakan certificate baru di direktori terisolasi agar tidak menimpa file lama. Tidak perlu memasang private root CA secara global; curl dan OpenSSL menerima trust anchor per command.

```bash
# Pilih folder baru; jangan timpa folder lab yang sudah ada.
cd systems-infrastructure/web-server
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

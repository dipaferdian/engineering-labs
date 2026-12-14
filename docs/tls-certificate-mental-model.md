# TLS Certificate — Mental Model dan Lab Praktik

Materi: Web Server / Nginx / TLS Termination. Fokus: memahami input, output, fungsi dan cara kerja setiap komponen sebelum menjalankan command. Contoh menggunakan Ubuntu, OpenSSL dan backend Node.js (jika sudah tersedia).

## 1. Masalah yang diselesaikan TLS

HTTP tidak memberikan kerahasiaan, integritas atau autentikasi server pada transport. HTTPS adalah HTTP yang dilindungi TLS. TLS memberikan autentikasi server, integritas dan kerahasiaan komunikasi. Certificate bukan alat yang secara langsung mengenkripsi seluruh HTTP request; certificate mengikat identitas server dengan public key agar autentikasi dapat dilakukan.

## 2. Istilah dasar

| Istilah | Input | Output / fungsi |
|---|---|---|
| Key generation | Randomness yang aman | Private key dan public key terkait |
| Hash | Data | Digest; perubahan data mengubah digest dengan probabilitas sangat tinggi |
| Signing | Data + private key | Digital signature |
| Signature | Hasil signing | Bukti kriptografis yang dapat diverifikasi |
| Verification | Data + signature + public key | Valid atau invalid |
| Validation | Certificate, chain, trust store, hostname, waktu, kebijakan | Keputusan apakah certificate dapat diterima |
| Encryption | Plaintext + encryption key | Ciphertext |
| Decryption | Ciphertext + decryption key | Plaintext |
| Authentication | Bukti identitas dan penguasaan key | Identitas pihak yang terautentikasi |

Signature adalah tanda tangan digital, bukan proses validasi. Signature bukan sekadar hash; hash saja dapat dihitung ulang oleh siapa pun. Algoritma signing memakai private key. Algoritma verification menggunakan public key. Jangan menganggap signing sebagai enkripsi menggunakan private key: RSA-PSS, ECDSA dan EdDSA mempunyai mekanisme masing-masing.

```text
Signing:       Sign(private_key, data) -> signature
Verification:  Verify(public_key, data, signature) -> true / false
```

Signature valid membuktikan bahwa data cocok dengan tanda tangan dari pemegang private key yang terkait (dengan asumsi algoritma aman dan key tidak bocor). Signature valid tidak otomatis membuktikan bahwa identitas pemegang key dipercaya.

## 3. File dan tanggung jawab

| File | Dibuat dari | Digunakan untuk | Lokasi / akses |
|---|---|---|---|
| server.key | Random key generation | Menandatangani TLS handshake dan CSR | Server; rahasia |
| server.pub | server.key | Memverifikasi signature server | Publik; file opsional |
| server.csr | Subject, public key, extensions yang diminta, signature server | Permintaan penerbitan | CA saat issuance; bukan runtime Nginx |
| rootCA.key | Random key generation terpisah | Signing root certificate dan certificate yang diterbitkannya | CA; rahasia, bukan Nginx |
| rootCA.crt | CA public key, identitas, extensions CA, self-signature | Trust anchor dan verification signature CA | Client trust store |
| server.ext | Konfigurasi penerbitan | SAN, basic constraints, key usage, EKU | CA/lab; bukan runtime |
| server.crt | Public key dan identitas dari CSR, kebijakan CA dan signature CA | Autentikasi identitas domain | Server, dikirim ke client; publik |
| fullchain.pem | Server certificate + intermediate certificate(s) | Membantu client membangun chain | Nginx; publik; root biasanya tidak disertakan |

## 4. Apa isi server.crt?

X.509 certificate berisi tiga komponen utama: TBSCertificate (data yang ditandatangani), signatureAlgorithm, dan signatureValue. TBSCertificate berisi serial number, issuer, subject, validity, subject public key info, dan extensions seperti SAN (Subject Alternative Name), basic constraints, key usage, dan extended key usage.

```text
server.crt
  |-- TBSCertificate
  |     |-- Subject / SAN: tls-lab.local
  |     |-- Issuer: Engineering Lab Root CA
  |     |-- Validity / serial number / extensions
  |     `-- Server public key
  |-- Signature algorithm
  `-- Signature value (dibuat dengan CA private key)
```

Tidak ada server private key atau CA private key di dalam certificate. Nama issuer bukan bukti keaslian; signature harus diverifikasi. PEM adalah encoding teks (Base64 dengan header/footer), bukan enkripsi.

## 5. Bagaimana file-file tersebut berhubungan?

```text
server.key -> server public key -> server.csr
     |                                 |
     `---- signing CSR ----------------'
                                       |
rootCA.key -> rootCA.crt                |
     |              |                  |
     `---- CA signing + issuer info + CSR + extensions
                              |
                              v
                          server.crt
```

CSR tidak otomatis menjadi certificate. CA memeriksa CSR, menentukan identitas dan extensions yang boleh diterbitkan, membentuk TBSCertificate, kemudian menandatanganinya. CSR signature membuktikan penguasaan key pemohon, tetapi tidak membuktikan kontrol atas domain. Public CA melakukan domain validation terpisah (misalnya ACME HTTP-01 atau DNS-01).

## 6. Lab A — digital signature tanpa certificate

Gunakan folder baru agar certificate lab yang sedang digunakan tidak tertimpa. Jalankan command dalam shell yang sama.

```bash
mkdir -p ~/tls-signature-lab
cd ~/tls-signature-lab
umask 077
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out demo.key
openssl pkey -in demo.key -pubout -out demo.pub
printf 'hello TLS\n' > message.txt
openssl dgst -sha256 -sign demo.key -out message.sig message.txt
openssl dgst -sha256 -verify demo.pub -signature message.sig message.txt
```

Expected: `Verified OK`. `demo.key` menghasilkan signature; `demo.pub` memeriksanya. Signature disimpan sebagai data binary dalam `message.sig`, tidak mengubah atau mengenkripsi `message.txt`.

Ubah pesan, tanpa membuat signature baru:

```bash
printf 'hello TLS modified\n' > modified.txt
openssl dgst -sha256 -verify demo.pub -signature message.sig modified.txt
```

Expected: `Verification failure` (exit status nonzero). Public key yang salah juga akan gagal. Inilah prinsip integrity yang digunakan pada certificate.

## 7. Lab B — membuat Root CA dan server certificate

Contoh sederhana: root langsung menandatangani leaf certificate. Pada produksi biasanya root dijaga offline dan intermediate CA yang melakukan issuance.

### Langkah 1 — membuat CA private key

```bash
mkdir -p ~/tls-certificate-lab
cd ~/tls-certificate-lab
umask 077
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out rootCA.key
```

Input: secure randomness. Output: `rootCA.key`. Digunakan untuk signing. Jangan distribusikan key ini ke client, Nginx, atau Git.

### Langkah 2 — membuat root certificate

```bash
openssl req -new -x509 -key rootCA.key -sha256 -days 3650 \
  -subj '/CN=Engineering Lab Root CA' \
  -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
  -addext 'keyUsage=critical,keyCertSign,cRLSign' \
  -out rootCA.crt
```

Input: CA private key dan identitas CA. Output: certificate yang berisi CA public key dan self-signature. CA:TRUE mengizinkan peran CA; pathlen:0 membatasi subordinate CA dalam contoh ini. Root menjadi dipercaya karena client memilihnya sebagai trust anchor, bukan semata-mata karena self-signature valid.

### Langkah 3 — membuat server private key

```bash
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out server.key
openssl pkey -in server.key -pubout -out server.pub
```

Server key berbeda dari CA key. `server.pub` hanya untuk observasi; tidak wajib bagi Nginx. Public key dapat diturunkan dari private key, tetapi kebalikannya tidak praktis dilakukan dengan algoritma dan ukuran key yang aman.

### Langkah 4 — membuat dan memverifikasi CSR

```bash
openssl req -new -key server.key -sha256 \
  -subj '/CN=tls-lab.local' \
  -addext 'subjectAltName=DNS:tls-lab.local' \
  -out server.csr
openssl req -in server.csr -noout -text -verify
```

Input: server private key, domain. Output: CSR dengan public key, informasi yang diminta dan signature server. `-verify` memeriksa self-signature CSR. CA tidak membutuhkan server private key.

### Langkah 5 — menentukan extensions

```bash
cat > server.ext <<'EXT'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=DNS:tls-lab.local
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer
EXT
```

CA:FALSE berarti leaf bukan CA. digitalSignature mengizinkan penggunaan key untuk signing; serverAuth menentukan tujuan autentikasi TLS server. SAN merupakan identitas DNS yang diperiksa HTTPS client. Jangan menyalin extension CSR tanpa kebijakan CA.

### Langkah 6 — CA menerbitkan server.crt

```bash
openssl x509 -req -in server.csr \
  -CA rootCA.crt -CAkey rootCA.key -CAcreateserial \
  -out server.crt -days 90 -sha256 -extfile server.ext
```

| Parameter | Fungsi |
|---|---|
| -req / -in | Input berupa CSR |
| -CA | Certificate CA, menyediakan identitas penerbit |
| -CAkey | Private key CA untuk signing |
| -CAcreateserial | Membuat file serial bila belum ada |
| -out | Lokasi certificate hasil issuance |
| -days | Masa berlaku |
| -sha256 | Hash algorithm untuk signing RSA pada lab ini |
| -extfile | Extensions certificate yang ditetapkan CA |

OpenSSL memverifikasi CSR, membentuk data certificate dan menandatanganinya dengan CA private key. Tidak perlu memasukkan `server.key` karena public key sudah ada dalam CSR. `server.crt` bukan CSR yang hanya diganti ekstensi.

### Langkah 7 — memeriksa hasil

```bash
openssl x509 -in server.crt -noout -text
openssl x509 -in server.crt -noout -subject -issuer -dates
openssl verify -CAfile rootCA.crt -purpose sslserver \
  -verify_hostname tls-lab.local server.crt
```

Expected: `server.crt: OK`. Verifikasi signature adalah bagian dari validasi certificate. Perintah ini memakai trust anchor eksplisit, memeriksa chain, waktu, tujuan dan hostname; bukan simulasi lengkap semua kebijakan browser.

Bandingkan public key dari tiga sumber:

```bash
openssl pkey -in server.key -pubout | openssl dgst -sha256
openssl req -in server.csr -noout -pubkey | openssl dgst -sha256
openssl x509 -in server.crt -noout -pubkey | openssl dgst -sha256
```

Ketiganya harus menghasilkan digest sama. Yang di-hash adalah public key PEM yang diekspor OpenSSL, bukan seluruh file.

Negative test:

```bash
openssl verify -CAfile rootCA.crt -purpose sslserver \
  -verify_hostname wrong.local server.crt
```

Expected: hostname mismatch. Signature tetap valid, tetapi certificate tidak cocok dengan hostname.

## 8. Certificate chain dan trust anchor

```text
Server certificate (server public key)
    | signature diverifikasi dengan issuer public key
    v
Intermediate CA certificate (intermediate public key)
    | signature diverifikasi dengan root public key
    v
Root CA certificate (trusted secara lokal oleh client)
```

Root CA lab menandatangani server langsung, jadi tidak ada intermediate. Pada Public CA, root public certificate biasanya telah disertakan oleh OS/browser atau trust store aplikasi; CA mengelola root dan intermediate private key. Root tidak menjadi dipercaya hanya karena dikirim oleh server. Intermediate dikirim agar client dapat membangun chain sampai root yang dipercaya.

## 9. Apa yang dilakukan Nginx saat TLS handshake?

Tiga signature berbeda:

| Tahap | Signer | Verification key | Tujuan |
|---|---|---|---|
| CSR | Server private key | Server public key dalam CSR | Bukti penguasaan key pemohon |
| Issuance | Issuer CA private key | Issuer CA public key | Mengikat identitas server dengan public key |
| TLS 1.3 handshake | Server private key | Server public key dalam leaf certificate | Membuktikan server yang sedang terhubung menguasai key |

Alur TLS 1.3 yang disederhanakan, untuk full handshake autentikasi server dengan ephemeral (EC)DHE:

```text
Client                                  Nginx
  | --- ClientHello + key share -------> |
  | <-- ServerHello + key share -------- |
  |     Derive handshake traffic keys    |
  | <-- EncryptedExtensions ------------ |
  | <-- Certificate + chain ------------ |
  | <-- CertificateVerify -------------- | server.key menandatangani konteks handshake
  | <-- Finished ----------------------- |
  | Validate chain, hostname, validity   |
  | Verify CertificateVerify & Finished  |
  | --- Finished ----------------------> |
  | <== Protected HTTP application data =>|
```

CertificateVerify memakai konteks TLS dan transcript hash. Signature CA bersifat tetap selama certificate itu digunakan; handshake signature terikat pada handshake tertentu. Client dan server menggunakan key exchange dan key derivation untuk menghasilkan symmetric traffic keys; HTTP data dilindungi dengan authenticated encryption (misalnya AES-GCM atau ChaCha20-Poly1305). Server certificate/private key bukan session traffic key. Detail urutan dapat berbeda untuk resumption, PSK dan client authentication.

## 10. Setup Nginx dan client: file mana yang dipasang?

Contoh server block (gunakan site lab yang sesuai, jangan membuat konfigurasi duplikat jika sudah ada). Backend Node.js diasumsikan berjalan di loopback port 3000.

```bash
sudo install -d -m 700 /etc/nginx/tls/tls-lab
sudo install -m 644 server.crt /etc/nginx/tls/tls-lab/server.crt
sudo install -m 600 server.key /etc/nginx/tls/tls-lab/server.key
```

```nginx
server {
    listen 443 ssl;
    server_name tls-lab.local;
    ssl_certificate /etc/nginx/tls/tls-lab/server.crt;
    ssl_certificate_key /etc/nginx/tls/tls-lab/server.key;
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

`ssl_certificate`: Nginx memuat certificate publik yang akan diberikan ke client. `ssl_certificate_key`: Nginx memuat private key untuk membuktikan identitasnya dalam handshake. Key tidak dikirim melalui jaringan. Pada lab ini root menandatangani langsung sehingga cukup server.crt; untuk Public CA gunakan fullchain.pem.

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Test tanpa mengubah trust store sistem dan tanpa DNS lokal:

```bash
curl --cacert rootCA.crt --resolve tls-lab.local:443:127.0.0.1 https://tls-lab.local/
openssl s_client -connect 127.0.0.1:443 -servername tls-lab.local \
  -CAfile rootCA.crt -verify_hostname tls-lab.local -verify_return_error </dev/null
```

`--cacert`: memberi trust anchor untuk satu command; `--resolve`: memetakan hostname ke IP untuk command tersebut. Jangan gunakan `-k` sebagai solusi trust. Untuk percobaan trust store Ubuntu (opsional), hanya tambahkan root yang kamu kontrol:

```bash
sudo install -m 644 rootCA.crt /usr/local/share/ca-certificates/engineering-lab-root.crt
sudo update-ca-certificates
```

Hapus trust setelah lab bila tidak diperlukan:

```bash
sudo rm /usr/local/share/ca-certificates/engineering-lab-root.crt
sudo update-ca-certificates --fresh
```

Beberapa browser/aplikasi menggunakan trust store sendiri. Jangan instal root CA private key. Jangan commit private keys ke Git.

Untuk menginspeksi certificate yang sudah kamu buat sebelumnya (tanpa mengubahnya):

```bash
openssl x509 -in /home/dipaferdian/works/personal/engineering-labs/web-server/certs/server.crt -noout -text
```

## 11. Jika menggunakan Public CA / production

Contoh: domain publik yang mengarah ke VPS dengan Nginx. Certbot mengotomatisasi private key dan CSR, membuktikan kontrol domain melalui ACME, mendapatkan signed certificate serta chain, dan dapat mengatur Nginx dan renewal.

```bash
sudo certbot --nginx -d example.com
```

Gunakan domain sendiri dan pastikan DNS serta akses jaringan untuk metode challenge benar. Nginx memakai `fullchain.pem` dan `privkey.pem`. Root dan intermediate CA private key dikelola CA; root certificate dipercaya melalui trust store client. Jika memakai managed TLS (load balancer, hosting, CDN), penyedia bisa mengelola certificate, key dan renewal.

## 12. Mental model akhir

```text
Key generation -> CSR -> CA validation -> CA signing -> server.crt
server.crt + server.key -> TLS server
root trust + chain + hostname + proof of private key -> server authentication
key exchange + key derivation -> traffic keys -> encrypted HTTP
```

Ingat: certificate menunjukkan identitas yang dikaitkan CA dengan public key; signature adalah bukti digital; verification memeriksa bukti itu; validation menentukan apakah certificate dapat diterima; TLS handshake membuktikan penguasaan key dan membangun koneksi yang aman.

## Referensi

- OpenSSL x509: https://docs.openssl.org/master/man1/openssl-x509/
- PKIX certificate and path validation: https://www.rfc-editor.org/rfc/rfc5280
- TLS 1.3, CertificateVerify dan key schedule: https://www.rfc-editor.org/rfc/rfc8446.html ; https://www.rfc-editor.org/info/rfc9846/

Catatan: dokumentasi ini merupakan materi tambahan mandiri, bukan perubahan langsung terhadap file lab lama yang tidak tersedia dalam konteks. Lab memakai CA langsung, RSA, dan nama domain lokal sebagai contoh; konfigurasi produksi dapat berbeda.

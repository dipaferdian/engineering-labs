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

## 10. Struktur Konfigurasi Nginx di Ubuntu

Nginx membaca konfigurasi dari file, kemudian menggunakan konfigurasi yang telah dimuat untuk menjalankan web server. File konfigurasi dan process Nginx yang sedang berjalan adalah dua hal berbeda.

### 10.1. File utama dan directive `include`

Pada instalasi paket Nginx standar Debian/Ubuntu, struktur konfigurasi umumnya seperti berikut:

```text
/etc/nginx/
    ├── nginx.conf
    ├── mime.types
    ├── conf.d/
    ├── sites-available/
    └── sites-enabled/
```

| File / Directory | Fungsi |
|---|---|
| `nginx.conf` | File konfigurasi utama Nginx |
| `mime.types` | Pemetaan ekstensi file ke MIME type |
| `conf.d/` | Tempat menyimpan konfigurasi tambahan |
| `sites-available/` | Tempat menyimpan file konfigurasi website yang tersedia |
| `sites-enabled/` | Tempat memilih konfigurasi website yang akan disertakan |

Pada konfigurasi standar Ubuntu, di dalam blok `http` biasanya terdapat:

```nginx
include /etc/nginx/conf.d/*.conf;
include /etc/nginx/sites-enabled/*;
```

Directive `include` memerintahkan Nginx membaca file konfigurasi lain yang cocok dengan path atau pola tersebut. Periksa konfigurasi aktual karena struktur ini bisa berbeda pada instalasi lain.

```bash
# Inspect the main configuration
cat /etc/nginx/nginx.conf

# Test and display the complete configuration from disk
sudo nginx -T
```

`nginx -T` menampilkan konfigurasi yang dibaca dari filesystem saat perintah dijalankan, bukan jaminan bahwa konfigurasi tersebut sudah diterapkan pada process yang sedang berjalan.

### 10.2. Mengapa ada `sites-available` dan `sites-enabled`?

Tujuannya adalah **memisahkan tempat penyimpanan konfigurasi dari pemilihan konfigurasi yang digunakan**.

```text
sites-available/                   sites-enabled/
    website-a  <--------------------- website-a (symlink)
    website-b                         (no symlink)
    website-c  <--------------------- website-c (symlink)
                                            ↑
                                      nginx.conf
                                      include sites-enabled/*;
```

Dalam contoh ini, konfigurasi `website-a` dan `website-c` disertakan oleh Nginx. Konfigurasi `website-b` tetap tersimpan tetapi tidak disertakan melalui `sites-enabled`.

- **Available:** file konfigurasi tersedia, terlepas dari status penggunaannya.
- **Enabled:** file konfigurasi dipilih untuk disertakan ketika Nginx memuat konfigurasi.

Status enabled pada filesystem belum berarti konfigurasi sudah aktif pada process Nginx. Perubahan perlu dimuat melalui reload atau start/restart yang berhasil.

### 10.3. Apa itu symbolic link?

**Symbolic link (symlink)** adalah file khusus yang menyimpan referensi berupa path menuju file atau direktori lain. Secara sederhana, mirip shortcut.

```bash
# Create a symbolic link (target must already exist)
sudo ln -s /etc/nginx/sites-available/web-server-lab \
    /etc/nginx/sites-enabled/web-server-lab
```

```text
sites-enabled/web-server-lab
            │
            │ symbolic link
            ▼
sites-available/web-server-lab
            │
            └── Original configuration content
```

Ketika Nginx membuka path di `sites-enabled`, sistem operasi mengikuti symlink menuju file aslinya. Tidak ada proses penyalinan atau sinkronisasi isi file.

| Symbolic link (`ln -s`) | Copy (`cp`) |
|---|---|
| Menunjuk ke path file asli | Membuat file salinan terpisah |
| Perubahan pada file asli dapat dibaca melalui link | Perubahan file asli tidak otomatis mengubah salinan |
| Satu sumber isi konfigurasi | Dua file yang dapat memiliki isi berbeda |

Untuk memeriksa link:

```bash
ls -l /etc/nginx/sites-enabled/
readlink /etc/nginx/sites-enabled/web-server-lab
realpath /etc/nginx/sites-enabled/web-server-lab
```

### 10.4. Mengapa perubahan di `sites-available` ikut terlihat di `sites-enabled`?

Misalnya file asli awalnya memiliki directive:

```nginx
listen 127.0.0.1:8080;
```

Kemudian file asli diubah menjadi:

```nginx
listen 0.0.0.0:8080;
```

Kedua path dapat digunakan untuk membaca isi konfigurasi yang sama selama symlink masih menunjuk ke file asli:

```bash
cat /etc/nginx/sites-available/web-server-lab
cat /etc/nginx/sites-enabled/web-server-lab
```

Namun, process Nginx masih menggunakan konfigurasi yang sebelumnya berhasil dimuat. Agar perubahan berlaku:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

```text
Edit original file
        ↓
New content available through symbolic link
        ↓
nginx -t: validate configuration
        ↓
Reload: read and apply configuration
        ↓
Running Nginx uses new configuration (if successful)
```

`nginx -t` memvalidasi konfigurasi, tetapi tidak menerapkan perubahan. `reload` meminta Nginx membaca ulang konfigurasi; jika konfigurasi baru gagal diterapkan, Nginx umumnya tetap menggunakan konfigurasi lama. Periksa listener aktual menggunakan `ss` setelah reload.

### 10.5. Mengaktifkan dan menonaktifkan konfigurasi

Mengaktifkan konfigurasi berarti membuat file tersebut disertakan dalam konfigurasi Nginx. Menonaktifkan konfigurasi berarti berhenti menyertakannya, **bukan menghapus file konfigurasi asli**.

```bash
# Enable a site: create the link if it does not already exist
sudo ln -s /etc/nginx/sites-available/web-server-lab \
    /etc/nginx/sites-enabled/web-server-lab
sudo nginx -t && sudo systemctl reload nginx
```

```bash
# Verify the entry is a symbolic link before removing it
ls -l /etc/nginx/sites-enabled/web-server-lab

# Disable a site: remove only the symbolic link
sudo unlink /etc/nginx/sites-enabled/web-server-lab
sudo nginx -t && sudo systemctl reload nginx
```

Setelah symlink dihapus, file `/etc/nginx/sites-available/web-server-lab` tetap ada. Konfigurasi tidak lagi disertakan melalui link tersebut, selama tidak ada directive `include` lain yang membacanya.

```text
BEFORE DISABLE                  AFTER DISABLE
sites-available/                sites-available/
    web-server-lab                  web-server-lab
          ↑
          │ symlink
sites-enabled/                  sites-enabled/
    web-server-lab                  (no lab link)
```

Perlu dibedakan: menonaktifkan satu server block tidak berarti menghentikan seluruh service Nginx. Server block lain tetap dapat melayani request, termasuk pada port yang sama jika memang dikonfigurasi demikian.

### 10.6. Mengapa tidak langsung membaca `sites-available`?

Bisa. Nginx tidak mewajibkan dua folder tersebut. Secara konsep, kita dapat menggunakan:

```nginx
include /etc/nginx/sites-available/*;
```

Jika pola ini dipakai, semua file yang cocok akan disertakan. Untuk menonaktifkan satu konfigurasi tanpa menghapusnya, kita perlu memindahkan file keluar dari pola `include`, mengubah daftar file yang disertakan, atau menjadikan isi server block sebagai komentar.

| Langsung membaca `sites-available` | Menggunakan `sites-enabled` |
|---|---|
| Semua file yang cocok dengan pola include dibaca | Hanya file yang dipilih melalui folder enabled yang dibaca |
| Perlu mekanisme tambahan untuk menyimpan konfigurasi nonaktif | Konfigurasi nonaktif dapat tetap berada di folder available |
| Tidak memerlukan symlink | Symlink memudahkan enable/disable tanpa mengubah file asli |

Contoh alternatif yang juga valid adalah menyimpan konfigurasi langsung di `conf.d/` dan menyertakannya dengan `include /etc/nginx/conf.d/*.conf;`, atau menulis server block di dalam blok `http` pada `nginx.conf`.

Jangan menambahkan include `sites-available/*` bersamaan dengan include `sites-enabled/*` tanpa memastikan tidak ada konfigurasi ganda. Untuk lab ini, pertahankan konvensi standar Ubuntu.

**Mental model:**

```text
sites-available  → What configurations do we have?
sites-enabled    → Which configurations should we load?
Symbolic Link    → Reference to original configuration
include          → Read selected configuration files
nginx -t         → Validate configuration on disk
reload           → Apply configuration to running Nginx
```

## 11. Lab Praktik Web Server dengan Nginx

Lab ini menggunakan Nginx native di Ubuntu, HTTP tanpa TLS, dan satu website statis pada `127.0.0.1:8080`. Tidak perlu DNS server tambahan atau Docker. Jalankan pada lingkungan lab sendiri; periksa konfigurasi yang sudah ada agar tidak mengganggu layanan lain.

### 11.1. Service dan process

Jika belum terpasang:

```bash
sudo apt update
sudo apt install nginx
```

```bash
systemctl status nginx
ps -ef | grep '[n]ginx'
sudo ss -ltnp | grep nginx
```

Master process membaca konfigurasi dan mengelola worker process. Worker process menangani koneksi dan request. Paket Nginx Ubuntu bisa langsung menjalankan service dengan listener default; periksa hasil `ss` dan jangan membuka layanan ke jaringan bersama tanpa kebutuhan.

### 11.2. Membuat document root dan resource

Pastikan direktori berikut memang khusus untuk lab sebelum menulis file.

```bash
sudo mkdir -p /var/www/web-server-lab

sudo tee /var/www/web-server-lab/index.html > /dev/null <<'HTML'
<!DOCTYPE html>
<html>
<head>
    <title>Web Server Lab</title>
    <link rel="stylesheet" href="/style.css">
</head>
<body>
    <h1>Hello from Nginx</h1>
    <a href="/about.html">About</a>
</body>
</html>
HTML

sudo tee /var/www/web-server-lab/about.html > /dev/null <<'HTML'
<h1>About Page</h1>
HTML

sudo tee /var/www/web-server-lab/style.css > /dev/null <<'CSS'
body { font-family: Arial, sans-serif; margin: 40px; }
CSS
```

**Document root** merupakan direktori yang digunakan Nginx untuk membentuk path filesystem dari URI sesuai konfigurasi.

### 11.3. Membuat dan mengaktifkan konfigurasi

Periksa apakah port `8080` sudah digunakan:

```bash
sudo ss -ltnp '( sport = :8080 )'
```

Jika sudah ada listener yang tidak terkait lab, pilih port kosong dan sesuaikan contoh berikut. Jika konfigurasi `web-server-lab` sudah ada, periksa isinya sebelum mengedit; tidak perlu membuat symlink kedua.

```bash
sudo nano /etc/nginx/sites-available/web-server-lab
```

```nginx
server {
    listen 127.0.0.1:8080;

    root /var/www/web-server-lab;
    index index.html;

    access_log /var/log/nginx/web-server-lab.access.log;
    error_log /var/log/nginx/web-server-lab.error.log;

    location / {
        try_files $uri $uri/ =404;
    }
}
```

| Directive | Fungsi |
|---|---|
| `server {}` | Mendefinisikan server block |
| `listen` | Menentukan alamat dan port listener |
| `root` | Menentukan document root |
| `index` | Menentukan file index untuk request direktori |
| `location` | Menentukan konfigurasi penanganan URI |
| `try_files` | Memeriksa keberadaan file atau direktori, atau menghasilkan 404 jika tidak cocok |
| `access_log` | Mencatat HTTP request |
| `error_log` | Mencatat error Nginx |

```bash
# Create the link only if it does not already exist
sudo ln -s /etc/nginx/sites-available/web-server-lab \
    /etc/nginx/sites-enabled/web-server-lab

sudo nginx -t && sudo systemctl reload nginx
```

Jika Nginx belum berjalan, gunakan `sudo nginx -t && sudo systemctl start nginx` sebagai pengganti reload. Tidak perlu menonaktifkan konfigurasi website default jika tidak ada konflik listener.

```bash
sudo ss -ltnp '( sport = :8080 )'
```

Listener yang diharapkan adalah `127.0.0.1:8080`.

### 11.4. Mengamati HTTP request dan response

```bash
curl -i http://127.0.0.1:8080/
curl -i http://127.0.0.1:8080/about.html
curl -i http://127.0.0.1:8080/style.css
curl -i http://127.0.0.1:8080/not-found.html
```

| Request path | File yang dicari/dilayani | Status yang diharapkan |
|---|---|---|
| `/` | `/var/www/web-server-lab/index.html` | `200 OK` |
| `/about.html` | `/var/www/web-server-lab/about.html` | `200 OK` |
| `/style.css` | `/var/www/web-server-lab/style.css` | `200 OK` |
| `/not-found.html` | File tidak tersedia | `404 Not Found` |

```text
GET /about.html
        ↓
Nginx: root /var/www/web-server-lab
        ↓
/var/www/web-server-lab/about.html
        ↓
Read file → HTTP 200 OK + HTML
```

HTTP path bukan otomatis path filesystem; konfigurasi web server menentukan pemetaannya.

### 11.5. Mengamati log dan traffic

Di terminal pertama:

```bash
sudo tail -f /var/log/nginx/web-server-lab.access.log
```

Di terminal kedua, ulangi beberapa request `curl` sebelumnya. Perhatikan source IP, method, path, dan status code pada log. Untuk melihat error log:

```bash
sudo tail -f /var/log/nginx/web-server-lab.error.log
```

Tidak setiap response 404 menghasilkan entri error log, khususnya dengan `try_files`.

Jika `tcpdump` tersedia, jalankan di terminal terpisah:

```bash
sudo tcpdump -i lo -nn -A 'tcp port 8080'
```

Kemudian ulangi `curl`. Karena lab menggunakan HTTP tanpa TLS, isi HTTP dapat terlihat pada packet capture. Hentikan `tail` atau `tcpdump` dengan `Ctrl+C`.

### 11.6. Eksperimen bind address

Pada jaringan pribadi/lab yang dikelola sendiri, kamu dapat menguji perbedaan tiga bentuk `listen`:

| Directive | Listener IPv4 |
|---|---|
| `listen 127.0.0.1:8080;` | Loopback saja |
| `listen 192.168.8.100:8080;` | Alamat lokal tertentu (contoh; ganti dengan IP aktual) |
| `listen 0.0.0.0:8080;` | Semua alamat IPv4 lokal yang sesuai |

```bash
ip -br -4 addr
sudo nano /etc/nginx/sites-available/web-server-lab
sudo nginx -t && sudo systemctl reload nginx
sudo ss -ltnp '( sport = :8080 )'
```

Ubah satu directive `listen` pada satu waktu. Coba akses melalui loopback dan alamat IP Wi-Fi yang aktual. Akses dari perangkat lain bergantung pada firewall, routing, dan kebijakan jaringan. Jangan menggunakan wildcard bind pada jaringan bersama untuk eksperimen ini; kembalikan ke `listen 127.0.0.1:8080;` dan reload setelah selesai.

### 11.7. Eksperimen enable dan disable

Dengan konfigurasi loopback yang berfungsi, hapus symlink lab (setelah memastikan bahwa entry tersebut benar-benar symbolic link):

```bash
ls -l /etc/nginx/sites-enabled/web-server-lab
sudo unlink /etc/nginx/sites-enabled/web-server-lab
sudo nginx -t && sudo systemctl reload nginx
ls -l /etc/nginx/sites-available/web-server-lab
sudo ss -ltnp '( sport = :8080 )'
curl -v http://127.0.0.1:8080/
```

File asli masih ada. Jika tidak ada konfigurasi lain yang memakai endpoint itu, listener lab akan berhenti menerima koneksi baru dan `curl` biasanya menghasilkan `Connection refused`. Aktifkan kembali dengan membuat symlink dan reload sebagaimana dijelaskan pada bagian 10.5.

### 11.8. Service lifecycle (opsional)

Hanya jika Nginx tidak digunakan oleh layanan lain, coba `sudo systemctl stop nginx`, lalu amati `ss` dan `curl`. Jalankan kembali dengan `sudo systemctl start nginx` setelah memastikan `sudo nginx -t` berhasil.

| Kondisi | TCP connection | HTTP response |
|---|---|---|
| Listener tersedia, file tersedia | Berhasil | `200 OK` |
| Listener tersedia, file tidak ditemukan | Berhasil | `404 Not Found` |
| Tidak ada listener dan koneksi ditolak | Gagal | Tidak ada |

**Target pemahaman lab:** dapat menjelaskan hubungan process, listener, konfigurasi, symbolic link, document root, HTTP response, dan access log. Semua output di atas adalah hasil yang diharapkan, bukan hasil eksekusi pada laptopmu.

## 12. Mental Model End-to-End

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

## 13. Ringkasan Konsep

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

## 14. Topik Berikutnya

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

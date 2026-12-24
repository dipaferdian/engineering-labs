# Backend Runtime, Process & Production Service

## Problem — Source code sudah di server, mengapa API belum berjalan?

**Skenario ilustratif:** sebuah aplikasi Node.js sudah di-clone ke VPS. File `server.js` tersedia, tetapi client tidak dapat mengakses API. Setelah developer menjalankan `node server.js`, API dapat diakses. Ketika process dihentikan dengan `Ctrl+C`, API kembali tidak dapat diakses.

Masalah berikutnya: bagaimana membuat aplikasi tetap tersedia tanpa bergantung pada terminal developer, serta dapat dijalankan kembali setelah kegagalan atau reboot?

**Pertanyaan pemantik:** jika source code masih ada di disk, mengapa menghentikan process dapat membuat API tidak tersedia? Apa yang seharusnya bertanggung jawab menjalankan kembali process tersebut?

### Core — Mental model

- **What:** program adalah kode yang tersimpan; process adalah instance program yang sedang berjalan; service adalah functionality yang tersedia bagi pengguna atau sistem lain.
- **Why:** keberadaan file tidak membuat operating system otomatis mengeksekusi program atau membuka listening socket.
- **How:** runtime mengeksekusi program di dalam process. Application server membuka listening socket; kernel menangani resource dan network I/O. Service manager mengelola lifecycle process.
- **Relationship:** Nginx meneruskan HTTP request, sedangkan systemd mengelola process. Keduanya memiliki tanggung jawab berbeda.

```text
Program di disk
    | execution melalui runtime (mis. Node.js)
    v
Process (PID) ---- dikelola oleh systemd
    | membuka listening socket
    v
HTTP service <---- Nginx (jika digunakan) <---- Client
```

### Peta belajar

| Level | Fokus |
|---|---|
| Core | Bedakan program, runtime, process, socket, service, dan service manager. |
| Practice | Temukan penyebab service tidak tersedia dengan `ps`, `ss`, `curl`, dan log. |
| Reference | Rails/Puma, npm, unit systemd, alternatif process management, native executable dan static frontend. |

### Practice — Diagnosis awal

| Tahap | Penerapan pada skenario |
|---|---|
| Symptom | API tidak dapat diakses meskipun source code tersedia. |
| Hypothesis | Process belum berjalan, berhenti, atau tidak membuka socket pada alamat/port yang diharapkan. |
| Evidence | Periksa process dengan `ps`, socket dengan `ss -lntp`, lalu uji upstream secara langsung dengan `curl`. Jika dikelola systemd, periksa status dan journal. |
| Root cause | Belum dapat ditentukan sebelum ada evidence; process yang tidak aktif berbeda dari process aktif yang gagal listen. |
| Fix | Jalankan aplikasi atau perbaiki penyebab kegagalannya; gunakan service manager untuk mengelola lifecycle. |
| Verification | Pastikan process dan socket tersedia serta HTTP response sesuai harapan. |

### Lab opsional — Process vs listening socket

Gunakan contoh `server.js` pada bagian 2 di lingkungan Linux lokal, bukan service production. Pastikan port 3000 belum dipakai. Prediksi terlebih dahulu apakah file, PID, dan listening socket akan tetap tersedia setelah process dihentikan.

```bash
# Terminal A
node server.js
```

```bash
# Terminal B — catat observasi sebelum dan setelah Ctrl+C di terminal A
ls -l server.js
ps aux | grep '[n]ode server.js'
ss -lntp 'sport = :3000'
curl -i http://127.0.0.1:3000/
```

Eksperimen ini membandingkan keadaan program di disk dengan process dan socket. `curl` saja tidak cukup untuk menentukan root cause; korelasikan dengan hasil `ps` dan `ss`. Tidak ada output aktual yang diasumsikan, dan lab belum dianggap selesai sebelum observasi dikonfirmasi.

## Deep reference — Materi teknis (bagian 1–9)

Bagian berikut mempertahankan penjelasan dan konfigurasi dari dokumentasi sebelumnya.

## 1. Konsep dasar

Deployment backend bukan sekadar menempatkan source code di server. Program harus dieksekusi agar menjadi process yang dapat menyediakan service.

  -----------------------------------------------------------------------------------------------------------
  Konsep                              Pengertian
  ----------------------------------- -----------------------------------------------------------------------
  Program                             Kode atau executable yang tersimpan di disk.

  Runtime                             Environment yang mengeksekusi program, seperti Node.js atau Ruby.

  Process                             Instance program yang sedang berjalan dan memiliki PID.

  Application server                  Komponen yang menerima request dan menjalankan aplikasi.

  Service                             Functionality yang disediakan sistem melalui satu atau lebih process.

  Service manager                     Komponen yang mengelola lifecycle process.
  -----------------------------------------------------------------------------------------------------------

``` text
Source Code / Artifact
        |
        v
     Execution
        |
        v
   Running Process
        |
        v
   Listening Socket
        |
        v
   Available Service
```

Untuk backend HTTP konvensional, process tetap hidup meskipun tidak ada request. Saat menunggu incoming connection, process tidak harus terus menggunakan CPU. Jika process berhenti, instance tersebut tidak dapat melayani request lagi.

## 2. Node.js

Contoh HTTP server menggunakan built-in module:

``` javascript
const http = require('node:http');

const server = http.createServer((req, res) => {
    res.end('Hello World');
});

server.listen(3000, '127.0.0.1');
```

Menjalankan aplikasi:

``` bash
node server.js
```

Operating system membuat process Node.js. Runtime mengeksekusi JavaScript, sementara kernel menyediakan resource seperti CPU, memory, dan socket.

### Node.js vs npm

Node.js adalah runtime, sedangkan npm adalah package manager dan script runner.

``` json
{
    "scripts": {
        "start": "node server.js"
    }
}
```

`npm start` menjalankan script `node server.js`. npm bukan komponen yang mengeksekusi business logic. npm tidak wajib tersedia saat runtime jika seluruh dependency dan artifact sudah tersedia dan aplikasi dijalankan langsung dengan Node.js.

## 3. Ruby on Rails

Pada development, Rails biasanya dijalankan dengan:

``` bash
rails s
# Sama dengan rails server
```

Pada Rails modern, perintah tersebut secara default menggunakan Puma sebagai application server.

``` text
Ruby Process
  └── Puma (HTTP application server)
        └── Rails (Rack application)
              └── Routing, Controller, Business Logic
```

Puma membuka listening socket, menerima HTTP request, meneruskan request ke Rails melalui interface Rack, dan mengirimkan response kepada client.

Pada production, Rails juga dapat dijalankan dengan:

``` bash
RAILS_ENV=production bundle exec rails server
```

Atau menjalankan Puma secara langsung:

``` bash
RAILS_ENV=production bundle exec puma -C config/puma.rb
```

`RAILS_ENV=production` memilih environment configuration Rails. `bundle exec` menjalankan command menggunakan dependency yang ditentukan oleh Bundler. Puma tetap berjalan menggunakan Ruby runtime.

Production mode saja tidak otomatis membuat deployment aman atau reliable. Dependency, secrets, database, asset build, dan konfigurasi jaringan juga perlu disiapkan sesuai aplikasi.

## 4. Development vs Production

  Komponen               Node.js            Ruby on Rails
  ---------------------- ------------------ ------------------
  Runtime                Node.js            Ruby
  Dependency manager     npm                Bundler
  Framework (contoh)     Express.js         Rails
  HTTP server            node:http          Puma
  Development (contoh)   npm run dev        rails s
  Production (contoh)    node server.js     bundle exec puma
  Process management     systemd / Docker   systemd / Docker

Perbedaan utama bukan apakah program dijalankan, melainkan bagaimana lifecycle process, configuration, logging, dan recovery dikelola.

## 5. Process management dengan systemd

Menjalankan aplikasi secara manual dari terminal tidak menyediakan automatic restart atau startup saat boot. Di Linux, systemd dapat mengelola aplikasi sebagai service.

Contoh `/etc/systemd/system/node-app.service`:

``` ini
[Unit]
Description=Node.js Application
After=network.target

[Service]
Type=simple
User=deploy
WorkingDirectory=/opt/node-app
Environment=NODE_ENV=production
ExecStart=/usr/bin/node /opt/node-app/server.js
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Contoh `/etc/systemd/system/rails-app.service`:

``` ini
[Unit]
Description=Rails Application
After=network.target

[Service]
Type=simple
User=deploy
WorkingDirectory=/opt/rails-app
Environment=RAILS_ENV=production
ExecStart=/usr/local/bin/bundle exec puma -C config/puma.rb
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Aktifkan salah satu service yang sudah dikonfigurasi:

``` bash
sudo systemctl daemon-reload
sudo systemctl enable --now rails-app
```

-   `enable`: mengatur service agar dimulai saat boot.
-   `--now`: sekaligus memulai service sekarang.
-   `Restart=on-failure`: restart process ketika mengalami kegagalan sesuai kebijakan systemd.

Contoh ini merupakan template, bukan konfigurasi siap deploy. User, executable path, working directory, secrets, dependency, dan port harus disesuaikan. Puma harus berjalan di foreground agar dapat dikelola dengan konfigurasi tersebut.

Alternatif lain adalah PM2 untuk Node.js, Docker dengan restart policy, atau Kubernetes untuk container orchestration.

## 6. Contoh production architecture

``` text
Client / Internet
        |
        | HTTPS :443
        v
Nginx (Reverse Proxy / TLS Termination)
        |
        | HTTP :3000 atau Unix socket
        v
Application Process (Node.js atau Ruby/Puma/Rails)
        |
        v
Database

systemd --> mengelola lifecycle application process
```

Nginx menerima request dan meneruskannya ke application server. systemd mengelola process, bukan meneruskan HTTP request. Nginx bersifat opsional jika fungsi reverse proxy dan TLS sudah ditangani komponen lain.

## 7. Observasi di Linux

``` bash
# Melihat application process
ps aux | grep -E '[n]ode|[p]uma'

# Melihat TCP listening socket dan process pemiliknya
sudo ss -lntp

# Melihat Unix listening socket
sudo ss -lxnp

# Melihat status service
systemctl status rails-app

# Melihat log service secara real-time
journalctl -u rails-app -f

# Menguji HTTP server jika menggunakan port 3000
curl -i http://127.0.0.1:3000/
```

Observasi ini menghubungkan program, PID, listening socket, dan service. Jalankan pada aplikasi yang sudah tersedia; output bergantung pada konfigurasi aktual. Tidak ada hasil eksperimen yang diasumsikan di sini.

## 8. Apakah semua aplikasi membutuhkan runtime eksternal?

  Jenis aplikasi          Contoh execution di production
  ----------------------- ------------------------------------
  Node.js backend         `node server.js`
  Rails backend           `bundle exec puma`
  Java                    `java -jar app.jar`
  Go / Rust               `./server` (native executable)
  Static frontend / SSG   Static file server, misalnya Nginx

Go dan Rust umumnya menghasilkan native executable yang tidak membutuhkan runtime eksternal seperti Node.js atau JVM, tetapi tetap membutuhkan operating system dan mungkin shared libraries.

Static frontend dapat menggunakan Node.js hanya pada build stage:

``` text
Source Code --> npm run build --> dist/ --> Static File Server
```

Jika hasil build sepenuhnya static, Node.js tidak perlu berjalan saat serving. Sebaliknya, backend atau SSR yang mengeksekusi JavaScript di server tetap membutuhkan execution environment.

## 9. Kesimpulan

Production bukan berarti program tidak lagi dijalankan. Production berarti execution dan lifecycle program dikelola secara otomatis, stabil, dan terkontrol.

Nginx, PostgreSQL, Redis, Node.js, dan Rails pada deployment konvensional sama-sama menyediakan service melalui running process. Paket Linux seperti Nginx sering sudah menyertakan konfigurasi service manager, sedangkan aplikasi buatan sendiri biasanya membutuhkan konfigurasi deployment tersendiri.

Konsep terkait untuk dipelajari berikutnya: daemon, process lifecycle, signal, graceful shutdown, socket, systemd, dan container.

## Review — Related concepts dan Active Recall

**Spiral learning:** hubungkan listening socket dengan TCP dan port; hubungkan HTTP request/response dengan process yang menangani request. Materi lanjutan yang relevan adalah signal dan graceful shutdown, lalu auto-deployment (lihat `vps-systemctl-github-webhook.md`).

**Checkpoint diskusi:** tanyakan terlebih dahulu apakah ada pertanyaan mengenai materi yang baru dijelaskan. Bahas pertanyaan tersebut sampai learner siap. Jangan memulai Active Recall sebelum memperoleh respons dan kesiapan learner.

### Active Recall (setelah checkpoint)

1. Mengapa file `server.js` masih ada tetapi API tidak dapat diakses setelah process berhenti?
2. Apa perbedaan tanggung jawab runtime Node.js, npm, systemd, dan Nginx?
3. Jika process terlihat di `ps`, tetapi tidak ada listening socket pada port yang diharapkan, apa hipotesis dan evidence berikutnya?
4. Apa perbedaan menjalankan service sekarang dan mengatur service agar dimulai saat boot?

**Indikator pemahaman:** mampu menjelaskan rantai program → process → socket → service, memprediksi dampak penghentian process, serta memilih evidence yang relevan sebelum menyimpulkan root cause.

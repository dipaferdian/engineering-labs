# VPS, systemctl, dan GitHub Auto-deployment

Dokumentasi dasar Engineering Labs untuk memahami infrastructure deployment aplikasi Node.js di Linux. Fokusnya adalah fungsi setiap komponen dan hubungan antarkomponen, bukan sekadar menghafal perintah.

## Problem — Git push berhasil, mengapa versi aplikasi di VPS tidak berubah?

**Skenario ilustratif:** aplikasi Node.js berjalan di VPS Ubuntu dengan Nginx sebagai reverse proxy. Developer mengirim perubahan ke GitHub melalui `git push`, tetapi client masih menerima response aplikasi versi lama. Developer harus masuk melalui SSH, mengambil perubahan repository, lalu me-restart aplikasi secara manual setiap kali ada update.

Bagaimana mengotomatisasi proses tersebut tanpa memberikan akses root kepada deployment script dan tanpa menerima sembarang request sebagai perintah deployment?

**Pertanyaan pemantik:** jika repository GitHub sudah memiliki commit baru, mengapa source code dan running process di VPS belum tentu ikut berubah? Komponen mana yang memberi notifikasi, mengambil perubahan, dan menjalankan versi baru?

### Core — Mental model

- **What:** auto-deployment adalah rangkaian mekanisme yang mengubah event perubahan repository menjadi pembaruan aplikasi yang berjalan.
- **Why:** repository GitHub, working tree VPS, dan running process memiliki state yang berbeda; `git push` saja tidak menyinkronkan ketiganya.
- **How:** webhook memberi notifikasi, receiver memvalidasi event, deployment script mengambil perubahan melalui Git, dan systemd mengelola restart process.
- **Relationship:** webhook secret mengautentikasi payload yang diterima, sedangkan Deploy Key atau PAT mengautentikasi akses ke repository ketika diperlukan. Nginx meneruskan traffic, bukan menjalankan deployment.

```text
Deployment flow:
Git push -> GitHub -> Webhook -> Nginx -> Receiver :9000
                                             |
                                       validasi event
                                             v
                                         deploy.sh
                                             | git pull
                                             | systemctl --user restart
                                             v
                                      Application :3000

Request flow:
Client -> Nginx -> Application :3000
```

### Peta belajar

| Level | Fokus |
|---|---|
| Core | Perbedaan infrastructure, event notification, authentication, automation script, reverse proxy, dan service management. |
| Practice | Menelusuri commit baru dari GitHub sampai response aplikasi berubah; mendiagnosis kegagalan pada setiap tahap. |
| Reference | Unit systemd, linger, SSH config, PAT, HMAC, deployment script, dan production safeguards. |

### Practice — Diagnosis awal

| Tahap | Penerapan pada skenario |
|---|---|
| Symptom | Git push berhasil, tetapi aplikasi masih memberikan response versi lama. |
| Hypothesis | Webhook tidak sampai atau ditolak, `git pull` gagal, restart gagal, atau request menuju instance yang berbeda. |
| Evidence | Periksa GitHub webhook delivery, journal receiver, commit lokal dengan `git log -1 --oneline`, status application service, dan HTTP response upstream. |
| Root cause | Tentukan tahap pertama yang gagal berdasarkan evidence; HTTP 202 saja tidak membuktikan deployment selesai. |
| Fix | Perbaiki tahap yang gagal, misalnya konfigurasi webhook, credential Git, atau unit service, sesuai hasil diagnosis. |
| Verification | Pastikan commit lokal sesuai commit yang ditargetkan, service aktif, dan response aplikasi menunjukkan versi yang diharapkan. |

### Lab opsional — Apakah source code baru berarti process sudah baru?

Gunakan repository dan service khusus lab. Jangan menjalankan restart pada service production. Prasyarat: application service `webhook-demo.service` sudah tersedia, berjalan, dan memiliki endpoint yang menampilkan versi (misalnya `/version`). Webhook auto-deployment tidak boleh berjalan bersamaan selama eksperimen manual ini.

Prediksi apa yang akan terjadi pada commit lokal, PID, dan HTTP response jika source code diperbarui tetapi process belum di-restart.

```bash
cd ~/apps/webhook-demo
# Catat baseline
git log -1 --oneline
systemctl --user show webhook-demo.service -p MainPID
curl -i http://127.0.0.1:3000/version

# Ambil commit baru yang mengubah response /version
# Gunakan repository lab dengan perubahan yang sudah diketahui.
git pull --ff-only origin main
git log -1 --oneline
systemctl --user show webhook-demo.service -p MainPID
curl -i http://127.0.0.1:3000/version

# Restart, lalu ulangi observasi
systemctl --user restart webhook-demo.service
systemctl --user status webhook-demo.service
systemctl --user show webhook-demo.service -p MainPID
curl -i http://127.0.0.1:3000/version
```

Untuk eksperimen ini, gunakan aplikasi Node.js biasa tanpa hot reload yang membaca versi saat startup; jika versi dibaca dari disk pada setiap request, perilaku dapat berbeda. Jika service belum siap setelah restart, periksa status/log sebelum mengulangi request. Bandingkan tiga keadaan tersebut; jangan menganggap hasil prediksi sebagai hasil eksperimen. Endpoint `/version` merupakan prasyarat tambahan untuk lab, bukan klaim bahwa endpoint itu sudah tersedia di repository asli.

## Deep reference — Materi teknis (bagian 1–9)

Bagian berikut mempertahankan penjelasan dan konfigurasi dari dokumentasi sebelumnya.

## 1. VPS (Virtual Private Server)

### Apa itu?

VPS adalah server virtual yang menyediakan lingkungan komputasi terisolasi, dengan sistem operasi, CPU, RAM, storage, dan network interface. Resource fisiknya dapat digunakan bersama dengan virtual machine lain melalui hypervisor.

### Untuk apa?

- Menjalankan aplikasi dan API tanpa bergantung pada komputer pribadi.
- Menjalankan web server, reverse proxy, database, dan background service.
- Menyediakan lingkungan Linux yang dapat dikelola melalui SSH.

Dalam lab ini, VPS Ubuntu menjadi tempat menjalankan Nginx, aplikasi Node.js pada port 3000, dan webhook receiver pada port 9000.

VPS bukan deployment mechanism. VPS menyediakan lingkungan tempat mekanisme deployment dijalankan. Akses publik juga bergantung pada konfigurasi jaringan, firewall, NAT, atau ingress gateway provider; VPS tidak selalu memiliki public IP khusus.

## 2. systemd dan systemctl

### Apa itu?

**systemd** adalah system and service manager pada Linux. Ia mengelola lifecycle service, termasuk menjalankan, menghentikan, dan me-restart proses.

**systemctl** adalah command-line tool untuk berinteraksi dengan systemd. systemctl bukan runtime Node.js dan bukan reverse proxy.

### Untuk apa?

- Menjalankan aplikasi di background tanpa mempertahankan terminal SSH.
- Mengaktifkan startup otomatis.
- Me-restart aplikasi ketika deployment selesai atau proses mengalami kegagalan, sesuai konfigurasi.
- Memeriksa status service.

### System service vs user service

| Aspek | System service | User service |
|---|---|---|
| Pengelola | System manager | User manager |
| Lokasi unit buatan administrator/user | `/etc/systemd/system/` | `~/.config/systemd/user/` |
| Perintah | `sudo systemctl` | `systemctl --user` |
| Hak akses proses | Sesuai konfigurasi `User=` dan unit | User pemilik manager |

Lab ini menggunakan user service milik `ubuntu`, sehingga deployment script tidak perlu akses root untuk me-restart aplikasi.

### Contoh unit service

File `~/.config/systemd/user/webhook-demo.service`:

```ini
[Unit]
Description=Node.js Application

[Service]
Type=simple
WorkingDirectory=/home/ubuntu/apps/webhook-demo
ExecStart=/home/ubuntu/.nvm/versions/node/v22.24.0/bin/node server.js
Restart=on-failure
RestartSec=3
Environment=NODE_ENV=production

[Install]
WantedBy=default.target
```

Sesuaikan path Node.js dengan `command -v node` dan entry point aplikasi. Systemd tidak otomatis membaca `.bashrc`; jika script membutuhkan `npm` atau `node` melalui PATH, sediakan PATH yang sesuai pada unit tersebut.

### Perintah penting

| Perintah | Fungsi |
|---|---|
| `systemctl --user daemon-reload` | Membaca ulang definisi unit |
| `systemctl --user start webhook-demo` | Menjalankan service |
| `systemctl --user stop webhook-demo` | Menghentikan service |
| `systemctl --user restart webhook-demo` | Menghentikan lalu menjalankan kembali service |
| `systemctl --user enable webhook-demo` | Mengatur startup otomatis |
| `systemctl --user disable webhook-demo` | Menghapus pengaturan startup otomatis |
| `systemctl --user enable --now webhook-demo` | Enable sekaligus start |
| `systemctl --user disable --now webhook-demo` | Disable sekaligus stop |
| `systemctl --user status webhook-demo` | Melihat status service |
| `journalctl --user -u webhook-demo -f` | Mengikuti log secara real-time |

Untuk user service yang harus tetap berjalan tanpa sesi login dan dapat dimulai saat boot, aktifkan linger:

```bash
sudo loginctl enable-linger ubuntu
```

`enable` tidak sama dengan `start`, dan `disable` tidak sama dengan `stop`.

## 3. Deploy Key

### Apa itu?

Deploy Key adalah SSH public key yang didaftarkan pada satu repository GitHub. Private key pasangannya disimpan pada mesin yang membutuhkan akses, misalnya VPS.

### Untuk apa?

Memberikan akses Git ke repository, terutama private repository, tanpa menggunakan credential akun pribadi secara langsung. Deploy Key bersifat read-only secara default; write access dapat diaktifkan jika benar-benar diperlukan.

### Cara kerja

```text
VPS (SSH private key) -- SSH authentication --> GitHub repository
                                                (SSH public key)
```

GitHub memverifikasi bahwa client memiliki private key yang sesuai. Private key tidak dikirimkan ke GitHub.

Contoh membuat key khusus deployment:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/github_deploy -C "vps-deployment"
cat ~/.ssh/github_deploy.pub
```

Tambahkan public key pada GitHub repository → Settings → Deploy keys. Jangan aktifkan write access jika VPS hanya perlu pull.

Contoh `~/.ssh/config`:

```sshconfig
Host github-deploy
    HostName github.com
    User git
    IdentityFile ~/.ssh/github_deploy
    IdentitiesOnly yes
```

Verifikasi host key GitHub terhadap fingerprint resmi sebelum mempercayainya. Uji akses dengan `ssh -T github-deploy` (GitHub tidak menyediakan interactive shell, sehingga exit status nonzero dapat terjadi meski autentikasi berhasil).

Untuk repository lab:

```bash
git remote set-url origin git@github-deploy:dipaferdian/webhook-demo.git
git pull --ff-only origin main
```

Jika menggunakan key dengan passphrase, siapkan mekanisme SSH agent yang tersedia untuk service non-interaktif. Lindungi private key dengan permission yang tepat dan jangan commit ke repository.

Deploy Key tidak memberi tahu VPS bahwa ada commit baru. Ia hanya menyediakan autentikasi akses repository.

## 4. Webhook

### Apa itu?

Webhook adalah mekanisme event notification antarsistem melalui HTTP request. Ketika suatu event terjadi, sistem pengirim mengirim request ke URL yang sudah dikonfigurasi.

### Untuk apa?

GitHub dapat mengirim event `push` ke VPS agar deployment dimulai tanpa polling repository secara berkala.

Contoh endpoint lab:

```text
POST https://<public-domain>/webhook/github
```

Alur:

```text
Git push -> GitHub -> HTTP POST -> Nginx -> Webhook receiver :9000
```

Webhook receiver membaca payload, memverifikasi signature, memeriksa jenis event, repository dan branch, lalu menjalankan deployment script.

### Webhook secret

Webhook secret adalah shared secret antara GitHub dan receiver. GitHub menghasilkan HMAC-SHA256 atas raw request body dan mengirimkannya melalui header `X-Hub-Signature-256`.

Receiver menghitung ulang HMAC menggunakan secret yang sama dan membandingkan signature secara timing-safe. Ini membantu memverifikasi integritas dan autentisitas payload. Gunakan HTTPS untuk melindungi komunikasi, simpan secret di luar repository, dan tangani delivery duplikat serta deployment bersamaan.

Webhook secret bukan Deploy Key dan tidak memberikan akses Git.

Webhook juga tidak otomatis menjalankan `git pull`; kode receiver dan deployment script yang melakukan pekerjaan tersebut.

## 5. Personal Access Token (PAT)

### Apa itu?

Personal Access Token adalah credential yang dibuat oleh pengguna GitHub untuk mengautentikasi akses programmatic atas nama pengguna tersebut, sesuai permission, resource, dan kebijakan yang berlaku.

### Untuk apa?

- Mengakses GitHub API dari script atau aplikasi.
- Mengautentikasi operasi Git melalui HTTPS, misalnya clone atau pull private repository.
- Menjalankan automation yang memerlukan permission tertentu, misalnya membaca repository atau membuat issue.

GitHub menyediakan fine-grained PAT dengan pilihan repository dan permission yang lebih terperinci, serta classic PAT dengan scope yang umumnya lebih luas. Utamakan fine-grained PAT jika mendukung kebutuhan automation.

Contoh akses API (token sudah disediakan secara aman sebagai environment variable):

```bash
curl -H "Authorization: Bearer $GITHUB_TOKEN" https://api.github.com/user
```

Untuk Git melalui HTTPS, token dapat digunakan sebagai pengganti password saat autentikasi. Jangan menaruh token langsung dalam remote URL, source code, atau command history. Gunakan credential manager atau secret storage yang sesuai. Batasi permission, tetapkan expiration, dan revoke token jika bocor.

PAT bukan webhook secret. PAT mengautentikasi akses ke GitHub; webhook secret memverifikasi event yang datang dari GitHub.

## 6. Perbandingan komponen

| Komponen | Jenis | Fungsi |
|---|---|---|
| VPS | Infrastructure | Menyediakan lingkungan server |
| systemd | Service manager | Mengelola lifecycle proses |
| systemctl | CLI | Mengontrol systemd |
| Nginx | Reverse proxy | Meneruskan HTTP traffic |
| Deploy Key | SSH credential | Mengautentikasi akses Git ke satu repository |
| PAT | Token credential | Mengautentikasi akses GitHub API atau Git HTTPS |
| Webhook | Event notification | Memberi tahu receiver ketika event terjadi |
| Webhook secret | Shared secret | Memverifikasi signature payload |
| deploy.sh | Automation script | Mengatur langkah deployment |

Deploy Key dan PAT merupakan alternatif untuk autentikasi Git dalam konteks pull repository. Tidak wajib menggunakan keduanya. Untuk public repository, pull biasanya tidak memerlukan credential.

## 7. Hubungan dalam auto-deployment

```text
Developer
    | git push
    v
GitHub repository
    | HTTPS webhook (push event + signature)
    v
VPS / ingress gateway
    |
    v
Nginx :80
    |-- /                 --> Node.js application :3000
    |-- /webhook/github   --> Node.js webhook receiver :9000
                                   | verify HMAC + event
                                   v
                               deploy.sh
                                   |-- git pull (Deploy Key / PAT jika perlu)
                                   |-- install dependencies jika diperlukan
                                   |-- systemctl --user restart webhook-demo
                                   v
                               Application versi baru
```

Kedua proses Node.js dapat dikelola oleh systemd sebagai unit terpisah. Nginx tidak menjalankan proses Node.js; ia hanya meneruskan request ke listening socket. TLS termination dapat terjadi pada ingress provider atau Nginx, bergantung pada konfigurasi aktual.

Contoh deployment script minimal:

```bash
#!/usr/bin/env bash
set -euo pipefail
cd /home/ubuntu/apps/webhook-demo
git pull --ff-only origin main
# npm ci  # aktifkan jika project memiliki lockfile dan membutuhkan instalasi dependency
systemctl --user restart webhook-demo.service
```

Ini contoh lab, bukan pipeline production lengkap. Untuk production, pertimbangkan deployment lock, build/test, health check, rollback, dan pembatasan akses.

## 8. Observasi dan troubleshooting

```bash
# Status kedua service
systemctl --user status webhook-demo.service webhook-receiver.service

# Listening sockets
sudo ss -lntp | grep -E ':3000|:9000'

# Log receiver
journalctl --user -u webhook-receiver.service -f

# Uji receiver tanpa signature
curl -i -X POST http://127.0.0.1:9000/webhook/github

# Uji aplikasi (jika endpoint tersedia)
curl -i http://127.0.0.1:3000/health

# Periksa error reverse proxy
sudo tail -n 30 /var/log/nginx/error.log
```

| Gejala | Makna / diagnosis awal |
|---|---|
| `EADDRINUSE` | Alamat/port sudah digunakan proses lain; periksa listening socket |
| `Unit ... not found` | Unit tidak ditemukan oleh manager yang dipilih; periksa nama, lokasi, dan daemon-reload |
| HTTP 401 | Dalam receiver lab, signature tidak ada atau tidak valid |
| HTTP 404 | Endpoint atau routing tidak ditemukan |
| HTTP 502 | Gateway gagal memperoleh response valid dari upstream; periksa service dan error log |
| HTTP 202 | Request diterima, bukan bukti deployment telah selesai |

Verifikasi keberhasilan deployment melalui log, `git log -1 --oneline`, status service, dan response aplikasi versi terbaru. Jangan menyimpulkan deployment sukses hanya berdasarkan response webhook.

## 9. Mental model

VPS menyediakan tempat. Nginx mengelola traffic. systemd mengelola proses, dan systemctl mengontrolnya. Webhook memberi sinyal bahwa perubahan terjadi. Deploy Key atau PAT memberikan akses repository ketika diperlukan. Deployment script menghubungkan semua mekanisme tersebut.

## Referensi resmi

- [systemctl manual](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)
- [systemd.service manual](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
- [loginctl manual](https://www.freedesktop.org/software/systemd/man/latest/loginctl.html)
- [GitHub: Managing deploy keys](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys)
- [GitHub: About webhooks](https://docs.github.com/en/webhooks/about-webhooks)
- [GitHub: Validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries)
- [GitHub: Managing personal access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
- [Nginx: Reverse proxy](https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/)

## Review — Related concepts dan Active Recall

**Spiral learning:** hubungkan webhook dengan HTTP request/response dan hubungan Nginx dengan upstream listening socket. Gunakan kembali mental model program → process → socket → service dari `backend-runtime-process-production.md` untuk memahami mengapa `git pull` dan restart adalah dua tindakan berbeda.

**Checkpoint diskusi:** tanyakan terlebih dahulu apakah ada pertanyaan mengenai materi yang baru dijelaskan. Bahas pertanyaan tersebut sampai learner siap. Jangan memulai Active Recall sebelum memperoleh respons dan kesiapan learner.

### Active Recall (setelah checkpoint)

1. Mengapa `git push` tidak otomatis mengubah running process pada VPS?
2. Mengapa webhook secret tidak dapat menggantikan Deploy Key atau PAT?
3. Jika webhook menerima HTTP 202 tetapi aplikasi masih menampilkan versi lama, evidence apa yang akan diperiksa secara berurutan?
4. Apa yang membedakan fungsi Nginx, systemd, systemctl, dan deployment script?

**Indikator pemahaman:** mampu menjelaskan alur auto-deployment tanpa menghafal command, membedakan state repository dan process, serta menemukan tahap kegagalan berdasarkan evidence sebelum melakukan fix.

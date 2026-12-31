# Engineering Labs

Workspace eksplorasi Software Engineering dengan fokus Backend & Infrastructure Engineering.

**Structured Knowledge, Non-linear Learning.** Roadmap adalah peta pengetahuan, bukan urutan belajar wajib. Pertanyaan, pemikiran, observasi, dan masalah engineering menjadi titik awal.

## Navigasi

- [Knowledge Map](docs/knowledge-map.md): domain, hubungan konsep, dan lokasi lab yang tersedia.
- [Learning Approach](docs/learning-approach.md): cara menggunakan workspace tanpa kurikulum linear.
- [Project Instructions](docs/project-instructions.md): instruksi mentor untuk pengaturan Project ChatGPT (salin manual bila diperlukan).
- `labs/`: eksperimen terisolasi, digunakan jika membantu menjawab pertanyaan.
- `projects/`: aplikasi terintegrasi jika kebutuhan nyata muncul; tidak wajib.

## Knowledge Map

| ID | Domain | Lokasi |
|---|---|---|
| 00 | Networking Fundamentals | [`labs/networking/`](labs/networking/) |
| 01 | Linux & Operating System Fundamentals | [`labs/linux/`](labs/linux/) |
| 02 | Containerization & Docker | [`labs/containerization/`](labs/containerization/) |
| 03 | Deployment & CI/CD Fundamentals | [`labs/deployment/`](labs/deployment/) |
| 04 | Programming & Computer Science Fundamentals | [`labs/programming/`](labs/programming/) |
| 05 | Database Fundamentals | [`labs/database/`](labs/database/) |
| 06 | Backend Engineering | [Peta konsep](docs/knowledge-map.md#06--backend-engineering) |
| 07 | System Design Fundamentals | [Peta konsep](docs/knowledge-map.md#07--system-design-fundamentals) |

Nomor hanya identitas kategori. Backend dan System Design sudah bersinggungan dengan HTTP, database, dan deployment labs; folder khusus dapat ditambahkan jika ada implementasi yang membutuhkannya.

## Contoh eksplorasi

**Bagaimana Node.js menangani concurrent requests dengan satu JavaScript thread?**

[Node.js Concurrency Lab](labs/programming/nodejs/concurrency/README.md) menghubungkan Event Loop, timer, HTTP, process, dan dampak blocking terhadap responsiveness. Ini contoh eksplorasi opsional, bukan materi wajib berikutnya.

## Penggunaan dan keamanan

- Jalankan lab dari direktori terkait. Baca manifest, konfigurasi, dan source sebelum menjalankannya; install dependency hanya bila diperlukan.
- Konfigurasi Nginx lama menggunakan path sistem dan memerlukan setup host yang sesuai. Jangan aktifkan semua konfigurasi sekaligus.
- `labs/linux/commands/general.sh` adalah catatan command lama, termasuk penghapusan cache lokal. Jangan menjalankan seluruh file sekaligus.
- TLS lab: jalankan `bash labs/deployment/web-server/certs/generate.sh` dari root untuk membuat sertifikat lokal, lalu sesuaikan path Nginx. Jangan gunakan CA lab untuk production.
- PostgreSQL Compose lama mempublikasikan port 5432 ke interface host dan menggunakan password demo. Gunakan hanya di lingkungan lokal terisolasi; bila perlu ubah binding ke `127.0.0.1:5432:5432` dan hindari mengeksposnya ke jaringan publik.
- HTTP debugging labs dapat menampilkan header/body. Gunakan data dummy, bukan credential atau data pribadi.
- Source lab lama dipertahankan apa adanya. Tidak semua lab merupakan aplikasi siap jalan atau telah diuji end-to-end.

## Migrasi repository

Arsip distribusi ini tidak membawa `.git` atau history lama. Simpan repository asli agar commit history dan remote tetap terjaga. Adopsi file yang berubah melalui branch terpisah, review diff, lalu commit sendiri. Jangan menimpa atau menghapus `.git` repository asli. Private keys yang pernah ter-commit mungkin masih terdapat dalam history lama; tangani rotasi dan history secara terpisah jika diperlukan.

Lihat [CHANGELOG](CHANGELOG.md) untuk perubahan dan batas verifikasi.

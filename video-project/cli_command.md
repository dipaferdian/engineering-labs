# PANDUAN COMMAND — VIDEO PROFIT STUDIO

**Versi:** 1.1 — ditambahkan contoh penggunaan setiap command  
**Sistem:** Ubuntu + Codex Desktop + Remotion + FFmpeg  
**Folder utama:** `video-profit-studio-starter/`  
**Tujuan:** Membuat enam perintah CLI tanpa menghapus konfigurasi, kode, dan data yang sudah ada.

> Paket ini menambahkan *command orchestration*, bukan menggantikan aplikasi Remotion yang seharusnya telah dibangun oleh Codex. Perintah reviewer yang berjalan tanpa `--ai` membuat bukti dan *work order*, bukan melakukan penilaian AI kreatif.

## A. Instalasi sekali saja

1. Pastikan terminal berada di folder proyek yang benar.

```bash
pwd
# .../video-project/video-profit-studio-starter
```

2. Ekstrak berkas ZIP **di folder tersebut**. Tanda `.` artinya direktori saat ini, bukan folder baru.

```bash
unzip -n ~/Downloads/Video-Profit-CLI-Addon.zip -d .
node install.mjs
```

3. Lihat command yang siap dipakai:

```bash
npm run video:status
```

Jika Anda sudah pernah memasang add-on dan ingin memperbarui kodenya, jangan menghapus `.video-profit-cli` secara manual. Audit perubahan dan cadangkan terlebih dahulu; `unzip -n` sengaja tidak menimpa file lama.

## B. Command sehari-hari

| Perintah | Fungsi | Output | Otomatis menjalankan AI? |
|---|---|---|---|
| `npm run video:create -- --topic "..." --project nama` | Membuat metadata dan folder video baru | `data/projects/nama/`, `public/projects/nama/` | Tidak |
| `npm run video:render -- --project nama` | Render menggunakan komposisi Remotion yang **sudah ada dan terpasang** | `output/nama/hook-v0.mp4`, berikutnya v1, dst | Tidak |
| `npm run video:review -- --project nama` | Ekstrak frame, audio diagnostics, metadata MP4 dan dokumen review | `reports/nama/evidence-v0/`, `review-v0.json`, `review-work-order-v0.md` | Tidak, harus dijalankan melalui Codex Desktop (lihat C) |
| `npm run video:fix -- --project nama` | Evaluasi quality gate & buat tugas koreksi | `reports/nama/gate-v0.json`, `fix-work-order-v0.md` | Tidak |
| `npm run video:improve -- --project nama` | Siapkan review dan berhenti jika butuh AI/human | Bukti review nyata, lalu berhenti | Tidak (aman) |
| `npm run video:status -- --project nama` | Menampilkan status tool dan file video | Informasi di terminal | Tidak |

**Mode opsional otomatis:** Tambahkan `--ai` pada `video:review`, `video:fix`, atau `video:improve` jika **Codex CLI** juga sudah terpasang dan Anda menyetujui pemakaian kuota Codex. Contoh:

```bash
npm run video:improve -- --project nama --ai
```

Mode tersebut memakai `codex exec`, bukan pemanggilan API video berbayar. Tetap memerlukan file yang benar-benar sudah dibuat dan akses agent sesuai akun Anda. Jika tidak tersedia, gunakan metode Codex Desktop di bawah. **Codex Desktop dan Codex CLI adalah antarmuka berbeda.**

## B1. Contoh lengkap untuk setiap command

> **Semua perintah di bawah dijalankan dari `video-profit-studio-starter/`, bukan dari `video-profit-cli/`.** Pastikan `pwd` menunjukkan folder proyek utama dan installer CLI sudah selesai dijalankan. Nama proyek yang kita pakai dalam contoh adalah `nokia`. Semua lokasi file output adalah lokasi **yang diharapkan jika perintah berhasil**, bukan bukti bahwa file tersebut sudah ada di komputer Anda.

### 1. `video:create` — Membuat proyek baru

**Contoh: dokumenter Nokia berdurasi 60 detik**

```bash
npm run video:create -- \
  --topic "The Rise and Fall of Nokia" \
  --project nokia \
  --duration 60 \
  --style rise-and-fall
```

**Hasil:** CLI membuat `data/projects/nokia/brief.json`, `asset-manifest.json`, `production.json`, `research.md`, dan folder `public/projects/nokia/{images,clips,narration,music,sfx}/`.

**Yang belum dibuat:** riset faktual lengkap, script terverifikasi, footage, narasi asli, atau video MP4. Anda/Codex masih perlu melengkapinya. Bila `nokia` sudah ada, command ini menolak menimpa proyek lama. Untuk memproduksi lagi, lanjutkan pada proyek yang sama alih-alih menjalankan `video:create` ulang.

**Contoh topik lain:**

```bash
npm run video:create -- \
  --topic "How SpaceX Survived 2008" \
  --project spacex-2008 \
  --duration 30
```

### 2. `video:status` — Memeriksa kesiapan proyek

**Contoh memeriksa proyek Nokia:**

```bash
npm run video:status -- --project nokia
```

**Contoh memeriksa proyek demo:**

```bash
npm run video:status
```

**Hasil:** menampilkan status file penting, keberadaan Remotion/review tools, jumlah MP4 dan versi terbaru, laporan review terakhir bila ada, serta apakah executable Codex CLI terdeteksi. Kata `OK` pada suatu komponen **bukan** berarti kualitas kontennya sudah disetujui. Jika muncul `MISSING`, periksa komponen tersebut sebelum menjalankan tahap terkait.

### 3. `video:render` — Menghasilkan MP4 dari data dan komposisi Remotion

Sebelum render proyek baru seperti Nokia, pastikan penelitian, script, narasi, aset, storyboard, serta komposisi Remotion yang benar sudah tersedia. Berkas `data/projects/nokia/remotion-props.json` perlu dibuat dan didukung oleh komposisi aktual, misalnya:

```json
{
  "projectId": "nokia",
  "projectDataDir": "data/projects/nokia"
}
```

**Contoh render Nokia:**

```bash
npm run video:render -- --project nokia
```

**Hasil yang diharapkan:** `output/nokia/hook-v0.mp4`. Render berikutnya menghasilkan versi baru `hook-v1.mp4`, dan seterusnya; versi lama tidak ditimpa.

**Contoh render demo bawaan:**

```bash
npm run video:render -- --project demo
```

**Hasil yang diharapkan:** `output/demo/hook-v0.mp4` (atau versi berikutnya), jika komposisi demo sudah benar-benar diimplementasikan. Render yang sukses tidak berarti video sudah memiliki voice-over asli atau lisensi footage yang lengkap.

**Jika error `Missing remotion-props.json`:** minta Codex menyiapkan data proyek dan menghubungkannya ke komposisi; jangan menggunakan props `demo` untuk video Nokia.

### 4. `video:review` — Menyiapkan bukti untuk reviewer

Jalankan **setelah MP4 benar-benar ada**.

```bash
npm run video:review -- --project nokia
```

**Hasil yang diharapkan untuk v0:**

```text
reports/nokia/evidence-v0/
reports/nokia/review-v0.json
reports/nokia/review-work-order-v0.md
```

Command tanpa `--ai` hanya mengambil frame, diagnostik audio, dan metadata serta membuat dokumen tugas. **Belum menjalankan penilaian kreatif AI.**

**Lanjutan di Codex Desktop:** kirim prompt ini dalam chat Codex pada proyek yang sama:

> Baca `reports/nokia/review-work-order-v0.md`, `AGENTS.md`, dan `qa-policy.json`. Gunakan `visual_reviewer`, `audio_reviewer`, dan `story_reviewer` yang tersedia untuk menilai bukti dari MP4 yang benar-benar ada. Perbarui `reports/nokia/review-v0.json` hanya berdasarkan bukti; jika narasi, fakta, identitas, atau lisensi belum bisa diperiksa, catat sebagai belum terverifikasi. Jangan memberikan persetujuan final atas nama saya.

**Opsional, hanya jika Codex CLI terpasang:**

```bash
npm run video:review -- --project nokia --ai
```

Mode `--ai` mencoba menjalankan `codex exec` dan dapat memakai kuota Codex. Ini bukan fitur yang otomatis tersedia hanya karena Anda menggunakan Codex Desktop.

### 5. `video:fix` — Memeriksa hasil review dan menyiapkan koreksi

Setelah reviewer benar-benar mengisi `reports/nokia/review-v0.json`:

```bash
npm run video:fix -- --project nokia
```

**Hasil yang diharapkan untuk v0:**

```text
reports/nokia/gate-v0.json
reports/nokia/fix-work-order-v0.md
```

**Arti keputusan gate:**

- `IMPROVE`: ada perbaikan yang didukung bukti; minta `video_fixer` mengerjakan `fix-work-order-v0.md`, lalu render ulang.
- `BLOCKED`: ada bukti, asset, audio, atau perizinan penting yang kurang; lengkapi dahulu, jangan dipaksa lulus.
- `READY_FOR_HUMAN_REVIEW`: pengguna masih harus meninjau hasil sebelum video dianggap final.

**Contoh instruksi Codex Desktop jika gate `IMPROVE`:**

> Baca `reports/nokia/fix-work-order-v0.md`. Sebagai `video_fixer`, perbaiki hanya masalah yang terbukti, pertahankan script dan aset yang telah disetujui, jalankan validasi, dan jelaskan file apa yang berubah. Setelah itu saya akan merender versi baru.

**Opsional dengan Codex CLI:**

```bash
npm run video:fix -- --project nokia --ai
```

Tanpa `--ai`, command **tidak otomatis mengedit video**; ia memeriksa quality gate dan membuat tugas perbaikan. Jika laporan masih template kosong, status wajar adalah `BLOCKED`.

### 6. `video:improve` — Mengorkestrasi siklus review → perbaikan

**Mode aman, digunakan dari Codex Desktop:**

```bash
npm run video:improve -- --project nokia
```

**Hasil:** mempersiapkan bukti review terbaru, kemudian **berhenti** saat membutuhkan penilaian AI atau keputusan manusia. Lanjutkan melalui Codex Desktop menggunakan dokumen work order sebagaimana pada langkah 4–5.

**Mode otomatis opsional, hanya bila Codex CLI tersedia:**

```bash
npm run video:improve -- --project nokia --ai
```

Dalam mode `--ai`, sistem mencoba menjalankan review, quality gate, perbaikan yang diperbolehkan, render versi baru, dan review ulang. **Batas awalnya maksimal tiga iterasi perbaikan**, sesuai kebijakan QA; dapat berhenti lebih awal jika `BLOCKED`, bukti tidak cukup, atau kualitas tidak layak dilanjutkan. Tidak menerbitkan video ke YouTube dan tidak memberi persetujuan manusia secara otomatis.

### 7. Urutan nyata: satu video Nokia dari awal sampai review

```bash
# 1. Jalankan dari folder utama
cd /path/to/video-project/video-profit-studio-starter

# 2. Buat proyek baru (sekali saja)
npm run video:create -- --topic "The Rise and Fall of Nokia" --project nokia --duration 60

# 3. Periksa persiapan awal
npm run video:status -- --project nokia

# 4. Di Codex Desktop: lengkapi riset, script, media, narasi,
#    timing, storyboard, lisensi, dan remotion-props.json.
#    Tahap ini TIDAK otomatis dilakukan oleh video:create.

# 5. Render jika sudah siap
npm run video:render -- --project nokia

# 6. Buat bukti untuk reviewer
npm run video:review -- --project nokia

# 7. Di Codex Desktop: laksanakan review-work-order-v0.md
#    dan perbarui review-v0.json berdasarkan pemeriksaan nyata.

# 8. Jalankan quality gate
npm run video:fix -- --project nokia

# 9. Jika gate IMPROVE: jalankan tugas fixer di Codex Desktop,
#    lalu render dan review ulang.
npm run video:render -- --project nokia
npm run video:review -- --project nokia

# 10. Periksa status terbaru
npm run video:status -- --project nokia
```

> **Catatan:** jangan menyalin seluruh blok sekaligus jika belum punya aset/narasi dan komposisi Remotion. Perintah di langkah 5 akan gagal sampai prasyaratnya terpenuhi. Setelah v1, nama work order mengikuti versi yang sebenarnya (`review-work-order-v1.md`, dan seterusnya).

### 8. Masalah umum dan solusinya

| Pesan / masalah | Arti | Tindakan |
|---|---|---|
| `Missing AGENTS.md + schemas` ketika install | Installer dijalankan bukan di proyek utama | Pindah ke `video-profit-studio-starter/`, lalu install di sana |
| `Project already exists` | ID proyek sudah digunakan | Lanjutkan proyek yang sudah dibuat; jangan `create` ulang |
| `Remotion is not installed locally` | Remotion belum siap | Minta Codex memverifikasi/memasang dependensi proyek |
| `Missing remotion-props.json` | Project baru belum terhubung ke komposisi | Buat props dari storyboard proyek dan hubungkan ke Remotion |
| `No MP4 found` | Belum ada video untuk ditinjau | Jalankan render lebih dahulu |
| `BLOCKED` setelah `fix` | Bukti, validasi, atau review belum lengkap | Perbaiki penyebab, jangan mengubah skor untuk memaksa PASS |
| `Codex CLI not installed` pada `--ai` | Codex Desktop tidak otomatis sama dengan CLI | Gunakan work order di chat Codex Desktop atau pasang CLI sesuai kebutuhan |

---

## C. Cara menjalankan AI Reviewer dari Codex Desktop (tanpa Codex CLI)

1. Jalankan command review setelah MP4 tersedia:

```bash
npm run video:review -- --project nokia
```

2. Buka `reports/nokia/review-work-order-v0.md` di Codex Desktop. Minta Codex membaca dan melaksanakan instruksinya dengan `visual_reviewer`, `audio_reviewer`, dan `story_reviewer` jika agent tersedia. **Jangan isi skor tanpa pemeriksaan media nyata.**

3. Setelah laporan `reports/nokia/review-v0.json` benar-benar diperbarui reviewer, jalankan:

```bash
npm run video:fix -- --project nokia
```

4. Jika status gate `IMPROVE`, berikan `reports/nokia/fix-work-order-v0.md` kepada `video_fixer` di Codex Desktop. Setelah perubahan diperiksa, jalankan `video:render` dan ulangi review untuk versi terbaru.

5. Jika status `BLOCKED`, jangan memaksa perbaikan; selesaikan dulu sumber masalah (contoh audio narasi belum ada, alignment palsu, izin footage tidak jelas). Status `READY_FOR_HUMAN_REVIEW` berarti Anda masih harus meninjau/menyetujui hasil final secara manual.

## D. Setup render khusus topik baru

Setelah membuat proyek baru, minta Codex menghasilkan data proyek yang benar dari riset dan aset disetujui, termasuk:

```text
data/projects/nokia/
  brief.json
  research.md
  asset-manifest.json
  script.json
  people.json
  clips.json
  storyboard.json
  timing.json
  overlays.json
  remotion-props.json  <-- diperlukan untuk render project selain 'demo'
```

`remotion-props.json` bukan pengganti data storytelling. File ini menjadi penghubung parameter komposisi Remotion menuju proyek video yang tepat. Contohnya:

```json
{
  "projectId": "nokia",
  "projectDataDir": "data/projects/nokia"
}
```

Codex harus mengimplementasikan pembacaan `projectDataDir` pada komposisi video aktual. CLI akan menolak render jika proyek baru belum memiliki props, untuk mencegah hasil salah topik.

## E. Fungsi file CLI dan aman hapus

| Berkas | Kegunaan | Boleh dihapus? |
|---|---|---|
| `.video-profit-cli/bin/video-profit.mjs` | Mesin command inti | **JANGAN** jika ingin command tetap berfungsi |
| `.video-profit-cli.json` | ID komposisi Remotion, pengaturan CLI | **JANGAN** |
| `package.json` | Definisi `npm run` dan dependensi | **JANGAN** |
| `install.mjs` | Installer sekali jalan | **Boleh diarsipkan** sesudah setup berfungsi, tetapi simpan bila ingin reinstall |
| `PANDUAN_COMMAND_VIDEO_PROFIT.md` | Dokumentasi operasi | **SIMPAN** |
| `data/projects/<id>/` | Naskah, riset, persetujuan, lisensi, data cerita | **JANGAN** |
| `public/projects/<id>/` | Gambar, audio, footage asli | **JANGAN** tanpa backup |
| `reports/<id>/review*.json` | Rekam jejak editorial QA | **SIMPAN** |
| `reports/<id>/evidence-v*/` | Frame dan diagnostik yang dapat diregenerasi dari MP4 yang sama | **Boleh dibersihkan** setelah review dan backup |
| `output/<id>/hook-v*.mp4` | Versi render | **Jangan hapus versi terbaik/final**; versi lama boleh dibersihkan setelah ada backup dan approval |
| `.video-profit-cli/backups/` | Cadangan package.json | **Simpan** setidaknya sampai instalasi terverifikasi |

Tidak ada command `clean` dalam paket ini. **Tidak ada otomatisasi penghapusan data**, untuk mencegah hilangnya footage berlisensi, storyboard atau video terbaik.

## F. Pengujian

```bash
node --test tests/*.test.mjs
```

Tes CLI memverifikasi instalasi aman, create/status, error bila render belum tersedia, dan laporan `BLOCKED` jika review belum dilakukan. Tes tersebut **bukan** bukti Remotion dan empat AI reviewer sudah berjalan pada komputer Anda.

## G. Hal yang sengaja TIDAK diotomatisasi

- Mengarang fakta, nama tokoh, wawancara, atau izin penggunaan media.
- Mengganti script atau aset yang sudah Anda setujui tanpa izin.
- Memastikan kualitas musik/narasi hanya dari metadata FFmpeg.
- Menyatakan sebuah video "siap YouTube" karena render berhasil.
- Mempublikasikan video secara otomatis.

---

**SOP praktis:** Buat proyek → validasi topik dan aset → sediakan narasi dan media asli → render → review berbasis bukti → fix bila boleh → render ulang → persetujuan manusia.

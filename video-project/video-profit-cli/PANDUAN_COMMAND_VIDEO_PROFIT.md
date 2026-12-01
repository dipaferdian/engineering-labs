# PANDUAN COMMAND — VIDEO PROFIT STUDIO

**Versi:** 1.0  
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

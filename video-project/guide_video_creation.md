# Panduan Persiapan Produksi Video — Video Profit Studio

**Untuk:** pengguna Codex Desktop di Ubuntu  
**Proyek utama:** `video-profit-studio-starter/`  
**Tujuan:** menjelaskan apa yang perlu disiapkan secara manual, contoh brief video, lokasi menyimpan media, dan alur kerja ideal setelah fitur produksi berfungsi.

> **Catatan status:** Panduan ini adalah panduan operasional, bukan bukti bahwa seluruh fitur sudah selesai diimplementasikan. Codex hanya dapat mengotomatisasi fitur yang benar-benar telah dibuat dan diuji pada proyek lokal. Media internet juga tidak otomatis boleh digunakan secara komersial.

## 1. Apa yang perlu Anda persiapkan secara manual?

Anda tidak harus mengisi `people.json`, `clips.json`, atau `storyboard.json` sendiri jika Codex sudah mengimplementasikan pengelolaan data tersebut. Tugas utama Anda adalah menentukan arah cerita, menyediakan/menyetujui aset, dan menilai hasil video.

| Kebutuhan | Yang Anda lakukan | Yang dapat dibantu Codex | Status kebutuhan |
|---|---|---|---|
| Topik video | Menentukan topik | Mengembangkan sudut cerita dan ide judul | **Wajib** |
| Gaya cerita dan durasi | Memilih gaya dan target durasi | Menyusun struktur hook dan storyboard | **Wajib** |
| Script narasi | Menulis sendiri **atau** menyetujui draft | Menyusun draft berbasis fakta yang dapat diverifikasi | Draft bisa otomatis; persetujuan tetap diperlukan |
| Foto orang dan peristiwa | Menyediakan aset atau menyetujui kandidat yang hak pakainya jelas | Mencari kandidat jika akses web tersedia; mencatat metadata | Diperlukan untuk shot yang memakainya |
| Video orang berbicara | Mengunggah klip yang diizinkan atau menyetujui kandidat | Menginventarisasi klip, merekomendasikan in/out point | Opsional; disarankan jika relevan |
| Suara narator | Menyediakan WAV atau memilih metode TTS yang tersedia | Memproses audio dan menyelaraskan waktu kata | **Wajib untuk video bernarasi** |
| Musik dan efek suara | Menyediakan atau menyetujui aset dan lisensi | Menempatkan, menyinkronkan, dan menyeimbangkan volume | Opsional |
| `people.json` dan `clips.json` | Memeriksa data dan status persetujuan | Mengisi/memperbarui data jika fitur tersedia | Diperlukan oleh workflow People & Clips |
| Storyboard dan label | Memeriksa kecocokan adegan dengan cerita | Mengisi data shot, pointer, posisi, dan waktu | Diperlukan oleh workflow rendering |
| Persetujuan video akhir | Menonton dan memutuskan lanjut/revisi | AI Reviewer dan Fixer dapat mengusulkan serta menguji perbaikan | **Wajib sebelum publikasi** |

### Checklist manual minimum

- [ ] Saya menentukan **topik**.
- [ ] Saya menentukan **gaya storytelling**, **bahasa**, dan **durasi**.
- [ ] Saya menyetujui **script** atau memberikan script sendiri.
- [ ] Saya menyetujui sumber dan hak penggunaan **gambar/footage** yang akan dipakai.
- [ ] Saya menyediakan atau menyetujui **audio narasi** jika video membutuhkan narator.
- [ ] Saya menonton **hasil video final** sebelum publikasi.

**Bila belum memiliki media:** mulai dari brief topik. Minta Codex membuat *Asset Research Report* yang mencantumkan kebutuhan shot, kandidat sumber, relevansi, tanggal/konteks, resolusi, lisensi, dan status persetujuan. Jangan menganggap video yang tersedia di internet otomatis bebas digunakan.

## 2. Contoh persiapan video Elon Musk

Berikut contoh brief yang dapat dijadikan pola ketika membuat proyek video baru.

| Pengaturan | Contoh nilai |
|---|---|
| **Topic** | How SpaceX Almost Failed in 2008 |
| **Style** | High-Stakes Documentary |
| **Duration** | 60 seconds |
| **Language** | English |
| **Main person** | Elon Musk |
| **Visuals** | Archival photos, rocket footage, relevant interview clips |
| **Narration** | Cinematic English voice-over |
| **Output** | 1920×1080 MP4 |

### Aset yang perlu diidentifikasi

| Aset | Kegunaan dalam cerita | Status awal |
|---|---|---|
| Foto Elon Musk sekitar 2008 | Memperkenalkan tokoh utama | Cari dan verifikasi hak penggunaan |
| Foto/video peluncuran Falcon 1 | Menunjukkan peristiwa utama | Cari dan verifikasi sumber, tanggal, dan lisensi |
| Foto Tesla Roadster pada periode tersebut | Mendukung konteks Tesla | Cari dan verifikasi |
| Wawancara Elon Musk yang terkait SpaceX/Tesla | Menambahkan suara atau visual tokoh nyata | Opsional; verifikasi konteks dan izin |
| Musik dan efek suara | Menegaskan eskalasi cerita | Pilih aset yang sesuai lisensi |

### Hal yang harus dikonfirmasi sebelum produksi

1. **Fakta:** setiap peristiwa, tanggal, dan klaim penting sesuai sumber yang dapat diperiksa.
2. **Konteks:** cuplikan wawancara tidak digunakan seolah-olah berasal dari peristiwa atau tahun lain.
3. **Lisensi:** simpan asal media dan ketentuan pemakaiannya; *tersedia untuk ditonton* tidak berarti *diizinkan untuk digunakan ulang*.
4. **Narasi:** script final sudah disetujui sebelum pengaturan timing kata dan pointer.

### Contoh instruksi produksi untuk Codex

```text
Create a new Video Profit Studio project.
Topic: How SpaceX Almost Failed in 2008
Style: High-Stakes Documentary
Language: English
Duration: 60 seconds
Main person: Elon Musk
Visual direction: authentic archival photos, Falcon 1 footage, and relevant interview clips
Output: 1920x1080 MP4

Prepare the research-backed script and an asset requirements report first.
Do not use unapproved media or invent footage, sources, licenses, or spoken quotes.
Preserve the existing schema, rendering, and review workflows.
Request editorial approval before final production and publication.
Do not use paid APIs.
```

## 3. Di folder mana Anda menyimpan gambar dan video?

Gunakan **satu proyek utama** yang sudah ada. Jangan membuat proyek baru untuk setiap aset.

```text
video-profit-studio-starter/
├── AGENTS.md
├── public/
│   ├── images/             # Foto orang, perusahaan, produk, peristiwa
│   ├── clips/              # Video wawancara, pidato, B-roll yang diizinkan
│   ├── narration/          # Rekaman voice-over, misalnya hook.wav
│   ├── music/              # Musik latar
│   └── sfx/                # Efek suara
├── data/
│   └── demo/
│       ├── people.json     # Data orang yang relevan
│       ├── clips.json      # Data klip dan keterkaitannya dengan orang
│       └── storyboard.json # Urutan shot dan referensi aset
├── schemas/
└── tools/
```

**Catatan:** lokasi di atas mengikuti struktur proyek yang kita bahas. Jika proyek Anda sudah memakai folder lain, Codex perlu mencocokkan jalur file sesuai implementasi yang sebenarnya. Jangan memindahkan aset secara sembarangan jika sudah direferensikan oleh JSON.

### Contoh penempatan file

| File Anda | Simpan di |
|---|---|
| `elon-2008.jpg` | `public/images/elon-2008.jpg` |
| `falcon1-launch.mp4` | `public/clips/falcon1-launch.mp4` |
| `elon-interview.mp4` | `public/clips/elon-interview.mp4` |
| `hook.wav` | `public/narration/hook.wav` |
| `tension-music.wav` | `public/music/tension-music.wav` |
| `impact.wav` | `public/sfx/impact.wav` |

Jika folder-folder tersebut belum tersedia, Codex dapat membuatnya. Anda dapat mengunggah media sendiri, atau menyetujui media hasil pencarian yang sumber dan hak penggunaannya sudah diperiksa.

### Hubungan data ketika video dibuat

1. `people.json` menyimpan informasi tokoh, misalnya Elon Musk.
2. `clips.json` menyimpan metadata klip yang terkait dengan tokoh tersebut (identitas, sumber, konteks, lisensi, penggunaan audio).
3. `storyboard.json` menentukan **kapan** gambar/klip tampil serta objek mana yang diberi label, highlight, atau pointer.
4. Remotion menggunakan storyboard dan aset untuk menyusun video; FFmpeg membantu pemrosesan audio/video.
5. AI Reviewer menguji hasil render. Untuk klip yang belum tersedia atau belum disetujui, sistem harus melaporkan masalahnya, bukan memasukkan video sembarangan.

**Jangan mengisi `approved: true` hanya karena sebuah media telah ditemukan.** Persetujuan harus didasarkan pada pemeriksaan yang nyata.

## 6. Cara kerja ideal setelah sistem selesai

Ini adalah **target workflow** setelah modul pencarian aset, People & Clips, rendering, dan AI Reviewer benar-benar sudah diimplementasikan dan diuji.

```text
ANDA
  │ Menentukan topik, gaya, bahasa, durasi, atau script sendiri
  ▼
CODEX — RESEARCH & SCRIPT
  │ Menyiapkan draft narasi, fakta, dan kebutuhan shot
  ▼
CODEX — ASSET RESEARCH
  │ Mencari kandidat foto, footage, dan speaking clips
  │ Mencatat sumber, relevansi, lisensi, dan statusnya
  ▼
ANDA — EDITORIAL APPROVAL
  │ Menyetujui script dan aset yang layak digunakan
  ▼
CODEX — STORYBOARD & MEDIA SETUP
  │ Mengisi people.json, clips.json, storyboard.json
  │ Menyiapkan voice-over dan word-level alignment bila tersedia
  ▼
REMOTION + FFMPEG — RENDER
  │ Menghasilkan preview/MP4
  ▼
AI REVIEWERS + FIXER
  │ Memeriksa bukti hasil render; memperbaiki masalah terverifikasi
  │ Melakukan review ulang maksimal sesuai batas revisi proyek
  ▼
ANDA — FINAL APPROVAL
    Menonton hasil terbaik dan memutuskan revisi atau publikasi
```

### Batasan penting

- **Pencarian media:** hanya dapat dilakukan otomatis jika Codex punya akses jaringan dan kemampuan yang sesuai.
- **Lisensi:** penggunaan ulang aset pihak ketiga perlu verifikasi; jangan menyamakan akses unduh dengan hak komersial.
- **Sinkronisasi narasi:** label/pointer baru bisa dianggap tepat setelah timestamp diselaraskan dengan audio narasi **asli**.
- **Review:** reviewer harus menilai **hasil MP4 dan bukti audio/visual**, bukan hanya source code.
- **Perbaikan berulang:** kualitas tidak selalu meningkat; batasi iterasi, simpan versi terbaik, dan berhenti bila bukti kurang atau hasil memburuk.
- **Persetujuan:** AI Reviewer tidak menggantikan keputusan editorial manusia.

### Checklist kesiapan workflow

- [ ] Fitur proyek custom dapat digunakan.
- [ ] Fitur pencatatan orang dan klip berfungsi.
- [ ] Gambar/video yang dipilih tersedia secara lokal dan memiliki metadata sumber.
- [ ] Storyboard merujuk aset yang benar.
- [ ] Audio narasi asli tersedia dan timestamp diselaraskan.
- [ ] Video dapat dipreview dan dirender menjadi MP4.
- [ ] Reviewer memeriksa MP4 dan melaporkan masalah konkret.
- [ ] Fixer dapat merevisi tanpa merusak script dan aset yang telah disetujui.
- [ ] Versi final disetujui sebelum publikasi.

---

## Cara menggunakan dokumen ini

Simpan file ini di folder proyek `video-profit-studio-starter/` sebagai **panduan operasional**. Tidak perlu menyalin seluruh isinya ke `AGENTS.md`.

Jika Anda ingin Codex membacanya saat produksi, cukup tambahkan satu aturan singkat ke `AGENTS.md`:

```markdown
Before starting a new video production task, read
PANDUAN_PERSIAPAN_VIDEO_PROFIT_STUDIO.md as the operational checklist.
Treat its workflow as a target state and verify implemented features before relying on them.
```

File ini **bukan perintah otomatis untuk menjalankan produksi**. Saat membuat video baru, berikan topik/brief, dan minta Codex mengikuti panduan tersebut.

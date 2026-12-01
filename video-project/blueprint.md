# BLUEPRINT PROYEK — VIDEO PROFIT STUDIO

**Versi:** 1.0  
**Tanggal:** 1 Desember 2026  
**Target:** Codex Desktop pada Ubuntu; produksi video dokumenter berbahasa Inggris dengan Remotion, FFmpeg, data JSON, aset asli, label/pointer sinkron narasi, dan review AI.  
**Lokasi proyek utama:** `video-project/video-profit-studio-starter/` (sesuaikan dengan lokasi di komputer Anda).

> **PENTING — BATAS VERIFIKASI:** Blueprint ini disusun dari paket **Video-Profit-Studio-JSON-Starter.zip**, **Video-Profit-Studio-People-Clips-Addon.zip**, **Video-Profit-Studio-Review-Agents.zip**, serta dua dokumen `CODEX_ASSET_RESEARCH_SELECTION.md` dan `PANDUAN_PERSIAPAN_VIDEO_PROFIT_STUDIO.md` yang sudah dibuat dalam percakapan. Saya **belum memeriksa isi folder proyek aktual di Ubuntu Anda setelah Codex melakukan perubahan**. Daftar bertanda “rancangan” tidak boleh dianggap sudah bekerja tanpa pengujian. Tidak ada video asli, narator, footage wawancara berlisensi, atau kode Remotion lengkap yang disertakan di ZIP starter awal.

---

## A. Ringkasan satu halaman — cara sistem bekerja

```text
ANDA: topik, gaya, durasi, aset custom, batas biaya
          |
          v
[1] PROJECT BRIEF & RESEARCH
    Codex menyusun fakta, sumber, angle, hook, dan draft script
          |
          v
[2] STORY APPROVAL (ANDA)
    Script dan fakta penting disetujui
          |
          v
[3] ASSET RESEARCH & SELECTION
    Kandidat foto asli, archival footage, video tokoh bicara,
    musik/SFX -> cek sumber, konteks, hak pakai
          |
          v
[4] ASSET APPROVAL (ANDA)
    Yang belum punya izin tetap ASSET_REQUIRED / NEEDS_REVIEW
          |
          v
[5] PRODUKSI DATA & AUDIO
    people.json + clips.json + script.json + storyboard.json
    + narration.wav + timing.json + overlays.json
          |
          v
[6] LOCAL RENDER
    Remotion = shot/label/pointer/transisi/audio timeline
    FFmpeg = inspeksi media, pemrosesan, diagnostik
    output/<project-id>/hook-v0.mp4
          |
          v
[7] REVIEW INDEPENDEN
    visual_reviewer + audio_reviewer + story_reviewer
    menggunakan bukti dari MP4 yang benar-benar dihasilkan
          |
          v
[8] FIXER & RERENDER
    video_fixer membenahi masalah -> hook-v1.mp4
    maksimal 3 iterasi, jangan merusak versi terbaik
          |
          v
[9] FINAL APPROVAL (ANDA)
    Baru boleh dianggap siap dipublikasikan
```

**Batas pekerjaan:** Codex mengerjakan kode dan otomasi yang *sudah diimplementasikan*; Codex tidak otomatis memiliki hak menggunakan footage dari internet, tidak bisa mengarang rekaman orang berbicara, dan tidak boleh menganggap hasil rendering sukses sebagai bukti kualitas editorial.

---

## B. Status: apa yang sudah ada di paket dan apa yang masih perlu dicek

Gunakan status berikut agar tidak menyamakan **ada file konfigurasi** dengan **fitur sudah berfungsi**.

| Komponen | Bukti dari paket yang diperiksa | Status pada Ubuntu Anda |
|---|---|---|
| 4 JSON Schema awal (`script`, `timing`, `storyboard`, `overlays`) | Ada di ZIP Starter | **Perlu dicek apakah sudah tersalin** |
| Data demo Elon Musk 2008 dan SVG placeholder | Ada di ZIP Starter | **Demo teknis**, bukan aset final |
| `tools/validate.py` dan tes validator | Ada di ZIP Starter | Perlu dijalankan pada kode aktual |
| `people.schema.json`, `clips.schema.json`, `people.json`, `clips.json` | Ada di People & Clips Add-on | Perlu dicek integrasinya |
| `tools/extend_storyboard_schema.py` | Ada di Add-on | Perlu dicek apakah patch schema pernah diterapkan |
| 4 konfigurasi agent `.codex/agents/*.toml` | Ada di Review Agents Add-on | Perlu dicek apakah Codex memuatnya |
| `qa-policy.json`, `qa_gate.py`, `video_review_prepare.py` | Ada di Review Agents Add-on | Skrip tersedia; bukan bukti review MP4 telah dijalankan |
| Asset Research & Selection | Ada dokumen spesifikasi `.md` | **Implementasi kode belum terverifikasi** |
| Antarmuka Custom Storytelling / upload aset | Dibahas sebagai fitur yang diminta Codex | **Implementasi belum terverifikasi** |
| Remotion composition / preview / render MP4 | Diminta dalam `AGENTS.md` starter | **Implementasi dan hasil render belum terverifikasi** |
| Voice-over asli + forced alignment | Data demo `audioFile: null`, `alignmentStatus: illustrative-only` | **Belum tersedia di paket demo** |
| Real archival footage dan speaking clips | Klip demo `mediaPath: null`, `approvalStatus: asset-required` | **Belum tersedia di paket demo** |
| AI review → fix → rerender otomatis | Ada desain, konfigurasi, skrip pemeriksaan | **Harus diuji pada MP4 sungguhan** |

**Kesimpulan status:** blueprint adalah peta kerja. Untuk memperoleh status *aktual*, minta Codex melakukan **audit file, tes, dan render end-to-end** (lihat bagian L).

---

## C. Struktur folder proyek — yang dipertahankan dan yang disarankan

**Legenda:**

- **[I] INTI** = instruksi, skema, kode, atau konfigurasi penting; jangan hapus.
- **[D] DATA** = data proyek; lindungi terutama yang telah disetujui.
- **[A] ASSET** = foto, footage, suara, musik, hak lisensi; jangan hapus sembarangan.
- **[G] GENERATED** = hasil render/cache/bukti; sebagian boleh dibersihkan dengan syarat.
- **[O] OPSIONAL / RANCANGAN** = folder dibuat ketika fitur sudah diimplementasikan; belum tentu ada sekarang.

```text
video-project/
└── video-profit-studio-starter/               [SATU PROYEK UTAMA]
    ├── AGENTS.md                              [I] Instruksi permanen Codex
    ├── README.md                              [I] Dokumentasi starter
    ├── PANDUAN_PERSIAPAN_VIDEO_PROFIT_STUDIO.md [I] Panduan operasional
    ├── CODEX_ASSET_RESEARCH_SELECTION.md      [I] Spesifikasi implementasi aset
    ├── config.md                              [O] Aturan tambahan bila Anda masih memakainya
    ├── CODEX_PROMPT.md                        [O] Prompt setup sekali jalan, jika disalin
    ├── qa-policy.json                         [I] Bobot, gate dan batas revisi
    ├── requirements.txt                       [I] Dependensi validator Python
    ├── package.json                           [I/O] Dependensi Remotion, jika sudah dibuat
    ├── package-lock.json                      [I/O] Versi dependensi Node
    ├── remotion.config.ts                      [I/O] Konfigurasi renderer, jika ada
    ├── .gitignore                             [I/O] Menjaga cache, output, dan rahasia
    ├── .env.local                             [RAHASIA] Hanya jika dibutuhkan, jangan dibagikan
    │
    ├── .codex/                                [I] Konfigurasi Codex
    │   ├── config.toml                        [I] Pengaturan project-scoped agents
    │   └── agents/                            [I] Subagents
    │       ├── visual_reviewer.toml           [I]
    │       ├── audio_reviewer.toml            [I]
    │       ├── story_reviewer.toml            [I]
    │       └── video_fixer.toml               [I]
    │
    ├── schemas/                               [I] Kontrak data, jangan dihapus
    │   ├── script.schema.json
    │   ├── timing.schema.json
    │   ├── storyboard.schema.json
    │   ├── overlays.schema.json
    │   ├── people.schema.json                 [bila add-on sudah dipasang]
    │   ├── clips.schema.json                  [bila add-on sudah dipasang]
    │   └── storyboard.schema.before-people-clips.bak [cadangan migrasi, bila ada]
    │
    ├── data/                                  [D] Metadata proyek
    │   ├── demo/                              [D] Dataset pengujian Elon 2008
    │   │   ├── script.json
    │   │   ├── timing.json
    │   │   ├── storyboard.json
    │   │   ├── overlays.json
    │   │   ├── people.json                    [bila add-on dipasang]
    │   │   └── clips.json                     [bila add-on dipasang]
    │   └── projects/                          [D/O] Satu folder per video produksi
    │       └── <project-id>/
    │           ├── brief.json                 [D] Topik, durasi, gaya, target audiens
    │           ├── research.md                [D] Temuan sumber dan fakta
    │           ├── script.json                [D] Naskah yang disetujui
    │           ├── people.json                [D] Data orang
    │           ├── clips.json                 [D] Metadata cuplikan orang bicara
    │           ├── asset-manifest.json        [D] Asal/lisensi/status semua aset
    │           ├── storyboard.json            [D] Urutan shot
    │           ├── timing.json                [D] Timestamp kata dari audio nyata
    │           ├── overlays.json              [D] Label, pointer, highlight
    │           └── review-history.json        [D] Riwayat revisi & persetujuan
    │
    ├── public/                                [A] Aset yang dibaca renderer
    │   ├── placeholders/                      [G, bersyarat] 5 SVG demo
    │   ├── images/                            [A/O] Foto asli/user-provided
    │   ├── clips/                             [A/O] Video wawancara, B-roll
    │   ├── narration/                         [A/O] Voice-over WAV
    │   ├── music/                             [A/O] Musik berlisensi
    │   ├── sfx/                               [A/O] Efek suara
    │   └── projects/<project-id>/             [A/O] Subfolder per produksi, jika dipilih
    │
    ├── src/                                   [I/O] Kode Remotion (dibuat Codex)
    │   ├── compositions/                      [I/O] Komposisi video
    │   ├── overlays/                          [I/O] Komponen label/pointer/callout
    │   ├── engine/                            [I/O] Pengolahan storyboard, timing, cues
    │   └── ...                                [I/O] Bergantung implementasi nyata
    │
    ├── tools/                                 [I] Alat validasi & produksi
    │   ├── validate.py                        [I] 4 dataset starter
    │   ├── test_validator.py                  [I]
    │   ├── extend_storyboard_schema.py        [I] Patch opsional schema storyboard
    │   ├── validate_people_clips.py           [I] Pemeriksaan data orang/klip
    │   ├── test_people_clips.py               [I]
    │   ├── video_review_prepare.py            [I] Ekstraksi bukti MP4
    │   ├── qa_gate.py                         [I] Keputusan kualitas dari review.json
    │   └── test_qa_gate.py                    [I]
    │
    ├── reports/                               [D + G] Bukti dan keputusan QA
    │   ├── review-template.json               [I] Template laporan reviewer
    │   ├── review-v0.json                     [D/G] Review aktual dari v0
    │   ├── review-v1.json                     [D/G] Review aktual dari v1
    │   └── qa-evidence/v0/                    [G] Contact sheet, frame, log diagnostik
    │
    ├── output/                                [G] Video yang dirender
    │   └── <project-id>/
    │       ├── hook-v0.mp4                    [G] Draft pertama
    │       ├── hook-v1.mp4                    [G] Setelah perbaikan
    │       └── final-approved.mp4             [PENTING] Hasil yang disetujui
    │
    ├── examples/                              [O] Contoh format (jika add-on disalin)
    ├── .venv/                                 [G] Environment Python bisa dibangun lagi
    ├── node_modules/                          [G] Dependensi Node bisa dibangun lagi
    ├── .cache/ / .next/ / dist/ / coverage/    [G/O] Cache/build artifacts
    └── temp/                                  [G/O] Frame/intermediate sementara
```

**Perhatian:** Semua folder `[O]` adalah **rancangan atau hasil implementasi Codex**, bukan klaim bahwa folder tersebut sekarang ada. Struktur tidak boleh dipindah tanpa memperbarui referensi `assetPath` di JSON. Dalam data starter, `assetPath` ditulis relatif terhadap `public/` (contoh: `placeholders/01-space.svg`, **tanpa awalan `public/`**).

---

## D. Penjelasan file paling penting dan siapa yang menggunakannya

### D1. Instruksi dan konfigurasi

| File | Kegunaan | Kapan digunakan | Hapus? |
|---|---|---|---|
| `AGENTS.md` | Aturan permanen Codex: produksi, sumber, sinkronisasi, QA | Setiap tugas proyek | **JANGAN** |
| `.codex/config.toml` | Mengonfigurasi multi-agent | Sesi Codex | **JANGAN** |
| `.codex/agents/visual_reviewer.toml` | Memeriksa visual/callout dari output | Sesudah render | **JANGAN** |
| `.codex/agents/audio_reviewer.toml` | Memeriksa narasi, musik, sinkronisasi | Sesudah render | **JANGAN** |
| `.codex/agents/story_reviewer.toml` | Memeriksa fakta, struktur cerita, relevansi adegan | Sesudah render | **JANGAN** |
| `.codex/agents/video_fixer.toml` | Perbaikan terarah pada masalah terverifikasi | Bila quality gate meminta revisi | **JANGAN** |
| `qa-policy.json` | Bobot penilaian, skor target 85/100, maksimum 3 revisi, hard gates | Quality Director | **JANGAN** |
| `README.md` | Instruksi dan keterbatasan paket | Setup / audit | **SIMPAN** |
| `PANDUAN_PERSIAPAN_VIDEO_PROFIT_STUDIO.md` | Checklist tugas manual dan workflow | Setiap produksi bila dirujuk | **SIMPAN** |
| `CODEX_ASSET_RESEARCH_SELECTION.md` | Spesifikasi pembangunan modul riset/persetujuan aset | Satu kali saat implementasi / saat maintenance | **SIMPAN/ARSIP**, jangan hapus sebelum selesai |
| `config.md` | Aturan kustom Anda (jika ada) | Hanya jika diinstruksikan via `AGENTS.md`/prompt | **BERSYARAT** |
| `CODEX_PROMPT.md`, `CODEX_PEOPLE_PROMPT.md`, `agent.md`, `agent-review.md` | Prompt **tugas implementasi**, bukan mesin produksi | Sekali hingga fitur selesai | **BOLEH ARSIP**, setelah verifikasi selesai dan tidak dirujuk |

> `AGENTS.md` **tidak sama** dengan `.codex/config.toml`: yang pertama instruksi kerja berbahasa manusia, yang kedua pengaturan teknis Codex.

### D2. File data JSON — hubungan dari cerita sampai render

| File | Isi nyata | Dipakai pada tahap | Hapus? |
|---|---|---|---|
| `script.json` | Naskah, segmen, entity mention, klaim dan sumber | Riset / narasi / storyboard | **JANGAN** untuk produksi |
| `people.json` | ID tokoh, nama, peran pada tanggal terkait, status verifikasi | Pencocokan orang | **JANGAN** jika dipakai |
| `clips.json` | ID klip, ID orang, video path, hak, konteks, mode audio, source in/out | Seleksi/penempatan klip | **JANGAN** jika dipakai |
| `asset-manifest.json` | Identitas, asal, izin, attribution, file path, shot pemakai | Persetujuan aset | **JANGAN** |
| `storyboard.json` | Urutan shot, waktu, file asset, objek dan bbox `0..1` | Render visual | **JANGAN** |
| `timing.json` | Waktu kata (`startSec`, `endSec`), `audioFile`, `alignmentStatus` | Sinkron label/audio | **JANGAN** jika aligned asli |
| `overlays.json` | Label, panah, highlight, tipe efek, objek target, awal/akhir cue | Render overlay | **JANGAN** |
| `review-history.json` | Versi render, masalah, keputusan, persetujuan | Audit / rollback | **SIMPAN** |
| `data/demo/*.json` | Data **demo** untuk menguji fitur | Regression test / contoh | **JANGAN** saat test masih menggunakannya; boleh arsip setelah migrasi tes |

**Lima nilai yang saling berhubungan** harus benar: `projectId`, `shotId`, `targetObjectId`, `personId`, `clipId`. ID yang berbeda / hilang menyebabkan cue dan pointer salah, bahkan ketika file JSON masing-masing valid secara skema.

**Contoh hubungan:**

```text
people.json: person-elon-musk
       |
clips.json: clip-elon-interview-candidate
       |       (candidate saja; belum boleh dipakai)
       v
storyboard.json: shot-07 -> clipId (hanya klip approved)
       |                -> visibleObjects.personId -> bbox
       v
timing.json: kata "Elon Musk" mulai pada timestamp AUDIO ASLI
       |
overlays.json: label "ELON MUSK" -> targetObjectId pada shot yang sama
       v
Remotion: render label + pointer di frame yang tepat
```

### D3. File aplikasi dan hasilnya

| File/folder | Fungsi | Keterangan |
|---|---|---|
| `src/` | Komponen UI/Remotion dan pipeline data | **Source code**; jangan disamakan dengan video output |
| `package.json`, `package-lock.json` | Dependensi Node/Remotion | Simpan untuk instal ulang |
| `requirements.txt` | Dependensi Python validator | Simpan untuk instal ulang |
| `public/images/`, `clips/`, `narration/`, `music/`, `sfx/` | Aset *input* | Bisa menjadi aset berlisensi, jangan otomatis hapus |
| `public/placeholders/*.svg` | Gambar test bersifat skematis | **Bukan footage profesional**; demo lama masih mereferensikannya |
| `output/hook-vN.mp4` | Hasil render versi N | Boleh bersihkan versi gagal setelah final/back-up dan audit selesai |
| `reports/review-vN.json` | Temuan QA per iterasi | Penting untuk audit versi terbaik |
| `reports/qa-evidence/vN` | Frame sampel, contact sheet, log audio/video | Bisa dihasilkan ulang dari MP4 dan data terkait |

---

## E. Proses produksi terperinci: apa input, output, dan gerbangnya?

| # | Tahap | Input | Output utama | Keputusan/Gate |
|---:|---|---|---|---|
| 0 | **Periksa setup** | Repo/folder, Codex, Node, Python, FFmpeg | Laporan status dan tes | Jangan mengaku siap kalau belum render |
| 1 | **Buat project brief** | Topik, target US/UK/CA/AU, gaya, panjang, aset custom | `data/projects/<id>/brief.json` | Anda setuju arah cerita |
| 2 | **Riset & script** | Brief, sumber primer/sekunder | `research.md`, `script.json` | Klaim penting diverifikasi; script disetujui |
| 3 | **Asset Research** | Script + daftar tokoh/objek/peristiwa | Kandidat aset + `asset-manifest.json` | Lisensi, sumber, periode, resolusi ditinjau |
| 4 | **People & Clips** | Orang utama, wawancara, upload Anda | `people.json`, `clips.json`, MP4/JPG lokal | Tidak ada klip unapproved masuk final |
| 5 | **Narration** | Script final, suara WAV/TTS yang diizinkan | `public/narration/*.wav` | Audio benar-benar terdengar jelas |
| 6 | **Forced alignment** | Audio asli + script yang cocok | `timing.json` aktual | Jangan pakai timestamp ilustratif sebagai real |
| 7 | **Storyboard & object cues** | Script, aset approved, timing, bbox orang/objek | `storyboard.json`, `overlays.json` | Target terlihat pada shot dan cue waktunya benar |
| 8 | **Preflight JSON** | Semua JSON dan file fisik | Hasil validator | 0 error kritis; lisensi dan audio bukan simulasi |
| 9 | **Preview & render v0** | JSON, aset, Remotion | MP4 v0 + preview | MP4 harus benar-benar dihasilkan |
| 10 | **Evidence & review** | MP4 v0, overlay/timing, audio | `qa-evidence/v0`, `review-v0.json` | Reviewer memeriksa bukti aktual |
| 11 | **Perbaikan terbatas** | Temuan terverifikasi | Perubahan kode/data; MP4 v1/v2/v3 | Hentikan jika memburuk/masalah tidak terpecahkan |
| 12 | **Final approval** | Versi terbaik dan laporan bukti | Final MP4 berstatus approved | **Keputusan Anda**, bukan otomatis AI |

### E1. Cara menangani objek orang dan klip orang berbicara

- **Orang sebagai objek:** person ID → media nyata yang sesuai → kotak koordinat `bbox`/tracking → label nama, jabatan sesuai periode, atau highlight saat nama disebut.
- **Mode visual-only:** video tokoh berjalan tanpa audio aslinya; narator tetap berbicara.
- **Mode original-quote:** gunakan *soundbite* asli yang sudah diverifikasi, subtitle akurat, awal/akhir klip, audio narator duck/mute supaya tidak bertabrakan.
- **Dilarang:** pakai orang salah, klip era berbeda yang menyesatkan, fake lip-sync/wawancara, atau mengklaim izin komersial tanpa bukti.
- **Objek bergerak:** `bbox` statis tidak cukup; butuh keyframe/track manual atau otomatis dan QA pointer.

### E2. Target kualitas review

Dari `qa-policy.json` paket review:

- Storytelling **25%**; semantic visual match **20%**; audio dan sinkronisasi **20%**; pacing/editing **15%**; teknis **10%**; fakta & hak **10%**.
- Ambang editorial awal **85/100**; **bukan** angka yang terbukti menaikkan retensi YouTube.
- **Maksimal 3** iterasi perbaikan; tidak boleh ada issue critical; stop jika skor regresi/tidak membaik.
- Quality gate: `BLOCKED`, `IMPROVE`, `READY_FOR_HUMAN_REVIEW`, `PASS`. `READY_FOR_HUMAN_REVIEW` **bukan izin publikasi**.
- `qa_gate.py` **hanya menghitung keputusan dari laporan**; ia **tidak melihat video atau mendengar audio** sendiri. Reviewer harus memeriksa bukti actual.

---

## F. Peta status file — mana boleh dihapus?

**Aturan emas: jangan hapus source code, konfigurasi, data approved, media input, bukti hak penggunaan, atau satu-satunya salinan MP4 final.** Buang hanya file yang benar-benar dapat diregenerasi, dengan pekerjaan render berhenti dan backup aman.

### F1. MERAH — Jangan hapus dari proyek aktif

| Kategori | Contoh |
|---|---|
| Instruksi dan setting | `AGENTS.md`, `.codex/config.toml`, `.codex/agents/*.toml`, `qa-policy.json` |
| Source code dan manifest | `src/`, `tools/*.py`, `schemas/*.schema.json`, `package.json`, `package-lock.json`, `requirements.txt` |
| File proyek produksi | `data/projects/<id>/{brief,script,people,clips,storyboard,timing,overlays,asset-manifest,review-history}.json` |
| Media asli/approved | `public/images/*`, `public/clips/*`, `public/narration/*`, `public/music/*`, `public/sfx/*` yang dipakai |
| Hak dan fakta | Lisensi, surat izin, bukti sumber, atribusi, riset/fakta yang mendukung video |
| Final master | `final-approved.mp4`, atau versi terbaik satu-satunya; review keputusan final |
| Rahasia | `.env.local` jika digunakan; jangan dibagikan ke pihak lain (hapus hanya bila ingin mengganti/menonaktifkan integrasi dan sudah tahu konsekuensinya) |

### F2. KUNING — Boleh dihapus **hanya setelah syarat terpenuhi**

| Item | Kapan aman? | Risiko jika terlalu cepat |
|---|---|---|
| `output/<id>/hook-v0.mp4`, `hook-v1.mp4` | Final disetujui, riwayat review selesai, arsip/backup dibuat, tidak perlu rollback | Tidak bisa membandingkan atau mereview ulang versi lama |
| `reports/review-v0.json`, `review-v1.json` | Jika ringkasan dan keputusan penting sudah diarsipkan di `review-history.json` | Kehilangan bukti perubahan dan alasan approval |
| `data/demo/*.json` | Demo/test sudah dimigrasi dan seluruh tes tidak lagi merujuk data demo | Validator/test/demo Remotion gagal |
| `public/placeholders/*.svg` | Semua storyboard/demo aktif telah diganti dan tidak mereferensikannya | Video demo lama missing asset; preview gagal |
| `examples/*.example.json` | Contoh sudah terdokumentasi dan tidak dipakai oleh tes / tutorial | Hilang contoh skema |
| `schemas/storyboard.schema.before-people-clips.bak` | Versi baru telah dites dan disimpan dalam version control/backup | Sulit rollback migrasi schema |
| `CODEX_PROMPT.md`, `CODEX_PEOPLE_PROMPT.md`, `agent.md`, `agent-review.md` | Implementasi sudah selesai dan teruji, tidak dirujuk lagi dari `AGENTS.md` atau proses Codex | Kehilangan instruksi implementasi yang belum selesai |
| `AGENTS_PEOPLE_APPEND.md`, `AGENTS_REVIEW_APPEND.md` | Seluruh instruksi sudah digabung ke `AGENTS.md`, diverifikasi, dan ada backup | Aturan agent hilang bila penggabungan tidak lengkap |
| `config.md` | Hanya jika seluruh aturan sudah dipindah/diterapkan dan **tidak lagi dirujuk `AGENTS.md`** | Codex kehilangan konfigurasi custom storytelling |
| Folder cadangan `video-profit-review-loop/` atau `video-profit-people-clips-addon/` di luar proyek | File telah disalin, config digabung, divalidasi, dan ada backup | Sulit memulihkan file add-on |

**Khusus demo sekarang:** `public/placeholders/01-space.svg` s.d. `05-question.svg` **jangan langsung dihapus** jika `data/demo/storyboard.json` masih mengarah ke file tersebut. Mereka hanya boleh tidak dipakai pada *final* produksi, bukan harus dihapus dari tes.

### F3. HIJAU — Biasanya boleh dibersihkan karena dapat dibuat ulang

| Folder/file | Syarat | Cara membuatnya kembali |
|---|---|---|
| `reports/qa-evidence/vN/` (frame, contact sheet, diagnostik) | MP4 versi tersebut dan metadata terkait masih disimpan; review sudah tercatat | `video_review_prepare.py` dari MP4 |
| `temp/`, `tmp/` milik aplikasi | Render tidak sedang berlangsung dan tidak ada sumber asli di dalamnya | Render ulang |
| `.cache/`, `.remotion/`, `.next/`, `dist/`, `build/`, `coverage/` | Pastikan semuanya memang build/cache, bukan folder aset custom | Jalankan build/preview lagi |
| Log debug sementara dan file `.log` | Tidak dibutuhkan untuk diagnosis/perbaikan | Jalankan tes lagi |
| `node_modules/` | `package.json` + lockfile ada dan bisa install ulang | `npm ci` (jika lockfile ada) |
| `.venv/` | `requirements.txt` tersedia dan dependency bisa diunduh lagi | `python3 -m venv .venv` + `pip install -r requirements.txt` |

**Jangan jalankan `rm -rf` massal** hanya karena file terlihat berukuran besar. Menghapus `node_modules` atau `.venv` menghemat ruang, tetapi membuat project tidak bisa langsung dijalankan sebelum dependensi dipasang lagi. Jangan hapus saat Codex sedang bekerja.

### F4. Apa bedanya `generated` dan `source`?

- **Generated tetapi penting:** `timing.json` hasil forced alignment asli, `storyboard.json` yang sudah disetujui, `asset-manifest.json`, final MP4. **Jangan** kategorikan aman hapus hanya karena AI membuatnya.
- **Generated dan dapat dibuat ulang:** screenshot review, contact sheet, waveform analisis, cache, preview transcode, build output.
- **Asset input berhak cipta:** meskipun Codex mengunduhnya, aset itu adalah **input/source media** dan membutuhkan pencatatan sumber serta izin. Bukan otomatis file sampah.
- **Prompt tugas implementasi:** bisa dipindahkan ke `archive/` setelah tugas selesai; berbeda dari `AGENTS.md` yang tetap digunakan.

---

## G. Prosedur cleanup yang aman di Ubuntu

**Langkah 1 — Pastikan Anda di proyek benar:**

```bash
pwd
# Harus berakhir dengan /video-profit-studio-starter
```

**Langkah 2 — Pastikan tidak ada proses render yang berjalan.** Tutup preview/terminal render yang terkait sebelum membersihkan cache.

**Langkah 3 — Lihat ukuran folder dulu (tidak menghapus):**

```bash
du -sh node_modules .venv .cache temp reports/qa-evidence output 2>/dev/null
```

**Langkah 4 — Lihat semua MP4 sebelum memilih mana yang akan diarsipkan (tidak menghapus):**

```bash
find output -type f -name '*.mp4' -print 2>/dev/null
```

**Langkah 5 — Periksa apakah placeholder masih dipakai (tidak menghapus):**

```bash
grep -R 'placeholders/' data src 2>/dev/null || true
```

**Langkah 6 — Periksa apakah prompt `.md` masih dirujuk (tidak menghapus):**

```bash
grep -R -nE 'config\.md|CODEX_ASSET_RESEARCH_SELECTION|CODEX_PROMPT|agent-review\.md|agent\.md' AGENTS.md .codex src tools 2>/dev/null || true
```

**Langkah 7 — Cadangkan file penting sebelum cleanup:** gunakan Git atau arsip terpisah, termasuk script, JSON, aset original, lisensi, final master, dan riwayat QA. Jangan memasukkan `.env.local` ke repositori publik.

**Langkah 8 — Hapus file satu per satu hanya setelah memenuhi tabel F.** Jika ragu, **pindahkan ke folder `archive/` di luar proyek** alih-alih menghapus permanen. Pastikan tidak ada referensi dari JSON ke aset yang dipindahkan.

---

## H. SOP setiap kali ingin membuat video baru (tanpa mengulang setup)

1. **Buka satu proyek** `video-profit-studio-starter/` di Codex Desktop. Jangan membuat ulang repo atau menginstal plugin dari awal.
2. Berikan **topik**, **gaya cerita**, **durasi**, **bahasa**, **target audiens**, dan aset custom bila ada.
3. Minta Codex membuat **project ID baru** misalnya `nokia-rise-fall-001`, bukan menimpa `data/demo/`.
4. Review draft cerita dan klaim penting. **Setujui script** terlebih dahulu.
5. Pilih foto/footage asli, termasuk video tokoh bicara jika relevan; cek hak pakai.
6. Rekam/generate narasi dengan metode yang tersedia dan diizinkan; buat alignment dari **audio nyata**.
7. Bangun/cek storyboard dan object callouts. Konfirmasi panah benar pada orang/objek yang dimaksud.
8. Render preview kemudian MP4 v0; jalankan reviewer independen dari bukti file aktual.
9. Jalankan perbaikan maksimal 3 iterasi dengan menyimpan versi sebelumnya.
10. Tonton hasil terbaik, setujui final, simpan master + manifest + review; baru pertimbangkan publikasi.

### Prompt produksi sehari-hari — gunakan pada new chat (bukan prompt implementasi)

```text
Read AGENTS.md and PANDUAN_PERSIAPAN_VIDEO_PROFIT_STUDIO.md.
Use the existing Video Profit Studio project and its implemented features.

Create a NEW video project. Do not overwrite data/demo or existing projects.
Topic: [ISI TOPIK]
Style: [High-Stakes / Mystery / Rise and Fall / Fully Custom]
Duration: [ISI DURASI]
Language: English
Audience: US, UK, Canada, Australia
Custom images/clips: [PATH jika ada; otherwise report needed assets]

First produce a factual research summary, draft script, asset requirements,
and an approval checklist. Use authentic and relevant media, including
real speaking clips only where permitted and contextually accurate.

After script/assets approval, align actual narration, create the storyboard,
render MP4, run independent reviewers, and apply up to 3 targeted fixes.
Preserve every approved script and licensed asset; do not use paid APIs.
Do not auto-publish. Report all missing inputs and verified results.
```

---

## I. Prompt instalasi / implementasi — BUKAN untuk setiap new chat

Gunakan file ini ketika modul belum dibuat atau terjadi kerusakan:

| Tujuan | File instruksi/spesifikasi |
|---|---|
| Membuat editor Remotion awal | `AGENTS.md` dari starter (atau prompt build pertama) |
| Memasang QA agents | `.codex/agents/*.toml`, `.codex/config.toml`, `AGENTS_REVIEW_APPEND.md`, `CODEX_PROMPT.md` |
| Memasang People & Clips | `README_PEOPLE_CLIPS.md`, `AGENTS_PEOPLE_APPEND.md`, `CODEX_PEOPLE_PROMPT.md` |
| Mengimplementasikan Asset Research | `CODEX_ASSET_RESEARCH_SELECTION.md` |
| Checklist operasional produksi | `PANDUAN_PERSIAPAN_VIDEO_PROFIT_STUDIO.md` |

**Setelah modul benar-benar diimplementasikan dan dites, jangan ulang prompt pembangunan setiap video baru.** `AGENTS.md` menyimpan aturan tetap; `data/projects/<id>/` menyimpan parameter khusus tiap video.

---

## J. Cara menguji kesiapan proyek aktual

Jalankan dari direktori `video-profit-studio-starter/` (jika dependensi sudah terpasang):

```bash
# 1. Verifikasi teknologi
ffmpeg -version
ffprobe -version
node --version
npm --version
python3 --version

# 2. Verifikasi validator starter
python tools/validate.py

# 3. Verifikasi People & Clips (jika sudah terpasang)
python tools/validate_people_clips.py

# 4. Verifikasi semua tes lokal yang ada
python -m unittest discover -s tools -p 'test_*.py' -v

# 5. Cek komponen aplikasi Remotion
ls -la package.json src .codex/agents 2>/dev/null
```

Jika Python menggunakan `.venv`, aktifkan dengan `source .venv/bin/activate` lebih dulu. Jika suatu file belum ada, jangan anggap test `ls`/validator melewati folder itu sebagai bukti sukses. Periksa apa yang belum dibangun.

**Ketika MP4 nyata tersedia** (contoh `output/hook-v0.mp4` dari panduan review awal):

```bash
python tools/video_review_prepare.py output/hook-v0.mp4 \
  --timing data/demo/timing.json \
  --overlays data/demo/overlays.json \
  --out reports/qa-evidence/v0

# Setelah reviewer BENAR-BENAR mengisi reports/review-v0.json:
python tools/qa_gate.py \
  --review reports/review-v0.json \
  --policy qa-policy.json
```

Untuk video baru, sesuaikan ketiga path input/output sesuai `<project-id>`. `qa_gate.py` tidak otomatis menjalankan visual reviewer; Codex harus mengoordinasikan review aktual terlebih dahulu.

**PASS validator** berarti data memenuhi kontrak, **BUKAN** berarti footage menarik, voice terdengar baik, atau video sudah layak dipublikasikan.

---

## K. Tabel keputusan cepat — aman hapus atau tidak?

| Pertanyaan | Jawaban |
|---|---|
| Hapus `AGENTS.md` setelah prompt dijalankan? | **Tidak.** Instruksi permanen. |
| Hapus `config.md` karena sudah menambah aturan ke `AGENTS.md`? | Hanya jika isinya sudah seluruhnya dipindah dan tidak ada file lain yang merujuk. |
| Hapus `agent.md` / `agent-review.md`? | **Boleh** setelah implementasi selesai, tervalidasi, dan tidak lagi dirujuk; lebih aman arsip. |
| Hapus `.codex/agents` setelah agen bekerja? | **Tidak.** Konfigurasi tetap diperlukan. |
| Hapus `public/placeholders/*.svg`? | **Belum** selama demo/storyboard masih memakai file tersebut. |
| Hapus `data/demo/*.json`? | **Jangan** jika validasi/preview demo masih bergantung padanya. |
| Hapus `reports/qa-evidence/v0/`? | Boleh jika MP4 v0 dan catatan review masih ada dan bukti bisa dibuat ulang. |
| Hapus `reports/review-v0.json`? | Sebaiknya simpan/arsip sebagai jejak perbaikan. |
| Hapus `output/hook-v0.mp4`? | Boleh setelah final benar-benar disetujui dan Anda tidak perlu rollback; simpan backup versi terbaik. |
| Hapus `output/final-approved.mp4`? | **Jangan** sebelum backup aman di lokasi lain. |
| Hapus `node_modules/` / `.venv/`? | Boleh, tetapi harus menginstal dependensi ulang. |
| Hapus gambar dan wawancara asli setelah video jadi? | **Tidak dianjurkan**: simpan sumber untuk revisi, audit, dan pengelolaan hak. |
| Hapus folder `video-profit-review-loop/` di luar proyek? | Boleh hanya jika sudah dipindah dan diuji; simpan sebagai cadangan lebih aman. |

---

## L. Satu prompt untuk meminta Codex audit proyek yang **benar-benar ada**

```text
Audit the ACTUAL current video-profit-studio-starter project on my Ubuntu machine.
Read AGENTS.md, this BLUEPRINT_VIDEO_PROFIT_STUDIO.md, and the existing files.
Do not assume a component is implemented just because it is documented.

1. Produce a complete file/folder inventory and classify each as:
   SOURCE, CONFIG, APPROVED_INPUT, GENERATED_REBUILDABLE,
   REVIEW_EVIDENCE, APPROVED_OUTPUT, or UNUSED/UNKNOWN.
2. Identify which workflows are implemented versus planned.
3. Run the existing schema validators, tests and any available Remotion checks.
4. Verify whether reviewers can actually inspect output frames and audio evidence.
5. Identify all references to public/placeholders and config.md.
6. List deletion candidates, but DO NOT delete or move anything.
7. For each candidate, show why it is safe, whether it is referenced,
   the regeneration method, approximate size, and its backup state.
8. Report the next smallest end-to-end milestone to produce and review
   one real documentary MP4 without paid APIs.

Never fabricate media review or licensing approval. Do not alter approved
assets, project files, or AGENTS.md during this audit.
```

**Itulah cara paling aman memperoleh daftar file yang benar-benar bisa dihapus dari komputer Anda.** Blueprint ini memberi klasifikasi dari paket yang tersedia; daftar penghapusan final harus berdasarkan file aktual dan referensi kode/JSON yang diperiksa Codex.

---

## M. Cara memasang blueprint ini

1. Simpan dokumen ini sebagai `video-profit-studio-starter/BLUEPRINT_VIDEO_PROFIT_STUDIO.md`.
2. Tambahkan hanya rujukan singkat di akhir `AGENTS.md` (jangan tempel seluruh blueprint):

```markdown
## Project Architecture Reference
Before restructuring files, implementing new production modules, or cleaning
up generated data, read `BLUEPRINT_VIDEO_PROFIT_STUDIO.md`.
Treat the documented folder structure as a reference and verify the actual
filesystem before modifying or deleting anything.
Do not delete files without explicit user approval.
```

3. Saat ingin produksi video baru, gunakan prompt di **bagian H**. Saat ingin memeriksa proyek atau file yang boleh dihapus, gunakan prompt di **bagian L**.

---

## N. Sumber konfigurasi yang digunakan untuk menyusun blueprint

- `Video-Profit-Studio-JSON-Starter.zip`: `AGENTS.md`, `README.md`, 4 schema awal, 4 data demo, SVG placeholder, validator.
- `Video-Profit-Studio-People-Clips-Addon.zip`: 2 schema baru, `people.json`, `clips.json`, patch storyboard, validator dan tes.
- `Video-Profit-Studio-Review-Agents.zip`: `.codex/config.toml`, 4 subagent TOML, `qa-policy.json`, bukti review dan quality gate.
- `CODEX_ASSET_RESEARCH_SELECTION.md`: spesifikasi asset research, verifikasi, persetujuan, speaking clips, dan alur QA.
- `PANDUAN_PERSIAPAN_VIDEO_PROFIT_STUDIO.md`: input manual, contoh brief SpaceX, lokasi media, dan alur produksi ideal.
- Instruksi tambahan yang dibahas dalam percakapan: custom storytelling, real footage first, objek orang, narasi yang menggerakkan pointer, dan kebijakan tanpa API berbayar.

**Dokumen ini bukan bukti bahwa seluruh fitur sudah berjalan di Ubuntu.** Satu-satunya cara memastikannya adalah audit folder aktual, menjalankan validator dan render, serta meninjau MP4 dengan bukti yang dapat diperiksa.

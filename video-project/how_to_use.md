# SOP Video Profit Studio — Dari CLI sampai video final

**Sistem:** Ubuntu + Codex Desktop + Remotion + FFmpeg  
**Folder proyek utama:** `video-project/video-profit-studio-starter/`  
**Contoh proyek:** `nokia` — *The Rise and Fall of Nokia* (60 detik, English)

> **Perbedaan penting:** **Terminal Ubuntu** menjalankan command `npm run ...`, sedangkan **Codex Desktop** menerima prompt untuk riset, produksi, review kreatif, dan perbaikan. Command CLI yang sekarang **tidak otomatis** menulis skrip, mencari aset, membuat narasi, atau menjalankan AI Reviewer jika tanpa integrasi Codex CLI. Jangan melewati persetujuan aset atau mengklaim video final hanya karena MP4 berhasil dirender.

---

## PETA SINGKAT: siapa mengerjakan apa?

| Urutan | Tempat | Tugas | Hasil/checkpoint |
|---|---|---|---|
| 0 | Terminal | Cek lokasi proyek dan tool | Status tool dan file tersedia |
| 1 | Terminal | `video:create` | Struktur proyek baru |
| 2 | Codex Desktop | Research + hook + script + daftar aset | Draft siap Anda tinjau |
| 3 | Anda + Codex | Setujui skrip, pilih aset asli dan klip berbicara | Asset manifest dan approval |
| 4 | Codex Desktop | Siapkan voice-over, timing kata, storyboard, objek, overlays | JSON valid, input Remotion tepat proyek |
| 5 | Terminal | `video:render` | `output/nokia/hook-v0.mp4` |
| 6 | Terminal | `video:review` | Bukti MP4 dan work order review |
| 7 | Codex Desktop | Jalankan reviewer dari work order | Laporan review berdasarkan bukti nyata |
| 8 | Terminal | `video:fix` | Status quality gate / tugas koreksi |
| 9 | Codex Desktop + Terminal | Perbaiki, render ulang, review lagi | Versi video baru (v1, v2, ...) |
| 10 | Anda | Lihat dan setujui video terbaik | Keputusan final; tidak auto-publish |

## 0. Persiapan dan cek status (Terminal Ubuntu)

Buka folder utama proyek di Codex Desktop. Kemudian, pada terminal **di folder proyek tersebut**:

```bash
pwd
# Pastikan berakhir: /video-project/video-profit-studio-starter

ls AGENTS.md schemas package.json
npm run video:status
```

Jika `npm run video:status` tidak tersedia, pastikan add-on CLI memang sudah diinstal melalui `node install.mjs` pada proyek utama. **Jangan** menjalankan installer dari folder sumber `video-profit-cli`.

> `video:status` adalah pemeriksaan awal, bukan jaminan fitur produksi dan AI Reviewer sudah siap semua. Jika ada `MISSING`, periksa penyebabnya bersama Codex sebelum lanjut.

## 1. Buat proyek baru (Terminal Ubuntu)

Contoh:

```bash
npm run video:create -- \
  --topic "The Rise and Fall of Nokia" \
  --project nokia \
  --duration 60 \
  --style rise-and-fall

npm run video:status -- --project nokia
```

**Yang dibentuk command saat ini:** `data/projects/nokia/brief.json`, `asset-manifest.json`, `production.json`, `research.md`, serta `public/projects/nokia/{images,clips,narration,music,sfx}/`.

**Belum dibuat otomatis:** skrip final, riset terverifikasi, people/clips, storyboard, timing real audio, overlays, props Remotion, atau MP4.

> Kalau muncul `Project already exists`, jangan menjalankan `video:create` lagi dengan ID yang sama. Gunakan proyek yang sudah ada.

## 2. Riset, storytelling, dan rencana aset (Prompt ke Codex Desktop)

Salin prompt ini ke **chat Codex Desktop yang membuka `video-profit-studio-starter`**:

```text
Continue the EXISTING Video Profit Studio project `nokia`. Do not create a new project.

Read AGENTS.md, the project blueprint, the operational guides and
`data/projects/nokia/brief.json`.

Topic: The Rise and Fall of Nokia
Audience: US, UK, Canada and Australia
Language: English
Duration: about 60 seconds
Style: cinematic business documentary / rise and fall

PHASE A — Research and script
- Research the most relevant claims using verifiable sources.
- Identify key people, products, turning points and conflict.
- Draft three distinct opening hooks; select one with clear reasoning.
- Prepare an original documentary script with a meaningful payoff.
- Write verified findings and source URLs to `data/projects/nokia/research.md`.
- Prepare structured narration in `data/projects/nokia/script.json`
  using the existing schema; do not fabricate facts.

PHASE B — Asset proposals only
- Identify real archival photos, actual people, relevant speaking clips,
  historical footage and contextual B-roll required for each shot.
- Record candidate asset URLs, approximate dates, context and rights
  questions in `data/projects/nokia/asset-manifest.json`.
- Prefer authentic footage; reject generic SVG placeholders and misleading media.
- Do not assume online video is licensed for reuse.
- Do not use paid APIs or download media with unclear rights.

STOP and present the script, shot plan, asset candidates, missing evidence,
and approval questions. Do not render yet.
```

**Anda periksa:** apakah cerita menarik, setiap klaim punya sumber, timeline historis tidak salah, gambar/klip orang tepat, lisensi jelas. Minta Codex revisi sampai Anda puas; setelah itu berikan persetujuan eksplisit, misalnya:

```text
Approve the documentary script version currently saved for project nokia.
Approve only the asset candidates explicitly marked by me as permitted.
Do not change approved facts or quotes without asking me.
Proceed to production preparation using verified or user-provided media.
```

## 3. Masukkan gambar, footage orang berbicara, dan audio (Anda + Codex)

Folder yang sudah dibuat oleh CLI:

```text
public/projects/nokia/
├── images/     # foto nyata, user-provided/licensed
├── clips/      # klip wawancara/speaker atau footage asli
├── narration/  # voice-over WAV/MP3, idealnya file final
├── music/      # musik yang berhak digunakan
└── sfx/        # sound effects berlisensi
```

Anda dapat menaruh aset sendiri di sini. Jangan ubah nama atau menghapus file tanpa memperbarui referensinya. Codex dapat membantu mendaftarkan metadata sumber, tanggal, speaker, waktu in/out, dan izin penggunaan ke `people.json`, `clips.json`, dan `asset-manifest.json`.

**Dua mode klip orang berbicara:**
- *Visual-only:* footage berbicara sebagai B-roll; audio asli tidak dipakai.
- *Soundbite:* audio asli ditampilkan beberapa detik, dengan subtitle dan konteks; kutipan dan hak penggunaan harus diverifikasi.

Jika media belum tersedia, lanjutkan membuat prototipe dengan *clearly marked placeholders* **hanya untuk pengujian**, bukan final.

## 4. Siapkan produksi, audio, overlay, dan data Remotion (Prompt ke Codex Desktop)

**Setelah naskah dan aset disetujui**, kirim:

```text
Prepare project `nokia` for a real Remotion render. Do not create another project.

Read the approved research, script, asset manifest and AGENTS.md.
Use the existing people/clips schemas, storyteller, object annotation engine,
Remotion components and reviewers where actually implemented.

1. Register verified people and speaker clips in people.json and clips.json.
2. Build storyboard.json with real footage/stills, shot timing, clip in/out,
   camera moves and visible-object coordinates.
3. Use approved original audio or a free local narration workflow.
   Do not claim a voice exists unless a real audio file was generated/supplied.
4. Produce word-level timestamps from the ACTUAL narration audio.
   Do not reuse illustrative demo timestamps.
5. Synchronize labels, arrows, highlights, lower-thirds and subtitles
   with verified mentions and visible targets.
6. Create overlays.json, timing.json and remotion-props.json.
7. Make the Remotion composition load data/projects/nokia rather than demo data.
8. Run available schema, referential, media and timing checks.
9. Report any unavailable asset, quote permission, narration, alignment,
   plugin or composition dependency. Do not claim completion if blocked.

Do not call paid APIs, publish, or overwrite approved media/scripts.
Show me the readiness report before final render.
```

**Checklist sebelum render:** ada narasi jika video memang bernarasi; timestamp bukan contoh; asset manifest menunjukkan hak penggunaan; storyboard/overlay dapat dibaca; `data/projects/nokia/remotion-props.json` tersedia dan komposisi Remotion benar-benar menggunakan `projectDataDir`.

Contoh minimal props:

```json
{
  "projectId": "nokia",
  "projectDataDir": "data/projects/nokia"
}
```

Props saja tidak cukup kalau kode Remotion belum menggunakannya. Minta Codex memverifikasi hal tersebut.

## 5. Render video (Terminal Ubuntu)

```bash
npm run video:status -- --project nokia
npm run video:render -- --project nokia
```

**Hasil target:** `output/nokia/hook-v0.mp4`.

Jika muncul `Missing remotion-props.json` atau `Remotion is not installed locally`, **jangan** mengganti dengan file demo secara sembarangan; minta Codex memperbaiki setup atau integrasi komposisi dahulu.

Tonton MP4 yang sudah terbentuk. Perhatikan ketajaman, apakah shot sesuai narasi, suara jernih, pointer tepat dan wajah/klip berbicara relevan.

## 6. Siapkan bukti review (Terminal Ubuntu)

```bash
npm run video:review -- --project nokia
```

**Hasil target:**

```text
reports/nokia/evidence-v0/
reports/nokia/review-v0.json
reports/nokia/review-work-order-v0.md
```

Command ini **belum menjalankan reviewer kreatif** ketika digunakan tanpa `--ai`. Ia mengekstrak bukti MP4 dan menyiapkan laporan awal/work order.

## 7. Jalankan AI Reviewer (Prompt ke Codex Desktop)

```text
Review project `nokia` version v0 using
`reports/nokia/review-work-order-v0.md` and AGENTS.md.

Ask visual_reviewer, audio_reviewer, and story_reviewer to perform
independent assessments based on actual accessible MP4 evidence.
Inspect the generated frames, timecodes, shot/overlay metadata,
real narration audio if accessible, historical claims and media permissions.

Record evidence-grounded issues, severity, timestamps, recommended fixes
and any supportable rubric scores in `reports/nokia/review-v0.json`.
Explicitly mark unobserved evidence as unverified. Do not invent scores,
claim to have listened to uninspected audio, approve rights, or set
humanApproval=true. Do not change the video yet.
```

**Anda periksa:** laporan berisi masalah konkret dengan bukti, bukan hanya kata-kata “professional” atau “quality PASS”. Jika audio tidak dapat ditinjau, hasil harus menyatakan keterbatasannya.

## 8. Jalankan quality gate dan siapkan perbaikan (Terminal Ubuntu)

Setelah reviewer mengisi laporan secara nyata:

```bash
npm run video:fix -- --project nokia
```

Periksa `reports/nokia/gate-v0.json`. Penjelasan status:

- **BLOCKED:** data atau bukti penting belum lengkap; perbaiki blocker, jangan paksa PASS.
- **IMPROVE:** ada masalah yang dapat diperbaiki; baca `reports/nokia/fix-work-order-v0.md`.
- **READY_FOR_HUMAN_REVIEW/PASS:** tetap lakukan peninjauan manusia, jangan otomatis terbitkan.

## 9. Jalankan Fixer dan render ulang (Prompt + Terminal)

Jika gate **IMPROVE**, kirim ke Codex Desktop:

```text
Read `reports/nokia/fix-work-order-v0.md`,
`reports/nokia/review-v0.json`, `reports/nokia/gate-v0.json` and AGENTS.md.

As video_fixer, address only verified, actionable issues in the latest video.
Do not change approved research, quotes or media usage rights.
Fix mismatched shots, object-pointer positions, subtitle timing, crop,
visual pacing, volume and transitions where evidence supports changes.
Run validation tests and summarize exactly which files changed.
Do not claim the result improved until a new MP4 is rendered and reviewed.
```

Kemudian di **Terminal**:

```bash
npm run video:render -- --project nokia
npm run video:review -- --project nokia
```

Render baru biasanya menjadi `output/nokia/hook-v1.mp4`. Ulangi langkah reviewer untuk **v1**, lalu `video:fix` lagi jika diperlukan. Maksimum awal **3 iterasi perbaikan**, sesuai policy, dan hentikan jika kualitas menurun.

## 10. Alternatif `video:improve`

**Jika hanya menggunakan Codex Desktop**, ini hanya membuat bukti review dan berhenti untuk interaksi Codex:

```bash
npm run video:improve -- --project nokia
```

**Mode opsional otomatis**, hanya jika `codex` CLI juga terpasang dan penggunaan kuota disetujui:

```bash
npm run video:improve -- --project nokia --ai
```

Jangan menganggap mode `--ai` pasti dapat berjalan di setiap komputer. Ia bergantung pada Codex CLI, izin sandbox, konfigurasi agent, komposisi Remotion, dan bukti reviewer. Tetap perlu human approval.

## 11. Persetujuan final (Anda)

- Tonton MP4 versi terbaik dari awal sampai akhir.
- Cek ketepatan fakta, konteks cuplikan orang, subtitle, musik, dan posisi penunjuk.
- Periksa hak penggunaan semua media dan atribusi jika dibutuhkan.
- Simpan versi final dan metadata proyek; jangan hapus footage atau review log yang masih diperlukan.
- **Publishing tidak otomatis**; unggah ke YouTube hanya setelah Anda menyetujui.

## Trouble-shooting singkat

| Masalah | Makna | Tindakan |
|---|---|---|
| `Project already exists` | Proyek sudah dibuat | Jangan buat ulang; gunakan project ID yang sama |
| `Missing remotion-props.json` | Render topik baru belum terhubung | Minta Codex membuat props dan integrasi nyata |
| `No MP4 found` | Belum ada hasil render | Jalankan render setelah data & komposisi siap |
| `GATE: BLOCKED` | Review belum lengkap atau ada blocker | Cek laporan, audio, alignment, sumber, izin |
| `Codex CLI not installed` | Mode `--ai` tidak tersedia | Gunakan work order lewat Codex Desktop |
| `MISSING` pada `video:status` | Beberapa syarat belum siap | Periksa satu per satu; jangan asumsikan semuanya gagal |
| `Render already exists` | CLI melindungi versi lama | Render versi baru; jangan timpa MP4 lama |

---

## Checklist versi ringkas (untuk setiap video baru)

1. **Terminal:** `npm run video:create -- --topic "..." --project id --duration 60`
2. **Codex:** research, script, dan kandidat aset → **Anda setujui**.
3. **Codex:** narration, timing real, people/clips JSON, storyboard, overlays, props → validasi.
4. **Terminal:** `npm run video:render -- --project id`.
5. **Terminal:** `npm run video:review -- --project id`.
6. **Codex:** laksanakan `reports/id/review-work-order-v0.md` dengan reviewer yang tersedia.
7. **Terminal:** `npm run video:fix -- --project id`.
8. **Codex + Terminal:** jika `IMPROVE`, perbaiki → render ulang → review ulang.
9. **Anda:** lihat, bandingkan, setujui MP4 terbaik sebelum publikasi.

**Ingat:** nama `id` hanya contoh pengganti Project ID valid, bukan perintah yang dapat langsung menjalankan proyek tanpa data.

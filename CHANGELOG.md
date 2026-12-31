# Changelog

## v2.0 — 2026-12-31

- README diperbarui untuk Structured Knowledge, Non-linear Learning.
- Ditambahkan Knowledge Map 00–07, Learning Approach, dan Project Instructions (di bawah 8.000 karakter).
- Ditambahkan lab opsional Node.js Concurrency: server HTTP lokal dan client untuk membandingkan timer dan synchronous busy loop.
- 67 file lama selain README dipertahankan byte-for-byte. Struktur direktori lab dan `projects/.gitkeep` tetap ada.
- `.git` tidak disertakan dalam distribusi; gunakan repository asli untuk mempertahankan history dan remote.

### Verifikasi

- Node.js v22.16.0: syntax check server/client baru lulus, `/fast` merespons, empat request concurrent untuk `/wait` dan `/block` selesai dengan HTTP 200.
- Satu pengukuran lokal (port 19500): batch `/wait` 528 ms, batch `/block` 2027 ms. Ini bukan benchmark production atau jaminan kinerja.
- Lab lama tidak diuji end-to-end; Docker tidak tersedia di lingkungan pengujian.
- Pengaturan ChatGPT Project tidak diubah; salin instruksi secara manual jika diperlukan.

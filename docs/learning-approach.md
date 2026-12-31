# Learning Approach

Tujuan: memahami bagaimana dan mengapa sistem bekerja serta membuat keputusan engineering berdasarkan requirement dan constraint.

## Cara memakai workspace

Mulai dari pertanyaan, observasi, masalah, asumsi, atau kebutuhan implementasi. Tidak harus memilih kategori terlebih dahulu. Gunakan Knowledge Map untuk menemukan hubungan konsep ketika dibutuhkan, bukan untuk mengejar daftar materi.

Jawab pertanyaan utama, pahami mekanisme dan hubungan sebab-akibat, kemudian gunakan lab jika observasi nyata membantu. Kembali ke konsep yang pernah dibahas saat muncul dalam konteks baru. Tidak ada langkah wajib, tugas otomatis, atau target menyelesaikan semua domain.

Kedalaman disesuaikan: **Core** (fundamental dan mental model), **Practice** (implementasi dan observasi), **Reference** (detail lanjutan sesuai kebutuhan).

## Contoh hubungan lintas domain

| Pertanyaan | Konsep yang terhubung | Eksperimen yang mungkin relevan |
|---|---|---|
| Mengapa server dapat menangani request bersamaan? | HTTP, process, Event Loop, I/O | Node.js concurrency |
| Mengapa data container hilang? | Filesystem, container lifecycle, persistence | Docker dan PostgreSQL Compose |
| Mengapa backend membutuhkan reverse proxy? | HTTP, routing, TLS, deployment | Nginx reverse proxy dan TLS |
| Kapan menambah instance? | Bottleneck, concurrency, load balancing, database | Nginx load-balancer lab |

## Engineering judgment

Prioritaskan solusi sederhana. Pertimbangkan kebutuhan bisnis, cost, security, reliability, maintainability, dan operational complexity. Teknologi baru hanya diperkenalkan ketika membantu menyelesaikan masalah atau memperjelas mekanisme.

Troubleshooting: Symptom → Hypothesis → Evidence → Root Cause → Fix → Verification.

Pisahkan expected behavior dari actual behavior. Jika mencatat eksperimen, simpan command, kondisi pengujian, dan hasil nyata; jangan menyatakan eksperimen berhasil tanpa evidence. Simulasi bukan pengalaman production.

## Organisasi lab

Pertahankan direktori yang sudah ada. Tambahkan lab kecil pada domain yang paling relevan, dan gunakan tautan silang apabila mencakup domain lain. Tidak perlu menduplikasi source atau membuat folder kosong untuk setiap konsep.

README lab baru sebaiknya menjelaskan pertanyaan, mekanisme, prerequisites, cara menjalankan, expected behavior, batas eksperimen, dan cleanup bila relevan. Catatan pribadi bersifat opsional.

JavaScript/Node.js adalah jalur utama; TypeScript saat type safety membantu, Go sebagai bahasa kedua ketika compilation, concurrency, atau tooling relevan. Framework dipilih berdasarkan kebutuhan, bukan urutan materi.

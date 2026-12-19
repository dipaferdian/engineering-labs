# Engineering Labs — Learning Roadmap

> **Main track:** Web & Application Engineering — memahami protocol, browser, application runtime, identity, data flow, dan interaksi antarkomponen.
>
> **Supporting track:** Systems & Infrastructure Engineering — memahami operating system, networking, runtime, storage, distributed systems, dan infrastructure dari fundamental hingga production.
>
> **Hacker mindset:** rasa ingin tahu, eksplorasi, membongkar abstraction, mempertanyakan asumsi, dan membuktikan perilaku sistem melalui eksperimen. Security mindset merupakan salah satu dimensinya. Hacking, bug bounty, dan pentesting adalah penerapan opsional dalam scope yang diizinkan, bukan jalur belajar.
>
> **Prinsip:** Depth over breadth. Understanding over memorization. Mechanism over tools. Evidence over assumptions. Mastery over completion.
>
> **Referensi mentor:** Thomas “Tommy” DeVoss (`dawgyg`, [@thedawgyg](https://x.com/thedawgyg)). Roadmap ini merupakan adaptasi Engineering Labs, bukan kurikulum resmi atau klaim bahwa mentor tersebut mengajarkan urutan ini.
>
> **Posisi berikutnya:** WEB-01.04 — HTTP Headers & Cookies. Tiga materi awal WEB-01 telah dibahas; status penguasaan dan lab mandiri menunggu konfirmasi.

## 1. Tujuan dan posisi awal

Belajar berdasarkan mekanisme, bukan daftar vulnerability. Nama materi menjawab apa yang dipelajari: HTTP, URL, browser, session, access control, database, filesystem, dan sebagainya. Dalam setiap topik, gunakan hacker mindset untuk menanyakan asal data, asumsi kepercayaan, batas akses, cara validasi, kondisi gagal, bukti, dan perbaikan. Tidak perlu memaksakan eksperimen vulnerability pada setiap konsep.

Systems & Infrastructure Engineering menjadi jalur pendukung untuk memahami mekanisme di bawah aplikasi: OS, network, storage, runtime, container, distributed systems, dan cloud. Fokusnya adalah cara sistem bekerja, termasuk performance, reliability, observability, dan security sebagai sifat sistem. Kedua jalur saling beririsan.

Bug Bounty adalah program yang mengizinkan security researcher melaporkan vulnerability sesuai scope dan kebijakan program, dengan kemungkinan reward apabila laporan memenuhi kriteria. Bug Bounty merupakan konteks penerapan riset dan pelaporan, bukan nama teknik pengujian. Reward tidak dijamin.

Web Pentesting (Web Penetration Testing) adalah pengujian keamanan aplikasi web secara sistematis dalam scope yang diizinkan. Tujuannya mengidentifikasi kelemahan, membuktikan dampaknya, menjelaskan penyebabnya, serta membantu pemilik sistem memperbaiki dan memverifikasi perbaikan.

Vulnerability Research adalah kegiatan meneliti kelemahan software atau sistem, termasuk memahami implementasi, memeriksa asumsi keamanan, membuktikan root cause, dan mendokumentasikan hasil. Riset dan assessment saling berhubungan, tetapi assessment terhadap sebuah aplikasi tidak selalu memerlukan penemuan vulnerability baru.

Kita tidak perlu menunggu sampai menguasai seluruh operating system, cloud, reverse engineering, atau binary security untuk mulai memahami aplikasi dan melakukan pengujian keamanan yang diizinkan. Fondasi networking dan web infrastructure yang sudah dibahas cukup untuk mulai belajar dan melakukan eksperimen dasar. Fondasi tersebut belum berarti seluruh mekanisme sistem telah dikuasai.

### Materi yang sudah dibahas

Roadmap ini melanjutkan `roadmap.md` (Roadmap Infrastruktur Web dan Arsitektur Server) sebagai fondasi utama. `cybersecurity-roadmap.md` dipertahankan hanya sebagai referensi opsional, bukan jalur aktif. Tidak perlu mengulang seluruh lab sebelumnya, kecuali ada gap pemahaman yang memengaruhi topik baru.

| Fondasi | Mental model | Perspektif keamanan |
|---|---|---|
| Hostname dan DNS | Menemukan alamat tujuan | Name resolution, DNS trust, subdomain configuration |
| IP, routing, TCP | Mencapai host dan membangun komunikasi | Network exposure, TCP stream, internal reachability |
| TLS dan HTTP | Melindungi komunikasi dan menukar pesan aplikasi | Server identity, message parsing, client-controlled input |
| Web Server | Menerima dan melayani HTTP request | Static files, filesystem exposure |
| Virtual Host | Memilih konfigurasi website | Host header trust, default virtual host |
| Reverse Proxy | Meneruskan request | Forwarding headers, trust boundary, parser consistency |
| Load Balancer | Memilih backend instance | Session state dan consistency |
| TLS Termination | Menentukan endpoint TLS | Certificate verification, upstream encryption |
| CDN, WAF, Caching | Distribusi, inspeksi, penggunaan ulang response | Origin exposure, cache isolation, keterbatasan WAF |
| Service Discovery, Health Checks, Failover | Menemukan instance yang layak dan mengalihkan traffic | Internal service trust, endpoint exposure, resilience |

Status seluruh fondasi di atas adalah **Discussed (materi telah dibahas)**, bukan otomatis Mastered. Lab hanya dinyatakan selesai setelah pengguna mengonfirmasi hasilnya.

Gap teknis utama pada tahap berikutnya adalah memahami aplikasi dan browser: bagaimana input diparsing, identitas dibuat, hak akses ditegakkan, data diproses, dan output diinterpretasikan.

## 2. Dua jalur yang saling mendukung

```text
             Networking & Web Infrastructure
                           |
              +------------+------------+
              |                         |
              v                         v
        MAIN TRACK                SUPPORTING TRACK
 Web & Application Engineering       Systems & Infrastructure Engineering
              |                         |
         HTTP / Browser <------> Networking / OS
         Identity       <------> Cryptography / Trust
         Access Control <------> Permissions / Isolation
         Input Handling <------> Filesystem / Database
         API & Logic    <------> Concurrency / State
         Infrastructure <-----> Networking / Cloud Infrastructure
              |                         |
              +------------+------------+
                           v
          Cross-layer understanding & research
```

Main track menjawab: bagaimana aplikasi web bekerja dari protocol hingga business logic? Bagaimana data dan state diproses, siapa yang berwenang, dan apa yang terjadi ketika suatu asumsi gagal?

Supporting track menjawab: mekanisme sistem apa yang harus dipahami agar analisis pada main track benar-benar dapat dijelaskan?

Contoh: ketika mempelajari Path Traversal, kita memperdalam filesystem dan path resolution terlebih dahulu. Setelah itu, kita kembali ke eksperimen web. Tidak perlu menyelesaikan satu kurikulum Linux penuh sebelum melanjutkan.

Main track menjadi fokus aktif; supporting track dan pembacaan riset masuk sesuai kebutuhan. Tidak ada persentase waktu yang wajib. Jika konsep fundamental belum dipahami, gunakan waktu sebanyak yang diperlukan. Tidak ada kuota materi atau lab per hari.

## 3. Main track — Web & Application Engineering

Tabel berikut adalah peta arah, bukan daftar materi yang harus segera diselesaikan. Kelompok materi dapat dipisah menjadi beberapa sesi kecil. Urutan dapat disesuaikan dengan gap pemahaman, dan konsep yang sudah dikuasai tidak perlu diulang tanpa alasan.

| ID | Tahap | Pertanyaan utama | Status |
|---|---|---|---|
| WEB-01 | HTTP Deep Dive | Bagaimana HTTP message dibentuk, dikirim, diparsing, dan diproses? | In progress |
| WEB-02 | Web & Browser Internals | Bagaimana browser menentukan origin, menjalankan code, dan mengatur akses data? | Planned |
| WEB-03 | Authentication & Session | Bagaimana aplikasi mengetahui identitas client pada request berikutnya? | Planned |
| WEB-04 | Authorization & Access Control | Bagaimana aplikasi memastikan pengguna berhak melakukan suatu operasi? | Planned |
| WEB-05 | Server-side Processing & Data Flow | Bagaimana data client diproses oleh backend dan interpreter lain? | Planned |
| WEB-06 | Client-side Execution & Data Handling | Bagaimana browser menginterpretasikan data dan menjalankan code? | Planned |
| WEB-07 | API, State & Business Logic | Bagaimana aplikasi menegakkan aturan bisnis, state, dan batas akses API? | Planned |
| WEB-08 | Advanced HTTP & Infrastructure Interactions | Apa yang terjadi ketika proxy, cache, dan backend memiliki asumsi berbeda? | Planned |
| WEB-09 | Systematic Investigation & Technical Reporting | Bagaimana menginvestigasi perilaku sistem dan menghasilkan laporan yang dapat diverifikasi? | Planned |
| WEB-10 | Source Code Analysis & System Research | Bagaimana meneliti source code dan membuktikan mekanisme serta penyebab kegagalan yang kompleks? | Planned |

### WEB-01 — HTTP Deep Dive

**Why:** setiap aplikasi web bergantung pada pertukaran message. Pemahaman tentang data yang dikirim client dan digunakan server untuk mengambil keputusan menjadi dasar engineering, troubleshooting, dan analisis keamanan. Status HTTP saja tidak selalu membuktikan apa yang dilakukan aplikasi.

**Urutan belajar aktif:**

| ID | Konsep | Status |
|---|---|---|
| WEB-01.01 | HTTP Message & Request Processing | Discussed |
| WEB-01.02 | URL, Path & Query String | Discussed |
| WEB-01.03 | Encoding, Decoding & Normalization | Discussed |
| WEB-01.04 | HTTP Headers & Cookies | Next |
| WEB-01.05 | Content-Type & Body Parsing | Planned |
| WEB-01.06 | HTTP Methods & Semantics | Planned |
| WEB-01.07 | HTTP Message Framing | Planned |
| WEB-01.08 | HTTP Connection Reuse | Planned |
| WEB-01.09 | HTTP Proxy & Request Inspection | Planned |

Pelajari satu pertanyaan utama pada satu waktu. Hubungkan request/response, client-controlled input, parsing, validation, normalization, form/JSON/multipart, encoding vs encryption vs hashing, serta framing (`Content-Length`, `Transfer-Encoding`) dengan TCP stream. Perkenalkan HTTP/2 dan HTTP/3 ketika perbedaan implementasinya membantu pemahaman. Status Discussed berarti materi telah diberikan, bukan konfirmasi mastery.

**Lab inti:** buat HTTP server lokal dengan `node:http` yang memperlihatkan method, URL, headers, body, dan informasi socket. Gunakan `curl -v`, browser DevTools, lalu Burp Suite untuk mengamati request yang sama. Bandingkan raw request, data hasil parsing Node.js, dan log. Gunakan dummy data tanpa credential nyata.

**Bukti pemahaman:** mampu menjelaskan dari mana setiap field berasal, siapa yang memprosesnya, apa yang bisa dikendalikan client, dan mengapa aplikasi tidak boleh langsung memercayai data tersebut. Mampu memprediksi hasil perubahan sebuah input, kemudian menguji prediksi itu.

### WEB-02 — Web & Browser Internals

**Why:** browser bukan hanya HTTP client. Browser mempunyai execution environment dan security model tersendiri.

**Fokus:** HTML parsing, DOM, JavaScript execution, origin (scheme/host/port), site, Same-Origin Policy, CORS, cookies, storage, dan CSP. Pelajari fungsi serta batas masing-masing mekanisme, bukan menganggap CORS sebagai pengganti authorization.

**Lab inti:** dua origin lokal yang berbeda port. Amati request melalui DevTools, bedakan request yang dikirim dengan response yang boleh dibaca oleh JavaScript, dan jelaskan efek perubahan policy.

**Bukti pemahaman:** dapat membedakan origin dengan site, menjelaskan pihak yang menegakkan Same-Origin Policy, dan menerangkan kapan cookie, CORS, dan CSP berperan.

### WEB-03 — Authentication & Session

**Why:** HTTP tidak otomatis mengetahui bahwa dua request berasal dari user yang sama. Aplikasi membutuhkan mekanisme identitas dan state.

**Fokus:** identity, credentials, login, password hashing, session ID, session storage, cookie attributes, session lifecycle, logout, expiry, MFA, token, JWT, serta pengenalan OAuth 2.0 dan OpenID Connect ketika dibutuhkan.

**Lab inti:** buat login dan session sederhana untuk akun dummy; amati perubahan cookie serta session state sebelum login, setelah login, dan setelah logout. Gunakan API kriptografi yang sesuai; jangan membuat algoritma kriptografi sendiri atau menyimpan password plaintext.

**Bukti pemahaman:** dapat menjelaskan data apa yang disimpan client dan server, bagaimana session divalidasi, bagaimana session berakhir, serta perbedaan authentication dan authorization. Bedakan digital signature (hasil signing) dari signature verification (proses memeriksa keabsahannya).

### WEB-04 — Authorization & Access Control

**Pertanyaan utama:** setelah identitas diketahui, bagaimana aplikasi memastikan user berhak mengakses object atau menjalankan action tertentu?

**Fokus:** ownership, roles, permissions, horizontal/vertical access control, IDOR/BOLA, function-level access control, server-side enforcement.

**Lab inti:** dua akun dummy dengan data milik masing-masing. Bandingkan implementasi yang hanya memeriksa login dengan implementasi yang juga memeriksa ownership. Buat regression test untuk akses sah dan akses yang harus ditolak.

**Bukti pemahaman:** dapat menelusuri keputusan akses dari request, identity, policy, query database sampai response; mampu menjelaskan mengapa UI yang menyembunyikan tombol bukan security boundary.

### WEB-05 — Server-side Processing & Data Flow

**Pertanyaan utama:** apa yang terjadi ketika input dari HTTP diteruskan ke komponen lain?

**Fokus bertahap:** SQL dan parameter binding (SQL injection), filesystem resolution (path traversal), shell dan process arguments (command injection), server-side HTTP client dan network reachability (SSRF), file upload, template rendering (template injection), serialization dan deserialization. Mulai dari cara kerja normal; nama vulnerability adalah konteks kegagalan, bukan nama materi utama.

Tidak perlu mempelajari semua kelas vulnerability sekaligus. Pilih satu data flow, pahami perilaku normalnya, lalu teliti kegagalan trust boundary dalam lab yang terisolasi.

**Lab inti:** buat baseline mekanisme normal terlebih dahulu, lalu buat dan perbaiki satu contoh minimal dengan data dummy, bandingkan implementasi aman dan tidak aman, kemudian buktikan perbedaan melalui test dan log. Gunakan sandbox lokal atau lab resmi yang sesuai untuk setiap eksperimen.

**Bukti pemahaman:** dapat menunjukkan bagaimana input berpindah dari source (asal data) ke sink (operasi yang menggunakan data), di mana validasi diperlukan, dan mengapa mitigation bekerja. Hindari menyimpulkan sebuah input berbahaya hanya berdasarkan nama field atau satu error response.

### WEB-06 — Client-side Execution & Data Handling

**Pertanyaan utama:** kapan data yang seharusnya hanya ditampilkan dapat mengubah perilaku browser?

**Fokus:** HTML rendering, DOM APIs, JavaScript execution, event handling, cross-origin messaging, form submission, embedding, context-aware output encoding, CSP, dan sanitization. Kaitkan mekanisme dengan reflected/stored/DOM-based XSS, CSRF, dan clickjacking ketika relevan.

**Lab inti:** gunakan halaman lokal dengan input dummy untuk membandingkan data yang dirender sebagai teks dan data yang diproses sebagai markup. Amati DOM serta policy browser, lalu verifikasi perbaikan dan fungsi normal.

**Bukti pemahaman:** dapat membedakan browser-side dan server-side enforcement, serta menjelaskan perbedaan XSS dan CSRF, peran origin, cookie, dan output context.

### WEB-07 — API, State & Business Logic

**Pertanyaan utama:** apakah operasi yang valid secara teknis juga valid menurut aturan bisnis?

**Fokus:** API contracts, REST dan JSON, object dan function authorization, mass assignment, input validation, rate limiting, workflow state, race condition, idempotency, serta GraphQL bila relevan.

**Lab inti:** gunakan API pesanan atau inventori dummy. Definisikan invariant (aturan yang harus selalu benar), misalnya stok tidak negatif dan pesanan tidak dapat diubah oleh user lain. Verifikasi invariant pada kondisi normal, input tidak valid, dan request bersamaan.

**Bukti pemahaman:** dapat menjelaskan bagaimana state berubah, siapa yang boleh mengubahnya, dan bagaimana concurrency memengaruhi keputusan. Mampu membuat test yang membuktikan aturan bisnis ditegakkan di server.

### WEB-08 — Advanced HTTP & Infrastructure Interactions

**Pertanyaan utama:** bagaimana perbedaan interpretasi atau kepercayaan antarkomponen dapat merusak security boundary?

**Fokus:** Host header trust, forwarding headers, HTTP parser inconsistencies dan request smuggling, cache poisoning/deception, origin exposure, reverse proxy dan CDN trust, serta TLS upstream verification. Materi ini bergantung pada penguasaan HTTP dan infrastruktur; gunakan kembali lab Nginx sebelumnya.

**Lab inti:** bandingkan request dan response pada client, Nginx, dan backend. Amati cache key, cache status, routing, dan forwarding metadata dalam lingkungan sendiri. Untuk vulnerability kompleks, gunakan lab resmi terisolasi.

**Bukti pemahaman:** mampu menunjukkan layer yang membuat keputusan, menjelaskan perbedaan interpretasi, dan membuktikan kebijakan aman tanpa mengandalkan WAF sebagai satu-satunya perlindungan.

### WEB-09 — Systematic Investigation & Technical Reporting

**Fokus:** system mapping, debugging, profiling, failure analysis, reproducibility, technical reporting. Untuk security assessment opsional: program policy, in-scope/out-of-scope assets, batas pengujian, application mapping, threat modeling, test plan, manual verification, evidence collection, impact assessment, reporting, triage, responsible disclosure, remediation, retesting yang diizinkan, dan keterbatasan hasil pengujian.

**Perbedaan dengan Web Pentesting:** pentesting biasanya merupakan assessment dengan cakupan dan tujuan yang disepakati; Bug Bounty berfokus pada penemuan dan pelaporan vulnerability yang memenuhi kebijakan program. Kemampuan teknis web pentesting tetap digunakan sebagai fondasi.

**Penerapan opsional — sebelum pengujian pada program nyata:** baca kebijakan terbaru, pastikan aset dan jenis pengujian diizinkan, pahami batas rate dan akses data, serta aturan pelaporan dan disclosure. Bila izin tidak jelas, jangan lakukan pengujian. Gunakan data dan akun uji yang diizinkan, minimalkan dampak, dan jangan mengakses data pengguna lain. Prioritaskan kualitas bukti, bukan jumlah laporan atau reward.

**Lab inti:** investigasi perilaku normal, bottleneck, atau failure pada aplikasi sendiri; sebagai latihan opsional, lakukan security assessment terhadap aplikasi dummy sendiri atau aplikasi training yang memberikan izin eksplisit. Tulis laporan yang membedakan fakta, hipotesis, risiko, dan keterbatasan. Tidak perlu mencari banyak temuan; satu temuan dengan root cause dan bukti yang jelas lebih berguna daripada daftar panjang tanpa validasi.

**Bukti pemahaman:** mampu menyusun pengujian yang sistematis, mereproduksi hasil, menjelaskan dampak, serta memverifikasi perbaikan tanpa merusak data atau layanan.

### WEB-10 — Source Code Analysis & System Research

**Fokus:** source code reading, runtime behavior, design decisions, correctness, performance, data flow dan trust analysis, reproduksi kelemahan yang terdokumentasi pada versi lab, patch comparison, regression testing, fuzzing terkontrol, dan responsible disclosure.

**Lab inti:** pilih satu komponen open source atau aplikasi training yang dapat dijalankan secara lokal. Baca dokumentasi dan source code, pahami expected behavior, teliti sebuah hipotesis, catat bukti, dan analisis perbaikan.

**Bukti pemahaman:** mampu menjelaskan penyebab kelemahan hingga mekanisme internal, membatasi kesimpulan sesuai bukti, dan menulis catatan riset yang dapat direproduksi. Menemukan vulnerability baru bukan syarat kelulusan.

## 4. Supporting track — Systems & Infrastructure Engineering

Supporting track bukan kurikulum wajib sebelum memulai Web & Application Engineering. Pelajari bagian yang diperlukan saat menemukan gap, lalu kembali ke main track. Setelah fondasi web lebih matang, lanjutkan eksplorasi bidang lain berdasarkan minat dan kebutuhan.

| Ketika mempelajari | Fundamental yang diperluas | Pertanyaan yang harus terjawab |
|---|---|---|
| HTTP parsing | TCP stream, socket, encoding | Mengapa satu TCP packet bukan selalu satu HTTP message? |
| Session dan JWT | Hash, MAC, digital signature, randomness, PKI | Apa yang dibuktikan cryptographic verification dan apa yang tidak? |
| Access control | Identity, privilege, trust boundary, least privilege | Siapa yang boleh mengakses resource, dan siapa yang memverifikasi? |
| SQL injection | Database, SQL, query parsing, parameter binding | Bagaimana database membedakan instruksi dan data? |
| Path traversal dan upload | Linux filesystem, path resolution, permissions, MIME | Bagaimana aplikasi dan OS menentukan file yang diakses? |
| Command injection | Shell, process, syscall, environment, arguments | Apa bedanya menjalankan executable dengan menginterpretasikan shell command? |
| SSRF | DNS, IP routing, network segmentation, HTTP client | Mengapa backend dapat memiliki akses jaringan berbeda dari client? |
| XSS | JavaScript, HTML parsing, DOM, browser origin | Bagaimana browser membedakan data dan executable code? |
| Race condition | Concurrency, transaction, atomicity | Mengapa dua operasi yang aman secara terpisah dapat melanggar invariant? |
| Cache dan proxy | HTTP semantics, reverse proxy, TLS, WAF | Apakah setiap layer memahami message dan cache key dengan cara yang sama? |
| Deployment | systemd, container, namespaces, cgroups, IAM | Bagaimana privilege, resource, dan network access dibatasi? |
| Native vulnerability research | C, assembly, memory, ELF/PE, debugging | Bagaimana CPU dan OS menjalankan serta melindungi program? |

### Arah perluasan jangka panjang — Systems & Infrastructure Engineering

- **Linux & Operating System Internals:** kernel/user space, process/thread, syscall, file descriptor, UID/GID, capabilities, memory, signals, IPC, systemd, sandboxing, AppArmor/SELinux.
- **Networking & Protocol Internals:** packet analysis, DNS trust, firewall, connection tracking, segmentation, VPN, IDS/IPS.
- **Cryptography & Identity:** hash, encryption, MAC, signature, key exchange, PKI, password security, federated identity.
- **Containers, Orchestration & Cloud Infrastructure:** container isolation, image supply chain, Kubernetes RBAC/network policy, cloud IAM, secret management, workload identity.
- **Observability & Reliability Engineering:** logs, metrics, traces, profiling, SLI/SLO, incident diagnosis, detection, recovery, capacity planning.
- **Low-Level Programming & Reverse Engineering:** C, pointers, stack/heap, assembly, executable format, debugger, memory safety dan mitigations. Jalur spesialisasi lanjutan, bukan syarat memulai web.

- **Storage & Database Internals:** filesystem, page cache, block storage, indexing, query execution, transactions, WAL, durability.
- **Distributed Systems & System Design:** replication, partitioning, consistency, consensus, queues, retries, idempotency, failure recovery, scalability dan trade-off.
- **Runtime & Performance:** event loop, scheduling, garbage collection, memory allocation, profiling, backpressure, resource limits.

Gunakan `roadmap.md` sebagai referensi fondasi infrastruktur. `cybersecurity-roadmap.md` lama dapat disimpan sebagai arsip opsional, bukan jalur aktif. Jangan menjadikan semua supporting topic sebagai prasyarat main track.

## 5. Metode belajar setiap konsep

### Hacker mindset — berlaku untuk kedua jalur

Hacker mindset adalah kebiasaan mengeksplorasi sistem, memahami implementasi di balik abstraction, mempertanyakan asumsi, membuat hipotesis, dan membuktikannya. Security mindset adalah salah satu dimensinya, bersama performance, reliability, correctness, dan kreativitas engineering. Praktikkan pertanyaan berikut secara proporsional pada setiap materi:

| Pertanyaan | Yang dicari |
|---|---|
| Bagaimana mekanisme seharusnya bekerja? | Expected behavior dan invariant |
| Mengapa desain ini dipilih? | Constraint, alternative, trade-off |
| Apa yang terjadi di balik abstraction? | Runtime, syscall, protocol, implementation |
| Apa yang terjadi saat resource terbatas atau komponen gagal? | Performance, backpressure, reliability, recovery |
| Siapa yang membuat dan mengontrol data? | Provenance, client-controlled input |
| Di mana data berubah representasi atau makna? | Parsing, decoding, normalization, data flow |
| Siapa yang dipercaya dan mengapa? | Trust model, identity, privilege |
| Di mana akses diperiksa? | Security boundary dan enforcement |
| Apa yang terjadi jika asumsi salah? | Failure mode, root cause, kemungkinan dampak |
| Bagaimana membuktikan kesimpulan? | Baseline, eksperimen, log, packet, source code, test |
| Apakah perbaikan menjaga fungsi normal? | Mitigation, trade-off, regression test |

Tidak semua perilaku yang tidak terduga adalah vulnerability. Bedakan perubahan perilaku, bug fungsional, misconfiguration, dan pelanggaran security policy yang terbukti. Jangan memaksakan pencarian kelemahan ketika mekanisme dasar belum dipahami.

### Siklus pembelajaran

```text
Understand -> Map -> Hypothesize -> Experiment
     ^                                |
     |                                v
     +---- Document <- Verify <- Mitigate <- Analyze
```

1. **Understand:** definisikan istilah secara literal dan teknis, fungsi, tanggung jawab, alasan, dan batasan.
2. **Map:** gambar komponen, data flow, protocol, endpoint, identitas, dan trust boundary. Tentukan initiator dan receiver.
3. **Hypothesize:** tulis apa yang diperkirakan terjadi jika input, state, atau konfigurasi berubah.
4. **Experiment:** buat lab minimal yang mengisolasi satu mekanisme; lakukan baseline sebelum failure experiment.
5. **Analyze:** baca source code, log, HTTP message, atau packet capture. Bedakan observasi dan dugaan. Temukan root cause.
6. **Mitigate:** perbaiki mekanisme yang gagal, bukan sekadar menutupi gejala. Jelaskan trade-off.
7. **Verify:** ulangi pengujian, cek fungsi normal tetap bekerja, dan buat regression test bila relevan.
8. **Document:** simpan diagram, asumsi, command, hasil aktual, penjelasan, batasan, dan pertanyaan yang belum terjawab.

Untuk setiap file konfigurasi atau source code, jelaskan siapa yang membuat, kapan dibaca, input/output, hubungan antarfile, permission, default behavior, dan dampak jika salah. Contoh: saat belajar certificate, bedakan `server.key`, `server.csr`, `server.crt`, CA signing, dan client verification; jangan berhenti pada command OpenSSL.

### Definition of understanding

Gunakan checklist ini per konsep, bukan sebagai target kecepatan belajar.

- [ ] Saya bisa menjelaskan konsep dengan bahasa sendiri dan memberi contoh.
- [ ] Saya tahu mengapa mekanisme diperlukan dan di mana tanggung jawabnya berakhir.
- [ ] Saya bisa menggambar alur data serta menunjukkan security boundary.
- [ ] Saya bisa memprediksi hasil perubahan dan membuktikannya dengan eksperimen.
- [ ] Saya bisa membedakan gejala, root cause, dan asumsi yang belum terbukti.
- [ ] Saya bisa menjelaskan mitigation serta memverifikasi bahwa fungsi normal tetap berjalan.

Jika belum memahami satu poin, kembali ke bagian yang belum jelas. Tidak perlu mengulang seluruh materi. Jika suatu konsep tidak relevan dengan salah satu poin, jangan memaksakan lab atau checklist tambahan. Status Mastered hanya digunakan ketika pengguna mengonfirmasi pemahamannya; hasil eksperimen dicatat sesuai bukti.

## 6. Learning environment dan tools

Gunakan environment yang sudah dimiliki: Linux, Nginx, JavaScript/Node.js (utamakan built-in modules). Tidak wajib mengganti OS atau memasang banyak tools.

| Tool | Kapan digunakan | Apa yang dibuktikan |
|---|---|---|
| `curl` | Sejak WEB-01 | HTTP request/response dan perilaku endpoint |
| Browser DevTools | Sejak WEB-01/02 | Request browser, DOM, cookie, storage, security policy |
| Burp Suite Community | Setelah memahami request dasar | Mengamati request via forward proxy dan mengulang eksperimen manual |
| `ss`, `tcpdump`, `openssl` | Ketika menganalisis network/TLS | Listener, TCP traffic, certificate verification |
| `strace`, `journalctl` | Ketika masuk OS atau service behavior | System call dan log process/service |
| `node:crypto`, `node:test` | Ketika belajar crypto dan verification | Cryptographic operation yang sesuai dan regression test |
| GDB, Ghidra, sanitizers | Ketika masuk native research | Runtime behavior dan binary/memory analysis |

Tools tidak menggantikan pemahaman protocol. Untuk proxy HTTPS lab, pelajari CA trust terlebih dahulu; gunakan browser profile khusus, hindari credential nyata, dan hapus trust CA lab setelah selesai bila dipasang. Jangan menonaktifkan certificate verification sebagai solusi permanen.

Semua pengujian dibatasi pada aplikasi milik sendiri atau environment dengan izin dan scope eksplisit. Gunakan dummy data, bind loopback jika memungkinkan, isolasi service rentan, jangan melakukan scanning/pengujian sistem publik tanpa izin, dan jangan menyimpan private key atau token di Git.

## 7. Milestone praktis — satu aplikasi, berkembang bertahap

Gunakan satu aplikasi toko sederhana sebagai benang merah. Aplikasi dibuat sedikit demi sedikit sesuai topik, bukan sebagai proyek besar di awal.

```text
Browser / curl / Burp (lab)
          |
          v
Nginx (optional, use existing infrastructure knowledge)
          |
          v
Node.js application
    |-- HTTP parsing and routing
    |-- Authentication and session
    |-- Authorization and ownership
    |-- Product / order business logic
    `-- Data layer (dummy database when needed)
```

Milestone pertama: pahami HTTP request sampai Node.js menghasilkan response. Berikutnya tambahkan browser, session, authorization, dan data layer ketika dibutuhkan. Setiap eksperimen yang disengaja untuk menunjukkan kelemahan harus terisolasi dari deployment lain; simpan versi perbaikan dan test yang membuktikan security policy.

Portfolio yang diharapkan bukan sekadar banyak screenshot lab, tetapi catatan teknis yang menunjukkan data flow, expected behavior, actual behavior, root cause, mitigation, dan retest. Satu laporan yang dapat direproduksi sudah merupakan hasil pembelajaran yang bernilai.

## 8. Format catatan lab dan research

Gunakan template ringan ini. Tambah bagian hanya apabila diperlukan.

```markdown
# Concept / Experiment

## Question
Apa satu pertanyaan yang ingin dijawab?

## Mental model
Definisi, tujuan, komponen, data flow, trust boundary.

## Scope and environment
Izin, endpoint lokal, versi software, data dummy, asumsi.

## Hypothesis and baseline
Perilaku yang diprediksi, alasan, kondisi normal.

## Experiment and evidence
Command/code/config, hasil aktual, log/packet, interpretasi.

## Root cause and mitigation
Mekanisme penyebab, perbaikan, trade-off.

## Verification and cleanup
Retest, regression test, pemulihan konfigurasi.

## Understanding and open questions
Penjelasan dengan bahasa sendiri; bagian yang masih belum dipahami.
```

Expected output merupakan prediksi, bukan hasil pengujian aktual. Catat versi software dan apa yang benar-benar dijalankan. Jika lab gagal, dokumentasikan alasan yang didukung bukti atau tandai root cause belum diketahui.

## 9. Referensi pembelajaran

- [PortSwigger Web Security Academy](https://portswigger.net/web-security) — materi dan lab resmi untuk menguji pemahaman web security. Gunakan sebagai latihan setelah memahami mekanisme dasar di Engineering Labs.
- [OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/) — referensi methodology, test coverage dan reporting; bukan daftar yang harus dihafal.
- [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) — persyaratan kontrol keamanan untuk membandingkan expected secure behavior.
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110) dan [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112) — bedakan semantics dari framing.
- [MDN Web Docs](https://developer.mozilla.org/en-US/docs/Web) — browser, HTTP, DOM, JavaScript, dan web security.
- [Node.js documentation](https://nodejs.org/api/) dan [Nginx documentation](https://nginx.org/en/docs/) — perilaku implementasi yang digunakan di lab.
- [Linux Kernel Documentation](https://docs.kernel.org/) — supporting track OS internals.
- [Thomas DeVoss — @thedawgyg](https://x.com/thedawgyg) — referensi mentor dan cara berpikir riset; tidak digunakan sebagai klaim kurikulum resmi.

Referensi ini merupakan titik awal membaca sesuai pertanyaan, bukan tugas membaca semua dokumentasi. Versi dan isi referensi eksternal tidak diverifikasi ulang dalam penyusunan roadmap ini.

## 10. Posisi belajar dan langkah berikutnya

```text
Networking Fundamentals                     Discussed
Web Infrastructure (7 tahap)                Discussed
             |
             v
MAIN TRACK — Web & Application Engineering
    WEB-01 HTTP Deep Dive                    In progress
        .01 HTTP Message & Request Processing Discussed
        .02 URL, Path & Query String           Discussed
        .03 Encoding, Decoding & Normalization Discussed
        .04 HTTP Headers & Cookies            NEXT
        .05 Content-Type & Body Parsing       Planned
        .06 HTTP Methods & Semantics          Planned
        .07 HTTP Message Framing              Planned
        .08 HTTP Connection Reuse             Planned
        .09 HTTP Proxy & Request Inspection   Planned
    WEB-02 Web & Browser Internals            Planned
    WEB-03 Authentication & Session           Planned
    WEB-04 Authorization & Access Control    Planned
    ... lanjut sesuai penguasaan konsep

SUPPORTING TRACK — Systems & Infrastructure Engineering
    Diperdalam paralel sesuai kebutuhan dan minat.

HACKER MINDSET
    Diterapkan pada seluruh materi di kedua jalur.
```

**Materi berikutnya — WEB-01.04: HTTP Headers & Cookies.** Pertanyaan pertama: siapa yang membuat HTTP header, siapa yang memprosesnya, dan bagaimana server membedakan klaim dari client dengan informasi yang dapat dipercaya? Setelah mekanisme header dipahami, lanjutkan ke cookie dan hubungan dengan state. Gunakan kembali HTTP Inspection Server lokal pada `127.0.0.1:9400`.

### Struktur repository yang disarankan

```text
engineering-labs/
├── engineering-labs-roadmap.md        # Roadmap aktif
├── roadmap.md                         # Fondasi infrastruktur (referensi)
├── cybersecurity-roadmap.md           # Arsip opsional, bukan jalur aktif
└── web-application/
    └── http-deep-dive/
        ├── app.js
        ├── http-request-processing.md
        ├── url-path-query-string.md
        └── encoding-decoding-normalization.md
```

`web-application/` adalah usulan nama direktori netral. Jika lab saat ini sudah berada pada direktori `web-security/`, tidak perlu memindahkan file sekarang; apabila ingin mengganti nama, sesuaikan path pada command dan dokumentasi. File dokumentasi dan directory lab sebelumnya tidak diubah oleh revisi roadmap ini. Pertahankan ID `WEB-01` sampai `WEB-10` agar referensi materi tetap konsisten. Roadmap aktif ini berorientasi pada pemahaman sistem, bukan pentesting atau program reward; simpan versi lama sebagai arsip bila diperlukan. Nama resmi referensi eksternal dipertahankan.

### Status dan cara melanjutkan

- Discussed: materi telah dibahas.
- In progress: tahap aktif, belum tentu semua konsep dikuasai.
- Next: satu topik berikutnya, bukan target penyelesaian cepat.
- Planned: materi yang direncanakan.
- Mastered / Lab verified: hanya setelah ada konfirmasi pemahaman atau bukti eksperimen mandiri yang relevan; tidak ditetapkan hanya karena dokumentasi tersedia.

Ketika pengguna mengatakan “lanjutkan”, lanjut dari topik Next atau dari gap pemahaman terakhir. Tidak perlu mengulang tahap yang telah dipahami maupun menghabiskan seluruh supporting track sebelum melanjutkan main track.

> Ukuran kemajuan adalah kemampuan menjelaskan, memprediksi, membuktikan, dan memperbaiki mekanisme — bukan seberapa banyak topik, vulnerability, lab, laporan, atau reward yang diperoleh.

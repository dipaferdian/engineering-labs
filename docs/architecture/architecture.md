# Roadmap Infrastruktur Web dan Arsitektur Server

> **Fokus:** Memahami konsep dan mental model terlebih dahulu, kemudian mengamati perilaku sistem dan mencoba lab sederhana.
>
> **Tujuan:** Memahami bagaimana HTTP(S) request mencapai backend, bagaimana aplikasi memproses dan menyimpan data, serta bagaimana infrastruktur mengelola traffic, observability, deployment, keamanan, dan kegagalan.
>
> **Prasyarat:** Materi **Hostname → DNS Resolution → IP Address / Routing → TCP Connection → TLS Handshake → HTTP Request / Response**.

---

## Prinsip pembelajaran — Progressive Disclosure

Mulai dari What, Why, How secara konseptual, hubungan antarkomponen, dan satu contoh sederhana. Prioritaskan pemahaman daripada kelengkapan. Detail internal, edge cases, security dan production diperdalam bila relevan atau diminta. Lab bersifat opsional; mulai dari observasi paling sederhana. Jangan menandai lab selesai tanpa konfirmasi. Roadmap adalah peta cakupan, bukan daftar yang harus dijelaskan sekaligus.

Materi inti HTTP tersedia dalam [Request Processing](08-http-deep-dive/8.1-http-request-processing.md), [URL Parsing](08-http-deep-dive/8.2-url-path-query-string.md), [Encoding](08-http-deep-dive/8.3-encoding-decoding-normalization.md), dan [Headers & Cookies](08-http-deep-dive/8.4-http-headers-cookies.md). Detail teknis dipertahankan dalam file topik masing-masing dan folder `advanced/` yang tersedia.


## Metode penggunaan roadmap (problem-first)

Gunakan [panduan belajar](LEARNING.md) dan [project instructions](PROJECT-INSTRUCTIONS.md). Tahap 0–16 tetap menjadi peta cakupan; detail teknis bukan syarat untuk maju. Mulai dari problem, lakukan active recall konsep lama, lalu observasi dan deep dive sesuai kebutuhan. Posisi pembelajaran ulang: tahap 0, materi 0.1 — Network Communication. Riwayat pembelajaran sebelumnya tidak dianggap sebagai konfirmasi penyelesaian lab.

## 1. Gambaran Besar

Sebelumnya kita mempelajari **bagaimana browser mencapai server**. Sekarang kita mempelajari **apa yang terjadi setelah request mencapai infrastruktur web**.

```text
Browser
   |
   v
Hostname: shop.example.com
   |
   v
DNS Resolution
   |
   v
Public IP Address
   |
   v
Edge / Reverse Proxy / Load Balancer
   |
   |-- TLS Termination (may happen here)
   |-- Virtual Host Selection
   |-- Routing to Application / Backend
   |
   +----------+-----------+
   |          |           |
   v          v           v
Backend A  Backend B   Backend C
   |          |           |
   +----------+-----------+
              |
              v
          Database
```

*Diagram tersebut hanya menunjukkan salah satu contoh arsitektur, bukan urutan yang selalu wajib digunakan. Fungsi Virtual Host, Reverse Proxy, TLS Termination, dan Load Balancer bisa digabung dalam satu komponen atau dipisahkan ke beberapa komponen.*

## 2. Roadmap Pembelajaran

### Tahap 0 — Networking Fundamentals

**Pertanyaan utama:** Bagaimana aplikasi berkomunikasi melalui jaringan, dari local delivery hingga internet?

**Cakupan inti:** Network Communication, IP Address, Network Interface, Subnetting & CIDR, Routing, Default Gateway, NAT, DHCP, Static IP, MAC Address, ARP, DNS, Socket, TCP dan TLS.

**Jalur belajar:** [Networking Fundamentals — 15 materi inti](00-networking-fundamentals/README.md).

**Deep Reference:** [MAC Address & Internet Backbone](00-networking-fundamentals/advanced/mac-address-internet-backbone.md) — pendalaman 0.10 MAC Address, mencakup hop-by-hop delivery, Ethernet, kabel bawah laut, satelit, serta hubungan Layer 1–3. Dibaca sesuai kebutuhan, bukan prasyarat untuk maju.

**Indikator pemahaman:** mampu memprediksi jalur packet, menjelaskan peran IP, MAC, routing dan socket, serta memilih observasi untuk diagnosis koneksi.

### Tahap 1 — Web Server

**Pertanyaan utama:** Apa yang menerima HTTP request dan mengembalikan HTTP response?

**Konsep yang perlu dipahami:**

- Fungsi web server, misalnya **Nginx** dan **Apache**.
- Alamat IP dan port tempat service menerima koneksi (*listening*), misalnya `0.0.0.0:80`, `127.0.0.1:8080`, atau port `443`.
- Perbedaan file statis (*static files*) dan response yang dihasilkan aplikasi.
- Perbedaan proses web server dan aplikasi backend.

**Mental model:**

```text
HTTP Request
     |
     v
Web Server
     |-- Serve Static Resource
     `-- Forward Request to Application
     |
     v
HTTP Response
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa port TCP yang terbuka tidak selalu berarti sebuah website tertentu dapat diakses.

### Tahap 2 — Virtual Host (VHost)

**Pertanyaan utama:** Bagaimana beberapa hostname dapat menggunakan satu server atau satu IP address?

**Konsep yang perlu dipahami:**

- **Name-based Virtual Hosting**: memilih website berdasarkan hostname.
- HTTP header `Host`, serta `:authority` pada HTTP/2 dan HTTP/3.
- **Default / Fallback Virtual Host** ketika hostname tidak cocok dengan konfigurasi tertentu.
- Hubungan antara DNS record, IP server, TLS SNI, dan pemilihan website berdasarkan hostname HTTP.
- Mengapa satu IP address dapat melayani beberapa website yang berbeda.

**Mental model:**

```text
blog.example.com ----\
shop.example.com -----+---> Same IP ---> Web Server
admin.example.com ---/                    |
                                          v
                                   Select Virtual Host
                                     |    |    |
                                    Blog Shop Admin
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa hostname yang berbeda bisa menghasilkan website yang berbeda, meskipun destination IP tetap sama.

### Tahap 3 — Reverse Proxy

**Pertanyaan utama:** Mengapa suatu server menerima request lalu meneruskannya ke server lain?

**Konsep yang perlu dipahami:**

- Perbedaan proxy yang menghadap client (*client-facing proxy*) dan backend/origin.
- Perbedaan **Reverse Proxy** dan **Forward Proxy**.
- Proses meneruskan request dan mengembalikan response kepada client.
- Header seperti `Host`, `X-Forwarded-For`, `X-Forwarded-Proto`, dan `Forwarded`.
- Mengapa aplikasi tidak boleh langsung memercayai forwarding header yang dapat dikirim client tidak tepercaya.

**Mental model:**

```text
Browser
   |
   v
Reverse Proxy (public-facing)
   |
   v
Backend Application (often private IP)
   |
   v
Response -> Reverse Proxy -> Browser
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa backend mungkin melihat alamat IP milik proxy, bukan alamat IP client asli.

### Tahap 4 — Load Balancer

**Pertanyaan utama:** Bagaimana satu layanan dapat menggunakan beberapa backend server?

**Konsep yang perlu dipahami:**

- Mengapa traffic dibagikan ke beberapa server: kapasitas, ketersediaan, dan kemudahan pemeliharaan.
- **Backend Pool** dan **Health Check**.
- Strategi pembagian traffic: **Round Robin**, **Least Connections**, dan pemilihan berbasis hash.
- Perbedaan **Layer 4 Load Balancing** (berbasis koneksi TCP) dan **Layer 7 Load Balancing** (memahami HTTP).
- **Session Affinity / Sticky Session** serta kelebihan dan kekurangannya.

**Mental model:**

```text
Client A ---\
Client B ----+--> Load Balancer
Client C ---/          |
                   +--+--+
                   |  |  |
                   v  v  v
                   A  B  C
                Backends
```

**Indikator pemahaman:** Kamu dapat menjelaskan bagaimana satu hostname dapat melayani banyak pengguna melalui beberapa instance backend.

### Tahap 5 — TLS Termination

**Pertanyaan utama:** Di komponen mana HTTPS yang terenkripsi didekripsi sehingga HTTP dapat diproses?

**Konsep yang perlu dipahami:**

- TLS Handshake terjadi pada komponen yang menjadi endpoint TLS.
- Pola yang umum: TLS di Reverse Proxy/Load Balancer, **TLS Passthrough**, dan **Re-encryption** ke backend.
- Sertifikat, SNI, dan perbedaan keamanan koneksi eksternal dengan koneksi internal menuju backend.
- Mengapa aplikasi mungkin membutuhkan metadata proxy yang tepercaya untuk mengetahui bahwa client awalnya menggunakan `https`.

**Mental model:**

```text
Browser === HTTPS ===> Reverse Proxy
                            |
                    TLS Terminates Here
                            |
                      HTTP or HTTPS
                            |
                            v
                         Backend
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa HTTPS pada browser tidak otomatis berarti komunikasi antara proxy dan backend juga terenkripsi.

### Tahap 6 — CDN, WAF, dan Caching

**Pertanyaan utama:** Apa yang terjadi jika request melewati layanan *edge* sebelum mencapai origin server?

**Konsep yang perlu dipahami:**

- Perbedaan **CDN Edge** dan **Origin Server**.
- **Cache Hit** versus **Cache Miss**, serta dasar header dan kebijakan cache.
- **WAF (Web Application Firewall)** sebagai lapisan penyaringan request, beserta keterbatasannya.
- Mengapa response dapat berbeda karena lokasi, kondisi cache, atau kebijakan edge.
- Perbedaan fungsi CDN, Reverse Proxy, dan Load Balancer.

**Mental model:**

```text
Browser
   |
   v
CDN / Edge (+ optional WAF)
   |                   |
Cache Hit            Cache Miss
   |                   |
   v                   v
Response             Origin
                       |
                       v
                    Response
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa sebagian request tidak pernah sampai ke origin server.

### Tahap 7 — Service Discovery, Health Checks, dan Failover

**Pertanyaan utama:** Bagaimana infrastruktur menemukan backend yang sehat dan tetap melayani traffic ketika salah satu backend gagal?

**Konsep yang perlu dipahami:**

- **Service Discovery**: menemukan lokasi instance layanan yang tersedia.
- **Health Check**: menentukan apakah suatu instance layak menerima traffic.
- **Failover** dan penghapusan backend yang tidak sehat dari pemilihan route.
- Perbedaan antara server yang dapat dijangkau melalui jaringan dan aplikasi yang benar-benar sehat.

**Mental model:**

```text
Backend Registry / Discovery
            |
            v
      Load Balancer
       /    |    \
      v     v     v
   Healthy Down Healthy
      |           |
      +-----+-----+
            |
       Route Traffic
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa backend yang port-nya masih terbuka tetap bisa gagal dalam application health check.

---

## 3. Roadmap Lanjutan — Dari Fondasi ke Production Infrastructure

Setelah memahami Tahap 1–7, perdalam mekanisme yang terjadi di dalam aplikasi, sistem operasi, dan layanan pendukung. Setiap tahap menggunakan fondasi sebelumnya dan dapat dipelajari kembali ketika menemukan gap pemahaman.

### Tahap 8 — HTTP Deep Dive

**Pertanyaan utama:** Bagaimana HTTP message dibentuk, ditransmisikan, ditafsirkan, dan diteruskan oleh browser, proxy, serta backend?

**Konsep yang perlu dipahami:**

- HTTP request/response, request target, URL parsing, encoding, decoding, dan normalization.
- HTTP headers, cookies, methods, status codes, dan content negotiation.
- Message framing (`Content-Length`, chunked transfer encoding pada HTTP/1.1), connection reuse, dan hubungan HTTP dengan TCP/TLS.
- Multiplexing pada HTTP/2, dasar HTTP/3, serta perbedaan koneksi dan stream.
- Perubahan request/response dan forwarding headers ketika melewati proxy.

**Mental model:**

```text
HTTP Client -> Proxy -> HTTP Parser -> Application
               |             |
               v             v
          Forwarding     Request Data
```

**Indikator pemahaman:** Kamu dapat menelusuri request asli, hasil parsing pada backend, dan perubahan metadata setelah request melewati proxy.

**Eksperimen:** Gunakan HTTP Inspection Server yang sudah tersedia untuk mengamati URL, headers, body, serta perilaku parsing.

**Materi:**

- [HTTP Message & Request Processing](docs/web-application/http-request-processing.md)
- [URL, Path, Query String & URL Parsing](docs/web-application/url-path-query-string.md)
- [Encoding, Decoding & Normalization](docs/web-application/encoding-decoding-normalization.md)

### Tahap 9 — Linux, Process, dan Application Runtime

**Pertanyaan utama:** Apa yang terjadi pada sistem operasi ketika aplikasi berjalan, menerima koneksi, dan memproses request?

**Konsep yang perlu dipahami:**

- Process, thread, PID, process lifecycle, signal, dan service management dengan systemd.
- User, group, permission, dan filesystem.
- CPU, memory, virtual memory, file descriptor, socket, dan resource limits.
- Blocking dan non-blocking I/O, event loop, serta concurrency pada Node.js.
- Environment variables, konfigurasi runtime, graceful shutdown, dan resource cleanup.

**Mental model:**

```text
HTTP Request -> Kernel Socket -> Application Process
                                      |
                             +--------+--------+
                             |                 |
                           CPU              I/O
                             |                 |
                          Memory           Filesystem
```

**Indikator pemahaman:** Kamu dapat menjelaskan perbedaan process yang hidup, process yang sedang menerima koneksi, dan process yang mampu melayani request dengan baik.

**Eksperimen:** Jalankan beberapa instance Node.js, amati PID, socket, penggunaan CPU dan memory, lalu periksa perilaku ketika process dihentikan atau melakukan graceful shutdown.

### Tahap 10 — State, Database, dan Storage

**Pertanyaan utama:** Bagaimana aplikasi menyimpan data dan mempertahankan state ketika request dilayani oleh beberapa instance?

**Konsep yang perlu dipahami:**

- Stateless dan stateful service, session yang disimpan dalam memory lokal, dan shared session storage.
- Relational database, SQL query, index, execution plan, dan connection pooling.
- Transaction, ACID, isolation, locking, dan concurrent update.
- Cache pada data layer, expiration, invalidation, dan cache consistency.
- Persistent storage, replication, backup, dan restore.

**Mental model:**

```text
Load Balancer
     |
  +--+--+
  |     |
 App A App B
  |     |
  +--+--+
     |
 Shared Data Store
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa session yang hanya disimpan dalam memory satu instance bisa hilang ketika traffic berpindah, serta bagaimana transaksi database menjaga konsistensi data.

**Eksperimen:** Gunakan [PostgreSQL lab](../dev/postgresql/) untuk mengamati query, index, transaksi, dan akses data dari beberapa koneksi.

### Tahap 11 — Observability dan Troubleshooting

**Pertanyaan utama:** Bagaimana menemukan penyebab request yang lambat atau gagal ketika request melewati beberapa komponen?

**Konsep yang perlu dipahami:**

- Logs, metrics, dan traces sebagai sumber informasi tentang perilaku sistem.
- Request ID dan correlation ID untuk menelusuri request antarkomponen.
- Latency, throughput, error rate, saturation, serta percentile latency.
- Service Level Indicator (SLI) dan Service Level Objective (SLO).
- Health check, monitoring, alerting, dan perbedaan gejala dengan root cause.

**Mental model:**

```text
Client -> Proxy -> Backend -> Database
            |         |          |
           Log      Metric     Metric
            +---------+----------+
                      |
              Correlated Evidence
```

**Indikator pemahaman:** Kamu dapat menentukan apakah latency berasal dari proxy, backend, database, atau jaringan berdasarkan data observasi.

**Eksperimen:** Tambahkan request ID, latency, dan upstream status pada log Nginx dan Node.js. Simulasikan backend lambat, lalu cocokkan timestamp dan durasi pada masing-masing komponen.

### Tahap 12 — Reliability dan Distributed Systems

**Pertanyaan utama:** Bagaimana aplikasi tetap berfungsi ketika dependency lambat, traffic meningkat, atau suatu komponen mengalami kegagalan?

**Konsep yang perlu dipahami:**

- Partial failure, timeout, deadline, retry, exponential backoff, dan jitter.
- Idempotency serta risiko pengulangan operasi yang memiliki side effect.
- Rate limiting, bounded concurrency, backpressure, dan circuit breaker.
- Asynchronous processing, message queue, acknowledgement, dan duplicate delivery.
- Availability, consistency, replication lag, dan graceful degradation.

**Mental model:**

```text
Client -> API
           |
      Timeout / Retry
           |
           v
       Dependency
           |
     Success or Failure
           |
      Response / Fallback
```

**Indikator pemahaman:** Kamu dapat menjelaskan kapan retry membantu, kapan retry memperburuk overload, dan bagaimana menangani request berulang tanpa menghasilkan side effect ganda.

**Eksperimen:** Tambahkan delay dan error pada backend lokal, amati timeout serta retry, lalu bandingkan perilaku sebelum dan sesudah menerapkan batas concurrency.

### Tahap 13 — Container dan Container Networking

**Pertanyaan utama:** Bagaimana aplikasi dan dependency dapat berjalan dalam environment yang terisolasi dan dapat direproduksi?

**Konsep yang perlu dipahami:**

- Perbedaan image, container, dan virtual machine.
- Namespace untuk isolasi dan cgroups untuk pembatasan resource.
- Dockerfile, image layers, build context, dan container lifecycle.
- Bridge network, DNS antarkontainer, port publishing, dan network isolation.
- Volume, bind mount, environment variables, dan Docker Compose.

**Mental model:**

```text
Host OS / Kernel
      |
 Docker Network
      |
 +----+---------+---------+
 |              |         |
Nginx        Node.js  PostgreSQL
                          |
                      Volume
```

**Indikator pemahaman:** Kamu dapat menjelaskan bagaimana beberapa container menggunakan kernel host, berkomunikasi melalui network internal, dan mempertahankan data melalui volume.

**Eksperimen:** Jalankan Nginx, beberapa instance Node.js, dan PostgreSQL dalam satu Compose project. Amati perbedaan alamat internal container dan port yang dipublikasikan ke host.

### Tahap 14 — Deployment, CI/CD, dan Container Orchestration

**Pertanyaan utama:** Bagaimana versi aplikasi baru dapat dikirim ke environment yang berjalan secara berulang dan dengan gangguan minimum?

**Konsep yang perlu dipahami:**

- Build, test, artifact, versioning, registry, dan CI/CD pipeline.
- Konfigurasi per environment, secret injection, dan database migration.
- Rolling deployment, blue-green deployment, canary deployment, serta rollback.
- Desired state, scheduler, workload, readiness, liveness, dan service discovery.
- Dasar Kubernetes berupa Pod, Deployment, Service, Ingress, dan autoscaling.

**Mental model:**

```text
Source Code -> Build & Test -> Versioned Artifact
                                     |
                                     v
                              Deployment Controller
                                     |
                              Healthy Instances
                                     |
                                 Traffic
```

**Indikator pemahaman:** Kamu dapat menjelaskan bagaimana traffic dialihkan menuju versi baru yang siap menerima request dan apa yang terjadi apabila deployment gagal.

**Eksperimen:** Mulai dengan dua versi backend lokal di belakang Nginx. Lakukan perpindahan traffic dan rollback, kemudian pelajari cara orchestrator mengotomatisasi mekanisme tersebut.

### Tahap 15 — Cloud Infrastructure, Security, dan Disaster Recovery

**Pertanyaan utama:** Bagaimana infrastruktur production dirancang agar service dapat diakses sesuai kebutuhan, resource terlindungi, dan data dapat dipulihkan?

**Konsep yang perlu dipahami:**

- Virtual network, subnet, route table, firewall, NAT, dan public/private addressing.
- Identity and Access Management (IAM), service identity, least privilege, dan secret management.
- Encryption in transit dan at rest, serta certificate lifecycle.
- Infrastructure as Code (IaC), configuration drift, dan pengelolaan perubahan.
- Availability Zone, region, redundancy, backup, Recovery Point Objective (RPO), dan Recovery Time Objective (RTO).

**Mental model:**

```text
Internet -> Public Edge
                 |
          Private Application Network
                 |
            Data Services
                 |
           Backups / Recovery
```

**Indikator pemahaman:** Kamu dapat menjelaskan batas akses antarservice, penyebab sebuah komponen dapat dijangkau dari internet atau jaringan internal, dan bagaimana data dipulihkan setelah kegagalan.

**Eksperimen:** Modelkan public gateway, backend internal, dan database pada network terpisah di environment lokal. Uji konektivitas sesuai kebutuhan service serta proses backup dan restore.

### Tahap 16 — Integrated System Design

**Pertanyaan utama:** Bagaimana seluruh komponen digabungkan menjadi sistem yang mampu melayani traffic, mempertahankan data, beradaptasi terhadap kegagalan, dan dikembangkan secara bertahap?

**Konsep yang perlu dipahami:**

- End-to-end request flow, data flow, dan dependency antarservice.
- Capacity planning, horizontal/vertical scaling, dan bottleneck identification.
- Failure domains, redundancy, trade-off consistency dan availability.
- Trust boundaries, observability, deployment, dan operational recovery.
- Pemilihan arsitektur berdasarkan kebutuhan traffic, data, reliability, security, dan operasional.

**Mental model:**

```text
Browser -> DNS -> CDN / Edge -> Nginx / Load Balancer
                                      |
                               Application Instances
                                      |
                             +--------+---------+
                             |                  |
                          Database            Queue
                             |                  |
                          Backup              Worker

               Monitoring + Logging + Deployment
```

**Indikator pemahaman:** Kamu dapat merancang arsitektur sederhana, menjelaskan peran setiap komponen, memprediksi dampak kegagalan, dan membuktikan asumsi melalui observasi.

**Eksperimen:** Bangun satu aplikasi lokal yang menggabungkan reverse proxy, beberapa instance backend, database, logging, dan health check. Uji request normal, backend failure, slow dependency, deployment, dan data recovery secara bertahap.

---

## 4. Perbedaan Fungsi Setiap Komponen

| Komponen | Pertanyaan yang dijawab |
|---|---|
| **DNS** | IP address apa yang menjadi tujuan hasil resolusi sebuah hostname? |
| **Web Server** | Bagaimana HTTP request diterima dan dilayani? |
| **Virtual Host** | Konfigurasi atau website mana yang cocok dengan hostname ini? |
| **Reverse Proxy** | Upstream/backend mana yang menerima request ini? |
| **Load Balancer** | Instance backend mana yang dipilih untuk menangani traffic? |
| **TLS Termination** | Di mana koneksi TLS berakhir dan data HTTPS didekripsi? |
| **CDN** | Apakah konten dapat dilayani dari edge atau cache? |
| **WAF** | Apakah request diizinkan berdasarkan aturan keamanan? |
| **Health Check** | Backend mana yang saat ini layak menerima traffic? |
| **HTTP Parser** | Bagaimana request/response diproses menjadi data yang dapat digunakan aplikasi? |
| **Application Runtime** | Bagaimana process menggunakan resource sistem untuk menjalankan aplikasi? |
| **Database / Storage** | Di mana data dan state disimpan serta bagaimana konsistensinya dijaga? |
| **Observability** | Bagaimana perilaku sistem diukur dan kegagalan ditelusuri? |
| **Reliability Mechanisms** | Bagaimana sistem merespons dependency lambat, overload, dan partial failure? |
| **Container** | Bagaimana aplikasi dijalankan dengan environment dan resource terisolasi? |
| **Orchestrator** | Bagaimana instance dikelola agar sesuai desired state? |
| **CI/CD Pipeline** | Bagaimana versi aplikasi dibangun, diuji, dan dikirim ke environment tujuan? |
| **Cloud Infrastructure** | Bagaimana networking, identity, resource, dan recovery dikelola di production? |

**Penting:** Semua istilah di atas menggambarkan **peran atau fungsi**, bukan berarti harus ada satu mesin fisik terpisah untuk setiap fungsi. Satu instance **Nginx** bisa menjadi Web Server, memilih Virtual Host, menjalankan Reverse Proxy, melakukan TLS Termination, dan berperan sebagai Load Balancer.

## 5. Urutan Belajar yang Disarankan

```text
[1] Web Server
        |
        v
[2] Virtual Host
        |
        v
[3] Reverse Proxy
        |
        v
[4] Load Balancer
        |
        v
[5] TLS Termination
        |
        v
[6] CDN + WAF + Caching
        |
        v
[7] Service Discovery + Health Checks + Failover
        |
        v
[8] HTTP Deep Dive
        |
        v
[9] Linux + Process + Application Runtime
        |
        v
[10] State + Database + Storage
        |
        v
[11] Observability + Troubleshooting
        |
        v
[12] Reliability + Distributed Systems
        |
        v
[13] Container + Container Networking
        |
        v
[14] Deployment + CI/CD + Orchestration
        |
        v
[15] Cloud Infrastructure + Security + Recovery
        |
        v
[16] Integrated System Design
```

Untuk setiap tahap, gunakan pola belajar berikut:

```text
Konsep
   |
   v
Fungsi / Tujuan
   |
   v
Hubungan dengan Komponen Lain
   |
   v
Mental Model End-to-End
   |
   v
Amati Perilakunya
   |
   v
Lab Lokal (Opsional)
```

Tujuannya adalah **memahami mengapa sebuah komponen dibutuhkan dan bagaimana hubungannya dengan komponen lain**, bukan sekadar menghafal perintah konfigurasi.

## 6. Target Pemahaman Setelah Roadmap Selesai

Setelah menyelesaikan materi ini, kamu diharapkan mampu menjelaskan alur berikut tanpa harus menghafal command:

> Browser melakukan DNS resolution untuk mendapatkan IP dari hostname, lalu membuat koneksi menuju infrastruktur di depan website. Infrastruktur tersebut menerima request dan memilih Virtual Host yang cocok. TLS bisa diakhiri pada Reverse Proxy atau Load Balancer. Reverse Proxy dapat meneruskan request, sedangkan Load Balancer dapat memilih backend yang sehat. CDN cache mungkin langsung mengembalikan response tanpa meneruskan request ke origin. Response selanjutnya dikirim kembali melalui infrastruktur terkait menuju browser.

Pada akhir Tahap 16, kamu juga diharapkan mampu:

- Menelusuri perjalanan request hingga application runtime dan data layer.
- Menjelaskan bagaimana state, transaksi, dan concurrency memengaruhi konsistensi.
- Mendiagnosis bottleneck atau kegagalan berdasarkan logs, metrics, dan traces.
- Menjalankan serta memperbarui service dengan konfigurasi, isolasi, dan pemulihan yang terencana.
- Menjelaskan trade-off keputusan arsitektur serta membuktikannya melalui lab lokal.

**Titik kelanjutan:** HTTP Message Framing merupakan topik yang terakhir dibahas. HTTP Connection Reuse dapat menjadi kelanjutan setelah konsep framing dipahami. Content-Type & Body Parsing serta HTTP Methods & Semantics tetap tercantum dalam roadmap; status penguasaan masing-masing belum dikonfirmasi.

Gunakan urutan ini sebagai panduan belajar. Kembali ke fondasi bila muncul gap pemahaman dan lanjutkan ketika sudah bisa menjelaskan mental model serta memprediksi perilaku komponen yang sedang dipelajari.


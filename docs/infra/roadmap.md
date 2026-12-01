# Roadmap Infrastruktur Web dan Arsitektur Server

> **Fokus:** Memahami konsep dan mental model terlebih dahulu, kemudian mengamati perilaku sistem dan mencoba lab sederhana.
>
> **Tujuan:** Memahami bagaimana HTTP(S) request mencapai website dan backend yang tepat, serta bagaimana infrastruktur menangani traffic, keamanan, dan kegagalan.
>
> **Prasyarat:** Materi **Hostname → DNS Resolution → IP Address / Routing → TCP Connection → TLS Handshake → HTTP Request / Response**.

---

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

## 3. Perbedaan Fungsi Setiap Komponen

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

**Penting:** Semua istilah di atas menggambarkan **peran atau fungsi**, bukan berarti harus ada satu mesin fisik terpisah untuk setiap fungsi. Satu instance **Nginx** bisa menjadi Web Server, memilih Virtual Host, menjalankan Reverse Proxy, melakukan TLS Termination, dan berperan sebagai Load Balancer.

## 4. Urutan Belajar yang Disarankan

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

## 5. Hubungan dengan Web Bug Bounty

Memahami arsitektur ini akan membantu kamu memahami:

- **Virtual Host Discovery:** hostname berbeda dapat membuka website berbeda pada IP yang sama.
- **Host Header Handling:** bagaimana proxy dan aplikasi menggunakan hostname yang diminta client.
- **Reverse Proxy Trust Boundary:** forwarding header mana yang boleh dipercaya oleh backend.
- **Origin Exposure:** apa dampaknya jika origin bisa diakses tanpa melalui lapisan edge yang seharusnya.
- **Caching Behavior:** mengapa response dapat berasal dari lapisan berbeda atau bergantung pada *cache key*.
- **Backend Inconsistency:** mengapa perilaku satu layanan bisa berbeda ketika ditangani instance backend yang berbeda.

Lakukan pengujian hanya pada sistem atau aset yang **secara eksplisit mengizinkan pengujian dan termasuk dalam scope**.

## 6. Target Pemahaman Setelah Roadmap Selesai

Setelah menyelesaikan materi ini, kamu diharapkan mampu menjelaskan alur berikut tanpa harus menghafal command:

> Browser melakukan DNS resolution untuk mendapatkan IP dari hostname, lalu membuat koneksi menuju infrastruktur di depan website. Infrastruktur tersebut menerima request dan memilih Virtual Host yang cocok. TLS bisa diakhiri pada Reverse Proxy atau Load Balancer. Reverse Proxy dapat meneruskan request, sedangkan Load Balancer dapat memilih backend yang sehat. CDN cache mungkin langsung mengembalikan response tanpa meneruskan request ke origin. Response selanjutnya dikirim kembali melalui infrastruktur terkait menuju browser.

**Topik berikutnya:** **Web Server**, kemudian **Virtual Host (VHost)**.

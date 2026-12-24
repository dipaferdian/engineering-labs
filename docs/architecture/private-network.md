# Private Network dalam Cloud Infrastructure

## 1. Apa itu Private Network?

Private Network adalah jaringan privat yang memungkinkan instance seperti Virtual Machine (VM) dan Pod berkomunikasi secara internal tanpa harus membuka port service ke public internet. Mental model-nya mirip LAN, tetapi berada dalam cloud infrastructure. Implementasinya tidak harus berupa LAN fisik atau satu subnet.

Private Network menyediakan konektivitas, bukan menjalankan aplikasi, mengatur autentikasi aplikasi, atau otomatis mengenkripsi traffic.

## 2. Mengapa dibutuhkan?

- **Security:** database, cache, dan internal API tidak perlu memiliki public endpoint.
- **Network isolation:** membatasi konektivitas antar kelompok instance.
- **Service discovery:** menggunakan hostname internal untuk menemukan instance, jika didukung provider.
- **Distributed systems:** memungkinkan komponen aplikasi berjalan pada mesin berbeda.
- **Separation of concerns:** memisahkan application server, database, cache, dan worker.

## 3. Public Network vs Private Network

| Aspek | Public Network | Private Network |
|---|---|---|
| Tujuan | Komunikasi dengan dunia luar | Komunikasi internal |
| Alamat | Public IP atau public domain | Private IP atau hostname internal |
| Akses | Bergantung pada routing, ingress, dan firewall publik | Bergantung pada membership, routing, dan firewall internal |
| Contoh | Website, public API, webhook GitHub | Database, Redis, internal API |

Satu VM dapat memiliki konektivitas publik sekaligus privat. Bergabung ke private network tidak otomatis menutup akses publik yang sebelumnya tersedia.

## 4. Mental model arsitektur

```text
Internet / GitHub
       |
       v
Public Ingress / Nginx
       |
       v
+--------- Private Network: backend ---------+
|                                            |
|  VPS A: Node.js :3000                      |
|       |                                    |
|       +----> VPS B: PostgreSQL :5432       |
|       |                                    |
|       +----> VPS C: Redis :6379            |
|                                            |
+--------------------------------------------+
```

Pengguna mengakses public API. Application server kemudian mengakses database dan cache melalui private network. Database dan cache tidak perlu dipublikasikan melalui Nginx.

## 5. Private Network pada lab saat ini

Berdasarkan dashboard provider:

| Komponen | Nilai |
|---|---|
| Nama network | `backend` |
| Anggota | `test-instance-1` |
| Hostname internal | `test-instance-1-8lusdk` |
| Kapasitas | 1 dari 20 instance |

Dashboard menyatakan bahwa Pod dan VM dalam network yang sama dapat saling mengakses semua port melalui hostname, tenant lain tidak dapat masuk, dan satu instance dapat bergabung ke beberapa network.

Saat ini hanya ada satu anggota. Untuk menguji komunikasi antar-instance, tambahkan VM atau Pod kedua ke network tersebut.

Detail implementasi provider (misalnya virtual bridge, overlay network, routing, atau internal DNS) belum diverifikasi. Jangan mengasumsikan teknologi tertentu hanya berdasarkan tampilan dashboard.

## 6. Bagaimana komunikasi terjadi?

Misalnya instance kedua menjalankan:

```bash
curl -i http://test-instance-1-8lusdk:3000/health
```

Secara konseptual:

1. Sistem melakukan hostname resolution untuk mendapatkan alamat tujuan.
2. Kernel memilih route menuju alamat tersebut.
3. Client membuka TCP connection ke port 3000.
4. Node.js menerima HTTP request melalui listening socket.
5. Node.js mengirim HTTP response.

Request ini tidak perlu melalui public domain atau Nginx apabila service diakses langsung melalui private network.

Hostname resolution bukan jaminan konektivitas: hostname dapat ditemukan tetapi TCP connection tetap gagal jika service berhenti, route tidak tersedia, atau firewall memblokir traffic.

## 7. Binding address dan listening socket

| Binding address | Makna |
|---|---|
| `127.0.0.1:3000` | Hanya dapat diakses dari host/network namespace yang sama melalui loopback |
| `0.0.0.0:3000` | Listening pada semua alamat IPv4 lokal |
| `PRIVATE_IP:3000` | Listening pada alamat IPv4 privat tertentu |

Contoh Node.js menggunakan built-in module:

```javascript
const http = require('node:http');

const server = http.createServer((req, res) => {
  res.end('Hello from private network');
});

server.listen(3000, '0.0.0.0');
```

`0.0.0.0` adalah wildcard binding address, bukan alamat tujuan yang digunakan client. Client tetap menggunakan hostname atau IP tujuan yang sebenarnya.

Binding ke semua interface tidak otomatis membuka port publik, tetapi dapat membuat service dapat dijangkau melalui interface publik jika routing, firewall, dan port forwarding mengizinkan. Gunakan binding yang sesuai kebutuhan.

## 8. Hubungan dengan komponen infrastructure

| Komponen | Tanggung jawab |
|---|---|
| Private Network | Konektivitas internal antar-instance |
| Hostname resolution | Menerjemahkan nama host menjadi alamat |
| Firewall | Mengontrol traffic yang diizinkan |
| Nginx | Meneruskan HTTP request ke upstream |
| systemd | Mengelola lifecycle proses |
| Node.js | Menjalankan aplikasi dan membuka listening socket |
| TLS | Melindungi komunikasi dengan enkripsi dan autentikasi peer sesuai konfigurasi |

Private Network tidak menggantikan authentication, authorization, TLS, atau firewall. Anggota network yang mengalami kompromi dapat mencoba mengakses service internal lainnya. Terapkan least privilege dan batasi membership sesuai kebutuhan.

## 9. Contoh penggunaan database dan cache

Misalnya terdapat dua hostname internal tambahan, `database-server` dan `cache-server`:

```env
DATABASE_URL=postgresql://user:password@database-server:5432/mydb
REDIS_URL=redis://cache-server:6379
```

Nama host dan credential tersebut hanya contoh. Gunakan hostname yang diberikan provider dan simpan credential sebenarnya secara aman. Database dan Redis tetap perlu dikonfigurasi untuk menerima koneksi internal yang sah; contoh URL Redis di atas tidak menunjukkan autentikasi atau TLS.

## 10. Lab opsional: observasi komunikasi antar-VM

### Persiapan

- Tambahkan instance kedua ke network `backend`.
- Pastikan aplikasi Node.js pada VM pertama berjalan di port 3000.
- Pastikan binding address dan firewall mengizinkan koneksi internal yang diperlukan.

Pada VM pertama:

```bash
sudo ss -lntp 'sport = :3000'
curl -i http://127.0.0.1:3000/health
```

Pada instance kedua:

```bash
getent hosts test-instance-1-8lusdk
curl -v --connect-timeout 5 http://test-instance-1-8lusdk:3000/health
```

`getent hosts` menguji hostname resolution melalui mekanisme resolver sistem. `curl` menguji konektivitas TCP dan HTTP sekaligus. Endpoint `/health` mengikuti contoh aplikasi lab; sesuaikan jika berbeda.

### Interpretasi hasil

| Hasil | Kemungkinan makna |
|---|---|
| Could not resolve host | Hostname resolution gagal; periksa nama dan membership network |
| Connection refused | Koneksi ditolak; periksa listening socket dan firewall |
| Connection timed out | Periksa routing, firewall, atau konektivitas network |
| HTTP 404 | HTTP server merespons, tetapi resource/path tidak ditemukan |
| HTTP 200 | Request berhasil jika endpoint memang mengembalikan 200 |

Hasil di atas adalah panduan diagnosis, bukan hasil eksperimen yang sudah dilakukan. Lab antar-instance belum diverifikasi.

## 11. Menentukan private IP address sendiri

### Problem

Apakah kita harus mendapatkan IP address dari ISP atau cloud provider untuk membangun private network sendiri? Tidak. Kita dapat menentukan private IPv4 address dan subnet sendiri dalam jaringan yang kita kelola, selama tidak terjadi konflik alamat atau routing dan network infrastructure mendukung konfigurasi tersebut.

### 11.1. RFC 1918 — Private IPv4 address space

RFC 1918 menyediakan tiga blok alamat IPv4 untuk penggunaan privat:

| Network (CIDR) | Rentang alamat |
|---|---|
| `10.0.0.0/8` | `10.0.0.0` – `10.255.255.255` |
| `172.16.0.0/12` | `172.16.0.0` – `172.31.255.255` |
| `192.168.0.0/16` | `192.168.0.0` – `192.168.255.255` |

Alamat tersebut tidak memerlukan alokasi individual dari ISP dan tidak dimaksudkan untuk dirutekan secara global di public internet. Jaringan yang terpisah dapat menggunakan alamat yang sama. Namun, overlapping subnet dapat menimbulkan routing conflict ketika jaringan tersebut dihubungkan, misalnya melalui VPN.

### 11.2. Contoh subnet buatan sendiri

Misalnya kita memilih `10.20.30.0/24` untuk backend infrastructure:

```text
Private Network: 10.20.30.0/24
       |
       +-- Application Server : 10.20.30.10
       +-- PostgreSQL         : 10.20.30.20
       +-- Redis              : 10.20.30.30
```

| Komponen | Nilai |
|---|---|
| Network address | `10.20.30.0` |
| Prefix length | `/24` |
| Subnet mask | `255.255.255.0` |
| Host address range | `10.20.30.1` – `10.20.30.254` |
| Broadcast address | `10.20.30.255` |

Pada subnet `/24` biasa, terdapat 254 alamat host, sebelum memperhitungkan alamat tambahan yang mungkin dicadangkan oleh provider. Setiap IP harus unik dalam subnet yang sama. Contoh di atas merupakan desain ilustratif, bukan konfigurasi aktual network `backend` pada lab.

### 11.3. Menetapkan IP address di Linux

Contoh static IP configuration pada network interface yang kita kelola:

```bash
# Identifikasi network interface
ip -br addr

# Tambahkan alamat IPv4
sudo ip addr add 10.20.30.10/24 dev eth0

# Verifikasi alamat dan routing table
ip addr show dev eth0
ip route
```

- `10.20.30.10`: alamat IPv4 yang dipilih.
- `/24`: prefix length yang menentukan bagian network dari alamat.
- `eth0`: network interface contoh; sesuaikan dengan interface sebenarnya.

Perintah `ip addr add` menambahkan alamat, bukan mengganti alamat lama. Konfigurasi runtime ini umumnya tidak bertahan setelah reboot. Gunakan network manager yang sesuai untuk konfigurasi permanen.

**Penting:** lakukan perubahan pada interface lab yang terisolasi. Jangan menetapkan IP sembarangan pada interface VPS atau interface yang sedang digunakan untuk SSH. Provider dapat membatasi alamat yang diizinkan, dan perubahan routing dapat mengganggu koneksi.

Untuk menghapus alamat tambahan tersebut:

```bash
sudo ip addr del 10.20.30.10/24 dev eth0
```

### 11.4. Mengapa menetapkan IP saja tidak cukup?

IP address merupakan alamat logis pada Layer 3. Menetapkan alamat pada interface tidak otomatis menciptakan jaringan atau membuat perangkat lain dapat menjangkaunya.

Untuk komunikasi langsung pada subnet IPv4 yang sama melalui Ethernet, kedua perangkat membutuhkan konektivitas Layer 2 yang sesuai. ARP digunakan untuk menemukan link-layer address tujuan. Untuk komunikasi melalui subnet berbeda, dibutuhkan routing dan jalur balik yang sesuai. Firewall juga harus mengizinkan traffic yang diperlukan.

| Komponen | Tanggung jawab |
|---|---|
| IP address | Alamat logis pada network interface |
| Subnet | Mendefinisikan kelompok alamat dan prefix network |
| Network infrastructure | Menyediakan jalur komunikasi antarperangkat |
| ARP | Resolusi alamat IPv4 ke MAC address pada link Ethernet lokal |
| Routing | Menentukan jalur atau next hop menuju destination |
| Firewall | Mengontrol traffic yang diizinkan |

### 11.5. Bagaimana jika menggunakan IP di luar RFC 1918?

Secara teknis, Linux dapat menerima alamat seperti `11.22.33.10/24`. Namun, alamat tersebut berada dalam public address space, bukan private address space RFC 1918.

Menggunakannya secara internal tanpa hak atas blok tersebut dapat menyebabkan routing conflict, misalnya ketika host mencoba mengakses alamat publik yang sebenarnya tetapi kernel memilih local route. Gunakan blok RFC 1918 untuk private IPv4 network biasa. Tidak semua alamat di luar RFC 1918 merupakan alamat publik yang dapat digunakan; terdapat pula address space khusus seperti loopback dan link-local.

### 11.6. Hubungan dengan cloud private network

| Mekanisme | Penentu alamat |
|---|---|
| Provider-managed network | Cloud provider mengelola alokasi alamat |
| User-configured subnet | Pengguna memilih subnet sesuai batasan provider |
| DHCP | DHCP server memberikan konfigurasi alamat secara otomatis |
| Static IP configuration | Alamat dikonfigurasi secara manual atau melalui mekanisme provider |

Mekanisme di atas tidak selalu saling eksklusif. Sebagai contoh, provider dapat mengalokasikan alamat dari subnet pilihan pengguna melalui DHCP.

Pada lab `backend`, kemampuan menentukan custom subnet atau static private IP belum diverifikasi. Hostname internal yang diberikan provider tidak membuktikan bahwa pengguna dapat bebas mengubah alamat interface. Periksa dokumentasi provider sebelum melakukan konfigurasi manual.

### 11.7. Diagnosis dan verifikasi

Jika dua host pada jaringan lab sudah dikonfigurasi dengan alamat yang sesuai, tetapi gagal berkomunikasi, periksa alamat, route, konektivitas, dan firewall.

```bash
ip -br addr
ip route get 10.20.30.20
ping -c 3 10.20.30.20
ip neigh
```

`ip route get` menunjukkan route yang dipilih kernel; `ip neigh` menampilkan neighbor cache (termasuk entri ARP untuk IPv4). `ping` menguji komunikasi ICMP, bukan availability aplikasi. Kegagalan ping tidak selalu berarti TCP juga gagal.

Contoh perintah ini merupakan panduan diagnosis, bukan hasil eksperimen yang telah dilakukan.

### 11.8. Core mental model

Kita dapat menentukan alamat IP privat sendiri, tetapi IP address, subnet, network infrastructure, dan routing memiliki tanggung jawab berbeda. Alamat yang valid tidak menjamin konektivitas.

Pertanyaan recall untuk sesi berikutnya:

- Mengapa dua private network yang terpisah dapat menggunakan IP address yang sama?
- Mengapa menambahkan IP address ke interface belum tentu membuat host lain dapat mengaksesnya?
- Apa yang terjadi jika dua jaringan dengan subnet yang overlap dihubungkan?

## 12. Kesimpulan

Public Network menghubungkan service dengan dunia luar, sedangkan Private Network menyediakan jalur komunikasi internal antar-instance. Nginx mengelola HTTP traffic, systemd mengelola proses, dan aplikasi membuka socket untuk menerima koneksi.

Private Network merupakan fondasi multi-tier architecture, microservices, dan distributed systems. Namun, private connectivity bukan berarti semua traffic otomatis aman atau terenkripsi.

## Referensi lanjutan

- RFC 1918 — Address Allocation for Private Internets: https://www.rfc-editor.org/rfc/rfc1918
- Node.js HTTP API: https://nodejs.org/api/http.html
- Linux `ss`: `man ss`
- Linux `getent`: `man getent`
- Linux IP configuration dan routing: `man ip-address`, `man ip-route`, `man ip-neighbour`

RFC 1918 menjelaskan private IPv4 address space, bukan implementasi private network spesifik provider.

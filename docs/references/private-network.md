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

## 11. Kesimpulan

Public Network menghubungkan service dengan dunia luar, sedangkan Private Network menyediakan jalur komunikasi internal antar-instance. Nginx mengelola HTTP traffic, systemd mengelola proses, dan aplikasi membuka socket untuk menerima koneksi.

Private Network merupakan fondasi multi-tier architecture, microservices, dan distributed systems. Namun, private connectivity bukan berarti semua traffic otomatis aman atau terenkripsi.

## Referensi lanjutan

- RFC 1918 — Address Allocation for Private Internets: https://www.rfc-editor.org/rfc/rfc1918
- Node.js HTTP API: https://nodejs.org/api/http.html
- Linux `ss`: `man ss`
- Linux `getent`: `man getent`

RFC 1918 menjelaskan private IPv4 address space, bukan implementasi private network spesifik provider.

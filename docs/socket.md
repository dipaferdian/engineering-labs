# Linux Networking & Socket Fundamentals

> Domain: Operating System / Networking  
> Subdomain: Kernel Networking, Socket Programming, Network Diagnostics  
> Environment: Ubuntu Linux, Node.js  
> Status: Materi dan lab siap dipelajari; eksperimen belum diverifikasi pada mesin pengguna.

## 1. Learning objectives

- Memahami socket sebagai resource kernel, bukan protocol.
- Membedakan socket, TCP, UDP, IP, port, endpoint dan file descriptor.
- Memahami lifecycle listening socket, connected socket, serta TCP state.
- Membaca output `ss` dan membuktikan mekanisme dengan packet capture dan system call tracing.
- Menghubungkan konsep dengan Nginx dan production infrastructure.

## 2. What, why, dan posisi socket

Secara literal socket berarti tempat sambungan. Secara teknis, socket adalah endpoint komunikasi yang dapat diakses aplikasi melalui API OS. Pada Linux, socket merupakan objek kernel yang biasanya diakses melalui file descriptor (FD), yaitu integer dalam tabel descriptor suatu process.

Socket menyediakan abstraksi agar aplikasi tidak perlu mengimplementasikan sendiri packet processing, TCP retransmission, sequencing, routing, atau pengelolaan buffer. Kernel mengerjakan fungsi tersebut untuk Internet socket biasa. Socket juga dapat dipakai untuk IPC (Inter-Process Communication), tanpa jaringan IP.

| Konsep | Arti dan tanggung jawab | Domain |
|---|---|---|
| Socket | Endpoint komunikasi | OS |
| FD | Handle resource dalam process | OS |
| TCP | Transmission Control Protocol; reliable ordered byte stream | Networking |
| UDP | User Datagram Protocol; datagram tanpa jaminan delivery | Networking |
| IP | Internet Protocol; addressing dan packet delivery | Networking |
| Port | Nomor endpoint transport, 16 bit | Networking |
| Endpoint | Alamat komunikasi; untuk TCP/UDP biasanya IP dan port | Networking / OS |
| HTTP | Aturan pertukaran pesan aplikasi | Application protocol |
| Nginx | Software yang menggunakan socket untuk melayani request | Web Server |

```mermaid
flowchart TD
    A[Application: Nginx / Node.js] --> B[Socket API / system calls]
    B --> C[Kernel socket dan buffers]
    C --> D[TCP atau UDP]
    D --> E[IP routing]
    E --> F[Network interface atau loopback]
    C --> G[Unix Domain Socket: local IPC]
```

Diagram merupakan model konseptual, bukan layer OSI formal. Socket bukan protocol dan bukan layer OSI tersendiri.

## 3. Address family, socket type, protocol

Linux menyediakan `socket(domain, type, protocol)` yang mengembalikan FD jika berhasil.

| Address family | Fungsi |
|---|---|
| AF_INET | IPv4 |
| AF_INET6 | IPv6 |
| AF_UNIX | IPC lokal, pathname atau abstract namespace Linux |
| AF_PACKET | Akses packet link layer Linux |

| Socket type | Contoh protocol | Semantik |
|---|---|---|
| SOCK_STREAM | TCP, Unix stream | Byte stream berurutan dan reliable |
| SOCK_DGRAM | UDP, Unix datagram | Message boundary dipertahankan; jaminan delivery bergantung protocol |
| SOCK_RAW | Raw IP / ICMP | Akses protocol tingkat rendah; biasanya memerlukan privilege |
| SOCK_SEQPACKET | SCTP, Unix seqpacket | Reliable, berurutan, message boundary dipertahankan |

Contoh TCP IPv4: `socket(AF_INET, SOCK_STREAM, 0)`. Nilai protocol 0 meminta default yang sesuai dengan family dan type. UDP IPv4 menggunakan `SOCK_DGRAM`.

Unix Domain Socket tidak membutuhkan IP atau port. Path seperti `/run/app.sock` dapat menjadi alamat lokal; permission filesystem dapat mengendalikan akses pathname socket.

## 4. Binding, port, dan file descriptor

Binding berarti mengaitkan socket dengan local address. `bind()` dapat meminta port tertentu atau port 0 agar kernel memilih port yang tersedia. Client TCP biasanya memperoleh ephemeral port secara otomatis ketika `connect()`.

| Binding | Makna |
|---|---|
| 127.0.0.1:8080 | IPv4 loopback; akses langsung hanya dalam network namespace yang sama |
| 0.0.0.0:8080 | Semua local IPv4 address; akses eksternal bergantung routing/firewall |
| [::1]:8080 | IPv6 loopback |
| [::]:8080 | IPv6 wildcard; penerimaan IPv4 bergantung IPV6_V6ONLY dan konfigurasi |

TCP dan UDP mempunyai ruang port terpisah. Dua TCP listener pada alamat dan port yang sama biasanya konflik, dengan pengecualian seperti SO_REUSEPORT. Port tidak sama dengan FD: FD hanya bermakna dalam process yang memilikinya. Beberapa process dapat memegang descriptor untuk objek socket yang sama melalui fork atau descriptor passing.

## 5. TCP server lifecycle

```mermaid
sequenceDiagram
    participant A as Server application
    participant K as Server kernel
    participant C as Client kernel
    A->>K: socket(), bind(), listen()
    Note over K: Listening socket: LISTEN
    C->>K: SYN
    K->>C: SYN-ACK
    C->>K: ACK
    Note over K: Connected socket: ESTABLISHED
    A->>K: accept()
    K-->>A: New connected FD
    C->>K: TCP data
    A->>K: read()/recv()
    K-->>A: Bytes from receive buffer
    A->>K: write()/send()
    K->>C: TCP data
```

| API | Fungsi | Dampak |
|---|---|---|
| socket() | Membuat socket | Menghasilkan FD |
| bind() | Menentukan local address | Konflik dapat menghasilkan EADDRINUSE |
| listen() | Menjadikan stream socket passive listener | LISTEN, menyiapkan backlog |
| connect() | Client meminta koneksi ke peer | Kernel menjalankan TCP handshake |
| accept()/accept4() | Mengambil koneksi dari accept queue | FD connected socket baru |
| read()/recv() | Membaca bytes dari socket | Dapat menunggu atau menghasilkan EAGAIN pada non-blocking I/O |
| write()/send() | Menyerahkan bytes untuk dikirim | Tidak membuktikan peer application sudah membaca |
| shutdown() | Menutup satu atau kedua arah komunikasi | TCP mendukung half-close |
| close() | Melepaskan FD | Objek dilepas setelah referensi terkait berakhir; TCP teardown dapat berlanjut |

TCP handshake berlangsung di kernel, tidak harus menunggu aplikasi memanggil `accept()`. Listening socket tetap LISTEN; koneksi baru memiliki state sendiri.

```text
Client A 127.0.0.1:52100 ── TCP ── Connected socket A :8080
Client B 127.0.0.1:52101 ── TCP ── Connected socket B :8080
                                    Listening socket :8080 (tetap LISTEN)
```

TCP connection dibedakan dengan 4-tuple: source IP, source port, destination IP, destination port (dalam konteks protocol dan network namespace). Karena itu satu server port dapat melayani banyak koneksi.

## 6. UDP lifecycle dan UNCONN

UDP bersifat connectionless: tidak ada TCP-style handshake, retransmission, atau ordered delivery yang dijamin protocol. Server cukup membuat socket dan melakukan bind. `recvfrom()` memperoleh datagram beserta alamat pengirim; `sendto()` menentukan tujuan respons.

```mermaid
sequenceDiagram
    participant C as UDP client
    participant S as UDP server socket
    Note over S: bind(): UNCONN
    C->>S: Datagram + source IP/port
    S->>C: Response datagram
    Note over S: Tetap UNCONN
```

UNCONN (Unconnected) berarti tidak ada peer tetap, bukan service mati. UDP socket yang sudah bind dapat menerima datagram dari banyak peer. UDP juga mendukung `connect()` untuk menetapkan default peer dan memfilter datagram masuk; `ss` dapat menampilkan ESTAB. Tidak terjadi handshake UDP dan tidak ada jaminan peer hidup. UNCONN juga dapat muncul pada family socket lain; bukan state eksklusif UDP.

## 7. Socket state: LISTEN, UNCONN, ESTAB

| State | Arti | Mekanisme |
|---|---|---|
| LISTEN | Menunggu koneksi | Passive TCP listener |
| UNCONN | Tidak memiliki peer tetap | Umum pada UDP yang sudah bind |
| ESTAB | Established | TCP handshake selesai; pada UDP menunjukkan peer ditetapkan |

LISTEN tidak berarti ada client aktif. UNCONN tidak berarti port tidak berfungsi. ESTAB tidak membuktikan aplikasi sehat atau HTTP request berhasil.

## 8. TCP state lengkap

| State pada ss / TCP | Arti dan pemicu |
|---|---|
| LISTEN | Passive open, menunggu SYN |
| SYN-SENT | Active opener mengirim SYN, menunggu respons |
| SYN-RECV | SYN diterima, SYN-ACK dikirim, menunggu ACK |
| ESTAB / ESTABLISHED | Handshake selesai |
| FIN-WAIT-1 | FIN lokal dikirim, menunggu ACK atau FIN peer |
| FIN-WAIT-2 | FIN lokal diakui, menunggu FIN peer |
| CLOSE-WAIT | FIN peer diterima, aplikasi lokal belum menutup arah kirim |
| CLOSING | FIN kedua pihak bersilangan, menunggu ACK FIN lokal |
| LAST-ACK | Setelah menerima FIN peer, FIN lokal dikirim dan menunggu ACK |
| TIME-WAIT | Menjaga state sementara untuk menangani FIN ulang dan segmen lama |
| CLOSE / CLOSED | Tidak ada koneksi TCP aktif; tidak selalu terlihat di ss |

```mermaid
stateDiagram-v2
    [*] --> CLOSED
    CLOSED --> LISTEN: passive open
    CLOSED --> SYN_SENT: active open / SYN
    LISTEN --> SYN_RECV: SYN / SYN-ACK
    SYN_SENT --> ESTABLISHED: SYN-ACK / ACK
    SYN_RECV --> ESTABLISHED: ACK
    ESTABLISHED --> FIN_WAIT_1: local FIN
    FIN_WAIT_1 --> FIN_WAIT_2: ACK
    FIN_WAIT_1 --> CLOSING: peer FIN before ACK
    FIN_WAIT_1 --> TIME_WAIT: peer FIN and ACK
    CLOSING --> TIME_WAIT: ACK
    FIN_WAIT_2 --> TIME_WAIT: peer FIN / ACK
    ESTABLISHED --> CLOSE_WAIT: peer FIN / ACK
    CLOSE_WAIT --> LAST_ACK: local FIN
    LAST_ACK --> CLOSED: ACK
    TIME_WAIT --> CLOSED: timer expires
```

Diagram menyederhanakan state machine RFC 9293: tidak mencakup semua jalur reset, timeout, simultaneous open, dan error. Jalur LISTEN ke SYN_RECV menggambarkan pembentukan koneksi anak, bukan perubahan permanen listener.

### Normal connection termination

```text
Active closer                     Passive closer
ESTABLISHED                       ESTABLISHED
FIN-WAIT-1       ---- FIN ---->   CLOSE-WAIT
FIN-WAIT-2       <--- ACK -----   CLOSE-WAIT
TIME-WAIT        <--- FIN -----   LAST-ACK
TIME-WAIT        ---- ACK ---->   CLOSED
CLOSED (timer)
```

FIN menutup satu arah byte stream; peer masih bisa mengirim data sampai menutup arah lainnya. RST merupakan abort/reset, berbeda dari graceful FIN. TIME-WAIT normal dan dapat bertahan setelah process menutup FD. CLOSE-WAIT yang terus bertambah dapat menandakan aplikasi gagal menutup socket; perlu bukti sebelum menyimpulkan leak.

## 9. Membaca ss dan kasus Nginx

Contoh berdasarkan bentuk output Nginx pada pembahasan:

```text
tcp LISTEN 0 511 127.0.0.1:8080 0.0.0.0:* users:(("nginx",pid=1944,fd=31),...)
```

| Kolom | Interpretasi |
|---|---|
| tcp | Transport protocol |
| LISTEN | Passive socket |
| Recv-Q = 0 | Untuk TCP listener: koneksi selesai handshake yang menunggu accept |
| Send-Q = 511 | Untuk TCP listener: batas accept backlog yang dilaporkan |
| Local Address:Port | Binding lokal |
| Peer Address:Port | Wildcard karena listener tidak memiliki peer tetap |
| users | Process yang memegang FD socket |

Pada connected TCP socket, Recv-Q umumnya bytes belum dibaca aplikasi dan Send-Q bytes yang belum diakui peer; jangan membaca kolom ini sebagai backlog listener. Pada UDP, interpretasi queue berbeda dan berkaitan dengan buffer datagram/kernel memory.

Nginx dapat membuka port 8080–8086 dalam satu service. Master biasanya membuka socket dan worker mewarisinya. Lima PID tidak otomatis berarti lima socket berbeda. Verifikasi inode dan process hierarchy:

```bash
ps -C nginx -o pid,ppid,user,cmd
sudo ls -l /proc/1944/fd/31
sudo nginx -T 2>&1 | grep -E 'configuration file|listen|server_name|proxy_pass'
sudo ss -ltnpe
```

PID dan FD di atas berasal dari contoh sebelumnya; sesuaikan jika process sudah berubah. Symlink `socket:[inode]` dapat dibandingkan antarprocess. `nginx -T` membaca konfigurasi disk, yang mungkin berbeda dari konfigurasi yang terakhir berhasil dimuat. Penyebab spesifik port 8080–8086 belum dikonfirmasi.

## 10. Buffers, backlog, dan concurrency

- Receive buffer: menyimpan data masuk sebelum dibaca aplikasi.
- Send buffer: menyimpan data yang diserahkan aplikasi untuk transmisi.
- SYN queue: menyimpan informasi koneksi TCP yang handshake-nya belum selesai; Linux dapat menggunakan SYN cookies dalam kondisi tertentu.
- Accept queue: koneksi yang sudah terbentuk dan menunggu aplikasi mengambilnya. `listen(backlog)` dibatasi antara lain oleh `net.core.somaxconn`.
- Blocking I/O: operasi dapat menunggu sampai resource siap.
- Non-blocking I/O: operasi dapat segera mengembalikan EAGAIN jika belum siap.
- I/O multiplexing: `select`, `poll`, `epoll` memantau banyak FD. epoll adalah fasilitas Linux yang memberi notifikasi readiness, bukan jaminan semua data sudah dibaca.

Nginx menggunakan event-driven workers; Node.js menggunakan libuv dan event loop. Pada Linux keduanya dapat memanfaatkan epoll. Banyak koneksi tidak mengharuskan satu thread per koneksi. TCP flow control melindungi receiver; congestion control mengatur pengiriman terhadap kondisi jaringan. UDP tidak menyediakan mekanisme tersebut secara otomatis.

## 11. Lab: TCP dan UDP pada port yang sama

### Tujuan dan prerequisites

Ubuntu, Node.js, iproute2 (`ss`), tcpdump, strace, netcat-openbsd. Gunakan port 9000 agar tidak mengganggu Nginx; periksa dahulu apakah tersedia. Semua binding memakai loopback.

```bash
node --version
sudo ss -ltunp 'sport = :9000'
sudo apt install iproute2 tcpdump strace netcat-openbsd
mkdir -p socket-lab && cd socket-lab
```

```text
socket-lab/
├── tcp-server.js
└── udp-server.js
```

### TCP server: tcp-server.js

```js
const net = require('node:net');
const server = net.createServer({ allowHalfOpen: false }, socket => {
  console.log('peer:', socket.remoteAddress, socket.remotePort);
  socket.on('data', data => socket.write(data));
  socket.on('end', () => console.log('peer sent FIN'));
  socket.on('error', err => console.error(err.code));
});
server.on('error', err => console.error(err.code));
server.listen(9000, '127.0.0.1', () => console.log('TCP ready'));
```

`net.createServer()` menyiapkan server; `listen()` meminta OS membuat listener. Callback memperoleh connected socket. Echo bytes tidak mengasumsikan satu event data sama dengan satu pesan: TCP adalah byte stream. `allowHalfOpen: false` membuat Node menutup arah kirim setelah peer mengakhiri arah kirim dan pending writes selesai.

### UDP server: udp-server.js

```js
const dgram = require('node:dgram');
const server = dgram.createSocket('udp4');
server.on('error', err => console.error(err.code));
server.on('message', (msg, peer) => {
  console.log('peer:', peer.address, peer.port);
  server.send(msg, peer.port, peer.address);
});
server.bind(9000, '127.0.0.1', () => console.log('UDP ready'));
```

`udp4` memilih IPv4 UDP. `bind()` menetapkan local endpoint. Event `message` mempertahankan datagram boundary. `peer` berisi alamat dan port sumber.

### Verification dan observation

Jalankan server pada terminal terpisah:

```bash
node tcp-server.js
# Terminal lain:
node udp-server.js
# Terminal observasi:
sudo ss -ltunp 'sport = :9000'
```

Expected output ilustratif (bukan hasil eksekusi aktual):

```text
udp UNCONN 0 0   127.0.0.1:9000 0.0.0.0:*
tcp LISTEN 0 511 127.0.0.1:9000 0.0.0.0:*
```

Nilai backlog dan PID dapat berbeda. Jalankan capture sebelum client:

```bash
sudo tcpdump -i lo -nn 'port 9000'
```

`-i lo` memilih loopback; `-nn` menonaktifkan resolusi nama host dan service port. Buka dua TCP client di terminal berbeda dan satu UDP client:

```bash
nc 127.0.0.1 9000
# Terminal lain:
nc 127.0.0.1 9000
# Terminal lain:
nc -u 127.0.0.1 9000
```

Ketik pesan dan amati echo. Biarkan client terbuka lalu jalankan:

```bash
sudo ss -atunp '( sport = :9000 or dport = :9000 )'
```

Hipotesis: TCP listener tetap LISTEN; ada dua koneksi server ESTAB dan endpoint client masing-masing. UDP server tetap UNCONN; netcat UDP mungkin ESTAB karena memakai connect(). Capture TCP menampilkan Flags [S], [S.], [.] untuk handshake normal; UDP langsung mengirim datagram. Setelah TCP client ditutup, amati FIN dan state teardown; state singkat mungkin terlewat.

### System call tracing

Hentikan TCP server pertama agar port bebas, kemudian jalankan ulang melalui strace:

```bash
strace -f -e trace=network,close,epoll_wait,epoll_pwait node tcp-server.js
```

`-f` mengikuti thread/child; `-e trace=...` memilih syscall. Cari socket, bind, listen, accept4 dan close. Nama syscall serta event yang muncul bergantung versi Node/libuv/kernel. Filter ini tidak mencakup seluruh read/write; tambahkan `read,write` bila perlu, dengan konsekuensi output lebih ramai. Jangan menganggap contoh sebagai hasil capture nyata.

### Failure experiments

1. Jalankan TCP server kedua pada port 9000: biasanya EADDRINUSE. UDP tetap dapat bind pada nomor yang sama.
2. Hentikan TCP server lalu coba `nc -vz 127.0.0.1 9000`: biasanya connection refused (RST), jika tidak ada listener lain dan firewall tidak mengubah perilaku.
3. Hentikan UDP server lalu kirim datagram: pengiriman lokal bisa berhasil tanpa respons; ICMP port unreachable dapat muncul. Tidak ada UDP handshake untuk memastikan server tersedia.
4. Tutup salah satu TCP client dan bandingkan state listener dengan koneksi yang tersisa. TIME-WAIT mungkin terlihat pada sisi active closer.

### Cleanup

Tekan Ctrl+C pada client, server, tcpdump dan strace. Verifikasi:

```bash
sudo ss -ltunp 'sport = :9000'
```

Listener lab seharusnya hilang. TIME-WAIT dapat tetap muncul sementara pada pemeriksaan semua TCP socket. Tidak perlu mengubah konfigurasi Nginx atau sysctl untuk lab ini.

## 12. Troubleshooting

| Gejala | Kemungkinan penyebab | Diagnosis / tindakan |
|---|---|---|
| EADDRINUSE | Binding bentrok | ss -ltnp / ss -lunp; identifikasi pemilik sebelum mengubah service |
| EACCES | Permission atau policy | Periksa privilege, capabilities, security policy |
| ECONNREFUSED | Tidak ada listener atau reject aktif | ss, tcpdump; periksa address, port, namespace |
| Timeout / SYN-SENT lama | Drop firewall, routing, peer tidak responsif | ip route get, tcpdump, firewall rules |
| SYN-RECV banyak | Handshake belum selesai | Periksa traffic, retransmission, queue; bukan otomatis serangan |
| LISTEN Recv-Q mendekati Send-Q | Aplikasi lambat accept atau burst traffic | ss, CPU, event loop, kernel counters |
| CLOSE-WAIT bertambah | Aplikasi belum menutup socket setelah FIN | ss -tanp, FD count, application logs |
| TIME-WAIT banyak | Connection churn | Periksa keep-alive/pooling dan ephemeral port usage; bukan otomatis leak |
| EMFILE | FD limit process tercapai | /proc/PID/limits, FD count, ulimit -n |
| UDP UNCONN tanpa respons | Salah tujuan, aplikasi tidak membaca, packet drop | ss -uanp, tcpdump, logs, buffer counters |

Commands observasi tambahan:

```bash
sudo ss -tanp
sudo ss -uanp
sudo ss -xap
sudo ss -tnp state established
sudo ss -tan state time-wait
sudo ss -tin
ss -s
nstat -az
sysctl net.core.somaxconn net.ipv4.tcp_max_syn_backlog
sudo journalctl -u nginx --since '10 minutes ago'
```

`-t` TCP, `-u` UDP, `-x` Unix, `-a` semua, `-l` listener (termasuk UDP bound yang relevan), `-n` numeric, `-p` process, `-i` internal TCP information, `-e` extended. `nstat` menampilkan counter protocol; bandingkan perubahan antarwaktu. PID visibility bergantung permission. Network namespace menentukan socket yang terlihat.

## 13. Local vs production

| Aspek | Lab | Production |
|---|---|---|
| Binding | Loopback | Sesuai arsitektur; backend private bila memungkinkan |
| Security | Tidak terekspos langsung | Firewall, least privilege, TLS, network segmentation |
| Capacity | Sedikit koneksi | FD limits, buffers, backlog, CPU, memory, connection limits |
| Lifecycle | Ctrl+C | Graceful shutdown, draining, health checks |
| Reliability | Echo sederhana | Timeout, backpressure, retry policy, monitoring |
| Observability | ss, tcpdump, strace | Metrics, logs, tracing, controlled packet capture |

Jangan menaikkan backlog, buffer atau mengubah TCP timer tanpa bukti bottleneck. Buffer lebih besar memerlukan memory; backlog besar dapat menambah waktu tunggu. Gunakan connection pooling/keep-alive sesuai protocol dan workload. Packet capture dan syscall tracing dapat menampilkan data sensitif dan menambah overhead; batasi scope di production.

## 14. End-to-end: browser → Nginx → Node.js

```mermaid
flowchart LR
    B[Browser] -->|HTTPS over TCP :443| N[Nginx listener]
    N --> C[Accepted client socket]
    C -->|TLS termination dan HTTP routing| P[Upstream client socket]
    P -->|HTTP over TCP 127.0.0.1:3000| A[Node.js listener]
    A --> D[Accepted socket dan business logic]
```

Dalam contoh reverse proxy ini, browser membuka TCP connection ke Nginx; kernel menyelesaikan handshake dan worker menerima FD. TLS dan HTTP diproses di user space pada konfigurasi umum. Nginx membuat atau memakai kembali koneksi upstream yang berbeda; Node.js menerima koneksi dan menjalankan business logic. Response kembali melalui dua koneksi tersebut. TLS upstream, Unix Domain Socket, pooling, dan HTTP/3/QUIC merupakan pilihan arsitektur lain, bukan tahapan wajib.

## 15. Related concepts dan roadmap

Pelajari berikutnya: process/thread dan FD inheritance → socket buffers dan backpressure → blocking/non-blocking I/O → epoll dan event loop → network namespace dan container networking → Nginx worker architecture → reverse proxy dan connection pooling → TLS dan HTTP lifecycle.

## 16. Referensi resmi

- Linux man-pages: [socket(2)](https://man7.org/linux/man-pages/man2/socket.2.html), [socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html), [tcp(7)](https://man7.org/linux/man-pages/man7/tcp.7.html), [udp(7)](https://man7.org/linux/man-pages/man7/udp.7.html), [unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html).
- [listen(2)](https://man7.org/linux/man-pages/man2/listen.2.html), [accept(2)](https://man7.org/linux/man-pages/man2/accept.2.html), [connect(2)](https://man7.org/linux/man-pages/man2/connect.2.html), [epoll(7)](https://man7.org/linux/man-pages/man7/epoll.7.html), [ss(8)](https://man7.org/linux/man-pages/man8/ss.8.html).
- IETF: [RFC 9293 — TCP](https://www.rfc-editor.org/rfc/rfc9293.html), [RFC 768 — UDP](https://www.rfc-editor.org/rfc/rfc768.html).
- Node.js: [net](https://nodejs.org/api/net.html), [dgram](https://nodejs.org/api/dgram.html).
- Nginx: [Core functionality](https://nginx.org/en/docs/ngx_core_module.html), [HTTP core module](https://nginx.org/en/docs/http/ngx_http_core_module.html).

Referensi disediakan untuk pendalaman; halaman tidak diperiksa secara live dalam penyusunan dokumen ini.

## Kesimpulan

Socket adalah endpoint yang dikelola OS; TCP/UDP adalah protocol. LISTEN berarti siap menerima koneksi, UNCONN berarti tidak memiliki peer tetap, ESTAB berarti koneksi TCP terbentuk atau peer UDP ditetapkan. State bukan indikator kesehatan aplikasi. Gunakan observasi kernel, packet, dan aplikasi secara bersama untuk membuktikan mekanisme.

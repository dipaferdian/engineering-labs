# Socket Lab — TCP, UDP dan System Call Tracing


> **Referensi:** gunakan saat problem membutuhkan detail ini; tidak wajib dibaca atau dihafal berurutan.


> Pendalaman opsional. Prerequisite: [0.13-socket.md](../0.13-socket.md).
> Lab belum dikonfirmasi pada mesin pengguna. Lakukan eksperimen di loopback; hasil di bawah adalah ekspektasi.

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

## Referensi resmi

- [socket(2)](https://man7.org/linux/man-pages/man2/socket.2.html)
- [socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html)
- [ss(8)](https://man7.org/linux/man-pages/man8/ss.8.html)
- [Node.js — net](https://nodejs.org/api/net.html)
- [Node.js — dgram](https://nodejs.org/api/dgram.html)

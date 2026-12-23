# HTTP Request/Response Transformation & Proxy Behavior

> Tahap 8 — HTTP Deep Dive | Materi 12

## 1. Konsep dasar

HTTP Transformation adalah perubahan HTTP request atau response oleh intermediary, seperti forward proxy, reverse proxy, API gateway, CDN, atau Layer 7 load balancer.

```text
Client -- Request A --> Proxy -- Request B --> Origin Server
Client <- Response B -- Proxy <- Response A -- Origin Server
```

HTTP message yang diterima tujuan tidak harus identik dengan message yang dikirim sumber. Intermediary dapat membaca, memproses, dan membangun outgoing message sesuai HTTP semantics dan kebijakannya.

Transformation digunakan untuk routing, security, observability, compression, compatibility, dan content optimization.

## 2. Hubungan proxy dengan web server

Proxy adalah **peran (role)** sebagai perantara. Web server adalah software yang menerima dan menangani HTTP request. Nginx dapat menjalankan kedua peran tersebut.

### Nginx sebagai origin server

```text
Client --> Nginx --> Filesystem (index.html)
```

```nginx
location / {
    root /var/www/html;
    index index.html;
}
```

Nginx menghasilkan response dari file lokal, bukan meneruskan request ke upstream.

### Nginx sebagai reverse proxy

```text
Client --> Nginx --> Node.js backend
```

```nginx
location / {
    proxy_pass http://127.0.0.1:3000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    add_header X-Proxy nginx;
}
```

- `proxy_pass`: forwarding.
- `proxy_set_header`: request header transformation.
- `add_header`: response header modification (untuk status yang didukung; gunakan `always` bila diperlukan).

Satu instance Nginx dapat melayani static files sekaligus menjadi reverse proxy untuk API.

| Software | Peran umum |
|---|---|
| Nginx / Apache HTTP Server | Web server, reverse proxy |
| HAProxy | Proxy, load balancer |
| Envoy | Application proxy |
| Squid | Forward proxy, caching proxy |
| Burp Suite | Intercepting proxy |
| Node.js | Runtime untuk mengimplementasikan HTTP server atau proxy |

## 3. Downstream dan upstream

HTTP proxy umumnya mengelola dua koneksi independen:

```text
Client <-- downstream --> Proxy <-- upstream --> Backend
```

| Karakteristik | Downstream (contoh) | Upstream (contoh) |
|---|---|---|
| HTTP version | HTTP/2 | HTTP/1.1 |
| Encryption | TLS | Plain HTTP |
| Port | 443 | 3000 |
| Connection lifetime | Persistent | Persistent atau sementara |

Proxy dapat menggunakan connection pooling; satu request tidak selalu membutuhkan koneksi upstream baru. HTTP/3 menggunakan QUIC, sehingga tidak semua hop menggunakan TCP.

## 4. Request Transformation

### Header modification

Sebelum proxy:

```http
GET /users HTTP/1.1
Host: api.example.com
Accept: application/json
```

Setelah proxy (contoh konfigurasi):

```http
GET /users HTTP/1.1
Host: backend.internal:3000
Accept: application/json
X-Forwarded-For: 192.0.2.10
X-Forwarded-Proto: https
X-Forwarded-Host: api.example.com
X-Request-ID: req-123
```

| Header | Fungsi |
|---|---|
| X-Forwarded-For | Informasi IP client dan proxy sebelumnya |
| X-Forwarded-Proto | Scheme request sebelum forwarding |
| X-Forwarded-Host | Host original |
| X-Request-ID | Korelasi request untuk observability |
| Forwarded | Standard forwarding information (RFC 7239) |
| Via | Informasi intermediary dan protocol |

Header yang ditambahkan bergantung pada implementasi dan konfigurasi.

### URL rewriting

```text
Client: GET /api/v1/users
             |
          Proxy (remove prefix /api/v1)
             |
Backend: GET /users
```

Rewriting mengubah target request di proxy, sedangkan redirect meminta client membuat request baru.

### Body transformation

```json
{"name":"Alice"}
```

Dapat diubah oleh API gateway menjadi:

```json
{"name":"Alice","source":"api-gateway"}
```

Jika body berubah, metadata terkait seperti Content-Length, Content-Encoding, dan integrity metadata harus tetap konsisten.

## 5. Response Transformation

Backend mengirim:

```http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 15

{"status":"ok"}
```

Proxy dapat menambahkan X-Request-ID, X-Content-Type-Options, atau Cache-Control sesuai kebijakan. Bentuk lain meliputi header removal, HTML rewriting, Location rewriting, cookie rewriting, compression, dan image optimization.

### Hubungan dengan Content Negotiation

Client mengirim `Accept-Encoding: gzip`. Backend mengirim body tanpa compression. Proxy dapat mengompresi body jika diizinkan dan sesuai kemampuan client, lalu menyesuaikan `Content-Encoding: gzip`, `Vary: Accept-Encoding` bila relevan, framing, dan metadata representasi terkait.

## 6. Hop-by-Hop vs End-to-End Headers

Hop-by-hop berlaku pada satu hop, sedangkan end-to-end membawa informasi yang umumnya diteruskan sepanjang jalur HTTP.

| Aspek | Hop-by-Hop | End-to-End |
|---|---|---|
| Scope | Satu hop | Sepanjang jalur HTTP |
| Contoh | Connection, Keep-Alive, Transfer-Encoding, Upgrade (HTTP/1.1) | Accept, Content-Type, Authorization, Cache-Control |
| Forwarding | Diproses per hop | Umumnya diteruskan |

Contoh:

```http
Connection: X-Internal
X-Internal: some-value
```

Intermediary harus menghapus field yang disebut dalam Connection serta menghapus atau mengganti Connection sebelum forwarding. Transfer framing ditentukan untuk outgoing connection. HTTP/2 dan HTTP/3 melarang connection-specific fields seperti Connection.

End-to-end bukan berarti tidak dapat diubah sama sekali; perubahan harus mengikuti semantics dan aturan masing-masing field.

## 7. Proxy Behavior

Proxy tidak selalu menghubungi backend.

| Behavior | Fungsi |
|---|---|
| Forwarding | Meneruskan request |
| Transformation | Memodifikasi message |
| Routing | Memilih upstream |
| Caching | Mengembalikan cached response |
| Filtering | Memblokir request |
| Redirecting | Menghasilkan redirect |
| Load balancing | Mendistribusikan request |
| Rate limiting | Membatasi request |
| Protocol translation | Menerjemahkan versi HTTP |

Status 403, 429, 502, atau 504 dapat berasal dari proxy, bukan backend.

## 8. HTTPS dan transformation

```text
TLS tunneling:
Client ===== encrypted TLS through proxy ===== Server

TLS termination:
Client ==== TLS ==== Proxy ---- HTTP/TLS ---- Backend
```

Pada tunnel CONNECT biasa, proxy tidak dapat membaca HTTP message di dalam TLS. Pada TLS termination, proxy mendekripsi traffic dan dapat melakukan transformation. Koneksi upstream dapat menggunakan TLS lagi.

Burp Suite menggunakan TLS interception ketika browser mempercayai CA Burp. TLS interception dan termination memiliki model kepercayaan berbeda.

## 9. Cache-Control: no-transform

```http
Cache-Control: no-transform
```

Directive ini melarang intermediary mengubah content message yang dilindungi. Contohnya, proxy tidak boleh mengubah PNG menjadi JPEG pada response dengan directive tersebut. Perubahan transfer framing yang tidak mengubah content tetap diperbolehkan.

## 10. Security: Trust Boundary

Client dapat mengirim `X-Forwarded-For: 127.0.0.1` sendiri. Header ini bukan bukti identitas.

```text
Untrusted client --> Trusted edge proxy --> Backend
                     sanitize headers      trust configured proxy only
```

Edge proxy perlu menghapus atau menormalisasi forwarding headers yang tidak dipercaya. Backend harus mempercayai hanya proxy yang dikonfigurasi dan mencegah akses langsung yang melewati trust boundary jika diperlukan.

Konsep terkait: HTTP Request Smuggling, Host Header Injection, Cache Poisoning, dan HTTP Header Injection.

## 11. Lab: Observasi HTTP Transformation

Tujuan: membandingkan message direct request dengan message yang melewati reverse proxy. Gunakan built-in modules Node.js.

### Backend — backend.js

```javascript
const http = require('node:http');

http.createServer((req, res) => {
  const data = { method: req.method, url: req.url, headers: req.headers };
  console.log('Backend received:', data);
  res.setHeader('Content-Type', 'application/json');
  res.setHeader('X-Backend', 'node-server');
  res.end(JSON.stringify(data, null, 2));
}).listen(3000, '127.0.0.1');
```

### Reverse proxy — proxy.js

```javascript
const http = require('node:http');
const { randomUUID } = require('node:crypto');

http.createServer((req, res) => {
  if (req.method !== 'GET') {
    res.writeHead(405, { Allow: 'GET' });
    return res.end();
  }
  const requestId = randomUUID();
  const upstream = http.request({
    hostname: '127.0.0.1',
    port: 3000,
    method: 'GET',
    path: req.url.replace(/^\/api(?=\/|$)/, '') || '/',
    headers: {
      accept: req.headers.accept || '*/*',
      'x-forwarded-for': req.socket.remoteAddress,
      'x-forwarded-host': req.headers.host || '',
      'x-forwarded-proto': 'http',
      'x-request-id': requestId
    }
  }, upstreamRes => {
    res.writeHead(upstreamRes.statusCode, {
      'content-type': upstreamRes.headers['content-type'],
      'x-request-id': requestId,
      'x-proxy': 'node-reverse-proxy'
    });
    upstreamRes.pipe(res);
  });
  upstream.on('error', () => {
    if (!res.headersSent) {
      res.writeHead(502);
      res.end('Bad Gateway');
    } else {
      res.destroy();
    }
  });
  upstream.end();
}).listen(8080, '127.0.0.1');
```

Jalankan di dua terminal:

```bash
node backend.js
```

```bash
node proxy.js
```

Bandingkan:

```bash
curl -i http://127.0.0.1:3000/users
curl -i http://127.0.0.1:8080/api/users
```

### Expected behavior

| Komponen | Direct | Via proxy |
|---|---|---|
| Client path | /users | /api/users |
| Backend path | /users | /users |
| Host di backend | 127.0.0.1:3000 | 127.0.0.1:3000 |
| X-Forwarded-For | Tidak ada | Ada |
| X-Request-ID | Tidak ada | Ada |
| Response X-Backend | Ada | Tidak ada |
| Response X-Proxy | Tidak ada | Ada |

### Network observation (Linux)

```bash
sudo tcpdump -i lo -nn -A 'tcp port 8080 or tcp port 3000'
```

Kirim ulang request melalui proxy dan amati path serta header pada masing-masing koneksi. Jika port 8080 digunakan Burp Suite, hentikan listener tersebut atau gunakan port lain secara konsisten.

Lab ini sengaja dibatasi pada GET request sederhana. Proxy menggunakan allowlist header untuk demonstrasi, bukan general-purpose reverse proxy. Request body forwarding, timeout, streaming error handling, dan protocol upgrade belum diimplementasikan. Expected behavior belum diverifikasi melalui eksekusi lab.

## 12. Mental Model

```text
Incoming HTTP message
        |
Parse message
        |
Evaluate policy
        |
Route / Filter / Transform
        |
Construct outgoing message
```

Bedakan software, role, protocol, mechanism, dan capability:

```text
Software   : Nginx
Role       : Reverse Proxy
Protocol   : HTTP
Mechanism  : Message Forwarding
Capability : Message Transformation
```

Proxy bukan sekadar penerus bytes. Setiap hop dapat memiliki konfigurasi protocol berbeda. Proxy dapat mengubah message atau menghasilkan response sendiri, tetapi tetap harus mematuhi HTTP semantics, framing, dan trust boundary.

Konsep ini menjadi fondasi untuk memahami Nginx, HAProxy, Envoy, API Gateway, CDN, WAF, dan Service Mesh.

## Referensi

- [RFC 9110 — Intermediaries](https://www.rfc-editor.org/rfc/rfc9110.html#section-3.7)
- [RFC 9110 — Message Forwarding](https://www.rfc-editor.org/rfc/rfc9110.html#section-7.6)
- [RFC 9110 — Message Transformations](https://www.rfc-editor.org/rfc/rfc9110.html#section-7.7)
- [RFC 9111 — HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html)
- [RFC 7239 — Forwarded HTTP Extension](https://www.rfc-editor.org/rfc/rfc7239.html)
- [Nginx — HTTP Proxy Module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)

## Status pembelajaran

- Materi 12: sudah dibahas.
- Lab: belum dikonfirmasi selesai.

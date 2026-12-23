# 8. Content-Type & Body Parsing

## 1. Content-Type

`Content-Type` adalah HTTP header yang mendeskripsikan media type dari representasi data yang dikirimkan, baik pada request maupun response.

```http
POST /users HTTP/1.1
Host: localhost:3000
Content-Type: application/json
Content-Length: 24

{"name":"Budi","age":25}
```

| Header | Fungsi |
|---|---|
| `Content-Length` | Menyatakan panjang content dalam bytes |
| `Transfer-Encoding` | Menyatakan transfer coding pada HTTP/1.1 |
| `Content-Type` | Menyatakan format data |
| `Content-Encoding` | Menyatakan encoding tambahan, seperti gzip |
| `Accept` | Menyatakan media type response yang diinginkan client |

**Message framing menentukan batas message, sedangkan Content-Type menentukan bagaimana data seharusnya diinterpretasikan.**

## 2. Common Media Types

| Media type | Kegunaan |
|---|---|
| `application/json` | API berbasis JSON |
| `application/x-www-form-urlencoded` | HTML form |
| `multipart/form-data` | Form dan file upload |
| `text/plain` | Plain text |
| `text/html` | HTML document |
| `application/octet-stream` | Generic binary data |
| `image/png` | PNG image |

Informasi yang sama dapat direpresentasikan dengan format berbeda:

```http
Content-Type: application/json

{"name":"Budi","age":25}
```

```http
Content-Type: application/x-www-form-urlencoded

name=Budi&age=25
```

```http
Content-Type: text/plain

name: Budi
age: 25
```

Media type juga dapat memiliki parameter, misalnya `text/plain; charset=utf-8` atau `multipart/form-data; boundary=example`. Boundary digunakan untuk memisahkan bagian-bagian dalam multipart body.

## 3. Body Parsing

Body parsing adalah proses menginterpretasikan raw body menjadi struktur data yang dapat digunakan aplikasi. HTTP membawa bytes, bukan JavaScript object.

```text
HTTP Message
     |
     v
HTTP Protocol Parser (headers & framing)
     |
     v
Raw Body Stream (bytes)
     |
     v
Content Decoding (jika diperlukan, misalnya gzip)
     |
     v
Body Parser (berdasarkan Content-Type)
     |
     +-- JSON   -> JavaScript value
     +-- Form   -> Key-value pairs
     +-- Text   -> String
     +-- Binary -> Buffer
     |
     v
Validation -> Business Logic
```

HTTP protocol parsing berbeda dari body parsing. Pada `node:http`, `IncomingMessage` merupakan readable stream. Node.js sudah memahami struktur HTTP, tetapi tidak otomatis melakukan JSON parsing.

## 4. Lab — Observing Raw HTTP Body

Buat `server.js`:

```javascript
const http = require('node:http');

const server = http.createServer(async (req, res) => {
  console.log('Content-Type:', req.headers['content-type']);

  const chunks = [];
  for await (const chunk of req) {
    console.log('Chunk:', chunk);
    chunks.push(chunk);
  }

  const body = Buffer.concat(chunks);
  console.log('Raw body:', body);
  console.log('Decoded body:', body.toString('utf8'));
  console.log('Data type:', typeof body.toString('utf8'));

  res.end('OK\n');
});

server.listen(3000, '127.0.0.1');
```

```bash
node server.js
```

### Experiment A — JSON

```bash
curl -v http://localhost:3000 \
  -H 'Content-Type: application/json' \
  -d '{"name":"Budi","age":25}'
```

Expected output (ringkas):

```text
Content-Type: application/json
Decoded body: {"name":"Budi","age":25}
Data type: string
```

`Buffer.toString()` hanya melakukan character decoding, bukan JSON parsing. Jumlah dan ukuran chunk dapat berbeda pada setiap request.

### Experiment B — URL Encoded

```bash
curl -v http://localhost:3000 -d 'name=Budi&age=25'
```

Expected output:

```text
Content-Type: application/x-www-form-urlencoded
Decoded body: name=Budi&age=25
Data type: string
```

Secara default, `curl -d` menggunakan `application/x-www-form-urlencoded` jika header tersebut tidak ditentukan sendiri.

### Experiment C — Incorrect Content-Type

```bash
curl -v http://localhost:3000 \
  -H 'Content-Type: application/json' \
  -d 'Hello World'
```

Expected output:

```text
Content-Type: application/json
Decoded body: Hello World
Data type: string
```

Server tetap menerima request karena belum melakukan body parsing. **Content-Type merupakan deklarasi format, bukan jaminan bahwa body benar-benar memiliki format tersebut.**

## 5. Lab — Implementing Body Parser

Tambahkan fungsi berikut ke `server.js`:

```javascript
function parseBody(contentType, body) {
  const mediaType = contentType?.split(';')[0].trim().toLowerCase();

  switch (mediaType) {
    case 'application/json':
      return JSON.parse(body.toString('utf8'));
    case 'application/x-www-form-urlencoded':
      return Object.fromEntries(
        new URLSearchParams(body.toString('utf8'))
      );
    case 'text/plain':
      return body.toString('utf8');
    default:
      return body;
  }
}
```

Ganti `res.end('OK\n')` di dalam request handler dengan:

```javascript
try {
  const parsedBody = parseBody(req.headers['content-type'], body);
  console.log('Parsed body:', parsedBody);
  res.end('OK\n');
} catch (error) {
  console.log('Parsing error:', error.message);
  res.statusCode = 400;
  res.end('Invalid body\n');
}
```

Restart server dan ulangi ketiga eksperimen.

| Input | Expected parsed body |
|---|---|
| JSON | `{ name: 'Budi', age: 25 }` |
| URL encoded | `{ name: 'Budi', age: '25' }` |
| Plain text dengan `text/plain` | String |
| Binary dengan `application/octet-stream` | Buffer |
| Malformed JSON | `400 Bad Request` |

JSON dapat merepresentasikan number, boolean, null, array, string, dan object. URL encoded merepresentasikan pasangan key-value berbentuk string.

Parser ini sengaja disederhanakan. Belum menangani body size limit, duplicate form keys (Object.fromEntries hanya menyimpan nilai terakhir), charset berbeda, compressed body, multipart parsing, dan stream errors. Media type yang tidak dikenal dikembalikan sebagai Buffer, bukan ditolak. Jangan gunakan langsung untuk production.

## 6. Hubungan dengan Web Framework

Express menyediakan body parsing middleware:

```javascript
app.use(express.json());
app.use(express.urlencoded({ extended: false }));

app.post('/users', (req, res) => {
  console.log(req.body);
  res.sendStatus(200);
});
```

```text
TCP Socket
    |
Node.js HTTP Parser
    |
IncomingMessage (Readable Stream)
    |
Body Parsing Middleware
    |
req.body
    |
Route Handler
```

`req.body` bukan properti bawaan `node:http`, melainkan disediakan oleh framework atau middleware.

## 7. Parsing vs Validation

```json
{"name":"Budi","age":"hello"}
```

Data tersebut valid secara syntax JSON, tetapi belum tentu valid menurut aturan aplikasi.

| Process | Tanggung jawab |
|---|---|
| HTTP Parsing | Memahami struktur HTTP message |
| Body Parsing | Memahami format body |
| Validation | Memastikan data memenuhi aturan aplikasi |
| Business Logic | Memproses data sesuai kebutuhan aplikasi |

Status code yang relevan:

- `400 Bad Request`: malformed JSON, misalnya.
- `413 Content Too Large`: content melebihi batas ukuran.
- `415 Unsupported Media Type`: format atau content encoding tidak didukung.
- `422 Unprocessable Content`: format dipahami, tetapi instruksi atau isi tidak dapat diproses secara semantik.

## 8. Mental Model

| Layer / Process | Pertanyaan utama |
|---|---|
| Transport | Bagaimana bytes dikirimkan? (TCP / QUIC) |
| Message Framing | Bagaimana batas message ditentukan? |
| Content-Type | Apa format data? |
| Body Parsing | Bagaimana bytes menjadi data yang dapat digunakan? |
| Validation | Apakah data memenuhi aturan aplikasi? |

Konsep Content-Type dan body parsing tetap berlaku pada HTTP/1.1, HTTP/2, dan HTTP/3 meskipun transport dan framing berbeda.

**Key takeaway:** HTTP membawa representasi data. Aplikasi bertanggung jawab menginterpretasikan dan memvalidasi representasi tersebut.

## References

- [RFC 9110 — Content-Type](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.3)
- [RFC 9110 — Content-Encoding](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.4)
- [RFC 8259 — JSON](https://www.rfc-editor.org/rfc/rfc8259.html)
- [Node.js — IncomingMessage](https://nodejs.org/api/http.html#class-httpincomingmessage)
- [Express API — Body parsing](https://expressjs.com/en/5x/api.html)

# WEB-01.03 — Encoding, Decoding & Normalization

> Main Track: Web & Application Engineering | Supporting Track: Cybersecurity
>
> Progressive Disclosure — konsep dahulu, pendalaman sesuai kebutuhan.

## Konsep inti
Encoding mengubah representasi data agar dapat dipahami sesuai format tertentu. Decoding menginterpretasikan representasi itu. Normalization menyeragamkan bentuk yang dianggap setara menurut aturan tertentu.

```text
é → UTF-8 bytes C3 A9 → URL percent-encoding %C3%A9
```

Unicode menentukan code point; UTF-8 merepresentasikannya sebagai byte. Hexadecimal hanyalah cara menuliskan nilai byte. Encoding bukan encryption.

| Mekanisme | Contoh |
|---|---|
| Encoding | `hello world` → `hello%20world` |
| Decoding | `%26` → `&` |
| Normalization | `/a/../b` → `/b` pada URL parser |
| Encryption | Melindungi kerahasiaan dengan kriptografi |
| Hashing | Menghasilkan digest, bukan format untuk dibalik |

## Cara kerja pada URL
Karakter seperti `&` dapat menjadi delimiter atau data. Percent-encoding membantu mempertahankan makna data.

```text
Input keyboard&mouse → q=keyboard%26mouse
    → HTTP request target → URLSearchParams → keyboard&mouse
```

`%20` merepresentasikan spasi. `+` berarti spasi dalam form URL encoding, tetapi tidak selalu pada path atau decoder lain. Double encoding terjadi ketika representasi encoded diencode lagi, misalnya `%20` menjadi `%2520`.

## Observasi opsional
Pada Node.js REPL:

```javascript
console.log(Buffer.from('é').toString('hex'));
console.log(encodeURIComponent('hello world'));
console.log(new URLSearchParams('q=C%2B%2B').get('q'));
console.log(decodeURIComponent('hello%2520world'));
```

Expected: `c3a9`, `hello%20world`, `C++`, `hello%20world`. Decoder terakhir hanya melakukan satu tingkat decoding.

## Security mindset dan mental model
Representasi, makna, dan kepercayaan adalah hal berbeda. Jangan melakukan decoding berulang tanpa kontrak format yang jelas. Perbedaan interpretasi antar komponen dapat menjadi masalah jika aturan keamanan dilanggar. Normalization bukan validation atau authorization.

Pertanyaan pemahaman: mengapa `é` menjadi `%C3%A9`? Mengapa `+` tidak selalu berarti spasi?

**Berikutnya:** HTTP Headers & Cookies.

## Pendalaman dan referensi

[Materi lengkap, source code, eksperimen, troubleshooting dan catatan verifikasi](reference/encoding-decoding-normalization.md).

- [RFC 3986 — URI Generic Syntax](https://www.rfc-editor.org/rfc/rfc3986.html), khususnya bagian 2 (characters), 2.4 (when to encode or decode), dan 6 (normalization).
- [RFC 3629 — UTF-8](https://www.rfc-editor.org/rfc/rfc3629.html) — representasi byte dan validitas sequence UTF-8.
- [RFC 4648 — Base Encodings](https://www.rfc-editor.org/rfc/rfc4648.html) — Base64 dan Base64URL.
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) — Content-Length dan semantik HTTP.
- [WHATWG URL Standard](https://url.spec.whatwg.org/) — URL parsing, percent-encoding, form-url-encoded parsing dan serialisasi.
- [Unicode Standard Annex #15](https://unicode.org/reports/tr15/) — Unicode normalization forms.
- [Node.js Buffer API](https://nodejs.org/api/buffer.html) — Buffer dan encoding.
- [Node.js URL API](https://nodejs.org/api/url.html) — URL dan URLSearchParams.
- [curl manual](https://curl.se/docs/manpage.html) — `--data-urlencode`, `--get`, `--path-as-is`, dan trace.

Status: materi tersedia; penyelesaian lab mandiri belum dikonfirmasi. Contoh observasi adalah expected behavior, tidak diuji ulang dalam revisi ini.

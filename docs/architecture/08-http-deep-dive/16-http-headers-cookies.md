# HTTP Headers & Cookies

> Main Track: Web & Application Engineering | Supporting Track: Cybersecurity
>
> Progressive Disclosure — konsep dahulu, pendalaman sesuai kebutuhan.

## Konsep inti: HTTP Headers
Header membawa metadata atau instruksi pemrosesan HTTP. Client, server, dan perantara dapat membuat atau mengubah header sesuai aturan masing-masing.

| Header | Fungsi |
|---|---|
| Host | Mengidentifikasi authority tujuan pada HTTP/1.1 |
| Content-Type | Menyatakan format content |
| Content-Length | Menyatakan panjang content dalam byte bila berlaku |
| Authorization | Membawa credential |
| Cache-Control | Mengatur caching |
| Cookie / Set-Cookie | Mengirim cookie / meminta client menyimpan cookie |
| X-Forwarded-For | Konvensi metadata forwarding dari proxy |

Header bukan otomatis fakta tepercaya. Backend harus mengetahui proxy mana yang dipercaya sebelum menggunakan forwarding headers.

## Cookies dan session
HTTP bersifat stateless secara semantik: setiap request tidak otomatis memiliki konteks login sebelumnya. Cookie memungkinkan client menyimpan nilai dan mengirimnya kembali pada request yang sesuai.

```text
Browser → Login request → Server memverifikasi credential
Browser ← Set-Cookie: sid=abc ← Server membuat session
Browser → Cookie: sid=abc → Server mencari session
```

Cookie adalah mekanisme penyimpanan dan pengiriman nilai. Session adalah state interaksi pengguna, sering disimpan di server. Token adalah nilai yang mewakili credential atau klaim; JWT adalah format token, bukan pengganti seluruh session management.

| Cookie attribute | Fungsi |
|---|---|
| HttpOnly | Membatasi akses cookie melalui JavaScript |
| Secure | Membatasi pengiriman melalui koneksi aman (dengan pengecualian implementasi seperti localhost) |
| SameSite | Mengatur pengiriman pada konteks cross-site |
| Domain / Path | Mengatur cakupan pengiriman |
| Max-Age / Expires | Mengatur masa berlaku penyimpanan |

## Observasi opsional
Jalankan inspection server dari materi HTTP Request Processing pada port 9400.

```bash
curl -v http://127.0.0.1:9400/products -H 'Cookie: sid=demo'
```

Amati header Cookie pada request dan hasil inspeksi server. Ini hanya membuktikan pengiriman cookie, bukan login atau session yang valid. Untuk mengamati Set-Cookie, cookie jar, login dan logout, gunakan lab session lengkap di referensi. Hentikan server dengan Ctrl+C.

## Security mindset dan mental model
Cookie dapat membawa session identifier, tetapi server tetap harus memverifikasinya. HttpOnly, Secure dan SameSite memiliki fungsi berbeda; tidak ada satu attribute yang menyelesaikan seluruh risiko. Jika beberapa backend melayani request, session state perlu dikelola sesuai arsitektur.

Pertanyaan pemahaman: apa perbedaan Cookie dan Set-Cookie? Apakah cookie selalu berisi session ID?

**Berikutnya:** Content-Type & Body Parsing, lalu HTTP Methods & Semantics, Message Framing dan Connection Reuse sesuai roadmap.

## Pendalaman dan referensi

[Materi lengkap, source code, eksperimen, troubleshooting dan catatan verifikasi](reference/http-headers-cookies.md).

- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)
- [RFC 9111 — HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html)
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html)
- [RFC 6265 — HTTP State Management Mechanism](https://www.rfc-editor.org/rfc/rfc6265.html) (fondasi; browser modern memiliki perkembangan tambahan)
- [RFC 7239 — Forwarded](https://www.rfc-editor.org/rfc/rfc7239.html)
- [MDN — HTTP Cookies](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies)
- [MDN — Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)
- [Node.js — HTTP](https://nodejs.org/api/http.html)
- [Nginx — Proxy Module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [OWASP — Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
- [OWASP — CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)

Status: materi tersedia; penyelesaian lab mandiri belum dikonfirmasi. Contoh observasi adalah expected behavior, tidak diuji ulang dalam revisi ini.

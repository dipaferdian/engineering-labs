# Engineering Labs

Repository pembelajaran software engineering melalui dokumentasi, eksperimen lokal, dan observasi perilaku sistem. Materi dikelompokkan menjadi Web & Application Engineering, Systems & Infrastructure Engineering, dan latihan development.

## Struktur repository

```text
engineering-labs/
├── docs/                          # Roadmap dan referensi umum
├── web-application/
│   ├── http-deep-dive/             # HTTP, URL, headers, encoding dan caching
│   ├── browsers/                  # CORS, CSP dan Chrome DevTools
│   └── authentication/
│       └── google-oauth/
├── systems-infrastructure/
│   ├── networking/                # DNS, IP, TCP dan TLS
│   │   └── dns/axfr/
│   └── web-server/
│       ├── docs/                  # Materi infrastruktur web
│       ├── nginx/                 # Contoh konfigurasi Nginx
│       ├── services/              # Backend lab Node.js
│       ├── certs/                 # Sertifikat lab TLS
│       └── static/                # Resource web server statis
├── dev/
│   ├── algorithms/                # Latihan algoritma JavaScript
│   └── postgresql/                # Docker Compose dan latihan SQL
└── commands/                      # Referensi perintah terminal
```

## Materi pembelajaran

| Area | Dokumentasi dan lab |
|---|---|
| Roadmap | [Infrastruktur](docs/infrastructure-roadmap.md) |
| HTTP Deep Dive | [Request Processing](web-application/http-deep-dive/http-request-processing.md) · [URL Parsing](web-application/http-deep-dive/url-path-query-string.md) · [Encoding](web-application/http-deep-dive/encoding-decoding-normalization.md) |
| Browser | [Browser Labs](web-application/browsers/) · [CORS](web-application/browsers/cors/) |
| Authentication | [Google OAuth](web-application/authentication/google-oauth/) |
| Networking | [Network Communication](systems-infrastructure/networking/network-communication.md) · [DNS](systems-infrastructure/networking/dns/dns.md) · [IP](systems-infrastructure/networking/ip-address.md) · [TCP](systems-infrastructure/networking/tcp.md) · [TLS](systems-infrastructure/networking/tls.md) |
| Web Infrastructure | [Web Server](systems-infrastructure/web-server/docs/web-server.md) · [Virtual Host](systems-infrastructure/web-server/docs/virtual-host.md) · [Reverse Proxy](systems-infrastructure/web-server/docs/reverse-proxy.md) · [Load Balancer](systems-infrastructure/web-server/docs/load-balancer.md) · [CDN/WAF/Caching](systems-infrastructure/web-server/docs/cdn-waf-caching.md) · [Service Discovery](systems-infrastructure/web-server/docs/service-discovery-health-check-failover.md) |
| Development | [Algoritma](dev/algorithms/algo.js) · [SQL](dev/postgresql/query.sql) |

## Menjalankan lab

Jalankan perintah berikut dari root repository. Ikuti dokumentasi topik untuk konfigurasi lengkap dan eksperimennya.

HTTP Inspection Server (Node.js 22+):

```bash
node web-application/http-deep-dive/app.js
```

DNS AXFR dan PostgreSQL (Docker Compose):

```bash
docker compose -f systems-infrastructure/networking/dns/axfr/compose.yml up -d
docker compose -f dev/postgresql/compose.yml up -d
```

Google OAuth memerlukan dependency npm dan konfigurasi `.env` lokal.

```bash
cd web-application/authentication/google-oauth
npm ci
node server.js
```

Simpan materi dan source code baru pada direktori topik terkait. Gunakan `docs/` untuk roadmap dan referensi lintas topik serta `commands/` untuk referensi perintah terminal. File konfigurasi Nginx di repository merupakan contoh untuk lab. Ikuti petunjuk dokumentasi ketika menerapkannya ke konfigurasi sistem.

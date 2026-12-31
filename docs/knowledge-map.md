# Engineering Knowledge Map

Peta navigasi, bukan checklist kompetensi. Tautan menunjukkan source yang tersedia, bukan bukti bahwa materi telah dikuasai atau lab sudah lulus pengujian. Konsep tanpa lab tidak otomatis menjadi tugas.

## 00 — Networking Fundamentals

Konsep: IP, TCP, UDP, DNS, HTTP, TLS, socket, request/response, connection lifecycle.

- [Network communication](../labs/networking/network-communication-fundamentals/)
- [DNS AXFR](../labs/networking/dns/axfr/)
- [HTTP experiments](../labs/networking/http/): methods, headers/cookies, content negotiation, content type/body parsing, URL parsing, encoding, request processing.

Hubungan: OS socket, Node.js HTTP server, reverse proxy, TLS, database connection.

## 01 — Linux & Operating System Fundamentals

Konsep: process, thread, PID, signals, lifecycle, filesystem, memory, scheduling, permissions.

- [Command notes](../labs/linux/commands/general.sh) (baca sebelum menjalankan)
- [Process/thread/PID](../labs/linux/process-thread-pid/)
- [Process lifecycle and signals](../labs/linux/process-lifecycle-signals/)

Hubungan: container isolation, process shutdown, runtime concurrency, resource limits.

## 02 — Containerization & Docker

Konsep: image, container, namespace, cgroups, filesystem, network, volume, security, resource limits.

- [Docker backend](../labs/containerization/docker/backend/)
- [Hardened backend](../labs/containerization/docker/hardened-backend/)
- [PostgreSQL Compose](../labs/database/postgresql/compose.yml)

Hubungan: Linux, deployment, persistence, application lifecycle, security.

## 03 — Deployment & CI/CD Fundamentals

Konsep: web server, reverse proxy, TLS termination, routing, load balancing, service discovery, caching, WAF, deployment automation, rollback.

- [Nginx configuration](../labs/deployment/web-server/nginx/)
- [Certificate generation](../labs/deployment/web-server/certs/)
- [Service experiments](../labs/deployment/web-server/services/): reverse proxy, load balancer, service discovery, CDN/WAF/cache.

CI/CD automation dan rollback adalah konsep eksplorasi; tidak ada pipeline CI/CD yang ditambahkan dalam versi ini.

## 04 — Programming & Computer Science Fundamentals

Konsep: data structures, algorithms, complexity, runtime, memory, concurrency, parallelism, asynchronous I/O.

- [Algorithms](../labs/programming/algorithms/)
- [Node.js concurrency](../labs/programming/nodejs/concurrency/README.md)

Hubungan: OS scheduling, socket readiness, HTTP handling, latency, throughput.

## 05 — Database Fundamentals

Konsep: SQL, schema, indexes, transactions, isolation, query planning, connection pooling, persistence, replication.

- [PostgreSQL SQL dan Compose](../labs/database/postgresql/)

Hubungan: backend persistence, Docker volumes, networking, latency, scaling. Tautan SQL tidak berarti semua konsep di atas telah diimplementasikan.

## 06 — Backend Engineering

Konsep: request lifecycle, API design, validation, authentication/authorization, error handling, data access, concurrency, observability, testing.

Eksperimen lintas domain yang tersedia:
- [HTTP request processing](../labs/networking/http/http-request-processing/)
- [Node.js concurrency](../labs/programming/nodejs/concurrency/README.md)
- [Docker backend](../labs/containerization/docker/backend/)
- [PostgreSQL](../labs/database/postgresql/)

Tambahkan implementasi backend khusus ketika diperlukan. Authentication, authorization, dan testing application-level merupakan area eksplorasi, bukan klaim fitur lab saat ini.

## 07 — System Design Fundamentals

Konsep: requirements, bottleneck, latency, throughput, scaling, availability, reliability, consistency, caching, replication, distributed systems, trade-offs.

- [Load-balancer service](../labs/deployment/web-server/services/load-balancer-lab/)
- [Load-balancer algorithms](../labs/deployment/web-server/nginx/load-balancer/algorithm/)
- [Service discovery](../labs/deployment/web-server/services/service-discovery-lab/)
- [CDN/WAF/cache service](../labs/deployment/web-server/services/cdn-waf-caching-lab/)
- [Node.js concurrency](../labs/programming/nodejs/concurrency/README.md)

Tidak ada kebutuhan untuk membuat microservices, Kubernetes, atau distributed systems sebelum ada problem yang relevan.

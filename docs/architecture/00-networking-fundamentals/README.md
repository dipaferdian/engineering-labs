# Networking Fundamentals — Engineering Labs


> **Referensi:** gunakan saat problem membutuhkan detail ini; tidak wajib dibaca atau dihafal berurutan.


Mulai dari 15 materi inti secara berurutan. Fokus pada mental model, kemudian observasi opsional. Folder `advanced/` adalah referensi pendalaman sesuai kebutuhan, bukan checklist wajib sebelum melanjutkan roadmap.

## Materi inti

1. [Hostname → DNS → IP → TCP → TLS → HTTP](0.1-network-communication.md)
2. [IP Address — Konsep, Mental Model, dan Praktik Ubuntu](0.2-ip-address.md)
3. [Network Interface dan Wi-Fi — Konsep, Mental Model, dan Praktik Ubuntu](0.3-network-interface.md)
4. [Subnetting dan CIDR — Konsep, Mental Model, dan Praktik Ubuntu](0.4-subnetting.md)
5. [Routing — Routing Table, Mental Model, dan Praktik Ubuntu](0.5-routing.md)
6. [Default Gateway — Konsep, Mental Model, dan Praktik Ubuntu](0.6-default-gateway.md)
7. [Network Address Translation (NAT) — Konsep, Mental Model, dan Praktik Ubuntu](0.7-nat.md)
8. [DHCP — Konsep, Mental Model, dan Praktik Ubuntu](0.8-dhcp.md)
9. [Static IP — Konsep, IP Conflict, dan Praktik Ubuntu](0.9-static-ip.md)
10. [MAC Address — Konsep, Mental Model, dan Praktik Ubuntu](0.10-mac-address.md)
11. [ARP — Address Resolution Protocol, Konsep dan Praktik Ubuntu](0.11-arp.md)
12. [DNS — Domain Name System](0.12-dns.md)
13. [Socket — Linux Networking Fundamentals](0.13-socket.md)
14. [TCP — Transmission Control Protocol](0.14-tcp.md)
15. [TLS — Transport Layer Security](0.15-tls.md)

## Pendalaman

- DNS: components, records dan resolution, resolver Linux/DoH, Unbound/DNSSEC, BIND9, zone/SOA/NS/AXFR.
- Socket: internals, diagnostics, TCP/UDP dan strace lab.
- TCP: internals, lifecycle dan diagnostics.
- TLS: cryptography, architecture dan local lab.

Tautan pendalaman tersedia di file utama masing-masing.

## Catatan revisi

- Nama 15 file utama dipertahankan agar link roadmap lama tetap berlaku. Materi 0.1–0.11 tidak dirombak; referensi resmi ditambahkan dan kalkulasi Python pada subnetting diganti dengan observasi routing serta hasil perhitungan yang sudah dijelaskan.
- DNS, Socket, TCP dan TLS memiliki jalur fundamental yang lebih ringkas. Bagian detail yang unik dipindahkan ke folder `advanced/`; beberapa ringkasan/diagram yang berulang dikonsolidasikan. Nomor section di dokumen pendalaman dapat mengikuti sumber asal agar riwayat tetap mudah ditelusuri.
- Contoh HTTP server Python pada TCP diganti dengan Node.js built-in `node:http`. Contoh menggunakan loopback dan tidak membagikan file direktori kerja.
- Checklist DNS dari catatan lama dipertahankan sebagai riwayat, bukan konfirmasi baru. Tidak ada lab pengguna yang ditandai selesai oleh revisi ini. Output historis bukan hasil pengujian ulang.
- Referensi resmi disediakan untuk pendalaman, tetapi bukan audit live terhadap versi terbaru standar, seluruh link eksternal, klaim historis, atau konfigurasi production. Arsip asli tetap menjadi sumber riwayat lengkap.

**Prinsip:** prioritize understanding over completeness.

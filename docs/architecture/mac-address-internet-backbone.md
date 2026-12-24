# MAC Address pada Internet Backbone

## Problem

Apakah source MAC dan destination MAC tetap dibawa ketika IP packet melewati internet, termasuk kabel bawah laut dan satelit?

## Core — Mental model

MAC address digunakan untuk pengalamatan pada link-layer tertentu, seperti Ethernet dan Wi-Fi. IP address digunakan untuk pengalamatan dan routing antarjaringan. Media transmisi tidak menentukan apakah MAC address diperlukan.

| Layer | Tanggung jawab | Contoh |
|---|---|---|
| L3 — Network | Pengalamatan dan routing | IP |
| L2 — Data Link | Pengiriman melalui link | Ethernet, PPP |
| L1 — Physical | Transmisi bit sebagai sinyal | Listrik, cahaya, radio |

## 1. MAC address sepanjang internet

Jika setiap routed link menggunakan Ethernet, setiap frame membawa source MAC dan destination MAC. Router melepaskan encapsulation Layer 2 lama, melakukan routing lookup, lalu membuat encapsulation baru untuk outgoing link.

```text
PC ───────── Router 1 ───────── Router 2 ───────── Server
   MAC PC → R1        MAC R1 → R2       MAC R2 → Server
```

MAC router pada diagram mengacu pada interface masuk atau keluar yang relevan. Switch biasa tidak mengganti source dan destination MAC ketika meneruskan frame.

Pada routing biasa tanpa NAT, source dan destination IP tetap, sedangkan TTL IPv4 berkurang pada setiap router. MAC asli komputer tidak diteruskan melampaui router pertama. Jika suatu link menggunakan PPP, MAC address tidak diperlukan pada link tersebut.

## 2. Kabel bawah laut (Submarine Fiber Optic)

Kabel bawah laut membawa data menggunakan sinyal cahaya. Salah satu kemungkinan implementasi backbone adalah membawa Ethernet melalui Optical Transport Network (OTN).

```text
Optical Transport (OTN)
└── Ethernet Frame
    ├── Source MAC
    ├── Destination MAC
    └── IP Packet
        └── TCP Segment
            └── HTTP Data
```

Dalam implementasi ini, MAC address ikut ditransmisikan sebagai bagian dari data. Optical repeater dapat memperkuat sinyal tanpa membaca MAC address atau IP packet. Satu Ethernet link logis dapat membentang ribuan kilometer melalui optical transport.

OTN dan DWDM tidak secara inheren membutuhkan MAC address. Keduanya dapat membawa data dari berbagai teknologi client. Struktur di atas adalah ilustrasi, bukan konfigurasi universal operator.

## 3. Satelit (Satellite Network)

Satelit menggunakan gelombang radio. Sistem satelit dapat menggunakan DVB-S2/S2X untuk transmisi dan GSE (Generic Stream Encapsulation) untuk membawa network-layer packet.

```text
Ground Station A ── radio ── Satelit ── radio ── Ground Station B
```

Dua kemungkinan encapsulation:

```text
A. Membawa Ethernet             B. Membawa IP langsung
Satellite Encapsulation         Satellite Encapsulation
└── Ethernet Frame              └── IP Packet
    ├── Source MAC
    ├── Destination MAC
    └── IP Packet
```

Pada skenario A, MAC address ikut dibawa. Pada skenario B, Ethernet MAC address tidak diperlukan; sistem satelit menggunakan mekanisme link-layer sendiri. Ini merupakan model konseptual, bukan konfigurasi semua sistem satelit.

## 4. Perbandingan

| Teknologi | Sinyal fisik | MAC address |
|---|---|---|
| Ethernet kabel tembaga | Listrik | Ya |
| Ethernet melalui fiber | Cahaya | Ya |
| Kabel bawah laut | Cahaya | Bergantung protocol |
| Wi-Fi | Radio | Ya |
| Satelit | Radio | Bergantung protocol |
| PPP | Bergantung media | Tidak |

## Practice — Diagnosis

Pada Linux, gunakan perintah berikut untuk mengamati link lokal:

```bash
ip route get 8.8.8.8
ip neigh
sudo tcpdump -i eth0 -e -nn 'host 8.8.8.8'
```

- `ip route get`: menentukan outgoing interface dan next hop.
- `ip neigh`: melihat mapping alamat IP ke link-layer address yang tersedia.
- `tcpdump -e`: menampilkan link-layer header yang tersedia pada capture.

Sesuaikan `eth0` dengan interface aktual. Jalankan traffic menuju alamat tersebut, misalnya `ping -c 3 8.8.8.8`. Capture lokal tidak membuktikan protocol yang digunakan pada seluruh jalur backbone. Eksperimen ini belum dijalankan pada komputer pengguna.

## Related concepts

- ARP: resolusi IPv4 next hop ke MAC address pada Ethernet.
- Routing: menentukan next hop dan outgoing interface.
- Encapsulation dan decapsulation: membungkus dan mengambil data protocol.
- LAN, WAN, Internet: internet menghubungkan berbagai jaringan, termasuk LAN dan WAN.
- MPLS: forwarding berdasarkan label; tidak secara inheren membutuhkan MAC address.

## Recall — untuk sesi berikutnya

1. Mengapa MAC address komputer tidak diteruskan sampai server di internet?
2. Apakah kabel bawah laut selalu membawa Ethernet frame? Mengapa?
3. Mengapa optical repeater tidak perlu membaca MAC address?

## Reference

- IEEE 802.3 — Ethernet.
- RFC 826 — Address Resolution Protocol.
- RFC 1661 — Point-to-Point Protocol.
- ITU-T G.709 — Interfaces for the Optical Transport Network.
- ETSI TS 102 606-1 — Generic Stream Encapsulation.

**Kesimpulan:** MAC address merupakan pengalamatan link-layer, bukan persyaratan universal internet. Protocol yang digunakan menentukan apakah source MAC dan destination MAC dibawa, bukan jarak atau media transmisi.

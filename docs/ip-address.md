# IP Address — Konsep, Mental Model, dan Praktik Ubuntu

> **Contoh ilustratif (bukan konfigurasi pribadi):** Wi-Fi `Example-WiFi`, interface `wlp0s20f3`, IPv4 `192.168.8.100/22`, subnet `192.168.8.0/22`, default gateway `192.168.8.1`. Nama Wi-Fi dan alamat di contoh ini digunakan untuk pembelajaran; sesuaikan perintah dengan jaringanmu sendiri.

## Daftar isi

1. [Posisi IP Address dalam alur website](#1-posisi-ip-address-dalam-alur-website)
2. [Apa itu IP Address?](#2-apa-itu-ip-address)
3. [Network interface dan Wi-Fi](#3-network-interface-dan-wi-fi)
4. [IPv4, network, dan host](#4-ipv4-network-dan-host)
5. [Subnet mask dan CIDR](#5-subnet-mask-dan-cidr)
6. [Memahami subnet /22 laptop](#6-memahami-subnet-22-laptop)
7. [Routing table dan default gateway](#7-routing-table-dan-default-gateway)
8. [Source IP, destination IP, dan NAT](#8-source-ip-destination-ip-dan-nat)
9. [Private IP, public IP, dan loopback](#9-private-ip-public-ip-dan-loopback)
10. [DHCP vs static IP](#10-dhcp-vs-static-ip)
11. [DNS vs gateway](#11-dns-vs-gateway)
12. [MAC address dan ARP: gambaran awal](#12-mac-address-dan-arp-gambaran-awal)
13. [Praktik Ubuntu](#13-praktik-ubuntu)
14. [Kesalahan konsep yang sering terjadi](#14-kesalahan-konsep-yang-sering-terjadi)
15. [Ringkasan Konsep IP Address](#15-ringkasan-konsep-ip-address)

---

## 1. Posisi IP Address dalam alur website

```text
Hostname
   ↓
DNS Resolution
   ↓
IP Address        ← fokus catatan ini
   ↓
TCP Connection
   ↓
TLS Handshake
   ↓
HTTP Request
   ↓
HTTP Response
```

DNS menjawab _"nama domain itu mengarah ke alamat apa?"_; IP addressing dan routing membantu mengirimkan paket menuju alamat tersebut. Mengetahui IP tujuan **tidak berarti** koneksi TCP sudah terbentuk.

```text
Browser wants example.com
        ↓
DNS resolves hostname
        ↓
Destination IP known
        ↓
OS selects route + source address
        ↓
IP packets can be sent toward destination
        ↓
Transport protocol (e.g., TCP)
```

## 2. Apa itu IP Address?

**IP Address** adalah alamat logis yang digunakan dalam komunikasi Internet Protocol. Sebuah paket IP mempunyai, antara lain, alamat sumber dan alamat tujuan.

```text
IP Packet
+-----------------------------------+
| Source IP:      192.168.8.100     |
| Destination IP: 8.8.8.8           |
| Payload:        ...               |
+-----------------------------------+
```

**Mental model:**

- **Source IP:** dari alamat IP mana paket berasal pada titik pengamatan tersebut.
- **Destination IP:** alamat IP yang dituju paket.
- **IP Address tidak sama dengan identitas permanen satu perangkat.** Perangkat dapat memiliki beberapa interface dan beberapa IP; alamat juga dapat berganti ketika berpindah jaringan.
- IP adalah **alamat network-layer**, bukan nama aplikasi. Aplikasi/layanan sering dibedakan lagi dengan port pada TCP/UDP.

## 3. Network interface dan Wi-Fi

`wlp0s20f3` **bukan IP Address**. Itu adalah nama interface Wi-Fi di Ubuntu.

```text
Ubuntu Laptop
   │
   ├── lo              → 127.0.0.1/8
   ├── wlp0s20f3      → 192.168.8.100/22   (example Wi-Fi)
   ├── docker0         → 172.17.0.1/16     (example Docker bridge)
   └── br-...          → other Docker bridge IPs
```

**Peran istilah:**

| Istilah           | Arti / fungsi                                                          |
| ----------------- | ---------------------------------------------------------------------- |
| Network interface | Jalur/objek OS untuk berkomunikasi melalui suatu network               |
| `wlp0s20f3`       | Nama interface Wi-Fi pada laptop                                       |
| Wi-Fi             | Teknologi link wireless untuk mengirim frame                           |
| Access Point (AP) | Menghubungkan perangkat Wi-Fi dengan jaringan lokal                    |
| LAN               | Jaringan lokal tempat perangkat dapat berkomunikasi sesuai konfigurasi |
| Router            | Meneruskan paket IP **antarjaringan**                                  |
| IP Address        | Alamat logis yang dikonfigurasi pada interface                         |

Access point dan router sering disatukan pada satu perangkat fisik ("Wi-Fi router"), tetapi **fungsi keduanya berbeda**. Berada di SSID yang sama tidak selalu menjamin perangkat dapat saling menjangkau: jaringan dapat menerapkan _client isolation_, VLAN, atau firewall.

## 4. IPv4, network, dan host

IPv4 mempunyai **32 bit**, ditulis sebagai empat kelompok 8-bit (_octet_):

```text
192 . 168 . 8 . 229
 8     8    8     8   bits
        = 32 bits
```

Setiap octet bernilai `0`–`255`.

**Network portion** menunjukkan bagian alamat yang digunakan sebagai prefix jaringan. **Host portion** adalah bit sisa di luar prefix, dipakai untuk membedakan alamat di dalam blok tersebut.

Analogi:

```text
Subnet = kompleks perumahan
IP     = alamat lengkap rumah
Host portion = bagian yang membedakan alamat dalam kompleks itu
```

Contoh khusus `/24`:

```text
192.168.8.100/24
───────── ───
 network  host portion (100)

192.168.8.50/24
───────── ──
 network  host portion (50)
```

Angka `100` atau `50` **bukan jumlah komputer**. Untuk prefix selain `/24`, batas network/host bisa **tidak tepat di antara octet**.

## 5. Subnet mask dan CIDR

**Subnet mask** menentukan bit IPv4 mana yang merupakan network portion (`1`) dan mana yang merupakan host portion (`0`). **CIDR prefix** seperti `/22` adalah cara ringkas menuliskan jumlah bit network.

```text
IP Address : 192.168.8.100
Mask       : 255.255.252.0
CIDR       : /22

Mask binary:
11111111 . 11111111 . 11111100 . 00000000
└────────────────────┘   └──────────────┘
      22 network bits       10 host bits
```

Perhitungan network address secara konsep:

```text
IP Address
    AND
Subnet Mask
    ↓
Network Address
```

**Subnet mask bukan alamat server atau perangkat.** Mask adalah **aturan yang menentukan batas blok alamat**.

Perbandingan prefix:

| Prefix | Subnet mask     | Contoh jaringan untuk IP `192.168.8.100` |
| ------ | --------------- | ---------------------------------------- |
| `/16`  | `255.255.0.0`   | `192.168.0.0/16`                         |
| `/22`  | `255.255.252.0` | `192.168.8.0/22`                         |
| `/24`  | `255.255.255.0` | `192.168.8.0/24`                         |

**Ingat:** tiga octet pertama **hanya otomatis menjadi bagian network ketika `/24`**, bukan pada semua subnet.

## 6. Memahami subnet /22 pada contoh laptop

Konfigurasi contoh:

```text
Wi-Fi IP:        192.168.8.100/22
Network address: 192.168.8.0
Subnet mask:    255.255.252.0
Broadcast:      192.168.11.255
```

**Rentang blok `/22` ini:**

```text
192.168.8.0      Network address
192.168.8.1      Usable host address (gateway dalam contoh kita)
192.168.8.x      In this subnet
192.168.9.x      In this subnet
192.168.10.x     In this subnet
192.168.11.x     In this subnet
192.168.11.254   Last usable host address
192.168.11.255   Broadcast address
192.168.12.0     Outside this subnet
```

Alamat host yang dapat digunakan dalam subnet IPv4 `/22` tradisional berjumlah **1.022** (`2^(32-22) - 2`), tetapi jumlah yang tersedia untuk dipakai pada jaringan nyata dapat lebih kecil karena sebagian dialokasikan ke router, perangkat, atau kebijakan DHCP.

**Mengapa 8, 9, 10, 11 masih satu network?** Karena pada octet ketiga mask-nya `252`, yang dalam binary adalah `11111100`. Bit host yang tersisa membuat blok berukuran empat nilai octet ketiga:

```text
8  = 00001000 → after mask: 00001000
9  = 00001001 → after mask: 00001000
10 = 00001010 → after mask: 00001000
11 = 00001011 → after mask: 00001000
12 = 00001100 → after mask: 00001100  (different subnet)
```

Contoh:

| Destination      | Di dalam `192.168.8.0/22`? |
| ---------------- | -------------------------- |
| `192.168.8.50`   | Ya                         |
| `192.168.9.50`   | Ya                         |
| `192.168.10.20`  | Ya                         |
| `192.168.11.100` | Ya                         |
| `192.168.12.50`  | Tidak                      |
| `8.8.8.8`        | Tidak                      |

**Poin kunci:** apakah sebuah destination termasuk subnet lokal ditentukan oleh **IP + prefix**, bukan sekadar apakah sebagian digit alamat terlihat mirip.

## 7. Routing table dan default gateway

Mengetahui subnet belum cukup; OS menggunakan **routing table** untuk memilih jalur pengiriman IP packet.

Contoh routing table:

```text
default via 192.168.8.1 dev wlp0s20f3 proto dhcp src 192.168.8.100 metric 600
192.168.8.0/22 dev wlp0s20f3 proto kernel scope link src 192.168.8.100 metric 600
```

Interpretasi:

```text
Destination IP
     ↓
OS checks routing table
     ↓
Choose most specific matching route
     │
     ├── Destination 192.168.9.50
     │       ↓
     │   Matches 192.168.8.0/22
     │       ↓
     │   On-link via wlp0s20f3
     │
     └── Destination 8.8.8.8
             ↓
         No more-specific route
             ↓
         Default route via 192.168.8.1
             ↓
         wlp0s20f3
```

**Default gateway** adalah perangkat berikutnya (_next hop_) untuk paket yang tidak punya route lebih spesifik. Gateway **tidak sama** dengan destination akhir.

```text
Destination IP: 8.8.8.8
Next hop:        192.168.8.1
```

OS mengutamakan _longest prefix match_ (route paling spesifik), bukan hanya memeriksa "lokal atau Internet". Docker, VPN, atau jaringan lain bisa menambah route spesifik tersendiri.

## 8. Source IP, destination IP, dan NAT

Saat laptop mengirim paket lewat Wi-Fi, **source IP mula-mula dipilih OS dari alamat interface/rute yang sesuai**. Menggunakan Wi-Fi **tidak otomatis mengubah source IP menjadi IP access point**.

Contoh lokal laptop:

```text
IP packet created by laptop:
  Source:      192.168.8.100
  Destination: 8.8.8.8

Laptop (wlp0s20f3)
       ↓
Wi-Fi Access Point
       ↓
Router / Gateway
       ↓
Other networks / Internet
```

Pada jaringan rumah IPv4, router sering melakukan **NAT (Network Address Translation)** yang dapat mengganti source IP ketika paket keluar ke jaringan lain.

```text
Before NAT:
  Source      = 192.168.8.100  (private laptop IP)
  Destination = 8.8.8.8

After NAT (illustrative public address):
  Source      = 203.0.113.20   (illustration only)
  Destination = 8.8.8.8
```

`203.0.113.20` adalah **alamat contoh dokumentasi**, bukan public IP nyata. NAT tidak wajib terjadi pada setiap router; bisa juga ada NAT tambahan di ISP (_CGNAT_).

## 9. Private IP, public IP, dan loopback

Rentang **private IPv4** (RFC 1918):

```text
10.0.0.0/8
172.16.0.0/12
192.168.0.0/16
```

`192.168.8.100` dan alamat Docker seperti `172.17.0.1` adalah contoh alamat private IPv4. Alamat private tidak dirutekan secara global pada Internet publik.

**Loopback:** `127.0.0.1` menunjukkan _komputer yang sedang dipakai_, bukan IP Wi-Fi yang dapat dipakai perangkat lain untuk menghubungi laptop.

```text
Laptop:
  lo           → 127.0.0.1  (local to the laptop)
  wlp0s20f3   → 192.168.8.100  (Wi-Fi interface)

Phone:
  127.0.0.1   → the phone itself, NOT the laptop
```

**Wi-Fi mati vs Internet mati:**

| Kondisi                                         | Loopback `127.0.0.1` | IP Wi-Fi                                                   |
| ----------------------------------------------- | -------------------- | ---------------------------------------------------------- |
| Wi-Fi terhubung                                 | Biasanya tersedia    | Umumnya ada                                                |
| Internet/ISP mati tetapi Wi-Fi masih tersambung | Tersedia             | Umumnya tetap ada                                          |
| Wi-Fi dimatikan                                 | Tersedia             | Sering dilepas oleh NetworkManager; tergantung konfigurasi |

Jika Wi-Fi terhubung tetapi Internet mati, komunikasi di dalam LAN **masih mungkin** berjalan.

## 10. DHCP vs static IP

**DHCP (Automatic):** konfigurasi IP, prefix, gateway, dan biasanya DNS diberikan oleh DHCP server.

**Static IP (Manual):** konfigurasi IP pada perangkat ditentukan dan disimpan sendiri.

```text
Automatic:
Wi-Fi → DHCP server → Assigned IP configuration

Manual:
Wi-Fi → NetworkManager saved profile → Configured IP
```

Static IP berguna saat alamat perangkat harus dapat diprediksi, misalnya server internal, DNS lab, atau perangkat infrastruktur. Namun, static IP **tidak otomatis membuat jaringan lebih cepat** atau lebih aman.

### Risiko IP conflict

Misalkan IP `192.168.8.100` awalnya diperoleh melalui DHCP. Menetapkan alamat yang sama secara manual **tidak otomatis memberi tahu DHCP server** bahwa alamat tersebut tidak boleh diberikan lagi.

```text
Laptop A: 192.168.8.100  (manual)
Laptop B: 192.168.8.100  (assigned by DHCP?)
                     ↓
               IP address conflict
```

DHCP tidak "mengambil" IP dari laptop A, tetapi dua perangkat bisa menggunakan alamat sama dan koneksi menjadi bermasalah. Mekanisme deteksi konflik pada sebagian DHCP/client dapat membantu, namun **tidak boleh dianggap jaminan**.

**Lebih aman:**

- Gunakan **DHCP reservation** di router untuk memberikan IP tetap pada perangkat tertentu; atau
- Koordinasikan alamat static dengan administrator jaringan, gunakan alamat di luar DHCP pool dan pastikan belum digunakan.

### Melihat profil Wi-Fi di Ubuntu

```bash
# Check saved connection method and settings
nmcli -f ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.dns \
  connection show "Example-WiFi"
```

`ipv4.method: auto` berarti profil menggunakan DHCP untuk IPv4. `manual` berarti pengaturan manual tersimpan. Kondisi IP aktif sebaiknya diverifikasi juga dengan `ip -br -4 addr`.

### Contoh konfigurasi manual (bukan perintah untuk langsung diterapkan)

```bash
# Example only: first coordinate with the network administrator
sudo nmcli connection modify "Example-WiFi" \
  ipv4.method manual \
  ipv4.addresses "192.168.8.100/22" \
  ipv4.gateway "192.168.8.1" \
  ipv4.dns "192.168.8.1,1.1.1.1,8.8.8.8"

# Re-activate the connection (brief Wi-Fi disconnect possible)
sudo nmcli connection up "Example-WiFi"
```

**Perhatian:** nama Wi-Fi dan IP di atas adalah placeholder. Jangan langsung menerapkan contoh ini pada jaringan aktif. Lakukan hanya setelah memastikan tidak ada konflik serta sesuai kebijakan jaringan.

### Mengembalikan IPv4 ke automatic

```bash
sudo nmcli connection modify "Example-WiFi" \
  ipv4.method auto \
  ipv4.addresses "" \
  ipv4.gateway "" \
  ipv4.dns ""

sudo nmcli connection up "Example-WiFi"
```

## 11. DNS vs gateway

Dua baris konfigurasi ini punya tugas berbeda:

```text
ipv4.gateway "192.168.8.1"
ipv4.dns     "192.168.8.1,1.1.1.1,8.8.8.8"
```

| Komponen        | Pertanyaan yang dijawab                                                 |
| --------------- | ----------------------------------------------------------------------- |
| DNS server      | "Hostname `example.com` menunjuk ke IP apa?"                            |
| Default gateway | "Ke next hop mana paket diarahkan jika tidak ada route lebih spesifik?" |

Alamat `192.168.8.1` dapat dipakai sebagai **gateway dan DNS server sekaligus** jika perangkat pada alamat tersebut menyediakan kedua fungsi itu. DNS publik seperti `1.1.1.1` dan `8.8.8.8` adalah DNS resolver berbeda.

DNS di Internet sendiri perlu dijangkau memakai routing; DNS **bukan** pengganti gateway.

**Catatan:** DNS server tidak selalu dicoba berurutan; mekanisme pemilihan bergantung pada resolver dan konfigurasinya. Pada jaringan internal, DNS publik tidak selalu bisa menyelesaikan nama internal.

## 12. MAC address dan ARP: gambaran awal

Bagian ini merupakan pengantar untuk memahami hubungan antara IP Address dan pengiriman frame pada jaringan lokal.

- **IP Address:** alamat untuk komunikasi pada _network layer_.
- **MAC Address:** alamat _link layer_ yang digunakan pada pengiriman frame lokal (contoh `aa:bb:cc:11:22:33`).
- **ARP:** pada IPv4, membantu mencari alamat MAC yang terkait dengan IP next hop pada link lokal.

```text
OS selects a route and next-hop IP
                ↓
On local IPv4 link, resolve next-hop MAC (ARP)
                ↓
Send a Wi-Fi frame toward next hop
```

Saat tujuan berada di luar subnet, laptop umumnya mencari informasi MAC **gateway lokal**, bukan MAC server Internet. Pada Wi-Fi, detail addressing frame melibatkan access point; model di atas disederhanakan.

## 13. Praktik Ubuntu

Gunakan command berikut untuk **mengamati** jaringan (tidak mengubah konfigurasi):

```bash
# Show active connections
nmcli connection show --active

# Show IPv4 addresses and prefixes
ip -br -4 addr

# Show Wi-Fi IPv4 address and prefix
ip -4 addr show dev wlp0s20f3

# Show routing table
ip route

# See which route and source IP Linux would select
ip route get 192.168.9.50
ip route get 192.168.12.50
ip route get 8.8.8.8

# Show current DNS servers provided to NetworkManager
nmcli -g IP4.DNS device show wlp0s20f3

# Show saved method (auto/manual)
nmcli -f ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.dns \
  connection show "Example-WiFi"

# Optional: show current Wi-Fi MAC address
ip link show dev wlp0s20f3

# Optional: show IPv4 neighbor / ARP table
ip -4 neigh show dev wlp0s20f3
```

**Cara membaca `ip route get`:**

```text
# Local destination according to example /22 route
192.168.9.50 dev wlp0s20f3 src 192.168.8.100

# Remote destination using example default route
8.8.8.8 via 192.168.8.1 dev wlp0s20f3 src 192.168.8.100
```

Ini adalah **output ilustratif dari routing table contoh**. Command `ip route get` menunjukkan keputusan routing OS; tidak membuktikan perangkat tujuan sedang aktif atau bisa dijangkau.

## 14. Kesalahan konsep yang sering terjadi

| Salah paham                                           | Pemahaman yang tepat                                                                                            |
| ----------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `wlp0s20f3` adalah IP laptop                          | Itu **nama interface Wi-Fi**; IP-nya terkonfigurasi pada interface tersebut                                     |
| `127.0.0.1` adalah IP Wi-Fi laptop                    | Itu **loopback**, menunjuk perangkat itu sendiri                                                                |
| Tiga angka IP pertama selalu menentukan network       | Hanya pada `/24` tertentu; **prefix** menentukan batas network                                                  |
| `192.168.9.50` pasti beda subnet dari `192.168.8.100` | Dengan `/22`, **keduanya satu subnet**                                                                          |
| Subnet mask adalah alamat router                      | Subnet mask adalah **aturan bit untuk batas network/host**                                                      |
| Gateway adalah IP tujuan akhir                        | Gateway biasanya **next hop** menuju jaringan lain                                                              |
| DNS dan gateway punya fungsi sama                     | **DNS mencari alamat**, gateway membantu **meneruskan paket**                                                   |
| Menggunakan Wi-Fi mengganti source IP dengan IP AP    | Tidak; laptop mula-mula memakai source IP yang dipilih OS. **NAT** di perangkat lain dapat mengubahnya kemudian |
| Static IP pasti tidak akan dipakai DHCP               | Tanpa reservation/exclusion, **konflik alamat tetap mungkin terjadi**                                           |
| Semua alamat `172.x.x.x` adalah private               | Hanya `172.16.0.0/12` (172.16.x.x sampai 172.31.x.x) yang private menurut RFC 1918                              |

## 15. Ringkasan Konsep IP Address

Konsep utama yang perlu dipahami setelah mempelajari IP Address:

1. **IP Address:** memahami source IP dan destination IP.
2. **Private vs public vs loopback:** membantu memahami batas akses internal dan eksternal.
3. **CIDR/subnet:** memahami ukuran jaringan dan rentang alamat dalam subnet.
4. **Gateway/routing:** memahami bagaimana request dari satu network mencapai network lain.
5. **DNS vs IP vs TCP:** tidak mencampur penerjemahan hostname, addressing, dan transport.

Kamu **tidak harus menghafalkan konversi binary subnet mask atau detail frame Wi-Fi** pada tahap awal. Utamakan pemahaman fungsi alamat, prefix, routing, dan next hop sebelum melanjutkan ke **TCP, TLS, HTTP, dan arsitektur web**.

### Mental model utama

```text
Application / Browser
         ↓
Hostname
         ↓
DNS Resolution
         ↓
Destination IP
         ↓
Routing Table ── uses prefix/routes to decide path
         ↓
Next Hop / Network Interface
         ↓
IP packets travel across network(s)
         ↓
Destination Server
         ↓
Transport + Application protocols (TCP / TLS / HTTP)
```

> **Satu kalimat kunci:** IP Address menunjukkan alamat sumber/tujuan, subnet mask/prefix menentukan batas network, routing table memilih jalur, dan gateway dapat menjadi next hop menuju network lain.

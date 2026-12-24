# MAC Address, MAC Spoofing, dan WiFi Access Control

## 1. Problem

- Laptop A diizinkan mengakses jaringan WiFi.
- Laptop B menggunakan MAC address miliknya sendiri dan tidak mendapatkan akses.
- Setelah menggunakan MAC address laptop A, laptop B mendapatkan akses.

**Pertanyaan:** Mengapa perubahan MAC address dapat memengaruhi hak akses ke jaringan WiFi?

**Hipotesis:** Jaringan menggunakan MAC-based Access Control, misalnya MAC Filtering atau Captive Portal yang mengaitkan status authorization dengan MAC address. Konfigurasi sebenarnya belum diverifikasi.

## 2. Core — Mental Model

MAC address adalah identifier pada Data Link Layer (Layer 2) yang digunakan network interface dalam komunikasi jaringan lokal, termasuk WiFi (IEEE 802.11).

MAC address memiliki dua bentuk yang perlu dibedakan:

| Jenis | Penjelasan |
| --- | --- |
| Permanent MAC Address | Alamat bawaan network interface, jika tersedia. |
| Current MAC Address | Alamat yang sedang digunakan network interface untuk berkomunikasi. |

Operating system dan network driver dapat menggunakan MAC address yang berbeda dari alamat bawaan perangkat. Access Point melihat alamat yang digunakan dalam wireless frame, bukan membaca langsung identitas fisik hardware laptop.

Menggunakan MAC address yang berbeda dari alamat asli untuk meniru identitas perangkat lain disebut **MAC Spoofing**.

> MAC address adalah identifier, bukan bukti identitas yang terjamin secara kriptografi.

## 3. How — MAC-based Access Control

Misalkan jaringan memiliki allowlist berikut:

```text
Allowed MAC: 02:00:00:00:00:0A

Sebelum MAC Spoofing:

Laptop A (02:00:00:00:00:0A) ──> Access Point ──> Allowed
Laptop B (02:00:00:00:00:0B) ──> Access Point ──> Denied

Setelah MAC Spoofing (jika MAC adalah satu-satunya syarat akses):

Laptop B (02:00:00:00:00:0A) ──> Access Point ──> Allowed
```

Secara konseptual, logika MAC Filtering dapat diilustrasikan dengan JavaScript:

```javascript
const allowedMAC = new Set(['02:00:00:00:00:0A']);

function authorizeDevice(mac) {
  return allowedMAC.has(mac.toUpperCase());
}

console.log(authorizeDevice('02:00:00:00:00:0A')); // true
console.log(authorizeDevice('02:00:00:00:00:0B')); // false
```

Kode ini hanya ilustrasi pemeriksaan allowlist, bukan implementasi autentikasi WiFi yang sebenarnya.

### Hubungan sebab-akibat

1. Jaringan menerima MAC address yang digunakan laptop.
2. Sistem access control memeriksa apakah alamat tersebut memiliki izin.
3. Jika izin hanya didasarkan pada MAC address, perangkat lain yang menggunakan alamat sama dapat dianggap memiliki izin yang sama.
4. Sistem tidak memiliki bukti kriptografis dari MAC address saja bahwa perangkat tersebut benar-benar laptop A.

## 4. Relationship — Identification, Authentication, Authorization

| Konsep | Pertanyaan | Contoh |
| --- | --- | --- |
| Identification | Identitas apa yang diklaim? | MAC address |
| Authentication | Bagaimana identitas atau kepemilikan kredensial dibuktikan? | WPA2/WPA3, autentikasi 802.1X |
| Authorization | Akses apa yang diizinkan? | MAC allowlist, network access policy |

MAC address dapat digunakan sebagai identification dan dasar authorization, tetapi tidak menyediakan autentikasi yang kuat dengan sendirinya.

### Hubungan dengan mekanisme jaringan lain

| Mekanisme | Fungsi |
| --- | --- |
| IEEE 802.11 | Komunikasi wireless pada jaringan lokal. |
| MAC Filtering | Membatasi akses berdasarkan MAC address. |
| WPA2/WPA3 | Autentikasi atau pembuktian kepemilikan kredensial dan perlindungan komunikasi wireless, sesuai mode yang digunakan. |
| DHCP | Memberikan konfigurasi IP secara otomatis. |
| Captive Portal | Mengontrol akses jaringan, misalnya melalui halaman login. |
| ARP | Memetakan alamat IPv4 ke alamat Layer 2 pada jaringan lokal. |

MAC Spoofing tidak dengan sendirinya menggantikan password WPA2/WPA3 atau kredensial 802.1X. Jika jaringan mensyaratkan autentikasi tersebut, perangkat tetap harus memenuhinya.

## 5. Duplicate MAC Address

Jika laptop A dan laptop B menggunakan MAC address yang sama pada jaringan yang sama secara bersamaan:

```text
Laptop A ──┐
           ├──> Access Point
Laptop B ──┘

Kedua laptop menggunakan MAC address yang sama.
```

Access Point atau perangkat jaringan lain dapat mengalami kesulitan membedakan kedua perangkat berdasarkan alamat Layer 2 tersebut. Dampak yang mungkin terjadi:

- Salah satu perangkat mengalami disconnect.
- Association state pada Access Point tergantikan atau terganggu.
- Pengiriman frame menjadi tidak stabil.
- Konflik atau gangguan konfigurasi IP, bergantung pada perilaku DHCP dan perangkat jaringan.

Perilaku tersebut bergantung pada implementasi dan topologi jaringan; tidak semua dampak pasti terjadi. Duplicate MAC address juga tidak selalu berarti duplicate IP address.

## 6. Practice — Diagnosis

| Symptom | Hipotesis | Evidence yang diperlukan |
| --- | --- | --- |
| Laptop B tidak dapat menyelesaikan koneksi WiFi dengan MAC aslinya. | MAC Filtering pada Access Point atau access control lain. | Association status, log Access Point, konfigurasi allowlist. |
| Laptop B terhubung ke WiFi tetapi belum memperoleh IP. | Masalah DHCP atau kebijakan pemberian alamat. | Konfigurasi IP, log DHCP. |
| Laptop B terhubung dan memiliki IP, tetapi tidak dapat mengakses internet. | Captive Portal atau kebijakan akses jaringan. | Status authorization, konfigurasi portal, routing dan DNS. |
| Kedua laptop tidak stabil ketika menggunakan MAC yang sama. | Duplicate MAC address. | Association logs dan status koneksi kedua perangkat. |

Alur troubleshooting:

```text
Symptom → Hypothesis → Evidence → Root Cause → Fix → Verification
```

Pada Linux, pemeriksaan awal yang bersifat read-only dapat dilakukan pada perangkat sendiri:

```bash
ip link show       # Current MAC address dan status interface
ip addr show       # Konfigurasi IP
ip route show      # Routing table
iw dev            # Wireless interfaces
```

Diagnosis belum selesai karena konfigurasi Access Point, status association, IP address, serta status akses internet sebelum perubahan MAC belum diketahui. Lakukan pengujian hanya pada jaringan milik sendiri atau yang telah memberikan izin.

## 7. Security Takeaway

MAC Filtering dapat menjadi kontrol tambahan, tetapi sebaiknya tidak digunakan sebagai satu-satunya mekanisme keamanan. Gunakan autentikasi dan perlindungan wireless yang sesuai, seperti WPA2/WPA3 dengan kredensial kuat atau 802.1X pada jaringan enterprise.

## 8. Active Recall (setelah diskusi materi)

- Mengapa MAC address bukan bukti identitas fisik perangkat?
- Apa perbedaan identification, authentication, dan authorization?
- Mengapa mengganti MAC address tidak otomatis melewati WPA2/WPA3?
- Apa kemungkinan dampak jika dua perangkat menggunakan MAC address yang sama?
- Bagaimana membedakan masalah MAC Filtering, DHCP, dan Captive Portal?

## 9. Reference

- IEEE 802.11 — Wireless LAN.
- IEEE 802.1X — Port-Based Network Access Control.
- RFC 826 — Address Resolution Protocol (ARP).
- RFC 2131 — Dynamic Host Configuration Protocol (DHCP).

**Kesimpulan:** Jika jaringan memberikan izin hanya berdasarkan MAC address, perangkat lain yang menggunakan alamat tersebut dapat memperoleh izin yang sama. Namun, penyebab kasus laptop A dan B tetap harus dikonfirmasi berdasarkan konfigurasi dan evidence jaringan.

# Node.js Concurrency — optional lab

**Pertanyaan:** Bagaimana satu JavaScript thread dapat menangani beberapa HTTP request yang sedang berlangsung, dan apa dampak synchronous CPU work?

Gunakan Node.js modern (lab ini diverifikasi dengan Node.js 22.16.0). Tidak membutuhkan dependency eksternal. Jalankan hanya di loopback karena `/block` sengaja membuat event loop sibuk.

Terminal 1:

```sh
node server.js
```

Terminal 2 (direktori yang sama):

```sh
node client.js
```

Opsional: `curl http://127.0.0.1:9500/fast`. Atur `PORT` yang sama di kedua terminal bila port 9500 sudah terpakai. Hentikan server dengan Ctrl+C.

## Mental model

`/wait` menggunakan timer 500 ms. Selama timer menunggu, JavaScript dapat menangani callback request lain. Timer adalah simulasi menunggu, bukan pengukuran network/disk I/O. `/block` menggunakan busy loop selama 500 ms, sehingga callback JavaScript lain tertunda.

Client mengirim empat request concurrent melalui koneksi terpisah untuk setiap skenario. Expected behavior: batch `/wait` mendekati satu interval timer, sedangkan `/block` mendekati empat interval. Waktu aktual dipengaruhi scheduling, load, dan overhead.

`handlerMs` mengukur durasi sejak handler berjalan, sedangkan `clientMs` juga mencakup waktu sebelum handler memperoleh giliran dan overhead HTTP. `activeAtStart` menghitung response yang belum ditutup saat handler masuk; bukan jumlah CPU threads.

## Batas eksperimen

JavaScript callback dalam satu event loop dieksekusi secara bergantian; Node.js sendiri bukan proses yang hanya memiliki satu OS thread. Network I/O melibatkan OS dan libuv; beberapa operasi lain menggunakan thread pool. Lab ini tidak mengukur kapasitas ribuan request, tidak menguji worker threads, dan bukan benchmark production.

Hubungan: [Linux process/thread](../../../linux/process-thread-pid/), [HTTP processing](../../../networking/http/http-request-processing/), [load-balancer service](../../../deployment/web-server/services/load-balancer-lab/).

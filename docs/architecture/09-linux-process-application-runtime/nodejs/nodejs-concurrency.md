# Node.js: Thread, Concurrency, dan Parallelism

## Cara menggunakan dokumentasi ini

Mulai dari problem dan mental model. Coba jawab dari ingatan sebelum membaca detail. Bagian teknis lengkap di bawah dipertahankan sebagai referensi; tidak wajib dikuasai sekaligus. Lab opsional dan hasilnya perlu diverifikasi sendiri.

**Problem scenario:** Satu operasi CPU-bound membuat request lain tertunda.

**Active recall:** Apa mekanisme yang terlibat? Bukti apa yang membedakan kemungkinan penyebab? Konsep sebelumnya apa yang relevan?


## 1. Execution model Node.js

Node.js adalah JavaScript runtime yang menggunakan V8 dan libuv. Secara default, kode JavaScript aplikasi dieksekusi pada satu main thread. Namun, runtime Node.js secara keseluruhan bersifat multithreaded.

```text
Node.js Process
├── Main Thread
│   ├── JavaScript Execution (V8)
│   └── Event Loop
├── libuv Thread Pool (default: 4 threads)
└── V8 Internal Threads
```

Thread pool digunakan untuk operasi tertentu seperti asynchronous file system, sebagian operasi DNS, crypto, dan zlib. Network I/O umumnya memanfaatkan mekanisme asynchronous I/O dari OS, bukan satu thread pool untuk setiap koneksi.

## 2. Concurrency dan Parallelism

| Konsep | Pengertian |
|---|---|
| Sequential | Satu pekerjaan selesai sebelum pekerjaan berikutnya dimulai. |
| Concurrency | Beberapa pekerjaan berlangsung dalam periode waktu yang saling tumpang tindih. |
| Parallelism | Beberapa pekerjaan benar-benar dieksekusi secara bersamaan. |
| Asynchronous | Pemanggil dapat melanjutkan pekerjaan tanpa menunggu hasil operasi. |
| Non-blocking | Operasi tidak menahan execution thread selama menunggu kesiapan atau hasil tertentu. |

```text
Sequential:
Thread 1: [ AAAAA ][ BBBBB ][ CCCCC ]

Concurrent (single thread):
Thread 1: [ A ][ B ][ C ][ A ][ B ][ C ]

Concurrent + Parallel:
Thread 1: [ A ][ B ][ A ][ B ]
Thread 2: [ C ][ D ][ C ][ D ]
                         Time →
```

Diagram concurrency menggambarkan bagian-bagian pekerjaan yang menyerahkan kontrol, bukan pemotongan paksa callback oleh Event Loop.

Node.js mendukung concurrency meskipun JavaScript secara default single-threaded. Lifecycle beberapa task dapat berlangsung bersamaan, tetapi instruksi JavaScript pada satu thread dieksekusi satu per satu.

## 3. Event Loop dan Non-blocking I/O

Event Loop memungkinkan main thread menangani banyak asynchronous task tanpa menunggu setiap operasi selesai.

Misalnya, server menerima tiga request:

1. Request A memulai query database.
2. Request B memulai pembacaan file ketika A masih menunggu.
3. Request C memulai HTTP request ke external API.
4. Ketika hasil masing-masing operasi siap, JavaScript menangani hasilnya secara bergantian.

```text
Request A: [JS] ----- I/O waiting ----- [JS]
Request B:      [JS] -- I/O waiting -- [JS]
Request C:           [JS] ------- I/O waiting ------- [JS]
```

Event Loop tidak membuat satu thread baru untuk setiap request. Operasi I/O dapat berlangsung di OS, libuv thread pool, atau sistem eksternal seperti database.

### Run-to-completion

Event Loop tidak melakukan preemption terhadap callback JavaScript yang sedang berjalan. Callback harus selesai atau eksekusi harus menyerahkan kontrol sebelum pekerjaan JavaScript lain dapat dijalankan. OS scheduler tetap dapat melakukan preemption terhadap thread itu sendiri.

## 4. Callback

Callback adalah function yang diberikan kepada function lain untuk dipanggil pada waktu atau kondisi tertentu.

```javascript
function callback() {
  console.log('Hello');
}

setTimeout(callback, 2000);
```

Contoh asynchronous callback:

```javascript
console.log('Start');
setTimeout(() => console.log('A'), 2000);
setTimeout(() => console.log('B'), 1000);
console.log('End');
```

Output yang diharapkan:

```text
Start
End
B
A
```

Timer tidak menjamin callback berjalan tepat pada waktu yang ditentukan; callback menunggu main thread tersedia.

Tidak semua callback asynchronous. Callback pada `Array.forEach()` dan `Array.map()` dijalankan secara synchronous.

### Contoh file I/O

```javascript
const fs = require('node:fs');

fs.readFile('data.txt', 'utf8', (err, data) => {
  if (err) return console.error(err);
  console.log(data);
});

console.log('Reading file...');
```

Operasi pembacaan file asynchronous menggunakan libuv thread pool. Main thread dapat melanjutkan pekerjaan, lalu menjalankan callback ketika hasil tersedia.

## 5. Async/await dan concurrency

```javascript
const { setTimeout } = require('node:timers/promises');

async function task(name) {
  console.log(`${name} started`);
  await setTimeout(2000);
  console.log(`${name} finished`);
}

async function main() {
  await Promise.all([task('A'), task('B'), task('C')]);
}

main();
```

Ketiga task diperkirakan selesai dalam sekitar dua detik, bukan enam detik, karena waktu tunggunya saling tumpang tindih. Timer digunakan untuk menyimulasikan waktu tunggu, bukan operasi I/O aktual.

`async`, `await`, dan `Promise.all()` tidak otomatis membuat thread baru. `Promise.all()` menggabungkan hasil promise; concurrency muncul dari operasi yang telah dimulai tanpa menunggu satu sama lain.

## 6. CPU-bound dan I/O-bound workload

- **I/O-bound:** sebagian besar waktu digunakan untuk menunggu database, network, file, atau layanan eksternal.
- **CPU-bound:** sebagian besar waktu digunakan untuk komputasi CPU.

Node.js sangat cocok untuk I/O-bound workload. Komputasi synchronous yang berat dapat memblokir Event Loop.

```javascript
setTimeout(() => console.log('Timer finished'), 100);

const end = Date.now() + 5000;
while (Date.now() < end) {
  // Simulasi CPU-bound workload
}

console.log('Calculation finished');
```

Output yang diharapkan:

```text
Calculation finished
Timer finished
```

Callback timer tertunda sekitar lima detik karena main thread sibuk. Menambahkan `async` pada function komputasi tidak otomatis menyelesaikan masalah ini.

## 7. Parallelism dan multi-core

| Mekanisme | Resource | Fungsi |
|---|---|---|
| Event Loop | Main thread | Concurrent JavaScript tasks |
| libuv Thread Pool | Native threads | Parallel native operations tertentu |
| `worker_threads` | Multiple threads dalam satu process | Parallel JavaScript execution |
| `cluster` | Multiple processes | Distribusi server workload |
| `child_process` | Multiple processes | Eksekusi process terpisah |

### Worker Threads

Setiap JavaScript worker memiliki V8 isolate dan Event Loop sendiri. Worker dapat mengeksekusi JavaScript secara parallel jika tersedia CPU execution resource.

```javascript
// worker-demo.js
const { Worker, isMainThread, parentPort, threadId } =
  require('node:worker_threads');

if (isMainThread) {
  for (let i = 0; i < 2; i++) {
    const worker = new Worker(__filename);
    worker.on('message', console.log);
    worker.on('error', console.error);
  }
} else {
  const end = Date.now() + 2000;
  while (Date.now() < end) {}
  parentPort.postMessage({ pid: process.pid, threadId });
}
```

Jalankan `node worker-demo.js`. Kedua worker memiliki PID yang sama, tetapi Node.js `threadId` berbeda. `threadId` ini bukan OS TID. Pada mesin dengan CPU resource yang cukup, kedua worker dapat berjalan paralel; output pesan saja tidak membuktikan parallelism aktual.

Worker threads memerlukan pengelolaan task, komunikasi, memory tambahan, dan synchronization jika menggunakan shared memory. Untuk workload berulang, worker pool dapat mengurangi overhead pembuatan worker.

## 8. Single thread dan penggunaan CPU core

Tanpa worker threads atau multiple processes, main JavaScript thread hanya dapat dieksekusi pada satu logical CPU pada satu waktu. Node.js tidak otomatis membagi satu synchronous JavaScript function ke beberapa core.

Namun, thread internal libuv dan V8 dapat menggunakan logical CPU lainnya. Karena itu, tidak tepat mengatakan seluruh process Node.js hanya dapat menggunakan satu core.

### CPU migration

OS scheduler dapat memindahkan main thread dari satu logical CPU ke logical CPU lain.

```text
             0–10 ms    10–20 ms    20–30 ms
Core 0       [ Main ]   [      ]    [      ]
Core 1       [      ]   [      ]    [ Main ]
Core 2       [      ]   [ Main ]    [      ]
Core 3       [      ]   [      ]    [      ]
```

Ilustrasi tersebut menunjukkan perpindahan thread, bukan parallel execution.

Saat thread dipindahkan, execution context disimpan dan dipulihkan oleh OS. Thread melanjutkan eksekusinya pada CPU baru. CPU sebelumnya dapat menjalankan thread lain atau menjadi idle.

| Komponen | Dampak migration |
|---|---|
| PID | Tetap |
| OS TID | Tetap |
| Memory address space | Tetap |
| Call stack | Tidak berubah karena migration itu sendiri |
| CPU yang menjalankan thread | Berubah |

CPU migration transparan bagi Event Loop. Perpindahan dapat menimbulkan overhead karena cache pada CPU baru mungkin belum memiliki data yang dibutuhkan.

## 9. Keunggulan dan keterbatasan

| Keunggulan | Keterbatasan |
|---|---|
| Efisien menangani banyak asynchronous I/O task | CPU-bound synchronous task dapat memblokir Event Loop |
| Tidak membutuhkan satu JavaScript thread per request | Parallel JavaScript membutuhkan worker atau process tambahan |
| Shared state pada main thread relatif sederhana | Logical race condition antar-asynchronous task tetap mungkin |
| Ekosistem JavaScript/TypeScript luas | Worker memiliki overhead memory dan komunikasi |

Contoh penggunaan yang cocok: REST API, WebSocket, API Gateway, Backend for Frontend, dan I/O orchestration. Workload komputasi berat dapat menggunakan worker threads, native libraries, atau external services.

Karakteristik ini bukan hasil benchmark; performa aktual bergantung pada workload, implementasi, dan resource.

## 10. Mental model

- **Single-threaded:** default JavaScript execution, bukan seluruh runtime.
- **Concurrent:** beberapa task dapat berlangsung tanpa harus selesai secara berurutan.
- **Parallel:** beberapa execution thread dapat bekerja secara bersamaan.
- **Event Loop:** mengatur eksekusi pekerjaan JavaScript yang siap, bukan OS thread scheduling.
- **OS scheduler:** menentukan kapan dan pada CPU mana thread berjalan.
- **CPU migration:** satu thread berpindah CPU, bukan menggunakan beberapa CPU sekaligus.

Node.js mengoptimalkan bagaimana satu JavaScript thread menangani banyak pekerjaan, serta menyediakan mekanisme tambahan untuk parallel JavaScript execution.

## Referensi resmi

- [Node.js — Event Loop](https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick)
- [Node.js — Don't Block the Event Loop](https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop)
- [Node.js — Worker Threads](https://nodejs.org/api/worker_threads.html)
- [Node.js — Cluster](https://nodejs.org/api/cluster.html)
- [Node.js — File System](https://nodejs.org/api/fs.html)
- [libuv — Thread Pool](https://docs.libuv.org/en/v1.x/threadpool.html)

Catatan: output dan timing contoh merupakan hasil yang diharapkan secara konseptual, bukan hasil eksperimen yang telah dijalankan.

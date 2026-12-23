# Roadmap AI Engineering — Dari Fondasi Model ke Production AI Systems

> **Fokus:** Memahami konsep dan mental model terlebih dahulu, kemudian mengamati perilaku model dan mencoba lab sederhana.
>
> **Tujuan:** Memahami bagaimana data digunakan untuk melatih model, bagaimana model menghasilkan prediction atau response, serta bagaimana model diintegrasikan dengan aplikasi, knowledge base, tools, dan production infrastructure.
>
> **Prasyarat:** Dasar programming (JavaScript/Node.js), HTTP/HTTPS, JSON, API, database, dan command line. Dasar matematika dipelajari secara bertahap ketika dibutuhkan. Roadmap `engineering.md` menjadi pendamping untuk networking, runtime, reliability, dan deployment.
>
> **Cakupan:** Applied AI Engineering, terutama aplikasi berbasis Large Language Model (LLM). Fondasi Machine Learning dan Deep Learning tetap dipelajari agar tidak hanya memahami cara menggunakan API. Roadmap ini bukan kurikulum lengkap untuk AI research atau melatih foundation model dari nol.

---

## Prinsip pembelajaran — Progressive Disclosure

Mulai dari What, Why, How secara konseptual, hubungan antarkomponen, dan satu contoh sederhana. Prioritaskan pemahaman daripada kelengkapan. Detail matematika, model architecture, training internals, security, performance, dan production diperdalam bila relevan atau diminta.

Lab bersifat opsional; mulai dari observasi paling sederhana. Gunakan JavaScript/Node.js dan built-in modules seperti `fetch`, `node:fs`, `node:http`, dan `node:assert` jika sesuai. Python, NumPy, atau PyTorch dapat dipelajari ketika eksperimen training dan tensor membutuhkan ekosistem tersebut. Tidak perlu langsung menggunakan AI framework, vector database, GPU, atau agent framework.

Jangan menandai lab selesai tanpa konfirmasi. Roadmap adalah peta cakupan, bukan daftar yang harus dijelaskan sekaligus.

## 1. Gambaran Besar

Pada aplikasi web konvensional, developer menentukan business logic melalui program. Pada aplikasi AI, sebagian fungsi dilakukan oleh model yang perilakunya dipelajari dari data. Model tetap merupakan salah satu dependency dalam sistem software, bukan pengganti seluruh aplikasi.

Ada dua alur utama yang perlu dibedakan.

**Training — bagaimana model memperoleh parameter:**

```text
Training Data -> Data Preparation -> Training Process
                                           |
                                    Loss + Optimizer
                                           |
                                           v
                                      Model Weights
                                           |
                                     Evaluation
                                           |
                                     Model Artifact
```

**Inference — bagaimana aplikasi menggunakan model yang sudah dilatih:**

```text
User / Client
      |
      v
Application Backend / AI Orchestrator
      |
      |-- Instructions + Conversation Context
      |-- Retrieval (optional) ------> Knowledge Base / Search
      |-- Tool Execution (optional) -> API / Database / Service
      |
      v
Model Runtime / Model API
      |
      v
Model Output
      |
      v
Validation / Application Logic
      |
      v
Response to User
```

*Diagram tersebut merupakan contoh arsitektur aplikasi LLM. Retrieval, tools, dan model calls dapat terjadi beberapa kali atau tidak digunakan sama sekali. Training umumnya dilakukan terpisah dari request pengguna. Mengirim prompt atau menyimpan percakapan tidak otomatis memperbarui model weights.*

## 2. Roadmap Pembelajaran — AI dan Model Foundations

### Tahap 1 — Artificial Intelligence, Machine Learning, dan Generative AI

**Pertanyaan utama:** Apa itu AI, dan apa yang membedakan model yang belajar dari data dengan program berbasis aturan?

**Konsep yang perlu dipahami:**

- Hubungan Artificial Intelligence (AI), Machine Learning (ML), Deep Learning (DL), dan Generative AI; kategori ini tidak semuanya saling eksklusif.
- Rule-based system versus learned model: explicit rules dan learned parameters.
- Model, algorithm, data, features, labels, parameters, prediction, dan inference.
- Supervised learning, unsupervised learning, self-supervised learning, dan reinforcement learning secara konseptual.
- Classification, regression, clustering, dan generation sebagai jenis task.
- Perbedaan AI Engineering, ML Engineering, Data Engineering, dan AI Research sebagai fokus pekerjaan yang dapat saling tumpang tindih.

**Mental model:**

```text
Traditional Programming: Input + Rules   -> Output
Machine Learning:        Data + Learning -> Model
Inference:               Input + Model   -> Output
```

**Indikator pemahaman:** Kamu dapat menjelaskan kapan sebuah masalah cukup diselesaikan dengan business rules dan kapan learned model mungkin membantu.

**Eksperimen:** Bandingkan klasifikasi teks menggunakan aturan keyword dengan sebuah classifier sederhana yang belajar dari contoh berlabel. Amati bagaimana keduanya menangani input baru.

### Tahap 2 — Data Representation dan Mathematical Foundations

**Pertanyaan utama:** Bagaimana teks, gambar, dan informasi lain dapat diproses oleh model sebagai angka?

**Konsep yang perlu dipahami:**

- Dataset, sample, feature, label, data quality, missing values, dan bias pada data.
- Scalar, vector, matrix, tensor, shape, dan dimension.
- Dot product, matrix multiplication, distance, similarity, dan normalization.
- Mean, variance, probability, probability distribution, dan uncertainty.
- Function, derivative, gradient, dan optimization sebagai fondasi training.
- Encoding data menjadi representasi numerik; perbedaan token ID dan learned representation.

**Mental model:**

```text
Raw Data -> Numeric Representation -> Model Computation
                    |
              Vector / Tensor
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa model membutuhkan representasi numerik dan mengapa dua vector dapat dibandingkan berdasarkan similarity.

**Eksperimen:** Gunakan array JavaScript untuk menghitung dot product, Euclidean distance, dan cosine similarity dari beberapa vector kecil. Uji pengaruh arah dan magnitude vector.

### Tahap 3 — Model Training, Generalization, dan Evaluation

**Pertanyaan utama:** Bagaimana model belajar dari data dan bagaimana mengetahui apakah model dapat bekerja pada data yang belum pernah dilihat?

**Konsep yang perlu dipahami:**

- Training, validation, dan test dataset; data leakage dan distribusi data.
- Parameter versus hyperparameter; prediction, target, loss function, dan optimizer.
- Gradient descent, learning rate, batch, epoch, dan training loop.
- Generalization, underfitting, overfitting, regularization, dan distribution shift.
- Baseline dan pemilihan metric sesuai task: accuracy, precision, recall, F1, atau MAE/MSE.
- Perbedaan training loss dan kualitas model pada penggunaan nyata.

**Mental model:**

```text
Training Data -> Model -> Prediction
                  ^           |
                  |           v
            Update Weights <- Loss (Prediction vs Target)

Held-out Data -> Trained Model -> Evaluation Metrics
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa model dengan training loss rendah belum tentu memiliki generalization yang baik.

**Eksperimen:** Implementasikan linear regression satu variabel dengan gradient descent menggunakan JavaScript. Amati perubahan weight dan loss, lalu evaluasi pada data yang tidak digunakan saat training.

### Tahap 4 — Neural Network dan Deep Learning

**Pertanyaan utama:** Bagaimana neural network mempelajari representasi dan hubungan yang lebih kompleks dari data?

**Konsep yang perlu dipahami:**

- Neuron, weight, bias, activation function, layer, dan hidden representation.
- Forward pass, loss, backpropagation, dan optimizer.
- Mengapa nonlinear activation memungkinkan model mempelajari fungsi yang lebih kompleks.
- Model architecture, parameter count, dan hubungan kapasitas model dengan kebutuhan data dan compute.
- Gambaran CNN, RNN, dan Transformer serta jenis hubungan data yang dapat dimodelkan.
- Peran CPU, GPU, dan parallel tensor computation secara konseptual.

**Mental model:**

```text
Input -> Layer 1 -> Layer 2 -> Output -> Loss
           ^          ^                   |
           +----------+--- Backpropagation+
```

**Indikator pemahaman:** Kamu dapat menjelaskan perbedaan forward pass yang menghasilkan output dengan backpropagation yang menghitung gradient untuk training.

**Eksperimen:** Buat forward pass neural network kecil menggunakan array JavaScript. Ubah weight, bias, dan activation function untuk mengamati perubahan output. Training network dapat menjadi lab lanjutan dengan PyTorch.

### Tahap 5 — Transformer dan Large Language Model (LLM)

**Pertanyaan utama:** Bagaimana language model memproses konteks dan menghasilkan teks?

**Konsep yang perlu dipahami:**

- Language modeling dan next-token prediction pada autoregressive LLM.
- Tokenization, vocabulary, token ID, token embedding, dan positional information.
- Self-attention, query/key/value, attention mask, dan Transformer block secara konseptual.
- Context window dan hubungan token dengan panjang input/output; token bukan selalu satu kata.
- Pretraining, instruction tuning, preference alignment, dan fine-tuning; pengenalan parameter-efficient fine-tuning (misalnya LoRA).
- Encoder, decoder, dan encoder-decoder sebagai pola architecture; dasar multimodal model.
- Hallucination, knowledge cutoff, dan mengapa model bukan database fakta yang selalu akurat.

**Mental model:**

```text
Text -> Tokenizer -> Token IDs -> Transformer
                                      |
                                      v
                             Next-token Logits
                                      |
                               Token Selection
                                      |
                                      v
                             Append Token -> Repeat
```

**Indikator pemahaman:** Kamu dapat menjelaskan bagaimana autoregressive LLM menghasilkan response token demi token dan mengapa response yang meyakinkan belum tentu benar.

**Eksperimen:** Gunakan tokenizer yang sesuai dengan model untuk membandingkan tokenisasi teks Indonesia, Inggris, angka, dan source code. Jika runtime menyediakan logits, amati beberapa kandidat next token.

### Tahap 6 — Model Inference, Runtime, dan Model Serving

**Pertanyaan utama:** Apa yang terjadi ketika model yang sudah dilatih dimuat dan digunakan untuk menghasilkan response?

**Konsep yang perlu dipahami:**

- Perbedaan training, fine-tuning, dan inference; inference biasanya tidak mengubah weights.
- Model architecture, checkpoint, weights, tokenizer, dan inference runtime.
- Prefill dan autoregressive decoding; KV cache pada Transformer yang mendukungnya.
- Logits, probability distribution, greedy decoding, temperature, top-k, dan top-p sampling.
- CPU/GPU, RAM/VRAM, model precision, quantization, batching, dan model loading.
- Time to First Token (TTFT), tokens per second, latency, throughput, dan concurrency.
- Local inference versus hosted model API; contoh runtime lokal seperti llama.cpp atau Ollama.

**Mental model:**

```text
Model Weights + Runtime
           |
Input -> Prefill -> Decode Loop -> Output Tokens
             |           ^
             +-> KV Cache+
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa model yang sama dapat memiliki latency, penggunaan memory, atau kualitas output yang berbeda ketika runtime dan konfigurasi inference berubah.

**Eksperimen:** Jika hardware memungkinkan, jalankan model kecil secara lokal. Bandingkan waktu response dan penggunaan memory untuk prompt pendek/panjang serta beberapa konfigurasi sampling. Gunakan model API jika local inference tidak praktis.

---

## 3. Roadmap Lanjutan — Dari Model ke Production AI Applications

### Tahap 7 — Model API, HTTP, dan Streaming Response

**Pertanyaan utama:** Bagaimana aplikasi berkomunikasi dengan model yang berjalan sebagai service?

**Konsep yang perlu dipahami:**

- Model API sebagai interface menuju inference service; request/response, JSON payload, model identifier, dan authentication.
- Hosted model API versus self-hosted inference endpoint; SDK versus raw HTTP request.
- Non-streaming response versus streaming response; SSE atau format streaming lain sesuai API.
- Perbedaan model token, application event, HTTP message, dan network chunk; batas-batasnya tidak selalu sama.
- API errors, timeout, cancellation, rate limits, token usage, dan billing.
- Input/output multimodal jika model dan API mendukungnya; text, image, dan audio.

**Mental model:**

```text
Browser -> Node.js Backend -> Model API -> Model Runtime
   ^              |                |
   |              +<- Stream ------+
   +<- Response --+
```

**Indikator pemahaman:** Kamu dapat menjelaskan perbedaan HTTP request yang memanggil model dengan proses inference yang berlangsung di balik endpoint tersebut.

**Eksperimen:** Panggil endpoint model yang tersedia menggunakan `curl` dan Node.js `fetch`. Bandingkan response biasa dengan streaming; amati status code, headers, event boundaries, dan waktu kedatangan data. Simpan credential di backend, bukan browser.

### Tahap 8 — Prompt Engineering dan Structured Output

**Pertanyaan utama:** Bagaimana aplikasi memberikan instruksi yang jelas kepada model dan menerima output yang dapat digunakan program?

**Konsep yang perlu dipahami:**

- System/developer instructions, user input, assistant message, dan role sesuai interface model.
- Task description, constraints, context, examples, delimiters, zero-shot, dan few-shot prompting.
- Perbedaan prompt, model configuration, dan application-level business rules.
- Natural language output, JSON output, schema-constrained generation jika didukung, dan validation.
- Prompt versioning, output parsing, error handling, dan fallback.
- Mengapa prompt bukan security boundary dan tidak menjamin model selalu mengikuti instruksi.

**Mental model:**

```text
Instructions + User Input + Examples
                  |
                  v
                 LLM
                  |
                  v
          Structured Output
                  |
           Parse + Validate
                  |
           Application Logic
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa output JSON yang valid secara syntax belum tentu valid secara schema, business rules, atau fakta.

**Eksperimen:** Buat task ekstraksi data sederhana. Bandingkan prompt bebas dengan prompt yang memiliki format output jelas. Gunakan `JSON.parse` dan `node:assert` untuk memeriksa hasil; gunakan schema validation ketika struktur menjadi kompleks.

### Tahap 9 — Context Engineering, Conversation State, dan Memory

**Pertanyaan utama:** Bagaimana aplikasi AI mempertahankan konteks percakapan jika model tidak otomatis mengingat seluruh interaksi sebelumnya?

**Konsep yang perlu dipahami:**

- Context window, input/output token budget, dan context assembly.
- Conversation history, session ID, message storage, dan stateless versus stateful API interface.
- Short-term conversation context, persistent memory, dan retrieval of relevant information.
- Context truncation, summarization, relevance selection, dan risiko hilangnya informasi.
- Perbedaan application memory, model weights, dan KV cache.
- User identity, session isolation, data retention, dan consent untuk persistent memory.

**Mental model:**

```text
User Message + Session ID
            |
            v
     Application Backend <--> Conversation Store
            |
     Assemble Context
            |
            v
          Model
            |
     Store New Response
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa menyimpan conversation history berbeda dari melatih ulang model dan mengapa seluruh history tidak selalu perlu dikirim kembali.

**Eksperimen:** Buat chatbot Node.js sederhana yang menyimpan history per session. Bandingkan response dengan dan tanpa history, lalu amati dampak pembatasan context. Gunakan memory lokal terlebih dahulu sebelum database.

### Tahap 10 — Embeddings, Semantic Search, dan Vector Retrieval

**Pertanyaan utama:** Bagaimana aplikasi mencari informasi berdasarkan kemiripan makna, bukan hanya kecocokan keyword?

**Konsep yang perlu dipahami:**

- Embedding model: mengubah input menjadi vector dalam representation space.
- Perbedaan token embedding internal dan embedding yang dihasilkan untuk retrieval.
- Cosine similarity, dot product, Euclidean distance, dan top-k retrieval.
- Exact nearest-neighbor search, Approximate Nearest Neighbor (ANN), dan vector index.
- Keyword search, semantic search, hybrid search, metadata filtering, dan reranking.
- Vector database versus database biasa dengan vector support; model/version compatibility saat indexing dan querying.

**Mental model:**

```text
Documents -> Embedding Model -> Document Vectors -> Index
                                                    |
Query -----> Embedding Model -> Query Vector ------> Search
                                                    |
                                              Relevant Results
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa vector similarity dapat menemukan dokumen dengan makna serupa meskipun kata yang digunakan berbeda, dan mengapa similarity bukan bukti bahwa dokumen tersebut benar.

**Eksperimen:** Simpan sejumlah embedding dokumen dalam array atau JSON. Hitung cosine similarity secara manual di Node.js, urutkan hasil, dan bandingkan dengan keyword search. Pelajari vector index setelah kebutuhan scale muncul.

### Tahap 11 — Retrieval-Augmented Generation (RAG)

**Pertanyaan utama:** Bagaimana model menjawab berdasarkan informasi eksternal yang tidak tersedia atau tidak mutakhir dalam model weights?

**Konsep yang perlu dipahami:**

- Perbedaan retrieval dan generation; grounding pada evidence.
- Ingestion pipeline: document parsing, cleaning, chunking, metadata, embedding, dan indexing.
- Query pipeline: query processing, retrieval, filtering, reranking, context assembly, dan generation.
- Chunk size, overlap, top-k, context budget, source attribution, dan document freshness.
- Access control pada retrieval, index update, deletion, dan versioning.
- Retrieval failure versus generation failure; RAG versus fine-tuning versus memasukkan dokumen langsung ke context.

**Mental model:**

```text
Indexing: Documents -> Chunks -> Embeddings -> Search Index
                                                   |
Query -> Retrieve Relevant Chunks <----------------+
                  |
       Question + Retrieved Context
                  |
                  v
                 LLM -> Answer + Source References
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa RAG tidak mengubah model weights, bagaimana retrieval yang salah memengaruhi jawaban, dan mengapa citation perlu diverifikasi terhadap sumber.

**Eksperimen:** Gunakan beberapa dokumen Markdown lokal sebagai knowledge base. Bangun ingestion dan retrieval sederhana, lalu bandingkan jawaban model tanpa dan dengan retrieved context. Uji juga pertanyaan yang jawabannya tidak tersedia dalam dokumen.

### Tahap 12 — Tool Calling, Function Calling, dan External Integration

**Pertanyaan utama:** Bagaimana model dapat meminta aplikasi membaca data atau melakukan tindakan di luar kemampuan text generation?

**Konsep yang perlu dipahami:**

- Tool definition, name, description, input schema, dan tool result.
- Perbedaan model yang mengusulkan tool call dengan application runtime yang mengeksekusinya.
- Tool selection, argument parsing, validation, authorization, timeout, dan error handling.
- Read-only tools versus tools dengan side effects; confirmation, least privilege, dan idempotency.
- Integrasi REST API, database, dan internal services; jangan memberikan akses database bebas tanpa batasan.
- Model Context Protocol (MCP) sebagai protocol untuk menghubungkan AI applications dengan tools, resources, dan prompts; bukan model atau agent itu sendiri.

**Mental model:**

```text
User -> Application -> LLM
           ^           |
           |      Proposed Tool Call
           |           |
           |           v
           |    Validate + Authorize
           |           |
           |       Execute Tool -> External Service
           |           |
           +---- Tool Result -> LLM -> Final Response
```

**Indikator pemahaman:** Kamu dapat menjelaskan mengapa model yang menghasilkan tool call belum berarti tindakan telah berhasil dilakukan, serta di mana permission harus diperiksa.

**Eksperimen:** Buat tool read-only seperti `getOrderStatus` dengan data dummy. Terima tool call dari model, validasi argument, jalankan fungsi JavaScript, dan kirim hasil kembali ke model. Uji input tidak valid dan tool failure.

### Tahap 13 — AI Workflow, Agents, dan Orchestration

**Pertanyaan utama:** Bagaimana model, tools, dan state dapat digabungkan untuk menyelesaikan task yang membutuhkan beberapa langkah?

**Konsep yang perlu dipahami:**

- Single model call, deterministic workflow, dan agentic workflow; tingkat otonomi sebagai spektrum.
- Routing, chaining, branching, parallel execution, dan state machine.
- Agent loop: observe, select next action, execute, observe result, dan stop.
- Task state, planning, context management, dan checkpointing.
- Termination condition, step/token/time budget, retry, dan human-in-the-loop.
- Single-agent versus multi-agent architecture; kapan workflow biasa lebih sederhana dan mudah diuji.

**Mental model:**

```text
Task -> Orchestrator / Agent Loop
                |
                v
          Model Decision
                |
          Validate Action
                |
          Execute / Retrieve
                |
           Observe Result
                |
          Update Task State
                |
          Done? -- No --> Next Step
                |
               Yes
                v
          Final Response
```

**Indikator pemahaman:** Kamu dapat menjelaskan perbedaan workflow yang langkahnya ditentukan developer dengan agent yang dapat memilih langkah berikutnya, serta mengapa agent membutuhkan batas eksekusi.

**Eksperimen:** Implementasikan workflow dua langkah dengan fungsi JavaScript biasa. Setelah itu buat loop tool calling terbatas dengan maximum steps dan timeout. Bandingkan predictability, jumlah model calls, latency, dan failure modes.

### Tahap 14 — AI Evaluation, Safety, dan Security

**Pertanyaan utama:** Bagaimana memastikan aplikasi AI menghasilkan output yang berguna, aman, dan dapat diuji meskipun model tidak selalu deterministik?

**Konsep yang perlu dipahami:**

- Perbedaan unit test, integration test, model evaluation, dan end-to-end AI application evaluation.
- Evaluation dataset, ground truth, rubric, baseline, regression test, dan human review.
- Task success, factual accuracy, groundedness, retrieval recall/precision, tool-call correctness, latency, dan cost.
- Exact-match checks, schema checks, semantic evaluation, dan LLM-as-a-judge beserta keterbatasan dan kebutuhan kalibrasinya.
- Direct/indirect prompt injection, untrusted retrieved content, data leakage, dan unsafe tool execution.
- Trust boundaries, authentication, authorization, tenant isolation, secret management, output validation, dan sandboxing bila dibutuhkan.
- Guardrails, moderation, human approval, audit logs, dan safe fallback; prompt saja bukan mekanisme keamanan yang cukup.

**Mental model:**

```text
Eval Dataset -> AI Application -> Output / Tool Trace
      |                                  |
      +---------- Expected Behavior -----+
                                         |
                                Score + Review + Regression

Untrusted Input -> Trust Boundary -> Model / Tools
                          |                 |
                   Access Control     Validate Actions
```

**Indikator pemahaman:** Kamu dapat membedakan retrieval failure, model failure, dan application failure, serta menjelaskan mengapa model tidak boleh menjadi satu-satunya penentu authorization.

**Eksperimen:** Buat dataset kecil berisi pertanyaan normal, pertanyaan tanpa evidence, invalid tool arguments, dan instruksi berbahaya dalam dokumen dummy. Jalankan evaluasi berulang, catat hasil nyata, dan periksa apakah application-level controls mencegah akses atau tindakan yang tidak diizinkan.

### Tahap 15 — AI Infrastructure, LLMOps, dan Production Reliability

**Pertanyaan utama:** Bagaimana aplikasi AI dijalankan, dipantau, diperbarui, dan dijaga biaya serta reliability-nya di production?

**Konsep yang perlu dipahami:**

- Hosted inference, self-hosted model serving, model gateway, dan model routing berdasarkan kebutuhan task.
- Resource management: CPU/GPU, RAM/VRAM, batching, quantization, concurrency, queue, dan autoscaling.
- Timeout, deadline, cancellation, bounded retry, backoff, rate limiting, circuit breaker, dan fallback.
- Logs, metrics, traces, request ID, model/prompt version, retrieval trace, dan tool trace; hindari logging data sensitif tanpa kebutuhan.
- TTFT, end-to-end latency, throughput, error rate, token usage, cost per task, dan quality metrics.
- Model registry/artifact, prompt dan dataset versioning, CI/CD, evaluation gate, canary deployment, dan rollback.
- Caching dengan memperhatikan context, model version, tenant, dan freshness; asynchronous processing untuk task yang lama.
- Data/model drift, monitoring kualitas, retention, backup, dan recovery untuk application state dan knowledge base.

**Mental model:**

```text
Client -> API Gateway -> AI Backend -> Model Gateway -> Model Server(s)
                            |                                |
                       Queue / Worker                   CPU / GPU
                            |
                     Database / Retrieval / Tools

          Observability + Evaluation + Deployment Pipeline
```

**Indikator pemahaman:** Kamu dapat menelusuri latency dari application backend hingga model runtime, menjelaskan sumber biaya, serta menentukan mekanisme yang tepat ketika model provider atau tool mengalami kegagalan.

**Eksperimen:** Gunakan Node.js mock model server untuk menyimulasikan streaming, delay, HTTP 429, dan HTTP 5xx. Tambahkan timeout, concurrency limit, logging, dan retry terbatas. Bandingkan perilaku sebelum dan sesudah mekanisme reliability diterapkan. Gunakan inference service nyata sebagai lab lanjutan.

### Tahap 16 — Integrated AI System Design

**Pertanyaan utama:** Bagaimana merancang sistem AI end-to-end yang sesuai kebutuhan bisnis, dapat dievaluasi, aman, dan dapat dioperasikan?

**Konsep yang perlu dipahami:**

- Problem definition, baseline non-AI, success criteria, dan batas kemampuan model.
- Pemilihan model dan architecture: single call, RAG, fine-tuning, tool calling, workflow, atau agent.
- End-to-end request flow, data flow, context flow, tool execution, dan trust boundaries.
- Trade-off quality, latency, cost, privacy, reliability, dan operational complexity.
- Capacity planning, failure domains, observability, evaluation, deployment, dan recovery.
- Incremental architecture: mulai dari solusi sederhana, tambahkan komponen berdasarkan evidence dan kebutuhan.

**Mental model:**

```text
Client -> Reverse Proxy / API Gateway -> AI Application
                                              |
                 +----------------------------+------------------+
                 |                            |                  |
           Context / State               Model Gateway       Tool Layer
                 |                            |                  |
           Database / Cache              Model Runtime      External API
                 |
           Retrieval Service
                 |
           Search / Vector Index
                 ^
           Ingestion Pipeline <- Documents

      Evaluation + Observability + Security + CI/CD + Recovery
```

**Indikator pemahaman:** Kamu dapat merancang aplikasi AI sederhana, menjelaskan fungsi setiap komponen, memilih trade-off berdasarkan kebutuhan, memprediksi failure modes, dan menguji asumsi dengan data observasi.

**Eksperimen:** Bangun AI Knowledge Assistant secara bertahap: mulai dari satu model call, tambahkan structured output, conversation state, RAG dari dokumen lokal, satu read-only tool, evaluation dataset, lalu production controls. Jangan menambahkan agent atau vector database sebelum ada kebutuhan yang dapat dijelaskan.

---

## 4. Perbedaan Fungsi Setiap Komponen

| Komponen | Pertanyaan yang dijawab |
|---|---|
| **Dataset** | Data apa yang digunakan untuk training atau evaluation? |
| **Training Process** | Bagaimana model parameters dipelajari dari data? |
| **Loss Function** | Bagaimana kesalahan atau objective training diukur? |
| **Optimizer** | Bagaimana parameters diperbarui berdasarkan gradient? |
| **Model Weights** | Nilai parameter apa yang telah dipelajari model? |
| **Tokenizer** | Bagaimana input teks diubah menjadi token ID dan sebaliknya? |
| **Transformer** | Architecture apa yang memproses representasi token dan konteks? |
| **Inference Runtime** | Bagaimana model computation dijalankan untuk menghasilkan output? |
| **Model API** | Bagaimana aplikasi mengirim input dan menerima hasil inference? |
| **Prompt / Context** | Instruksi dan informasi apa yang diberikan pada model untuk task ini? |
| **Conversation Store** | Di mana state dan riwayat percakapan disimpan? |
| **Embedding Model** | Bagaimana input direpresentasikan sebagai vector untuk task seperti retrieval? |
| **Search / Vector Index** | Bagaimana kandidat informasi ditemukan secara efisien? |
| **Reranker** | Bagaimana kandidat hasil retrieval diurutkan ulang berdasarkan relevansi? |
| **RAG Pipeline** | Bagaimana evidence eksternal ditemukan dan diberikan kepada model? |
| **Tool Calling** | Bagaimana model menyatakan permintaan untuk menggunakan fungsi eksternal? |
| **Tool Executor** | Bagaimana fungsi eksternal divalidasi, diotorisasi, dan dijalankan? |
| **MCP** | Bagaimana AI application terhubung dengan tools, resources, dan prompts melalui protocol standar? |
| **Workflow / Orchestrator** | Bagaimana langkah, state, dan dependency eksekusi dikelola? |
| **Agent** | Bagaimana sistem memilih tindakan berikutnya berdasarkan task dan hasil observasi? |
| **Evaluation** | Bagaimana kualitas dan keberhasilan task diukur secara sistematis? |
| **Guardrails** | Bagaimana input, output, dan tindakan dibatasi sesuai kebijakan? |
| **Model Gateway** | Bagaimana akses, routing, dan kebijakan penggunaan model dikelola? |
| **Observability** | Bagaimana perilaku, latency, biaya, dan kegagalan sistem ditelusuri? |
| **LLMOps / MLOps** | Bagaimana model dan aplikasi AI dikelola, dievaluasi, dan diperbarui sepanjang lifecycle? |

**Penting:** Istilah tersebut menggambarkan fungsi, mechanism, architecture, atau protocol yang berbeda. Tidak semuanya harus menjadi service terpisah. Satu backend Node.js dapat mengelola context, retrieval, tool execution, validation, dan orchestration sekaligus. RAG tidak selalu membutuhkan vector database, dan aplikasi LLM tidak selalu membutuhkan agent.

## 5. Urutan Belajar yang Disarankan

```text
[1] AI + Machine Learning + Generative AI
        |
[2] Data Representation + Mathematics
        |
[3] Training + Generalization + Evaluation
        |
[4] Neural Network + Deep Learning
        |
[5] Transformer + LLM
        |
[6] Inference + Runtime + Model Serving
        |
[7] Model API + HTTP + Streaming
        |
[8] Prompt Engineering + Structured Output
        |
[9] Context + Conversation State + Memory
        |
[10] Embeddings + Semantic Search
        |
[11] Retrieval-Augmented Generation
        |
[12] Tool Calling + External Integration + MCP
        |
[13] Workflow + Agents + Orchestration
        |
[14] AI Evaluation + Safety + Security
        |
[15] AI Infrastructure + LLMOps + Reliability
        |
[16] Integrated AI System Design
```

Untuk setiap tahap, gunakan pola belajar berikut:

```text
Konsep -> Fungsi / Tujuan -> Hubungan dengan Komponen Lain
                                    |
                                    v
                         Mental Model End-to-End
                                    |
                                    v
                            Amati Perilakunya
                                    |
                                    v
                            Lab Lokal (Opsional)
```

Urutan ini merupakan jalur konseptual, bukan syarat kaku. Kamu dapat mulai mengamati Model API sambil memperdalam fondasi ML. Evaluation, security, dan reliability diperkenalkan sejak lab pertama yang relevan, meskipun memiliki tahap khusus di bagian akhir.

## 6. Target Pemahaman Setelah Roadmap Selesai

Setelah menyelesaikan materi ini, kamu diharapkan mampu menjelaskan alur berikut tanpa harus menghafal framework atau SDK tertentu:

> Model memperoleh parameters melalui training. Saat inference, input diproses menjadi representasi numerik dan model menghasilkan output sesuai architecture serta konfigurasi inference. Pada aplikasi LLM, backend menyusun context, mengirim request ke model runtime, dan dapat menambahkan evidence dari retrieval. Jika model mengusulkan tool call, aplikasi memvalidasi dan mengotorisasi tindakan sebelum menjalankannya. Hasil model kemudian diperiksa dan dikembalikan kepada pengguna. Seluruh sistem dievaluasi dan dipantau berdasarkan kualitas, latency, biaya, keamanan, dan reliability.

Pada akhir Tahap 16, kamu juga diharapkan mampu:

- Membedakan training, fine-tuning, inference, prompting, memory, dan retrieval.
- Menjelaskan tokenization, embeddings, attention, dan generation secara konseptual.
- Mengintegrasikan model ke backend Node.js menggunakan HTTP API dan streaming.
- Membangun RAG, tool calling, dan workflow sederhana tanpa bergantung pada framework sejak awal.
- Menentukan kapan AI dibutuhkan dan kapan deterministic software lebih sesuai.
- Menguji kualitas output, menelusuri failure, dan merancang security boundaries.
- Menjelaskan trade-off model selection, deployment, cost, latency, dan operational complexity.

**Titik awal:** Tahap 1 — Artificial Intelligence, Machine Learning, dan Generative AI. Status pemahaman dan lab pada setiap tahap belum dikonfirmasi.

Gunakan roadmap ini bersama `engineering.md`. Kembali ke fondasi bila muncul gap pemahaman dan lanjutkan ketika sudah dapat menjelaskan mental model serta memprediksi perilaku komponen yang sedang dipelajari.

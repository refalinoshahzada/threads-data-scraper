# Rencana TK3: dari anotasi sampai RQ3

Dokumen ini menetapkan **alur kerja, keputusan final, dan rincian tahap yang belum dikerjakan**. Ia bukan hasil dan bukan draf laporan. Tahap yang sudah selesai: [preprocessing_protocol.md](preprocessing_protocol.md), [tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md), [tk3_annotation_status.md](tk3_annotation_status.md). Bahan penulisan laporan: [tk3_report_notes.md](tk3_report_notes.md).

## 1. Alur

```text
 korpus pp3 (3.413 unit)                                                          ✔ selesai
     │
 [01 audit] [02 deskriptif]                                                       ✔ selesai
     │
 [03 anotasi]  853 unit berlabel (25%): train 597 / validation 127 / test 129     ✔ selesai
     │
 [04 sentimen] latih model pada train → pilih lewat validation → evaluasi test sekali
     │          → model memberi label pada 2.560 unit sisanya (75%)
     │          → 3.413 unit punya label sentimen (853 anotasi + 2.560 prediksi)
 [05 topik]    topik pada SELURUH 3.413 unit
     │
 [06 sintesis] gabung per unit_id → RQ1, RQ2, RQ3 (+ sensitivitas)
     │
 [laporan]
```

## 2. Keputusan final

| # | Keputusan | Konsekuensi yang wajib ditulis di laporan |
|---|---|---|
| 1 | Threads saja; 3–30 September 2026 WIB; satuan = satu post/reply/self-thread | tidak ada klaim lintas-platform atau populasi |
| 2 | Korpus = `pp3` final, 3.413 unit (teks sendiri menyebut MBG/BGN; tanpa bot, kampanye, repetitif, duplikat); 9.368 baris tetap di interim | hanya ±53% unit final membahas alokasi |
| 3 | Reply yang relevan hanya lewat thread tidak dianalisis | opini bersifat reaksi kurang terwakili |
| 4 | Anotator = tiga persona subagen AI (`literal`, `contextual`, `skeptical`), bukan manusia; pedoman `tk3_v2`; tiga kelas: positif, negatif, netral; unit yang tak dapat dilabeli disisihkan | label AI, bukan ground truth; pernyataan penggunaan AI wajib |
| 5 | Sampel anotasi = 25% korpus (853 unit): pemilihan acak dengan pencarian terarah untuk positif, seluruh 79 positif dipertahankan | proporsi kelas data latih tidak mewakili korpus |
| 6 | Split 70/15/15 per komponen thread/penulis/duplikat, bertingkat per kelas; test dikunci | positif di validation dan test masing-masing 12 |
| 7 | Model sentimen tiga kelas dilatih pada train; unit tak berlabel (75%) diprediksi model; relevansi diserahkan ke model (tanpa kelas "tidak relevan") | "netral" prediksi dapat memuat unit yang tidak membahas alokasi; proporsi positif prediksi dapat bias |
| 8 | Test set hanya dievaluasi sekali per model final; model dipilih lewat validation; ketidakseimbangan ditangani dengan bobot kelas; tanpa oversampling atau data sintetis | interval kepercayaan lebar pada kelas positif |
| 9 | Baseline TF-IDF + regresi logistik selalu dijalankan; IndoBERTweet bila lingkungan memungkinkan; baseline menjadi cadangan yang sah | |
| 10 | Topik dimodelkan pada seluruh 3.413 unit; BERTopic utama, NMF pembanding | nama topik ditetapkan kita/AI; proporsi outlier dilaporkan |
| 11 | RQ3 = gabungan per `unit_id` (label anotasi untuk 853, prediksi untuk 2.560) | tiap tabel menyebut denominator dan membedakan anotasi vs prediksi |

## 3. Tata letak dan penamaan

Mengikuti gaya repo: skrip bernomor versi, konstanta di bagian atas, fungsi sederhana, keluaran bertag, manifest di `metadata/`, agregat di `reports/`, data per unit privat di `data/`, bobot model di `runs/` (diabaikan Git).

```text
analysis/
    tk3_common.py, tk3_charts.py             # pembantu bersama                      ✔
    01_data_audit_v1.py  02_descriptive_v1.py  03_annotation_v1.py                  ✔
    04_sentiment_v1.py                       # baseline | finetune | predict
    05_topics_v1.py                          # run
    06_synthesis_v1.py                       # run
data/analysis/04_sentiment_v1/predictions.csv     data/analysis/05_topics_v1/topics.csv
data/analysis/06_synthesis_v1/unit_table.csv      # satu baris per unit_id
runs/analysis/04_sentiment_v1/                    # bobot model (diabaikan Git)
reports/tk3_04_sentiment_v1_*.csv  tk3_05_topics_v1_*.csv  tk3_06_synthesis_v1_*.csv
reports/figures/tk3_04_*.svg  tk3_05_*.svg  tk3_06_*.svg
metadata/analysis_04_sentiment_v1_*_manifest.json  (dst. per tahap)
requirements-analysis.txt                         # pustaka ML yang dipin
tests/test_sentiment_tk3.py  test_topics_tk3.py  test_synthesis_tk3.py
```

Setiap skrip memverifikasi hash masukan, menulis manifest (skema sama dengan tahap 01–03), dan dapat diperiksa `python scripts/verify_manifest.py`. Perintah: `python analysis/<NN>_<tahap>_v1.py <aksi>`.

## 4. Tahap 04: analisis sentimen

**Masukan:** `text_model` dari `data/processed/threads_2026-09_pp3_final.csv`; partisi dan label dari `data/analysis/03_annotation_v1/split.csv`.

**Lingkungan:** `requirements-analysis.txt` (versi dipin; torch 2.14.1+cu126 memerlukan `--extra-index-url` yang sudah tercantum di berkas itu). Model dipin di `analysis/ml_models.json` (ID, revisi, hash bobot): IndoBERTweet `indolem/indobertweet-base-uncased` dan embedding `paraphrase-multilingual-MiniLM-L12-v2`. Cache model di luar repo (`HF_HOME`, saat ini `D:\# Download\tk3_ml\hf_home`, mode `HF_HUB_OFFLINE=1`). GPU RTX 2050 4 GB: batch 16 dengan `max_length` 128 memakai ±2,2 GiB; `max_length` 128 mencakup 99,4% teks (median 54 token, persentil 95 = 105).

| Aksi | Isi | Keluaran |
|---|---|---|
| `baseline` | TF-IDF (kata 1–2-gram + karakter 3–5-gram) + regresi logistik berbobot kelas; hyperparameter dipilih pada validation (macro-F1) | metrik validation dan test, confusion matrix |
| `finetune` | fine-tune IndoBERTweet: batch kecil + akumulasi gradien dan fp16 (GPU 4 GB), kerugian berbobot kelas, laju belajar dan jumlah epoch (maks. 5, penghentian dini) dipilih pada validation, tiga seed | metrik per seed (rata-rata dan simpangan), bobot di `runs/`, hash di manifest |
| `predict` | model terpilih (macro-F1 validation tertinggi; probabilitas dirata-ratakan antar-seed) memberi label pada 2.560 unit tak berlabel | `predictions.csv`: `unit_id, source (annotated/predicted), label, p_positif, p_negatif, p_netral, max_prob` untuk seluruh 3.413 unit |

**Evaluasi:** confusion matrix, precision/recall/F1 per kelas, macro-F1, dukungan per kelas, interval kepercayaan 95% bootstrap (seed tetap), pemisahan menurut jenis unit; analisis kesalahan memakai **validation**, bukan test. Test dikunci: satu evaluasi per model final (baseline dan IndoBERTweet masing-masing sekali), dan model untuk prediksi dipilih lewat validation, bukan test. Ringkasan prediksi: jumlah per kelas, sebaran `max_prob`, dan porsi `max_prob` rendah (dilaporkan, tidak dibuang).

**Baseline (`04 baseline`, sudah dijalankan):** kata 1–2-gram, C = 0,3 (dipilih pada validation). Macro-F1 validation 0,743 dan test 0,644 (CI 95% bootstrap 0,53–0,75). Positif adalah kelas terlemah (F1 test 0,25 dengan 12 contoh), sehingga hasil RQ1 untuk kelas positif harus dibaca bersama dukungan dan intervalnya. Keluaran: `reports/tk3_04_sentiment_v1_baseline_{grid,metrics,confusion}.csv`, prediksi privat `data/analysis/04_sentiment_v1/baseline_predictions.csv`.

**IndoBERTweet (`04 finetune`, sudah dijalankan):** 3 laju belajar × 3 seed, bobot terbaik per run di `runs/` (tidak dikomit). Laju belajar terpilih menurut rata-rata macro-F1 validation: 5e-5. Ansambel tiga seed: macro-F1 validation 0,737 dan test 0,704 (CI 95% 0,57–0,81); per seed test 0,67–0,77. Selisih dengan baseline (validation 0,743) ada di dalam derau (127 unit validation).

**Pemilihan model (`04 predict`):** keputusan tim: ansambel IndoBERTweet memberi label pada 2.560 unit tak berlabel (macro-F1 validation 0,737 vs baseline 0,743, selisih di dalam derau; pilihan tidak didasarkan pada skor test). Alasan: model bahasa khusus teks media sosial Indonesia. Baseline tetap dilaporkan sebagai pembanding.

**Selesai bila:** metrik dan manifest tersimpan, satu baris `experiments/experiment_log.csv` per run nyata, `predictions.csv` berisi 3.413 ID unik dengan penanda sumber yang benar (853 `annotated`, 2.560 `predicted`), dan tes lolos (termasuk tes bahwa pemilihan model tidak membaca test).

## 5. Tahap 05: pemodelan topik

**Masukan:** `text_model` seluruh 3.413 unit (23 unit di bawah 5 kata tetap ikut dan ditandai).

- **BERTopic (utama):** embedding kalimat multibahasa (ID dan revisi dipin; model diverifikasi saat diunduh) + UMAP + HDBSCAN + `CountVectorizer` dengan `resources/stopwords_id.txt` + c-TF-IDF. Konfigurasi kecil dan terencana: `min_topic_size` {15, 25, 40, 60, 80} × `n_neighbors` {10, 15}, tiga seed.
- **NMF (pembanding):** TF-IDF, jumlah topik {6, 8, 10, 12, 15}.
- **Evaluasi:** koherensi (NPMI dihitung dari ko-kemunculan dokumen), keragaman topik, proporsi outlier (`-1`), stabilitas antar seed, dan **telaah istilah serta dokumen representatif tiap topik**. Nama topik ditetapkan oleh kita/AI dengan alasan tertulis, bukan nama otomatis.
- **Keluaran:** `topics.csv` (`unit_id, topic, prob`), tabel topik (ukuran, persentase, 15 istilah teratas, ID dokumen representatif), tabel metrik konfigurasi, prevalensi topik per minggu; dokumen representatif (berteks) hanya di data privat.

**Pemilihan (aturan tetap):** konfigurasi layak bila **setiap** seed menghasilkan 5–20 topik dan ≤ 40% outlier (seed yang runtuh menjadi 2 topik menggugurkan konfigurasi); dari yang layak, NPMI rata-rata tertinggi, lalu keragaman. Terpilih `min_topic_size` 80, `n_neighbors` 15: 9 topik dan 29% outlier pada seed utama; stabilitas antar-seed (ARI) hanya 0,40, jadi batas topik tidak tajam. NMF (pembanding, 6–15 topik) memberi NPMI dan keragaman lebih tinggi (0,14–0,19; 0,68–0,87) karena menugaskan setiap unit ke satu topik. Seluruh korpus membahas MBG dan anggaran, sehingga istilah "mbg anggaran" ada di hampir semua topik dan nama topik bertumpu pada istilah pembeda dan dokumen representatif (`analysis/topic_names_v1.json`).

**Selesai bila:** satu konfigurasi terpilih dengan justifikasi tertulis, penugasan untuk 3.413 unit, manifest, dan tes lolos.

## 6. Tahap 06: sintesis RQ1–RQ3

`unit_table.csv`: satu baris per `unit_id` (sentimen + sumbernya + topik + atribut deskriptif); audit jumlah sebelum dan sesudah join (3.413 ID tepat sekali).

| RQ | Analisis | Catatan |
|---|---|---|
| RQ1 | distribusi positif/negatif/netral: 853 teranotasi, 2.560 prediksi, dan gabungan 3.413 (tabel utama); koreksi matriks konfusi dari validation sebagai sensitivitas | jumlah per kelas dan interval; label anotasi dan prediksi dibedakan |
| RQ2 | prevalensi topik pada 3.413 dan per minggu; proporsi outlier | nama topik dengan alasan |
| RQ3 | tabel silang topik × sentimen (jumlah dan persen baris), peta panas, uji asosiasi (khi-kuadrat dan Cramér's V) dengan kehati-hatian; tampilan terpisah untuk teranotasi vs prediksi | tanpa klaim sebab-akibat; baris outlier dilaporkan |

**Sensitivitas:** hanya teranotasi; hanya prediksi; tanpa unit di bawah 5 kata; tanpa 30 September; post vs reply; tanpa positif yang diperdebatkan pada audit.

**Hasil (`06 run`, sudah dijalankan; angka lengkap di `reports/tk3_06_synthesis_v1_*.csv`):**

- **RQ1:** gabungan 3.413 unit: negatif 76,5%, netral 18,1%, positif 5,4%. Teranotasi (853) dan prediksi (2.560) berbeda (negatif 63,7% vs 80,8%; netral 27,1% vs 15,1%; positif 9,3% vs 4,1%) karena sampel anotasi mempertahankan semua positif dan memangkas negatif/netral, jadi sebaran teranotasi bukan estimasi prevalensi. Koreksi matriks konfusi (validation, hanya 12 positif) menaikkan positif prediksi dari 4,1% ke 16,3%; perkiraan ini sangat tidak pasti dan hanya sensitivitas.
- **RQ2:** topik terbesar "anggaran pendidikan dan sekolah dibanding MBG" (17,6%); 29,2% unit outlier.
- **RQ3:** hubungan topik–sentimen kuat (Cramér's V 0,52; CI bootstrap per thread 0,50–0,55). Topik berita/angka (pagu BGN, perbandingan kuliah gratis) didominasi netral (65% dan 86%); topik opini hampir seluruhnya negatif (85–95%). Sebagian besar asosiasi mencerminkan jenis unit: post 57% netral, reply 90% negatif; pada reply saja V turun ke 0,27. Label prediksi dan topik sama-sama berasal dari teks, sehingga asosiasi dapat terinflasi; baca sebagai deskriptif, bukan sebab-akibat.
- **Sensitivitas:** V 0,48–0,56 pada semua subset kecuali reply saja (0,27).

**Selesai bila:** tabel dan gambar tersimpan, manifest dan tes lolos, dan semua angka laporan dapat ditelusuri ke satu berkas agregat.

## 7. Urutan pekerjaan

1. Lingkungan ML dan baseline sentimen (`04 baseline`).
2. IndoBERTweet (`04 finetune`), lalu prediksi (`04 predict`).
3. Topik (`05`), dapat berjalan paralel dengan langkah 2.
4. Sintesis (`06`), README TK3, tinjau `git status`, commit.
5. Laporan pada template mengikuti `tk3_report_notes.md`; ekspor PDF.

Prioritas bila waktu terbatas: baseline sentimen → topik → sintesis → laporan; IndoBERTweet bila ada waktu.

## 8. Aturan tetap

- Teks asli tidak diubah; data per unit tidak pernah dikomit.
- Mengubah skrip atau konfigurasi setelah sebuah tahap berjalan berarti menjalankan ulang tahap itu dan memeriksa hash keluaran; perubahan metode = skrip versi baru.
- Suara asli anotator tidak boleh dihapus atau disunting.
- Tidak ada teks post, permalink, username, atau `author_hash` mentah di laporan, lampiran, atau commit.
- Lacak hanya yang dibutuhkan untuk reproduksibilitas; keadaan yang sudah digantikan ditimpa.
- Hasil ML (bobot GPU) dapat sedikit berbeda antar-eksekusi; yang direproduksi persis adalah prediksi dari bobot yang tersimpan dan hash-nya.

## 9. Risiko dan cadangan

| Risiko | Cadangan |
|---|---|
| GPU 4 GB atau unduhan model gagal | baseline TF-IDF + regresi logistik tetap metode sentimen yang sah, dinyatakan di laporan |
| Positif sedikit (79 berlabel; 12 di validation dan 12 di test) | dukungan dan interval dilaporkan; bobot kelas; tanpa oversampling atau data sintetis |
| Label netral rapuh menurut audit | tampilkan per kelas; analisis kesalahan pada validation |
| Topik sulit diinterpretasi atau banyak outlier | bandingkan NMF; laporkan outlier apa adanya |
| Hanya ±53% unit final membahas alokasi | dinyatakan sebagai batasan; sensitivitas anotasi vs prediksi |


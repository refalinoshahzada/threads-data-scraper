# Rancangan dan hasil analisis TK3 (anotasi sampai RQ3)

Dokumen ini memuat **alur, keputusan final, rancangan metode, dan hasil ringkas** tahap 03–06. Ia bukan draf laporan. Dokumen terkait: [preprocessing_protocol.md](preprocessing_protocol.md) (korpus), [tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md) (tahap 01–02), [annotation_guide.md](annotation_guide.md) dan [annotation_protocol.md](annotation_protocol.md) (standar anotasi), [tk3_annotation_status.md](tk3_annotation_status.md) (hasil tahap 03), [tk3_error_analysis.md](tk3_error_analysis.md) (tahap 07), [tk3_topic_review.md](tk3_topic_review.md) (nama dan tinjauan topik), [tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md) (tahap 08), dan [tk3_report_notes.md](tk3_report_notes.md) (bahan penulisan laporan). Angka lengkap ada di `reports/`; sebelum mengutip angka jalankan `python scripts/verify_manifest.py`.

## 1. Alur dan status

```text
 korpus pp3 (3.413 unit)                                                       ✔
     │
 [01 audit] [02 deskriptif]                                                    ✔
     │
 [03 anotasi]  853 unit berlabel (25%): train 597 / validation 127 / test 129  ✔
     │
 [04 sentimen] latih pada train → pilih lewat validation → evaluasi test sekali ✔
     │          → IndoBERTweet memberi label pada 2.560 unit sisanya (75%)
     │          → 3.413 unit berlabel sentimen (853 anotasi + 2.560 prediksi)
 [05 topik]    BERTopic pada SELURUH 3.413 unit (NMF sebagai pembanding)        ✔
     │
 [06 sintesis] gabung per unit_id → RQ1, RQ2, RQ3 + sensitivitas                ✔
     │
 [07 kesalahan] analisis kesalahan model pada validation                        ✔
 [08 kampanye]  sensitivitas unit kampanye yang dikeluarkan                      ✔
     │
 [laporan]                                                                      belum
```

## 2. Keputusan final

| # | Keputusan | Konsekuensi yang wajib ditulis di laporan |
|---|---|---|
| 1 | Threads saja; 3–30 September 2026 WIB; satuan = satu post/reply/self-thread | tidak ada klaim lintas-platform atau populasi |
| 2 | Korpus = `pp3` final, 3.413 unit (teks sendiri menyebut MBG/BGN; tanpa bot, kampanye, repetitif, duplikat); 9.368 baris tetap di interim | hanya ±53% unit final membahas alokasi |
| 3 | Reply yang relevan hanya lewat thread tidak dianalisis | opini bersifat reaksi kurang terwakili |
| 4 | Anotator = tiga persona subagen AI (`literal`, `contextual`, `skeptical`), bukan manusia; pedoman `tk3_v2`; tiga kelas: positif, negatif, netral; unit yang tak dapat dilabeli disisihkan | label AI, bukan ground truth; pernyataan penggunaan AI wajib |
| 5 | Sampel anotasi = 25% korpus (853 unit): pemilihan acak dengan pencarian terarah untuk positif; seluruh 79 positif dipertahankan | proporsi kelas data latih tidak mewakili korpus |
| 6 | Split 70/15/15 per komponen thread/penulis/duplikat, bertingkat per kelas; test dikunci | positif di validation dan test masing-masing 12 |
| 7 | Model sentimen tiga kelas dilatih pada train; unit tak berlabel (75%) diberi label model; relevansi diserahkan ke model (tanpa kelas "tidak relevan") | "netral" prediksi dapat memuat unit yang tidak membahas alokasi; proporsi positif prediksi dapat bias |
| 8 | Test dievaluasi sekali per model final; model dan hyperparameter dipilih lewat validation; ketidakseimbangan ditangani dengan bobot kelas; tanpa oversampling atau data sintetis | interval kepercayaan lebar pada kelas positif |
| 9 | Baseline TF-IDF + regresi logistik dan IndoBERTweet sama-sama dilatih; **IndoBERTweet memberi label** pada 2.560 unit (keputusan tim, bukan skor test); baseline dilaporkan sebagai pembanding | selisih validation kedua model (0,737 vs 0,743) di dalam derau |
| 10 | Topik dimodelkan pada seluruh 3.413 unit; BERTopic utama, NMF pembanding; nama topik ditetapkan oleh tim/AI | proporsi outlier dan stabilitas rendah dilaporkan |
| 11 | RQ3 = gabungan per `unit_id` (label anotasi untuk 853, prediksi untuk 2.560) | tiap tabel menyebut denominator dan membedakan anotasi vs prediksi |

## 3. Tata letak dan penamaan

Skrip bernomor versi, konstanta di bagian atas, fungsi sederhana; keluaran bertag; manifest di `metadata/`; agregat di `reports/`; data per unit privat di `data/`; bobot model di `runs/` (diabaikan Git). Perintah: `python analysis/<NN>_<tahap>_v1.py <aksi>`.

| Tahap | Skrip (aksi) | Keluaran privat (`data/analysis/…`) | Agregat (`reports/`) |
|---|---|---|---|
| 01–02 | `01_data_audit_v1.py`, `02_descriptive_v1.py` | | `tk3_01_*`, `tk3_02_*`, `figures/` |
| 03 | `03_annotation_v1.py` (`import`, `sample`, `consensus`, `audit-prepare`, `audit-summarize`, `split`) | `03_annotation_v1/` (suara, konsensus, `split.csv`) | `tk3_03_annotation_v1_*` |
| 04 | `04_sentiment_v1.py` (`baseline`, `finetune`, `predict`) | `04_sentiment_v1/` (`baseline_predictions.csv`, `finetune_probs.csv`, `predictions.csv`); bobot di `runs/tk3_04_sentiment_v1/` | `tk3_04_sentiment_v1_*` |
| 05 | `05_topics_v1.py` (`run`) | `05_topics_v1/topics.csv` | `tk3_05_topics_v1_*` |
| 06 | `06_synthesis_v1.py` (`run`) | `06_synthesis_v1/unit_table.csv` | `tk3_06_synthesis_v1_*`, `figures/tk3_06_*.svg` |
| 07 | `07_error_analysis_v1.py` (`run`) | `07_error_analysis_v1/` (`validation_errors.csv`, `error_categories.csv` hasil pembacaan) | `tk3_07_error_analysis_v1_*`, `figures/tk3_07_*.svg` |
| 08 | `08_campaign_sensitivity_v1.py` (`run`) | `08_campaign_sensitivity_v1/campaign_predictions.csv` | `tk3_08_campaign_sensitivity_v1_*` |

Konfigurasi dan pembantu: `analysis/tk3_common.py`, `tk3_charts.py`, `ml_models.json` (ID, revisi, dan hash bobot model), `topic_names_v1.json` (nama topik), `requirements-analysis.txt` (pustaka ML dipin), `experiments/experiment_log.csv` (satu baris per run fine-tune). Tes: `tests/test_*_tk3.py`. Setiap tahap memverifikasi hash masukan dan menulis `metadata/analysis_<NN>_<tahap>_*manifest.json`.

## 4. Tahap 04: analisis sentimen

**Masukan:** `text_model` dari `data/processed/threads_2026-09_pp3_final.csv`; partisi dan label dari `data/analysis/03_annotation_v1/split.csv`.

**Lingkungan:** Python 3.11, torch 2.14.1+cu126 (perlu `--extra-index-url` yang tercantum di `requirements-analysis.txt`). Model dipin di `analysis/ml_models.json`: IndoBERTweet `indolem/indobertweet-base-uncased` dan embedding `paraphrase-multilingual-MiniLM-L12-v2`. Cache model di luar repo (`HF_HOME`, mode `HF_HUB_OFFLINE=1`). GPU RTX 2050 4 GB: batch 16 dengan `max_length` 128 memakai ±2,2 GiB; 128 token mencakup 99,4% teks (median 54, persentil 95 = 105). Di Windows torch harus dimuat sebelum pandas (sudah ditangani di skrip).

| Aksi | Isi | Keluaran |
|---|---|---|
| `baseline` | TF-IDF (kata 1–2-gram; atau ditambah karakter 3–5-gram) + regresi logistik berbobot kelas; fitur dan C dipilih pada validation (macro-F1) | metrik, confusion matrix, grid |
| `finetune` | IndoBERTweet: batch 16, fp16, kerugian berbobot kelas, AdamW dengan pemanasan 10%, maks. 5 epoch dengan penghentian dini (kesabaran 2); laju belajar {2e-5, 3e-5, 5e-5} × 3 seed; epoch terbaik per run menurut validation; ansambel tiga seed pada laju belajar terpilih (probabilitas dirata-rata) | metrik per seed dan ansambel, probabilitas per seed, bobot di `runs/`, hash di manifest |
| `predict` | ansambel IndoBERTweet (`CHOSEN_MODEL`) memberi label pada unit tak berlabel; unit teranotasi mempertahankan label anotasi | `predictions.csv`: `unit_id, source, label_annotated, label_model, p_positif, p_negatif, p_netral, max_prob, label, model` untuk 3.413 unit; ringkasan per sumber dan kelas |

**Evaluasi:** precision/recall/F1 per kelas, macro-F1, dukungan, interval 95% bootstrap (seed tetap) dan confusion matrix pada train, validation, dan test. Pemilihan memakai validation saja (fungsi pemilihan tidak menerima data test; diuji). GPU tidak deterministik bit-per-bit: yang direproduksi persis adalah `predict` dari probabilitas tersimpan, dan bobot dihash di manifest.

**Hasil** (`reports/tk3_04_sentiment_v1_*`):

| Model | Macro-F1 validation | Macro-F1 test (CI 95%) | F1 positif test (n = 12) |
|---|---:|---:|---:|
| TF-IDF + regresi logistik (kata 1–2-gram, C = 0,3) | 0,743 | 0,644 (0,53–0,75) | 0,25 |
| IndoBERTweet, ansambel 3 seed (laju belajar 5e-5) | 0,737 | 0,704 (0,57–0,81) | 0,38 |

Hasil per seed IndoBERTweet bervariasi (test 0,67–0,77). Positif adalah kelas terlemah pada kedua model (recall test 2 dan 3 dari 12). Prediksi 2.560 unit: 2.069 negatif, 387 netral, 104 positif; 32% prediksi positif memiliki `max_prob` < 0,6 (negatif 3%, netral 4%). Alasan memilih IndoBERTweet: model bahasa khusus teks media sosial Indonesia; pilihan tidak didasarkan pada skor test.

## 5. Tahap 05: pemodelan topik

**Masukan:** `text_model` seluruh 3.413 unit (23 unit di bawah 5 kata tetap ikut).

- **BERTopic (utama):** embedding kalimat multibahasa (revisi dipin) + UMAP (5 dimensi, kosinus) + HDBSCAN + `CountVectorizer` dengan `resources/stopwords_id.txt` + c-TF-IDF. Grid: `min_topic_size` {15, 25, 40, 60, 80} × `n_neighbors` {10, 15} × 3 seed.
- **NMF (pembanding):** TF-IDF, jumlah topik {6, 8, 10, 12, 15}.
- **Metrik:** koherensi NPMI (ko-kemunculan dokumen, 10 istilah teratas), keragaman topik, proporsi outlier, stabilitas antar-seed (ARI).
- **Aturan pemilihan (tetap):** konfigurasi layak bila **setiap** seed menghasilkan 5–20 topik dan ≤ 40% outlier (seed yang runtuh menjadi 2 topik menggugurkan konfigurasi); dari yang layak, NPMI rata-rata tertinggi, lalu keragaman.
- **Nama topik:** ditetapkan setelah membaca 15 istilah teratas dan, pada lintasan kedua, 10 unit per topik; tersimpan di `analysis/topic_names_v1.json` dan dicocokkan dengan konfigurasi terpilih (skrip berhenti bila tidak cocok). Tinjauan lengkap per topik: [tk3_topic_review.md](tk3_topic_review.md).

**Hasil** (`reports/tk3_05_topics_v1_*`): terpilih `min_topic_size` 80, `n_neighbors` 15 → **9 topik dan 29,2% outlier**. Stabilitas antar-seed rendah (ARI 0,40), sehingga batas topik tidak tajam. Seluruh korpus membahas MBG dan anggaran, jadi "mbg anggaran" muncul di hampir semua topik dan nama topik bertumpu pada istilah pembeda. NMF memberi NPMI dan keragaman lebih tinggi (0,14–0,19; 0,68–0,87) karena menugaskan setiap unit ke satu topik tanpa outlier.

## 6. Tahap 06: sintesis RQ1–RQ3

`unit_table.csv`: satu baris per `unit_id` (sentimen dan sumbernya, topik, atribut deskriptif); join diaudit (3.413 ID tepat sekali, setiap topik bernama).

| RQ | Analisis |
|---|---|
| RQ1 | distribusi positif/negatif/netral: 853 teranotasi, 2.560 prediksi, gabungan 3.413 (interval Wilson); koreksi matriks konfusi (validation) sebagai sensitivitas |
| RQ2 | prevalensi topik pada 3.413 unit (interval Wilson) dan per minggu ISO; outlier dilaporkan |
| RQ3 | tabel silang topik × sentimen (jumlah dan persen baris), peta panas, khi-kuadrat dan Cramér's V dengan CI bootstrap per thread; unit outlier dikeluarkan pada tabel utama |
| Sensitivitas | outlier sebagai baris; hanya teranotasi; hanya prediksi; tanpa unit di bawah 5 kata; tanpa 30 September; post saja; reply saja; tanpa positif yang diperdebatkan |

**Hasil** (`reports/tk3_06_synthesis_v1_*`, gambar `reports/figures/tk3_06_*.svg`):

- **RQ1.** Gabungan: negatif 76,5%, netral 18,1%, positif 5,4%. Teranotasi vs prediksi: negatif 63,7% vs 80,8%; netral 27,1% vs 15,1%; positif 9,3% vs 4,1%. Sebaran teranotasi bukan prevalensi karena sampel anotasi mempertahankan semua positif dan memangkas negatif/netral. Koreksi matriks konfusi menaikkan positif prediksi dari 4,1% ke 16,3%, tetapi bersandar pada 12 positif di validation sehingga hanya sensitivitas.
- **RQ2.** Topik terbesar: perdebatan dana pendidikan dipakai untuk MBG (17,6%), lalu keracunan MBG dan kritik pelaksanaan (11,5%) dan besaran pagu MBG/BGN 2027 dan pengesahan DPR (9,8%); 29,2% unit outlier. Keracunan, bencana, dan efisiensi memudar sepanjang September; topik pagu-vs-kuliah-gratis melonjak pada minggu terakhir.
- **RQ3.** Asosiasi kuat: Cramér's V 0,52 (CI 0,50–0,55). Topik berita dan angka (pagu BGN, perbandingan dengan kuliah gratis) didominasi netral (65% dan 86%); topik opini 85–95% negatif. Sebagian besar asosiasi mengikuti jenis unit (post 57% netral, reply 90% negatif); pada reply saja V = 0,27. Label prediksi dan topik sama-sama berasal dari teks, sehingga asosiasi dapat terinflasi. Hasil bersifat deskriptif, bukan sebab-akibat.
- **Sensitivitas.** V 0,45–0,56 pada semua subset kecuali reply saja (0,27).

## 7. Tahap 07–08: evaluasi lanjutan dan sensitivitas

- **07 analisis kesalahan** ([tk3_error_analysis.md](tk3_error_analysis.md)): akurasi validation 88,2% (15 salah dari 127). Positif salah 9 dari 12, hampir semuanya pembelaan yang ditulis sebagai bantahan atas kritik; kritik tersirat lolos sebagai netral. Keyakinan model tidak menandai kesalahan (14 dari 15 punya `max_prob` ≥ 0,6). Confusion matrix validation dan test ada di `reports/figures/`.
- **08 unit kampanye** ([tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md)): 1.068 unggahan bertagar kampanye (hampir semua post, 949 pada 30 September) yang dikeluarkan di preprocessing diprediksi 99,8% netral; bila disertakan, porsi negatif turun dari 76,5% ke 58,3% dan netral naik ke 37,6%, negatif tetap mayoritas.

## 8. Sisa pekerjaan

1. Persetujuan tim atas nama topik (`analysis/topic_names_v1.json`); mengubah nama = menyunting berkas lalu menjalankan ulang tahap 05 dan 06.
2. Laporan pada template mengikuti [tk3_report_notes.md](tk3_report_notes.md); ekspor PDF.
3. Daftar periksa akhir di `tk3_report_notes.md` §9, lalu `git status` dan publikasi hanya setelah izin pemilik repo.

## 9. Aturan tetap

- Teks asli tidak diubah; data per unit tidak pernah dikomit.
- Mengubah skrip atau konfigurasi setelah sebuah tahap berjalan berarti menjalankan ulang tahap itu dan memeriksa hash keluaran; perubahan metode = skrip versi baru.
- Suara asli anotator tidak boleh dihapus atau disunting.
- Tidak ada teks post, permalink, username, atau `author_hash` mentah di laporan, lampiran, atau commit.
- Lacak hanya yang dibutuhkan untuk reproduksibilitas; keadaan yang sudah digantikan ditimpa.
- Label anotasi dan label prediksi tidak pernah disebut ground truth manusia.

## 10. Risiko dan batasan

| Risiko atau batasan | Penanganan |
|---|---|
| Positif sedikit (79 berlabel; 12 di validation dan 12 di test) | dukungan dan interval dilaporkan; bobot kelas; tanpa oversampling atau data sintetis |
| Label netral dan positif 2-dari-3 rapuh menurut audit | tampil per kelas; sensitivitas tanpa positif yang diperdebatkan |
| Hanya ±53% unit final membahas alokasi | dinyatakan sebagai batasan; sensitivitas anotasi vs prediksi |
| Topik tumpang tindih, outlier 29%, stabilitas rendah | NMF sebagai pembanding; outlier dilaporkan apa adanya |
| Asosiasi topik–sentimen bercampur dengan jenis unit | sensitivitas post saja dan reply saja |
| Unggahan bertagar kampanye dikeluarkan dan bergaya siaran | sensitivitas tahap 08; dinyatakan di batasan |
| Kesalahan model tidak terlihat dari keyakinan; positif kurang-hitung | tahap 07; sebaran positif dibaca sebagai batas bawah |

# Rancangan dan hasil analisis TK3 (anotasi sampai sintesis topik × sentimen)

Dokumen ini memuat **alur, keputusan final, rancangan metode, dan hasil ringkas** tahap 03–06. Ia bukan draf laporan. Dokumen terkait: [preprocessing_protocol.md](preprocessing_protocol.md) (korpus), [tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md) (tahap 01–02), [annotation_guide.md](annotation_guide.md) (definisi label) dan [tk3_annotation.md](tk3_annotation.md) (ketentuan, mutu, dan hasil tahap 03), [tk3_error_analysis.md](tk3_error_analysis.md) (tahap 07), [tk3_topic_review.md](tk3_topic_review.md) (nama dan tinjauan topik), [tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md) (tahap 08), dan [tk3_report_notes.md](tk3_report_notes.md) (bahan penulisan laporan). Angka lengkap ada di `reports/`; sebelum mengutip angka jalankan `python scripts/verify_manifest.py`.

## 1. Alur dan status

```text
 korpus pp3 (3.413 unit)                                                       ✔
     │
 [01 audit] [02 deskriptif]                                                    ✔
     │
 [03 anotasi]  25% korpus (853 unit) dianotasi 3 agen AI: train 597 / validation 127 / test 129  ✔
     │
 [04 sentimen] fine-tune IndoBERTweet pada train → pilih lewat validation → evaluasi test sekali ✔
     │          → IndoBERTweet memberi label pada 2.560 unit sisanya (75%)
     │          → 3.413 unit berlabel sentimen (853 anotasi + 2.560 prediksi)
 [05 topik]    BERTopic pada SELURUH 3.413 unit                                  ✔
     │
 [06 sintesis] gabung topik × sentimen per unit_id → sentimen di tiap topik      ✔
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
| 4 | Anotator = tiga agen AI (`literal`, `contextual`, `skeptical`), bukan manusia; pedoman `tk3_v2`; tiga kelas: positif, negatif, netral; unit yang tak dapat dilabeli disisihkan | label AI, bukan ground truth; pernyataan penggunaan AI wajib |
| 5 | Data berlabel = 25% korpus (853 unit): semua 79 positif dipertahankan, negatif/netral dipotong acak | proporsi kelas data latih tidak mewakili korpus |
| 6 | Split 70/15/15 per komponen thread/penulis/duplikat, bertingkat per kelas; test dikunci | positif di validation dan test masing-masing 12 |
| 7 | Model sentimen tiga kelas (IndoBERTweet) di-fine-tune pada train; unit tak berlabel (75%) diberi label model; relevansi diserahkan ke model (tanpa kelas "tidak relevan") | "netral" prediksi dapat memuat unit yang tidak membahas alokasi; proporsi positif prediksi dapat bias |
| 8 | Test dievaluasi sekali; laju belajar dan epoch dipilih lewat validation; ketidakseimbangan ditangani dengan bobot kelas; tanpa oversampling atau data sintetis | interval kepercayaan lebar pada kelas positif |
| 9 | Topik dimodelkan dengan BERTopic pada seluruh 3.413 unit; nama topik dan enam aspek kebijakan ditetapkan oleh peneliti/AI sesuai tujuan TK2 (tema dalam diskusi alokasi anggaran) | proporsi outlier dan stabilitas rendah dilaporkan |
| 10 | Sintesis = gabungan topik dan sentimen per `unit_id` (label anotasi untuk 853, prediksi untuk 2.560); yang dilihat: sentimen di dalam tiap topik | tiap tabel menyebut denominator dan membedakan anotasi vs prediksi |

## 3. Tata letak dan penamaan

Skrip bernomor versi, konstanta di bagian atas, fungsi sederhana; keluaran bertag; manifest di `metadata/`; agregat di `reports/`; data per unit privat di `data/`; bobot model di `runs/` (diabaikan Git). Perintah: `python analysis/<NN>_<tahap>_v1.py <aksi>`.

| Tahap | Skrip (aksi) | Keluaran privat (`data/analysis/…`) | Agregat (`reports/`) |
|---|---|---|---|
| 01–02 | `01_data_audit_v1.py`, `02_descriptive_v1.py` | | `tk3_01_*`, `tk3_02_*`, `figures/` |
| 03 | `03_annotation_v1.py` (`sample`, `run`) | `03_annotation_v1/` (`sample/` unit putaran 2, `votes/` suara asli, `consensus.csv`, `split.csv`) | `tk3_03_annotation_v1_*` |
| 04 | `04_sentiment_v1.py` (`finetune`, `predict`) | `04_sentiment_v1/` (`finetune_probs.csv`, `predictions.csv`); bobot di `runs/tk3_04_sentiment_v1/` | `tk3_04_sentiment_v1_*` |
| 05 | `05_topics_v1.py` (`run`) | `05_topics_v1/topics.csv` | `tk3_05_topics_v1_*` |
| 06 | `06_synthesis_v1.py` (`run`) | `06_synthesis_v1/unit_table.csv` | `tk3_06_synthesis_v1_*`, `figures/tk3_06_*.svg` |
| 07 | `07_error_analysis_v1.py` (`run`) | `07_error_analysis_v1/` (`validation_errors.csv`, `error_categories.csv` hasil pembacaan) | `tk3_07_error_analysis_v1_*`, `figures/tk3_07_*.svg` |
| 08 | `08_campaign_sensitivity_v1.py` (`run`) | `08_campaign_sensitivity_v1/campaign_predictions.csv` | `tk3_08_campaign_sensitivity_v1_*` |

### Peta data dan keterlacakan

Alur data privat (di `data/`, tidak masuk Git; setiap berkas di-hash di manifest `metadata/` dan `python scripts/verify_manifest.py` memeriksa isi tiap berkas serta rantai antar tahap: masukan sebuah tahap harus identik dengan keluaran tahap yang membuatnya):

| Berkas | Isi | Dibuat oleh | Menjadi masukan |
|---|---|---|---|
| `raw/threads_units_2026-09_v1.csv` | 9.368 unit hasil koleksi (beku) | koleksi | preprocessing |
| `interim/…pp3_flagged.csv`, `processed/…pp3_final.csv` | semua unit dengan flag; 3.413 unit korpus | `preprocess_v3.py` | semua tahap 01–08 |
| `analysis/03…/votes/*_anno_*` | suara tiga agen AI, putaran 1 (1.000 unit; 926 ada di korpus) | agen AI (di luar skrip) | `run` |
| `analysis/03…/sample/round2.csv`, `round2_blind.csv` | 485 unit putaran 2 (acak seed + kata sinyal) dan berkas yang dilihat agen | `sample` | agen AI; `run` |
| `analysis/03…/votes/*_b2_*`, `verifier.csv` | suara putaran 2; pembacaan ulang positif | agen AI (di luar skrip) | `run` |
| `analysis/03…/consensus.csv` | 1.411 unit yang dibaca: putaran, kerangka, label konsensus atau alasan disisihkan | `run` | `run` |
| `analysis/03…/split.csv` | **853 unit berlabel (25%)** dengan partisi train/validation/test | `run` | tahap 04, 06, 07 |
| `analysis/04…/finetune_probs.csv`, `runs/…/*.pt` | probabilitas per seed untuk 3.413 unit; bobot model | `04 finetune` | `04 predict`, tahap 07 |
| `analysis/04…/predictions.csv` | **sentimen 3.413 unit**: label anotasi untuk 853, label model untuk 2.560 | `04 predict` | tahap 06, 08 |
| `analysis/05…/topics.csv` | topik 3.413 unit | tahap 05 | tahap 06 |
| `analysis/06…/unit_table.csv` | topik, aspek, dan sentimen per unit | tahap 06 | — |

Langkah yang dikerjakan AI atau manusia, bukan skrip, beserta tempat rekamnya:

| Langkah | Pelaksana | Rekam |
|---|---|---|
| Koleksi data (login manual di Chrome) | manusia dengan pengumpul Selenium | `data/raw`, `metadata/collection_snapshot_*.json` |
| Audit relevansi preprocessing (60 unit per kelompok) | dua penilai AI | `data/interim/relevance_audit_pp3/`, manifest `relevance_audit_pp3` |
| Anotasi sentimen, putaran 1 dan 2 | tiga agen AI | `votes/`, di-hash di manifest tahap 03 |
| Pemilihan unit putaran 1 | pendahulu pipeline ini; tidak dapat direproduksi dengan skrip | hanya daftar unit pada berkas suara putaran 1 |
| Pembacaan ulang positif konsensus (audit anotasi) | satu pembaca AI | `votes/verifier.csv` |
| Nama topik dan aspek kebijakan | peneliti/AI | `analysis/topic_names_v1.json` (di Git) |
| Kategori kesalahan model | satu pembaca AI | `data/analysis/07…/error_categories.csv`, di-hash di manifest tahap 07 |
| Pembacaan 18 unit kampanye | satu pembaca AI | tidak direkam; hanya deskripsi di [tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md) |

Reproduksi dari awal membutuhkan data privat di atas (raw, suara AI, berkas kategori, berkas penilai audit) dan cache model Hugging Face (`analysis/ml_models.json`); semua skrip menolak berjalan bila hash masukan berbeda.

Konfigurasi dan pembantu: `analysis/tk3_common.py`, `tk3_charts.py`, `ml_models.json` (ID, revisi, dan hash bobot model), `topic_names_v1.json` (nama topik), `requirements-analysis.txt` (pustaka ML dipin). Tes: `tests/test_*_tk3.py`. Setiap tahap memverifikasi hash masukan dan menulis `metadata/analysis_<NN>_<tahap>_*manifest.json`.

## 4. Tahap 04: analisis sentimen

**Masukan:** `text_model` dari `data/processed/threads_2026-09_pp3_final.csv`; partisi dan label dari `data/analysis/03_annotation_v1/split.csv`.

**Model dan lingkungan:** IndoBERTweet `indolem/indobertweet-base-uncased`, revisi dipin di `analysis/ml_models.json`; cache di luar repo (`HF_HOME`, `HF_HUB_OFFLINE=1`). Python 3.11, torch 2.14.1+cu126 (`requirements-analysis.txt`), GPU RTX 2050 4 GB (batch 16, `max_length` 128 ≈ 2,2 GiB; 128 token mencakup 99,4% teks).

| Aksi | Isi | Keluaran |
|---|---|---|
| `finetune` | fp16, kerugian berbobot kelas, AdamW dengan pemanasan 10%, maks. 5 epoch dengan penghentian dini (kesabaran 2); laju belajar {2e-5, 3e-5, 5e-5} × 3 seed; epoch terbaik per run menurut validation; ansambel tiga seed pada laju belajar terpilih (probabilitas dirata-rata) | metrik per seed dan ansambel, probabilitas per seed, bobot di `runs/`, hash di manifest |
| `predict` | ansambel IndoBERTweet memberi label pada unit tak berlabel; unit teranotasi mempertahankan label anotasi | `predictions.csv`: `unit_id, source, label_annotated, label_model, p_positif, p_negatif, p_netral, max_prob, label, model` untuk 3.413 unit; ringkasan per sumber dan kelas |

**Evaluasi:** precision/recall/F1 per kelas, macro-F1, dukungan, interval 95% bootstrap (seed tetap) dan confusion matrix pada train, validation, dan test. Pemilihan (laju belajar, epoch) memakai validation saja. Pelatihan GPU tidak dijamin identik bit-per-bit; `predict` direproduksi persis dari probabilitas tersimpan dan bobot dihash di manifest.

**Hasil** (`reports/tk3_04_sentiment_v1_*`):

| Model | Macro-F1 validation | Macro-F1 test (CI 95%) | F1 positif test (n = 12) |
|---|---:|---:|---:|
| IndoBERTweet, ansambel 3 seed (laju belajar 5e-5) | 0,737 | 0,704 (0,57–0,81) | 0,38 |

Hasil per seed IndoBERTweet bervariasi (test 0,67–0,77). Positif adalah kelas terlemah (recall test 3 dari 12). Prediksi 2.560 unit: 2.069 negatif, 387 netral, 104 positif; 32% prediksi positif memiliki `max_prob` < 0,6 (negatif 3%, netral 4%).

## 5. Tahap 05: pemodelan topik

**Masukan:** `text_model` seluruh 3.413 unit (23 unit di bawah 5 kata tetap ikut).

- **BERTopic:** embedding kalimat multibahasa (`paraphrase-multilingual-MiniLM-L12-v2`, revisi dipin di `analysis/ml_models.json`) + UMAP (5 dimensi, kosinus) + HDBSCAN + `CountVectorizer` dengan `resources/stopwords_id.txt` + c-TF-IDF. Grid: `min_topic_size` {15, 25, 40, 60, 80} × `n_neighbors` {10, 15} × 3 seed.
- **Metrik:** koherensi NPMI (ko-kemunculan dokumen, 10 istilah teratas), keragaman topik, proporsi outlier, stabilitas antar-seed (ARI).
- **Aturan pemilihan (tetap):** konfigurasi layak bila **setiap** seed menghasilkan 5–20 topik dan ≤ 40% outlier (seed yang runtuh menjadi 2 topik menggugurkan konfigurasi); dari yang layak, NPMI rata-rata tertinggi, lalu keragaman.
- **Nama dan aspek:** ditetapkan setelah membaca 15 istilah teratas dan 10 unit per topik, disesuaikan dengan tujuan TK2 (tema atau aspek kebijakan dalam diskusi alokasi anggaran); sembilan topik dikelompokkan ke enam aspek (prioritas antar sektor; besaran dan penetapan anggaran; sumber dana dan efisiensi; pelaksanaan dan efektivitas program; kritik umum dan penolakan; reaksi singkat tanpa argumen). Tersimpan di `analysis/topic_names_v1.json` dan dicocokkan dengan konfigurasi terpilih (skrip berhenti bila tidak cocok). Tinjauan per topik: [tk3_topic_review.md](tk3_topic_review.md).

**Keluaran** (`reports/tk3_05_topics_v1_*`): grid dan ringkasan konfigurasi, tabel topik (nama, aspek, ukuran, istilah), porsi topik per minggu ISO, gambar `figures/tk3_05_topic_prevalence.svg`.

**Hasil:** terpilih `min_topic_size` 80, `n_neighbors` 15 → **9 topik dan 29,2% outlier**. Stabilitas antar-seed rendah (ARI 0,40), sehingga batas topik tidak tajam. Seluruh korpus membahas MBG dan anggaran, jadi "mbg anggaran" muncul di hampir semua topik dan nama topik bertumpu pada istilah pembeda. Topik terbesar: prioritas anggaran, dana pendidikan dipakai untuk MBG (17,6%); pelaksanaan, keracunan dan kualitas MBG (11,5%); besaran pagu MBG/BGN 2027 dan pengesahan DPR (9,8%). Keracunan, bencana, dan efisiensi memudar sepanjang September; topik pagu-vs-kuliah-gratis melonjak pada minggu terakhir.

## 6. Tahap 06: sintesis topik × sentimen

Menggabungkan topik (tahap 05) dan sentimen (tahap 04) per `unit_id` untuk menjawab: **bagaimana sentimen di dalam tiap topik?** `unit_table.csv`: satu baris per unit (topik, label, sumber label); join diaudit (3.413 ID tepat sekali, setiap topik bernama).

| Keluaran (`reports/tk3_06_synthesis_v1_*`) | Isi |
|---|---|
| `topic_sentiment.csv` | per topik dan per aspek kebijakan (kolom `level`): jumlah dan persen positif/negatif/netral, untuk semua unit dan lima subset pemeriksa: hanya teranotasi, hanya prediksi, hanya post, hanya reply, tanpa positif yang diperdebatkan; baris "Semua unit" = sebaran sentimen keseluruhan |
| `association.csv` | khi-kuadrat dan Cramér's V topik × sentimen per subset (CI bootstrap per thread); unit outlier dikeluarkan |
| `figures/tk3_06_topic_sentiment_heatmap.svg`, `tk3_06_sentiment_by_source.svg` | peta panas topik × sentimen; sebaran sentimen menurut sumber label |

**Hasil:**

- **Sebaran keseluruhan (3.413 unit):** negatif 76,5%, netral 18,1%, positif 5,4%. Teranotasi vs prediksi: negatif 63,7% vs 80,8%; netral 27,1% vs 15,1%; positif 9,3% vs 4,1%. Sebaran teranotasi bukan prevalensi karena semua positif dipertahankan dan negatif/netral dipangkas.
- **Sentimen per topik dan aspek:** aspek opini hampir seluruhnya negatif (pelaksanaan 95%, kritik umum dan penolakan 93%, reaksi singkat 92%, prioritas antar sektor 86%, sumber dana 85%); positif terbanyak di prioritas antar sektor (8%; topik dana pendidikan 9,3%, pembelaan atas kritik). Aspek besaran dan penetapan anggaran (berita dan angka) didominasi netral (73%; pagu vs kuliah gratis 86%, pagu dan DPR 65%) dan hanya 24% negatif; pada reply saja aspek itu 66% negatif.
- **Asosiasi:** kuat, Cramér's V 0,52 (CI 0,50–0,55; 2.418 unit bertopik). Sebagian besar asosiasi mengikuti jenis unit: post 55,5% netral, reply 90,8% negatif; pada reply saja V = 0,27 (topik berita hampir seluruhnya post). V 0,50–0,56 pada subset lain.
- **Batas:** label prediksi dan topik sama-sama diturunkan dari teks, sehingga asosiasi dapat terinflasi; positif kemungkinan terlalu rendah (tahap 07). Hasil deskriptif, bukan sebab-akibat.

## 7. Tahap 07–08: evaluasi lanjutan dan sensitivitas

- **07 analisis kesalahan** ([tk3_error_analysis.md](tk3_error_analysis.md)): akurasi validation 88,2% (15 salah dari 127). Positif salah 9 dari 12, hampir semuanya pembelaan yang ditulis sebagai bantahan atas kritik; kritik tersirat lolos sebagai netral. Keyakinan model tidak menandai kesalahan (14 dari 15 punya `max_prob` ≥ 0,6). Confusion matrix validation dan test ada di `reports/figures/`.
- **08 unit kampanye** ([tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md)): 1.068 unggahan bertagar kampanye (hampir semua post, 949 pada 30 September) yang dikeluarkan di preprocessing diprediksi 99,8% netral; bila disertakan, porsi negatif turun dari 76,5% ke 58,3% dan netral naik ke 37,6%, negatif tetap mayoritas.

## 8. Sisa pekerjaan

1. Nama topik dan aspek sudah ditetapkan; tim dapat mengubahnya (`analysis/topic_names_v1.json`) dengan menjalankan ulang tahap 05 dan 06.
2. Masukkan [hasil perbandingan sentimen](tk3_sentiment_comparison.md) ke §4.3 dan diskusi pada [draf laporan](../report/TK3_beno.pdf).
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
| Topik tumpang tindih, outlier 29%, stabilitas rendah | outlier dan stabilitas dilaporkan apa adanya |
| Asosiasi topik–sentimen bercampur dengan jenis unit | tabel dan V untuk post saja dan reply saja |
| Unggahan bertagar kampanye dikeluarkan dan bergaya siaran | sensitivitas tahap 08; dinyatakan di batasan |
| Kesalahan model tidak terlihat dari keyakinan; positif kurang-hitung | tahap 07; sebaran positif dibaca sebagai batas bawah |

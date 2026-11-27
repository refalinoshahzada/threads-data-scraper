# Catatan penulisan laporan TK3

Dokumen kerja untuk menulis laporan; **bukan draf laporan**. Tenggat **2 Desember 2026, 23:59:59** (PDF wajib; selain PDF bernilai 0), 4.000–5.000 kata di luar referensi, template ACM dari SCeLE tidak boleh dimodifikasi, referensi format ACM, kode di repositori publik. Status: semua analisis (preprocessing `pp3`, anotasi, sentimen, topik, sintesis topik × sentimen, analisis kesalahan, sensitivitas unit kampanye) selesai dan terverifikasi; yang tersisa adalah menulis laporan. Sebelum mengutip angka, jalankan `python scripts/verify_manifest.py`.

## 1. Alur argumen: TK2 → jawaban RQ

**Tujuan TK2:** memahami respons publik terhadap alokasi anggaran MBG 2027 pascapemaparan RKA BGN (3 September 2026) lewat sentimen, tema, dan keterkaitannya, di Threads. **Celah yang diisi** (TK2 §1.2): (1) integrasi topik dan sentimen yang spesifik untuk anggaran (Uska et al. belum memisahkan sentimen per subtopik); (2) konteks anggaran yang mutakhir (studi terdahulu berhenti sebelum RKA 2027); (3) sumber data selain X dan TikTok.

| RQ (TK2) | Jawaban singkat | Bukti |
|---|---|---|
| **RQ1** distribusi sentimen positif/negatif/netral | Negatif 76,5%, netral 18,1%, positif 5,4% pada 3.413 unit (853 label anotasi AI + 2.560 prediksi IndoBERTweet). Teranotasi vs prediksi: negatif 63,7% vs 80,8%, positif 9,3% vs 4,1%; sebaran teranotasi bukan prevalensi. Negatif tetap mayoritas bila 1.068 unggahan kampanye disertakan (58,3%) | baris "Semua unit" di `topic_sentiment.csv`; tahap 08 |
| **RQ2** tema dominan | 9 topik (29,2% outlier) dalam 6 aspek kebijakan: prioritas antar sektor (dana pendidikan dan bencana; 756 unit), besaran dan penetapan anggaran (534), pelaksanaan dan efektivitas (keracunan; 392), kritik umum dan penolakan (289), reaksi singkat (279), sumber dana dan efisiensi (168). Topik terbesar: dana pendidikan dipakai untuk MBG (17,6%) | `tk3_05_topics_v1_topics.csv`; [tk3_topic_review.md](tk3_topic_review.md) |
| **RQ3** keterkaitan tema dan sentimen | Kuat (Cramér's V 0,52; CI 0,50–0,55). Aspek berita dan angka (besaran dan penetapan anggaran) 73% netral, 24% negatif; aspek opini 85–95% negatif; positif terbanyak di prioritas antar sektor (8%). Sebagian asosiasi mengikuti jenis unit: pada reply saja V = 0,27 dan aspek besaran anggaran 66% negatif | `topic_sentiment.csv`, `association.csv`, peta panas |

**Bahan pembanding untuk Diskusi** (angka dari TK2; periksa ke sumber sebelum disitasi): Uska et al. [9] negatif 50,08% pada X (Jan–Mar 2026); Kayadu et al. [7] netral dominan 43,29% pada TikTok; Sianturi [8] netral 87,8%; Sultoni et al. [12] positif 47,1% dan negatif 41,9%. Sebaran kita lebih negatif; penjelasan yang dapat dibahas (tanpa klaim sebab): platform dan pengguna berbeda, periode pasca-RKA, korpus dibatasi unit yang menyebut MBG/BGN dan mengeluarkan unggahan siaran, label AI dan model, sampel pelatihan yang diperkaya positif.

**Penyimpangan dari rencana TK2 yang harus dinyatakan terbuka:** (a) TK2 merencanakan pelabelan manual; label dibuat tiga agen AI ([tk3_annotation.md](tk3_annotation.md)); (b) korpus analisis 3.413 unit (aturan relevansi: teks sendiri menyebut MBG/BGN) lebih sempit daripada 8.759/6.762 unit di TK2; (c) sensitivitas non-organik (bot, kampanye, akun repetitif) dilakukan lewat tahap 08 dan flag di interim, bukan dengan menjalankan seluruh analisis pada dua himpunan.

## 2. Boleh dan tidak boleh diklaim

**Boleh** (dengan bukti di repo): karakter dan bias sampel Threads yang menyebut MBG secara eksplisit; pola temporal dan engagement; korpus dipilih dengan aturan yang diuji lewat audit baca; sentimen per topik dan aspek pada korpus itu; hasil model terhadap label AI pada test terkunci (129 unit, hanya 12 positif).

**Tidak boleh:**
- opini publik Indonesia atau seluruh pengguna Threads;
- distribusi sentimen "seluruh percakapan MBG" (reaksi tanpa kata MBG tidak masuk korpus);
- bahwa semua 3.413 unit membahas alokasi (hanya ±53% menurut audit);
- label AI atau penilaian audit AI sebagai ground truth manusia;
- sebab-akibat (mis. lonjakan 30 September "disebabkan" peristiwa tertentu; asosiasi topik–sentimen bukan kausal);
- kelengkapan koleksi (log/checkpoint akhir tidak ada).

## 3. Pernyataan wajib (integritas akademik dan etika)

- **Penggunaan AI.** Kode dan dokumentasi ditulis dengan bantuan asisten AI; audit relevansi dinilai dua penilai AI; anotasi sentimen oleh tiga agen AI; nama topik dan aspek oleh satu pembaca AI. Contoh kalimat: *"Penilaian relevansi dan label sentimen dalam studi ini dihasilkan oleh penilai AI dan tidak divalidasi oleh penilai manusia."*
- **Privasi.** Konten publik; `author_hash` adalah pseudonim bergaram, bukan anonimitas pasti; teks post, permalink, dan data per unit tidak dibagikan; di laporan hanya agregat (dan contoh yang telah ditinjau privasinya, tanpa username/tautan).
- **Platform dan etika** di bagian dataset: akun login manusia, jeda acak 3–7 detik, tanpa menembus tantangan login; rujuk AoIR Internet Research Ethics 3.0 (TK2 [16]).

**Ketentuan mentor untuk LLM pada analisis sentimen** (disampaikan lewat chat): LLM boleh dipakai, tetapi (1) **prompt harus dijelaskan**, (2) **output prompt harus divalidasi**, (3) **beberapa metode dibandingkan**. Pemenuhannya: prompt, desain, dan lapisan validasi otomatis di [tk3_prompts.md](tk3_prompts.md) (templat prompt masuk lampiran); validasi manusia oleh empat anggota tim dan perbandingan metode di [tk3_validation_protocol.md](tk3_validation_protocol.md) (**belum dijalankan**; sebelum selesai, kalimat contoh di atas tetap berlaku dan label disebut label AI).

## 4. Peta ke struktur laporan (template §4) dan sumber bukti

| Bagian (kata) | Isi yang harus ada | Sumber bukti | Status |
|---|---|---|---|
| Judul & abstrak (10–20 / 150–250) | masalah, data, metode, temuan, kontribusi | tulis terakhir | tunda |
| Pendahuluan (500–700) | latar, RQ, celah, justifikasi Threads, pendekatan, kontribusi | TK2 §1 (RQ dan celah di §1 di atas) | ambil dari TK2 |
| Tinjauan pustaka (500–700) | sintesis, bukan daftar ringkasan | TK2 §2 dan §10 di bawah | ambil dari TK2, perbarui |
| Dataset & metodologi (800–1.000) | sumber, periode, jumlah baris, atribut, pra-pemrosesan, isu kualitas; anotasi, model, topik, sintesis, parameter, evaluasi | §5–§6; `docs/preprocessing_protocol.md`, [tk3_annotation.md](tk3_annotation.md), [tk3_plan.md](tk3_plan.md), `metadata/*.json` | **bahan siap** |
| Hasil (800–1.000) | deskriptif, hasil metode, visualisasi, evaluasi, per RQ | §1, §7, §9; [tk3_topic_review.md](tk3_topic_review.md); [tk3_error_analysis.md](tk3_error_analysis.md) | **bahan siap** |
| Diskusi (700–900) | tafsir, jawaban RQ, bandingkan pustaka, hasil mengejutkan, implikasi, batasan, penjelasan alternatif | §1, §8; [tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md) | tulis |
| Penutup (200–300) | ringkasan; **tanpa hasil baru** | | terakhir |
| Lampiran | konfigurasi model, rincian evaluasi, dokumentasi pra-pemrosesan | `docs/`, `metadata/` | |

## 5. Ringkasan metode (untuk Dataset & metodologi)

| Tahap | Metode | Parameter dan evaluasi |
|---|---|---|
| Pengumpulan | Selenium, 12 kueri (`keywords.txt`), pencarian Recent/Top dan reply crawl, 3–30 Sep 2026 | 9.368 unit unik |
| Preprocessing `pp3` | flag bot, kampanye, akun repetitif, duplikat, teks kosong; aturan relevansi (teks sendiri menyebut MBG/BGN); teks model format IndoBERTweet | 3.413 unit; aturan dipilih lewat audit baca (n = 60 per kelompok) |
| Anotasi | 1.411 unit dibaca dalam dua putaran (putaran 2 ditarik seed oleh `sample`); tiga agen AI (`literal`, `contextual`, `skeptical`), pedoman `tk3_v2`, label positif/negatif/netral atau disisihkan; konsensus 2-dari-3 | 25% korpus = 853 unit; κ Fleiss 0,865; penyisihan 15,5%; audit baca ulang positif 82,3% dikonfirmasi |
| Sentimen | fine-tune IndoBERTweet (`indolem/indobertweet-base-uncased`), kerugian berbobot kelas, 3 laju belajar × 3 seed, ansambel 3 seed | split 70/15/15 per thread/penulis/duplikat; pemilihan di validation; test sekali |
| Topik | BERTopic (embedding MiniLM multibahasa, UMAP, HDBSCAN, c-TF-IDF), grid 5 × 2 × 3 seed, aturan pemilihan tetap (NPMI) | min_topic_size 80, n_neighbors 15; 9 topik, outlier 29,2%, ARI 0,40 |
| Sintesis | gabung per `unit_id`; tabel topik × sentimen, Cramér's V (CI bootstrap per thread), subset pemeriksa | 6 subset; unit outlier dikeluarkan dari asosiasi |
| Evaluasi lanjutan | analisis kesalahan validation (satu pembaca AI); sensitivitas unit kampanye | tahap 07 dan 08 |

## 6. Bahan "Persiapan dan Penilaian Kualitas Data" (rubrik kriteria 1, 10 poin)

Rubrik tingkat tertinggi menuntut: isu kualitas dinilai sistematis, pra-pemrosesan dijelaskan, bukti bahwa data cocok untuk analisis, dan bias/batas dijelaskan. Semuanya sudah ada. Bahan rinci dan interpretasi per pemeriksaan: [tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md) Bagian A (21 pemeriksaan validitas, kelengkapan konteks, dampak penyaringan per kelompok, bias sampling).

**Funnel 9.368 → 3.413** (tabel/diagram aliran; gambar `tk3_01_funnel_pp3.svg`): teks kosong −81; tanpa kata −16; off-topic −5; duplikat teks −507 (→ 8.759); bot Meta AI −818; hashtag kampanye −1.079; penulis repetitif −100 (→ 6.762); teks sendiri tidak menyebut MBG −3.349 (→ **3.413**, 36,4% dari ekspor). Tiap langkah punya alasan di [preprocessing_protocol.md](preprocessing_protocol.md) §4.

**Menjustifikasi penyusutan** ("kenapa data berkurang banyak?"):
- Ekspor berisi 6.835 reply dari *reply crawl*; banyak tidak menyebut topik. Ekspor tidak pernah berarti "semua pembicaraan tentang MBG".
- Penyaringan **tidak memakai sentimen**; ia memakai ada-tidaknya kata MBG/BGN, sehingga tidak langsung membiaskan distribusi sentimen.
- 3.413 dokumen memadai untuk deskriptif, model sentimen, dan topik.
- Semua baris tetap di interim dengan flag; kelompok yang dikeluarkan dilaporkan sebagai temuan (818 balasan otomatis Meta AI; 1.354 unit berhashtag kampanye, 1.205 di antaranya pada 30 September).

**Bukti pemilihan aturan relevansi (audit baca)**, satu tabel: kelompok yang dipertahankan 53% (CI 41–65%) membahas alokasi; aturan "reply dengan induk MBG + kata petunjuk" 3% (dengan konteks 12%); reply relevan hanya lewat thread 0%. Kappa antar penilai 0,57–0,68. Nyatakan: penilai AI, n = 60 per kelompok, interval lebar.

**Bias dan batas data:** pencarian berbasis kata kunci dan antarmuka (12 kueri; urutan Top/Recent; batas crawl reply); pengguna Threads yang membahas MBG tidak mewakili warga; **konteks reply tidak lengkap** (74% parent dan 78% root tidak ada di data pada reply korpus final); lonjakan 30 September (324 unit, 9,5%; 22% pada `in_all`); teks berulang bisa sah (repost) maupun terkoordinasi; engagement sangat miring (59% tanpa like, median 0, p90 = 8).

## 7. Bahan Deskriptif (rubrik kriteria 2, 10 poin): korpus final (n = 3.413)

Sumber lengkap beserta interpretasi: [tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md) (Bagian A = §3.1, Bagian B = §3.2; 12 tabel dan 8 gambar di `reports/` dan `reports/figures/`).

| Ukuran | Nilai |
|---|---|
| Jenis unit | 2.434 reply, 791 post, 188 self-thread |
| `author_hash` unik / root thread unik | 2.823 / 2.430 (pseudonim, bukan jumlah orang) |
| Konsentrasi | penulis teratas 0,8%; 10 penulis teratas 2,9%; thread teratas 1,5%; 10 thread teratas 7,9% |
| Waktu | rata-rata ±122 unit/hari; puncak 30 Sep = 324, lalu 6 Sep = 224 dan 7 Sep = 189 |
| Teks | median 37 kata (teks model); 23 unit < 5 kata; 211 < 10 kata |
| Engagement | like: 58,7% nol, median 0, p90 8; balasan: 62% nol; repost: 91,8% nol; kutipan: 97,6% nol |
| Mode penemuan | `recent` 2.849, `reply_crawl` 509, `top` 55 |

Pilih ukuran yang relevan dengan RQ dan **interpretasikan**; rubrik: "bukan melaporkan setiap pengukuran statistik". Usulan: funnel, pola harian (dengan catatan cakupan), konsentrasi thread/penulis (korpus tidak didominasi segelintir akun), dan engagement miring sebagai alasan tidak memakai engagement sebagai bobot.

## 8. Batasan dan keputusan yang harus tertulis di Diskusi/Batasan

1. Hanya ±53% unit final membahas alokasi; sisanya menyebut MBG tetapi membahas pelaksanaan. Sentimen "netral" prediksi dapat memuat unit seperti itu.
2. Reply sebagai reaksi (opini tanpa kata MBG) tidak masuk korpus: pilihan konstruk, sikap terhadap alokasi tidak terbaca dari teks mereka (0% pada audit, bahkan dengan konteks).
3. Label sentimen adalah label AI dari satu keluarga model; kesepakatan tinggi antar agen bukan validasi. Pemilihan unit putaran 1 (926 dari 1.193 unit berlabel) tidak dapat direproduksi dengan skrip; hanya hasilnya yang terekam. Audit relevansi juga hanya memakai penilai AI (kappa 0,57–0,68).
4. Positif langka (79 berlabel; 12 di validation dan 12 di test): laporkan dukungan per kelas dan interval.
5. Penjelasan alternatif untuk lonjakan 30 September: cakupan pencarian dan kampanye berhashtag seragam, bukan hanya peristiwa.
6. Model sentimen: IndoBERTweet di-fine-tune pada 597 unit; macro-F1 validation 0,737, test 0,704 (CI 95% 0,57–0,81, 129 unit); F1 positif test 0,38 (recall 3 dari 12); hasil per seed bervariasi (test 0,67–0,77).
7. Sebaran teranotasi dan prediksi berbeda karena pengambilan sampel anotasi (semua positif dipertahankan); sebaran gabungan bukan prevalensi.
8. Topik: 9 topik dan 29% outlier; stabilitas antar-seed rendah (ARI 0,40); topik berbagi kosakata "mbg anggaran" dan batasnya tidak tajam; nama dan aspek ditetapkan satu pembaca AI.
9. Sentimen per topik: asosiasi sebagian besar mengikuti jenis unit (post vs reply); label prediksi dan topik sama-sama berasal dari teks; bukan sebab-akibat.
10. Kesalahan model: positif hanya 25% recall; tujuh dari sembilan positif yang salah adalah pembelaan berbentuk bantahan atas kritik; kritik tersirat lolos sebagai netral; keyakinan model tidak menandai kesalahan (14 dari 15 punya `max_prob` ≥ 0,6). Porsi positif prediksi kemungkinan terlalu rendah ([tk3_error_analysis.md](tk3_error_analysis.md)).
11. Unit kampanye: 1.068 unggahan bertagar `#jagaindonesia`/`#gizidanpendidikan` dikeluarkan; bergaya siaran, hampir seluruhnya post, 949 pada 30 September; diprediksi 99,8% netral. Bila disertakan, negatif 76,5% → 58,3% dan netral 18,1% → 37,6%; korpus utama lebih kritis daripada ruang percakapan penuh ([tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md)).
12. Unggahan berformat serupa dari banyak akun tanpa tagar kampanye (topik pagu vs kuliah gratis, 200 unit) tetap ada di korpus; tidak dibuktikan terkoordinasi.

## 9. Peta tabel dan gambar hasil (sumber angka)

| Isi untuk laporan | Berkas agregat | Catatan baca |
|---|---|---|
| Gerbang mutu dan audit anotasi | `tk3_03_annotation_v1_quality_gates.csv`, `_audit.csv` | label AI; κ tinggi bukan validasi |
| Data latih dan split | `tk3_03_annotation_v1_label_counts.csv`, `_set_aside_reasons.csv` | positif 79 (55/12/12) |
| Metrik model | `tk3_04_sentiment_v1_finetune_metrics.csv`, `_finetune_confusion.csv`, `_finetune_runs.csv` | test dibaca sekali; interval lebar |
| Ringkasan prediksi | `tk3_04_sentiment_v1_predictions_summary.csv` | `max_prob` positif prediksi rendah |
| Analisis kesalahan | `tk3_07_error_analysis_v1_by_class_type.csv`, `_confidence.csv`, `_categories.csv`; `figures/tk3_07_confusion_validation.svg`, `tk3_07_confusion_test.svg` | label acuan AI; satu pembaca AI; validation saja |
| Pemilihan topik | `tk3_05_topics_v1_bertopic_grid.csv`, `_bertopic_summary.csv` | aturan pemilihan tetap; ARI 0,40 |
| Topik terpilih (RQ2) | `tk3_05_topics_v1_topics.csv` (nama, aspek, ukuran, istilah), `_weekly_share.csv`, `topic_names_v1.json`; `figures/tk3_05_topic_prevalence.svg` | nama dan aspek = penilaian peneliti/AI; outlier 29% |
| Sebaran sentimen (RQ1) | baris "Semua unit" di `tk3_06_synthesis_v1_topic_sentiment.csv`; `figures/tk3_06_sentiment_by_source.svg` | tampilkan teranotasi, prediksi, gabungan; bukan prevalensi |
| Sentimen per topik dan aspek (RQ3) | `tk3_06_synthesis_v1_topic_sentiment.csv`, `_association.csv`; `figures/tk3_06_topic_sentiment_heatmap.svg` | deskriptif; bercampur dengan jenis unit (subset post saja dan reply saja) |
| Unit kampanye | `tk3_08_campaign_sensitivity_v1_distribution.csv`, `_profile.csv` | prediksi saja; bukan anotasi |
| Deskriptif dan audit data | `tk3_01_*`, `tk3_02_*`, `figures/tk3_01_*`, `tk3_02_*` | pilih yang relevan dengan RQ |

Gambar yang disarankan untuk laporan (caption mencantumkan n dan sumber label): funnel (`tk3_01_funnel_pp3`), pola harian (`tk3_02_daily_final_by_type`), prevalensi topik, peta panas topik × sentimen, confusion matrix test.

## 10. Pustaka

**Dari TK2 (sudah dipakai tim; periksa ulang rincian sebelum disitasi di laporan):** [7] Kayadu dkk. 2026 (BERTopic + IndoBERT, TikTok); [8] Sianturi 2025 (Frontiers in Communication); [9] Uska dkk. 2026 (sentimen alokasi anggaran MBG, X, IndoBERT); [10] Manao dan Mujiyono 2026; [11] Setiawan dkk. 2026 (IndoBERTweet + BERTopic, X); [12] Sultoni dkk. 2025; [13] Threads API; [14] Selenium; [15] Mitchell 2018; [16] AoIR Ethics 3.0; konteks kebijakan: [1]–[6] (SSGI 2024, Satriawan dan Nugroho 2025, berita pagu Rp240,2 triliun, berita keracunan). **Catatan:** DOI TK2 [11] sama dengan DOI [10]; perbaiki sebelum dipakai.

**Kandidat tambahan (dari pengetahuan umum, belum diperiksa terhadap sumbernya; jangan disitasi sebelum bibliografinya dipastikan dan sumbernya dibaca):**
- Koto, Lau, Baldwin (2021), IndoBERTweet (EMNLP 2021): alasan pemilihan model dan format masukan.
- Grootendorst (2022), BERTopic.
- Cohen (1960), Fleiss (1971) untuk kesepakatan antar penilai; Wilson (1927) untuk interval proporsi.
- Literatur *stance detection* / sentimen berbasis target (mis. SemEval-2016 Task 6) untuk menjustifikasi mengapa reply tanpa target tidak diberi label sentimen terhadap anggaran.
- Literatur anotasi berbantuan model bahasa untuk membingkai keterbatasan label AI.

## 11. Peta rubrik (100 poin) ke bukti

| # | Kriteria (bobot) | Bukti yang ada | Kekurangan |
|---|---|---|---|
| 1 | Persiapan & kualitas data (10) | funnel, flag, audit baca, manifest, protokol | tulis dampak tiap langkah |
| 2 | Deskriptif (10) | §7 | interpretasi dan kaitan dengan RQ |
| 3 | Metode substantif (15) | §5; `tk3_plan.md` §4–§6; skrip 03–06; konfigurasi dan seed di manifest | uraikan pilihan metode dengan alasan |
| 4 | Evaluasi & validasi (10) | audit relevansi, gerbang mutu anotasi, metrik model (validation/test, interval), grid topik, analisis kesalahan | pilih tabel dan gambar yang dipakai |
| 5 | Hasil & visualisasi (10) | §1 dan §9 | pilih gambar; caption dengan n |
| 6 | Interpretasi & diskusi (15) | §1, §8 | penjelasan alternatif |
| 7 | RQ–literatur (10) | §1 (pembanding), §10 | sintesis pustaka |
| 8 | Batasan, implikasi, etika (5) | §2–§3, §8 | bedakan bukti vs spekulasi |
| 9 | Reproduksibilitas (5) | manifest, `verify_manifest.py`, tes, README TK3, `ml_models.json`, `requirements-analysis.txt`, seed | tautkan repositori publik |
| 10 | Penulisan, pustaka, format (10) | | template, caption, ACM, PDF |

## 12. Daftar periksa akhir

- [ ] `python scripts/verify_manifest.py` dan `python -m unittest discover -s tests` lolos; jalankan ulang bila ada skrip/konfigurasi diubah.
- [ ] Setiap angka di laporan dapat dilacak ke berkas agregat di `reports/` atau `metadata/`; tidak ada angka dari ingatan.
- [ ] Pernyataan penggunaan AI, etika, dan batas klaim (§2–§3) tertulis; semua tabel hasil menyebut apakah label dari anotasi atau prediksi.
- [ ] Penyimpangan dari rencana TK2 (§1) dinyatakan.
- [ ] Denominator dan n tercantum pada setiap tabel/gambar; caption informatif; funnel lengkap ditampilkan.
- [ ] Tidak ada teks post, permalink, username, atau `author_hash` mentah di laporan atau lampiran.
- [ ] Penutup tidak memuat hasil baru; pustaka yang disitasi ada di daftar dan sebaliknya (ACM).
- [ ] Repositori publik hanya berisi kode, dokumen, dan agregat; `git status` bersih dari `data/`, `runs/`, `profiles/`, `output/`; tinjau riwayat Git sebelum dipublikasikan (riwayat lama mungkin memuat teks).
- [ ] PDF (bukan format lain), mengikuti template tanpa modifikasi, diunggah ke SCeLE sebelum tenggat.

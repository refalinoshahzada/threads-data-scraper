# Catatan penulisan laporan TK3

Dokumen kerja untuk menulis laporan; **bukan draf laporan**. Tenggat **2 Desember 2026, 23:59:59** (PDF wajib; selain PDF bernilai 0), 4.000–5.000 kata di luar referensi, template ACM dari SCeLE tidak boleh dimodifikasi, referensi format ACM, kode di repositori publik. Status: seluruh analisis (preprocessing `pp3`, anotasi, sentimen, topik, sintesis topik × sentimen) selesai dan terverifikasi; ditambah analisis kesalahan (tahap 07), tinjauan topik, dan sensitivitas unit kampanye (tahap 08); yang tersisa adalah persetujuan tim atas nama topik dan penulisan laporan ([tk3_plan.md](tk3_plan.md) §8). Sebelum mengutip angka, jalankan `python scripts/verify_manifest.py`.

## 1. Pesan inti dan batas klaim

RQ (dari TK1/TK2): **RQ1** distribusi sentimen positif/negatif/netral terhadap alokasi anggaran MBG/BGN 2027; **RQ2** tema diskusi dominan; **RQ3** hubungan tema dan sentimen.

**Boleh diklaim** (dengan bukti di repo): karakter dan bias sampel Threads yang menyebut MBG secara eksplisit; pola temporal dan engagement; bahwa korpus dipilih dengan aturan yang diuji lewat audit baca; hasil model terhadap label AI pada test terkunci (129 unit, hanya 12 positif).

**Tidak boleh diklaim:**
- opini publik Indonesia atau seluruh pengguna Threads;
- distribusi sentimen "seluruh percakapan MBG" (reaksi tanpa kata MBG tidak masuk korpus);
- bahwa semua 3.413 unit membahas alokasi (hanya ±53% menurut audit);
- label AI atau penilaian audit AI sebagai ground truth manusia;
- sebab-akibat (mis. lonjakan 30 September "disebabkan" peristiwa tertentu);
- kelengkapan koleksi (log/checkpoint akhir tidak ada).

### Cara menuliskan sampel anotasi

Data berlabel = **25% korpus siap pakai (853 dari 3.413 unit)** yang dianotasi tiga agen AI (positif, negatif, netral) dengan satu pedoman, dipakai untuk fine-tuning IndoBERTweet; 75% (2.560 unit) diberi label oleh model. Semua 79 positif dipertahankan dan negatif/netral dipotong acak, sehingga sebaran berlabel bukan prevalensi. Split 70/15/15 (train 597 / validation 127 / test 129; positif 55 / 12 / 12). Ketentuan, mutu, dan batas: [tk3_annotation.md](tk3_annotation.md).

## 2. Pernyataan wajib (integritas akademik dan etika)

- **Penggunaan AI.** Kode dan dokumentasi ditulis dengan bantuan asisten AI; audit relevansi dinilai dua penilai AI; anotasi sentimen oleh tiga agen AI. Rencana TK2 menyebut penilai manusia; perubahan ini diputuskan tim dan dinyatakan terbuka. Contoh kalimat: *"Penilaian relevansi dan label sentimen dalam studi ini dihasilkan oleh penilai AI dan tidak divalidasi oleh penilai manusia."*
- **Privasi.** Konten publik; `author_hash` adalah pseudonim bergaram, bukan anonimitas pasti; teks post, permalink, dan data per unit tidak dibagikan; di laporan hanya agregat (dan contoh yang telah ditinjau privasinya, tanpa username/tautan).
- **Platform dan etika** dijelaskan di bagian dataset: akun login manusia, jeda acak 3–7 detik, tanpa menembus tantangan login.

## 3. Peta ke struktur laporan (template §4) dan sumber bukti

| Bagian (kata) | Isi yang harus ada | Sumber bukti | Status |
|---|---|---|---|
| Judul & abstrak (10–20 / 150–250) | masalah, data, metode, temuan, kontribusi | tulis terakhir | tunda |
| Pendahuluan (500–700) | latar, RQ, justifikasi Threads, pendekatan, kontribusi | gunakan TK2 | ambil dari TK2 |
| Tinjauan pustaka (500–700) | sintesis, bukan daftar ringkasan | §8 | tulis |
| Dataset & metodologi (800–1.000) | sumber, periode, jumlah baris, atribut, pra-pemrosesan, isu kualitas; prosedur deskriptif, metode, parameter, evaluasi, tools | `docs/preprocessing_protocol.md`, `reports/funnel_pp3.csv`, `reports/flag_summary_pp3.csv`, `reports/relevance_audit_pp3.csv`, `metadata/*.json` | **bahan siap** |
| Hasil (800–1.000) | deskriptif, hasil metode, visualisasi, evaluasi, per RQ | §5 dan §10; [tk3_error_analysis.md](tk3_error_analysis.md); [tk3_topic_review.md](tk3_topic_review.md) | **bahan siap** |
| Diskusi (700–900) | tafsir, jawaban RQ, bandingkan pustaka, hasil mengejutkan, implikasi, batasan, penjelasan alternatif | §6, §10; [tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md) | tulis |
| Penutup (200–300) | ringkasan; **tanpa hasil baru** | | terakhir |
| Lampiran | konfigurasi model, rincian evaluasi, dokumentasi pra-pemrosesan | `docs/`, `metadata/` | |

## 4. Bahan "Persiapan dan Penilaian Kualitas Data" (rubrik kriteria 1, 10 poin)

Rubrik tingkat tertinggi menuntut: isu kualitas dinilai sistematis, pra-pemrosesan dijelaskan, bukti bahwa data cocok untuk analisis, dan bias/batas dijelaskan. Semuanya sudah ada.

Bahan rinci dan interpretasi per pemeriksaan ada di [tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md) Bagian A (21 pemeriksaan validitas, kelengkapan konteks, dampak penyaringan per kelompok, bias sampling).

**Funnel 9.368 → 3.413** (tampilkan sebagai tabel/diagram aliran; gambar `tk3_01_funnel_pp3.svg`): teks kosong −81; tanpa kata −16; off-topic −5; duplikat teks −507 (→ 8.759); bot Meta AI −818; hashtag kampanye −1.079; penulis repetitif −100 (→ 6.762); teks sendiri tidak menyebut MBG −3.349 (→ **3.413**, 36,4% dari ekspor). Tiap langkah punya alasan di [preprocessing_protocol.md](preprocessing_protocol.md) §4.

**Pernyataan kunci untuk menjustifikasi penyusutan** (pertanyaan yang pasti muncul: "kenapa data berkurang banyak?"):
- Ekspor berisi 6.835 reply dari *reply crawl*; banyak tidak menyebut topik. Ekspor tidak pernah berarti "semua pembicaraan tentang MBG".
- Penyaringan **tidak memakai sentimen**; ia memakai ada-tidaknya kata MBG/BGN, sehingga tidak langsung membiaskan distribusi sentimen.
- 3.413 dokumen memadai untuk deskriptif, model sentimen, dan topik.
- Bukan hanya dibuang: semua baris tetap di interim dengan flag; kelompok yang dikeluarkan dilaporkan sebagai temuan (818 balasan otomatis Meta AI; 1.354 unit berhashtag kampanye, 1.205 di antaranya pada 30 September).

**Bukti pemilihan aturan relevansi (audit baca)**, tampilkan sebagai satu tabel: kelompok yang dipertahankan 53% (CI 41–65%) membahas alokasi; aturan "reply dengan induk MBG + kata petunjuk" 3% (dengan konteks 12%); reply relevan hanya lewat thread 0%. Kappa antar penilai 0,57–0,68. Nyatakan: penilai AI, n = 60 per kelompok, interval lebar.

**Bias dan batas data:** pencarian berbasis kata kunci dan antarmuka (12 kueri; urutan Top/Recent; batas crawl reply); pengguna Threads yang membahas MBG tidak mewakili warga; **konteks reply tidak lengkap** (74% parent dan 78% root tidak ada di data pada reply korpus final); lonjakan 30 September (324 unit, 9,5%; 22% pada `in_all`); teks berulang bisa sah (repost) maupun terkoordinasi; engagement sangat miring (59% tanpa like, median 0, p90 = 8).

## 5. Bahan Deskriptif (rubrik kriteria 2, 10 poin) — karakteristik korpus final (n = 3.413)

**Sumber lengkap beserta interpretasi: [tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md)** (Bagian A = §3.1, Bagian B = §3.2; 12 tabel dan 8 gambar di `reports/` dan `reports/figures/`). Ringkasan angka:

| Ukuran | Nilai |
|---|---|
| Jenis unit | 2.434 reply, 791 post, 188 self-thread |
| `author_hash` unik / root thread unik | 2.823 / 2.430 (pseudonim, bukan jumlah orang) |
| Konsentrasi | penulis teratas 0,8%; 10 penulis teratas 2,9%; thread teratas 1,5%; 10 thread teratas 7,9% |
| Waktu | rata-rata ±122 unit/hari; puncak 30 Sep = 324, lalu 6 Sep = 224 dan 7 Sep = 189 |
| Teks | median 37 kata (teks model); 23 unit < 5 kata; 211 < 10 kata |
| Engagement | like: 58,7% nol, median 0, p90 8; balasan: 62% nol; repost: 91,8% nol; kutipan: 97,6% nol |
| Mode penemuan | `recent` 2.849, `reply_crawl` 509, `top` 55 |

Pilih ukuran yang relevan dengan RQ dan **interpretasikan**, jangan melaporkan semuanya (rubrik: "bukan melaporkan setiap pengukuran statistik"). Usulan: funnel, pola harian (dengan catatan cakupan), konsentrasi thread/penulis (menunjukkan korpus tidak didominasi segelintir akun setelah penyaringan), dan engagement miring sebagai alasan tidak memakai engagement sebagai bobot.

## 6. Keputusan dan risiko yang harus tertulis di Diskusi/Batasan

1. Hanya ±53% unit final membahas alokasi; sisanya menyebut MBG tetapi membahas pelaksanaan. Sentimen "netral" hasil prediksi dapat memuat unit seperti itu.
2. Reply sebagai reaksi (opini tanpa kata MBG) tidak masuk korpus; ini pilihan konstruk, bukan kelalaian: sikap terhadap alokasi tidak terbaca dari teks mereka (0% pada audit, bahkan dengan konteks).
3. Label sentimen adalah label AI dari satu keluarga model; kesepakatan tinggi antar agen bukan validasi. Audit baca relevansi juga hanya memakai penilai AI (kappa antar penilai 0,57–0,68).
4. Positif langka; evaluasi harus melaporkan dukungan per kelas, interval, dan analisis kesalahan.
5. Penjelasan alternatif untuk lonjakan 30 September: cakupan pencarian dan kampanye berhashtag seragam, bukan hanya peristiwa.
6. Model sentimen: IndoBERTweet (model bahasa khusus teks media sosial Indonesia) di-fine-tune pada 597 unit; macro-F1 validation 0,737, test 0,704 (CI 95% 0,57–0,81) dengan 129 unit dan hanya 12 positif; hasil per seed bervariasi (test 0,67–0,77).
7. Sebaran sentimen teranotasi dan prediksi berbeda karena pengambilan sampel anotasi (semua positif dipertahankan); sebaran gabungan bukan prevalensi.
8. Topik: 9 topik dan 29% outlier; stabilitas antar-seed rendah (ARI 0,40); topik berbagi kosakata "mbg anggaran" dan batasnya tidak tajam; nama topik ditetapkan oleh kami/AI setelah membaca istilah dan dokumen.
9. Sentimen per topik (RQ3): asosiasi topik–sentimen sebagian besar mengikuti jenis unit (post vs reply) dan bukan sebab-akibat; label prediksi dan topik sama-sama berasal dari teks.
10. Kesalahan model: positif hanya 25% recall; tujuh dari sembilan positif yang salah adalah pembelaan berbentuk bantahan atas kritik; kritik tersirat lolos sebagai netral; keyakinan model tidak menandai kesalahan (14 dari 15 punya `max_prob` ≥ 0,6). Porsi positif prediksi kemungkinan terlalu rendah. Pembacaan oleh satu pembaca AI pada 15 kesalahan validation ([tk3_error_analysis.md](tk3_error_analysis.md)).
11. Unit kampanye: 1.068 unggahan bertagar `#jagaindonesia`/`#gizidanpendidikan` dikeluarkan; bergaya siaran, hampir seluruhnya post, 949 pada 30 September; diprediksi 99,8% netral. Bila disertakan, negatif 76,5% → 58,3% dan netral 18,1% → 37,6%. Korpus utama karena itu lebih kritis daripada ruang percakapan penuh ([tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md)).
12. Unggahan berformat serupa dari banyak akun tanpa tagar kampanye (topik pagu vs kuliah gratis, 200 unit) tetap ada di korpus; tidak dibuktikan terkoordinasi.

## 7. Peta rubrik (100 poin) ke bukti

| # | Kriteria (bobot) | Bukti yang ada | Kekurangan |
|---|---|---|---|
| 1 | Persiapan & kualitas data (10) | funnel, flag, audit baca, manifest, protokol | tulis dampak tiap langkah |
| 2 | Deskriptif (10) | §5 | interpretasi dan kaitan dengan RQ |
| 3 | Metode substantif (15) | `tk3_plan.md` §4–§6; skrip 03–06; konfigurasi dan seed di manifest | uraikan pilihan metode dengan alasan |
| 4 | Evaluasi & validasi (10) | audit relevansi, gerbang mutu anotasi, metrik model (validation/test, interval), grid topik, tes | pilih tabel dan gambar yang dipakai (confusion matrix, kesalahan per kelas) |
| 5 | Hasil & visualisasi (10) | funnel, grafik deskriptif, `tk3_05_topic_prevalence.svg`, `tk3_06_*.svg` (sentimen per topik, sentimen menurut sumber label), tabel di §10 | pilih gambar yang dipakai; caption dengan n |
| 6 | Interpretasi & diskusi (15) | §6, §10 | penjelasan alternatif |
| 7 | RQ–literatur (10) | | sintesis pustaka (§8) |
| 8 | Batasan, implikasi, etika (5) | §1–§2, §6 | bedakan bukti vs spekulasi |
| 9 | Reproduksibilitas (5) | manifest, `verify_manifest.py`, tes, protokol, README TK3, `ml_models.json`, `requirements-analysis.txt`, seed | tautkan repositori publik |
| 10 | Penulisan, pustaka, format (10) | | template, caption, ACM, PDF |

## 8. Kandidat pustaka (harus dibaca dan diverifikasi sebelum disitasi)

Daftar ini dari pengetahuan umum dan **belum diperiksa terhadap sumbernya**; jangan disitasi sebelum bibliografi lengkapnya dipastikan dan sumbernya dibaca.
- Koto, Lau, Baldwin (2021), IndoBERTweet (EMNLP 2021): alasan pemilihan model dan format masukan.
- Grootendorst (2022), BERTopic, bila dipakai.
- Cohen (1960), Fleiss (1971) untuk kesepakatan antar penilai; Wilson (1927) untuk interval proporsi.
- Literatur *stance detection* / sentimen berbasis target (mis. tugas bersama stance di tweet, SemEval-2016 Task 6) untuk menjustifikasi mengapa reply tanpa target tidak diberi label sentimen terhadap anggaran.
- Literatur anotasi berbantuan model bahasa untuk membingkai keterbatasan label AI.
- Karya tentang sentimen berbahasa Indonesia dan opini terhadap kebijakan anggaran/program pemerintah (cari dan verifikasi sendiri).

## 9. Daftar periksa akhir

- [ ] `python scripts/verify_manifest.py` dan `python -m unittest discover -s tests` lolos; jalankan ulang bila ada skrip/konfigurasi diubah.
- [ ] Setiap angka di laporan dapat dilacak ke berkas agregat di `reports/` atau `metadata/`; tidak ada angka dari ingatan.
- [ ] Pernyataan penggunaan AI, etika, dan batas klaim (§1–§2) tertulis; semua tabel hasil menyebut apakah label dari anotasi atau prediksi.
- [ ] Denominator dan n tercantum pada setiap tabel/gambar; caption informatif; funnel lengkap ditampilkan.
- [ ] Tidak ada teks post, permalink, username, atau `author_hash` mentah di laporan atau lampiran.
- [ ] Penutup tidak memuat hasil baru; pustaka yang disitasi ada di daftar dan sebaliknya (ACM).
- [ ] Repositori publik hanya berisi kode, dokumen, dan agregat; `git status` bersih dari `data/`, `runs/`, `profiles/`, `output/`; tinjau riwayat Git sebelum dipublikasikan (riwayat lama mungkin memuat teks).
- [ ] PDF (bukan format lain), mengikuti template tanpa modifikasi, diunggah ke SCeLE sebelum tenggat.

## 10. Peta tabel dan gambar hasil (sumber angka)

| Isi untuk laporan | Berkas agregat | Catatan baca |
|---|---|---|
| Gerbang mutu dan audit anotasi | `tk3_03_annotation_v1_quality_gates.csv`, `_audit.csv`, `_label_counts.csv` | label AI; κ tinggi bukan validasi |
| Data latih dan split | `tk3_03_annotation_v1_label_counts.csv`, `_set_aside_reasons.csv` | positif 79 (55/12/12) |
| Metrik model | `tk3_04_sentiment_v1_finetune_metrics.csv`, `_finetune_confusion.csv`, `_finetune_runs.csv` | test dibaca sekali; interval lebar |
| Ringkasan prediksi | `tk3_04_sentiment_v1_predictions_summary.csv` | `max_prob` positif prediksi rendah |
| Analisis kesalahan | `tk3_07_error_analysis_v1_by_class_type.csv`, `_confidence.csv`, `_pairs.csv`, `_categories.csv`; `figures/tk3_07_confusion_validation.svg`, `tk3_07_confusion_test.svg` | label acuan AI; satu pembaca AI; validation saja |
| Pemilihan topik | `tk3_05_topics_v1_bertopic_grid.csv`, `_bertopic_summary.csv` | aturan pemilihan tetap; stabilitas ARI 0,40 |
| Topik terpilih (RQ2) | `tk3_05_topics_v1_topics.csv` (istilah dan ukuran), `_weekly_share.csv`, `topic_names_v1.json`; `figures/tk3_05_topic_prevalence.svg` | nama = penilaian tim/AI; outlier 29% |
| Sebaran sentimen (RQ1) | baris "Semua unit" di `tk3_06_synthesis_v1_topic_sentiment.csv`; `figures/tk3_06_sentiment_by_source.svg` | tampilkan teranotasi, prediksi, gabungan; bukan prevalensi |
| Sentimen per topik (RQ3) | `tk3_06_synthesis_v1_topic_sentiment.csv`, `_association.csv`; `figures/tk3_06_topic_sentiment_heatmap.svg` | deskriptif; bercampur dengan jenis unit (lihat subset post saja dan reply saja) |
| Unit kampanye | `tk3_08_campaign_sensitivity_v1_distribution.csv`, `_profile.csv` | prediksi saja; bukan anotasi |

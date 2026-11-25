# TK3 §3.1 dan §3.2: persiapan dan validasi data, serta analitika deskriptif

Dokumen ini merekam **hasil dan interpretasi** dua bagian awal tugas TK3 yang harus selesai sebelum anotasi dan pemodelan. Semua angka berasal dari berkas keluaran bermanifest; tidak ada yang ditulis dari ingatan.

| Bagian tugas | Skrip | Keluaran agregat | Manifest |
|---|---|---|---|
| §3.1 Persiapan dan validasi data | `analysis/01_data_audit_v1.py` | `reports/tk3_01_data_audit_v1_{schema,validity,completeness,filter_impact,sampling_bias}.csv`, `_summary.json`, `reports/figures/tk3_01_*.svg` | `metadata/analysis_01_data_audit_v1_manifest.json` |
| §3.2 Analitika deskriptif | `analysis/02_descriptive_v1.py` | `reports/tk3_02_descriptive_v1_*.csv` (12 tabel), `_summary.json`, `reports/figures/tk3_02_*.svg` (6 gambar) | `metadata/analysis_02_descriptive_v1_manifest.json` |

Menjalankan: `python analysis/01_data_audit_v1.py` lalu `python analysis/02_descriptive_v1.py`; memverifikasi: `python scripts/verify_manifest.py`; tes: `python -m unittest discover -s tests`. Kedua skrip membaca berkas yang hash-nya dicek terhadap manifest `pp3`, hanya menulis agregat (tanpa teks, permalink, atau `author_hash`), dan menghasilkan keluaran identik byte-per-byte bila dijalankan ulang (27 keluaran dibandingkan). Pembantu bersama: `analysis/tk3_common.py` (pemuat korpus + manifest) dan `analysis/tk3_charts.py` (grafik SVG tanpa dependensi).

---

# Bagian A. Persiapan dan validasi data (§3.1)

## A1. Struktur, variabel, tipe

Ekspor mentah beku: **9.368 baris × 17 kolom** (SHA-256 `95c2af37…`), satu platform (`threads`), tiga jenis unit (2.196 post, 6.835 reply, 337 self-thread). Seluruh 17 kolom sesuai tipe yang diharapkan dan **0 pelanggaran** pada: platform, jenis unit, ID (digit, unik), stempel waktu (UTC dan WIB terbaca), keempat metrik engagement (bilangan bulat tak negatif), `permalink` (https), `author_hash` (64-heksa), dan `search_mode`. Tabel: `tk3_01_data_audit_v1_schema.csv`.

## A2. Nilai hilang

| Kolom | Hilang | Penjelasan |
|---|---|---|
| `parent_id` | 2.196 (23,4%) | tepat sama dengan jumlah post: wajar (post tidak punya parent) |
| `root_id` | 1.787 (19,1%) | root diturunkan ulang di `thread_root_id` saat preprocessing |
| `matched_keywords` | 4.063 (43,4%) | tepat sama dengan unit `reply_crawl`: reply dikumpulkan dari thread, bukan dari kueri |
| `text` | 81 (0,9%) | 81 teks kosong; diperiksa pada halaman publik dan seluruhnya media tanpa caption; dikeluarkan |
| lainnya | 0 | |

Tidak ada nilai kosong pada engagement; bila ada, NULL tidak boleh diisi 0 (nol dan kosong adalah dua hal berbeda).

## A3. Duplikasi dan baris tidak valid

| Pemeriksaan | Jumlah | Penanganan |
|---|---:|---|
| ID ganda | 0 | pemeriksaan keras (run berhenti) |
| Teks kosong | 81 | `flag_text_missing`, di luar `in_all` |
| Tanpa kata setelah masking URL/mention | 16 | `flag_no_words` |
| "MBG 2027" tidak terkait (Malaysia) | 5 | `flag_offtopic` |
| Teks mentah identik dengan yang lebih awal | 476 | lihat di bawah |
| Teks model identik (huruf kecil, URL/mention dimasker) | 507 | `flag_dup_text`, satu salinan dipertahankan |
| Penulis sama mengulang teks yang sama | 149 | `flag_dup_same_author` |
| Di luar 3–30 September WIB; UTC ≠ WIB; waktu scrape sebelum waktu terbit | 0 | |

Pemeriksaan yang bukan aturan di preprocessing (platform, jenis unit, UTC/WIB, engagement, parent post, `author_hash`, `permalink`, kata kunci) **hanya diaudit di sini** dan semuanya 0 pelanggaran; bila ada pelanggaran, aturan baru perlu ditambahkan (kolom `handled_by` mencatat ini). Tabel: `tk3_01_data_audit_v1_validity.csv` (21 pemeriksaan; 6 dengan temuan, semuanya sudah tertangani).

## A4. Kelengkapan dan konsistensi

Konsistensi waktu dan ID lengkap (A1, A3). **Kelengkapan konteks adalah keterbatasan utama:**

| Kelompok | Unit | Parent tidak ada di data | Root tidak ada di data | Thread dengan root ada |
|---|---:|---:|---:|---:|
| Mentah | 9.368 | 39,5% | 42,0% | 2.196 dari 4.687 |
| `in_clean` | 6.762 | 32,6% | 34,2% | 803 dari 2.437 |
| **Final** | 3.413 | **74,1%** | **77,9%** | 796 dari 2.430 |

Korpus final justru **lebih miskin konteks** daripada data mentah: unit yang menyebut MBG sendiri sering membalas parent yang tidak ikut terkumpul. Konsekuensi: label sentimen reply harus dibaca dari teksnya sendiri, dan model tidak boleh bergantung pada konteks. Tabel: `tk3_01_data_audit_v1_completeness.csv`.

## A5. Dampak pra-pemrosesan dan penyaringan

Profil tiap kelompok yang dikeluarkan dibandingkan dengan korpus final (`tk3_01_data_audit_v1_filter_impact.csv`, gambar `tk3_01_funnel_pp3.svg`):

| Kelompok | n | Post | Reply | Median kata | 30 Sep | Penulis unik | Catatan |
|---|---:|---:|---:|---:|---:|---:|---|
| Semua unit | 9.368 | 23,4% | 73,0% | 25 | 24,0% | 6.880 | |
| Cacat/duplikat (keluar dari `in_all`) | 609 | 56,8% | 37,3% | 32 | 51,7% | 468 | setengahnya terbit 30 Sep |
| Bot Meta AI | 818 | 0% | 100% | 84,5 | 6,1% | **1** | satu akun, seluruhnya reply panjang |
| Kampanye | 1.079 | 97,6% | 0% | 40 | **88,7%** | 1.035 | posting seragam, hampir semua 30 Sep |
| Penulis repetitif | 100 | 3,0% | 97,0% | 12 | 0% | **1** | satu akun |
| Teks sendiri tidak menyebut MBG | 3.349 | 0,1% | 97,3% | **8** | 18,1% | 2.912 | 26,9% di bawah 5 kata |
| **Korpus final** | **3.413** | 23,2% | 71,3% | **37** | **9,5%** | 2.823 | |

Interpretasi: penyaringan terutama menyingkirkan (i) konten otomatis atau terkoordinasi yang menumpuk pada 30 September (bot, kampanye), dan (ii) reaksi pendek tanpa topik. Hasilnya korpus yang lebih "organik": penulis teratas turun dari 8,7% menjadi 0,8% unit, porsi `reply_crawl` turun dari 43,4% menjadi 14,9%, rasio hari puncak terhadap median hari turun dari 9,4 menjadi 2,8, median kata naik dari 25 menjadi 37. Engagement rata-rata naik (like rata-rata 22,5 → 53,6) karena yang tersisa lebih banyak posting asli, bukan karena penyaringan memakai engagement.

## A6. Potensi bias sampling dan keterbatasan

Tabel `tk3_01_data_audit_v1_sampling_bias.csv`, gambar `tk3_01_query_membership_raw.svg`:

- **Bias kueri.** Sampel dibentuk 12 kueri; kueri "MBG anggaran pendidikan" menangkap 28,4% unit mentah dan 34,9% korpus final, "MBG dana pendidikan" 12,4% → 25,8%. Pembingkaian pendidikan–anggaran mungkin sebagian dibentuk oleh kueri, bukan hanya oleh diskusi publik. Satu unit dapat cocok dengan beberapa kueri.
- **Cara penemuan.** Korpus final: `recent` 83,5%, `reply_crawl` 14,9%, `top` 1,6%. Urutan Recent dan batas crawl membentuk sampel; ini bukan sensus Threads.
- **Konsentrasi.** Hampir seluruh penulis hanya muncul sekali (87,8% di final); 10 thread teratas = 7,9% unit. Tidak ada konsentrasi yang membahayakan setelah penyaringan.
- **Waktu.** Lonjakan 30 September (24,0% data mentah; 9,5% final) dipengaruhi cakupan dan kampanye, bukan hanya aktivitas publik.
- **Keterbatasan umum** (dimuat di `_summary.json`): pengguna Threads yang membahas MBG tidak mewakili warga Indonesia; teks berulang bisa repost sah maupun koordinasi; aturan bot, kampanye, repetitif, dan relevansi adalah keputusan operasional; log/checkpoint akhir koleksi tidak ada sehingga kelengkapan semua pencarian tidak dapat dibuktikan.

## A7. Kesimpulan kesiapan data

Struktur, tipe, ID, waktu, dan engagement valid; semua masalah kualitas yang ditemukan (teks kosong, duplikat, off-topic, bot, kampanye, akun repetitif, reply tanpa topik) tercatat, dihitung dalam funnel, dan dikeluarkan dari korpus final dengan justifikasi dan bukti ([preprocessing_protocol.md](preprocessing_protocol.md)). **Dataset final (3.413 unit) siap untuk metode berikutnya, dengan tiga keterbatasan yang harus dinyatakan:** konteks reply tidak lengkap (74% parent hilang), bias kueri dan cara penemuan, serta hanya ±53% unit yang membahas alokasi (audit relevansi).

---

# Bagian B. Analitika deskriptif (§3.2)

**Pemilihan ukuran.** Rubrik meminta ukuran yang relevan dengan pertanyaan penelitian, bukan semua statistik. Dipilih: karakteristik dataset (RQ: siapa dan berapa), pola temporal (apakah diskusi terkonsentrasi pada waktu tertentu), karakteristik konten (RQ2: istilah dan hashtag yang mendahului pemodelan topik), pola engagement (apakah engagement layak dipakai sebagai bobot), dan struktur thread. **Tidak dipilih:** analisis jejaring pengguna (tidak dikumpulkan; hanya struktur reply thread yang dideskripsikan), *views* dan *shares* (tidak tersedia), analisis sebelum/sesudah peristiwa (tidak ada kalender peristiwa yang divalidasi).

## B1. Karakteristik dataset (n = 3.413)

`tk3_02_descriptive_v1_characteristics.csv`: 791 post, 2.434 reply, 188 self-thread; **2.823** `author_hash` unik (pseudonim, bukan jumlah orang), rata-rata 1,21 unit per penulis (median 1, maksimum 28, hanya 28 penulis dengan ≥ 5 unit); **2.430** thread, 2.087 di antaranya (86%) hanya diwakili satu unit, thread terbesar 51 unit. Total interaksi: 182.832 like, 10.341 hitungan balasan, 18.169 repost, 579 kutipan.

*Interpretasi:* korpus berisi banyak suara yang masing-masing sekali muncul, bukan percakapan panjang; analisis sentimen sebaiknya bertumpu pada teks unit, bukan pada urutan percakapan.

## B2. Pola temporal

`tk3_02_descriptive_v1_{daily,hourly,weekday}.csv`, gambar `tk3_02_daily_final_by_type.svg`, `tk3_02_hourly_final.svg`.

- Rata-rata ±122 unit per hari. **Puncak 30 September: 324 unit (9,5%)**, lalu 6 September (224) dan 7 September (189); hari terendah 27 September (45).
- Lonjakan 30 September didorong **posting**: 180 post, dibanding 5–45 post per hari pada hari lain.
- Puncak data mentah 17–19 dan 25 September (526, 532, 588, 473) **hampir seluruhnya hilang** di korpus final (117, 156, 133, 115). Kelompok `in_clean` masih tinggi pada hari-hari itu (464, 442, 472, 431), sehingga puncak itu berasal dari reply yang tidak menyebut MBG, bukan dari bot atau kampanye.
- Per jam (WIB): aktivitas terendah pukul 02–04 (25–46), naik mulai pukul 06 dan bertahan sekitar 155–212 per jam antara pukul 07 dan 22.
- Per hari dalam seminggu: Rabu tertinggi (634) karena 30 September jatuh pada hari Rabu.

*Interpretasi dan batas:* diskusi tampak lebih ramai pada awal bulan (6–7 September) dan pada hari terakhir periode. Penjelasan alternatif yang tidak dapat dibedakan di sini: cakupan pencarian dan crawl, dan unggahan terkoordinasi. **Tidak ada klaim sebab-akibat** terhadap peristiwa tertentu.

## B3. Karakteristik konten

`tk3_02_descriptive_v1_{terms,hashtags,lexical_indicators,length}.csv`, gambar `tk3_02_top_terms.svg`, `tk3_02_top_hashtags.svg`, `tk3_02_lexical_indicators.svg`. Frekuensi dihitung per dokumen (persen unit yang memuat istilah), setelah menghapus stopword (daftar 757 kata, MIT) dan kata kueri.

- **Istilah teratas** (di luar kata kueri): *program* 22,6%, *aja* 14,5%, *kopdes* 13,8%, *sekolah* 12,5%, *pemerintah* 12,0%, *kesehatan* 11,9%, *gak* 11,7%, *keracunan* 10,2%, *apbn* 9,8%, *bencana* 8,6%. **Bigram:** gizi nasional (87), gaji guru (65), juta mahasiswa (60), penerima manfaat (60), penanggulangan bencana (54), tata kelola (49).
- **Hashtag.** Di data mentah didominasi hashtag kampanye (`#jagaindonesia` 13,9%, `#gizidanpendidikan` 11,3%); di korpus final tidak ada. Teratas di final: `#mbg` 4,4%, `#bgn` 1,4%, `#makanbergizigratis` 1,3%, `#kuliahgratis` 1,2%.
- **Indikator leksikal** (bukan topik; satu unit dapat cocok dengan beberapa): pendidikan 62,3% (45,6% di mentah), efisiensi/pemangkasan 31,2% (16,0%), angka anggaran (triliun/miliar/Rp) 19,2%, utang/APBN/pajak 16,0%, keracunan/mutu makanan 13,0%, korupsi/transparansi 10,9%.
- **Panjang teks:** median 37 kata (post 45, reply 32, self-thread 50); hanya 0,8% di bawah 5 kata. Bahasa informal tampak (*aja, gak, nya, kalo*), yang relevan bagi model bahasa Indonesia media sosial.

*Interpretasi:* diskusi sering dibingkai sebagai **pertukaran prioritas anggaran**: MBG dibandingkan dengan pendidikan (gaji guru, kuliah gratis, sekolah), kesehatan, dan penanggulangan bencana, ditambah isu pelaksanaan (keracunan) dan tata kelola. "Kopdes" kemungkinan merujuk program koperasi desa (perlu diverifikasi dari sumber, jangan disimpulkan dari data ini saja). Ini **hipotesis tema** untuk pemodelan topik, bukan temuan tema. Catatan penting: bingkai pendidikan sebagian dibentuk kueri (A6).

## B4. Pola engagement

`tk3_02_descriptive_v1_{engagement,engagement_concentration,likes_bins}.csv`, gambar `tk3_02_likes_distribution.svg`.

- **Sangat miring ke nol:** 58,7% unit tanpa like (median 0, persentil 90 = 8), 62,0% tanpa balasan, 91,8% tanpa repost, 97,6% tanpa kutipan.
- **Sangat terkonsentrasi:** 1% unit teratas memegang **87,1%** seluruh like; 10 unit teratas 61,2%. Hanya 92 unit (2,7%) yang lebih dari 100 like.
- Post jauh lebih banyak berinteraksi daripada reply: rata-rata 157 like per post vs 24 per reply; maksimum 16.994 like.

*Interpretasi:* sebagian kecil posting viral menyerap hampir seluruh engagement. **Engagement tidak dipakai sebagai bobot** pada analisis sentimen atau topik karena akan menyerahkan hasil pada segelintir unit; ia dipakai deskriptif saja.

## B5. Struktur thread (pengganti analisis jejaring)

`tk3_02_descriptive_v1_thread_structure.csv`: dari 2.430 thread di korpus final, 2.087 berisi satu unit, 197 berisi dua, 104 berisi 3–5, 23 berisi 6–10, dan 19 lebih dari 10. Hanya **796 thread** yang root-nya ada di dataset (1.634 tidak; 791 unit final adalah root). Jejaring pengguna tidak dibangun karena tidak dikumpulkan dan tidak dibutuhkan untuk RQ.

*Interpretasi:* struktur percakapan di korpus ini dangkal dan terfragmentasi; ini menguatkan keputusan memperlakukan tiap unit sebagai satuan analisis mandiri.

## B6. Daftar gambar (usulan caption)

| Gambar | Caption (draf) |
|---|---|
| `tk3_01_funnel_pp3.svg` | Funnel penyaringan dari 9.368 unit mentah menjadi 3.413 unit korpus final |
| `tk3_01_query_membership_raw.svg` | Jumlah unit mentah per kueri pencarian; satu unit dapat cocok dengan beberapa kueri |
| `tk3_02_daily_final_by_type.svg` | Unit korpus final per hari (WIB) menurut jenis unit |
| `tk3_02_hourly_final.svg` | Unit korpus final menurut jam terbit (WIB) |
| `tk3_02_likes_distribution.svg` | Distribusi jumlah like per unit pada korpus final |
| `tk3_02_top_terms.svg` | Lima belas istilah paling sering (kata kueri dan stopword dibuang) |
| `tk3_02_top_hashtags.svg` | Hashtag paling sering pada korpus final |
| `tk3_02_lexical_indicators.svg` | Persentase unit yang cocok dengan indikator leksikal (bukan topik) |

Setiap gambar dan tabel di laporan wajib dibahas, bukan hanya diulang angkanya.

## B7. Keterbatasan khusus bagian deskriptif

1. Frekuensi istilah dan indikator leksikal bergantung pada daftar stopword dan pola yang dipilih; keduanya tercatat di manifest.
2. Kata kueri dibuang dari daftar istilah agar tidak mendominasi, tetapi isi korpus tetap dibentuk oleh kueri (A6).
3. `author_hash` adalah pseudonim; "penulis unik" bukan "orang unik".
4. Ringkasan temporal tidak menyatakan sebab: tidak ada kalender peristiwa yang divalidasi.

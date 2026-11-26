# Analisis kesalahan model sentimen (tahap 07)

Bahan untuk bagian Evaluasi dan Diskusi laporan. Skrip: `analysis/07_error_analysis_v1.py run`. Agregat: `reports/tk3_07_error_analysis_v1_*.csv`; gambar: `reports/figures/tk3_07_confusion_validation.svg` dan `tk3_07_confusion_test.svg`; manifest: `metadata/analysis_07_error_analysis_v1_run_manifest.json`. Data per unit (privat): `data/analysis/07_error_analysis_v1/` (`validation_errors.csv` dan `error_categories.csv`).

## 1. Cara kerja

- **Model:** ansambel IndoBERTweet tiga seed (tahap 04), label acuan = label anotasi AI. Jadi "kesalahan" berarti beda dengan label AI, bukan dengan kebenaran manusia.
- **Partisi:** semua kesalahan **dibaca pada validation** (127 unit), bukan test, agar apa yang dipelajari tidak ikut menyetel model. Test hanya ditampilkan sebagai confusion matrix dari evaluasi yang sudah dilakukan pada tahap 04.
- **Pembacaan kualitatif:** 15 unit yang salah diprediksi dibaca satu per satu oleh satu pembaca AI dan dikelompokkan ke empat kategori. Pengelompokan disimpan di `error_categories.csv`; skrip berhenti bila ada kesalahan tanpa kategori atau kategori tak dikenal. Kategori bersifat deskriptif, bukan label tambahan.

## 2. Ringkasan angka (validation, n = 127)

Akurasi **88,2%** (112 benar, 15 salah); macro-F1 0,737.

| Label anotasi | n | Salah | Tingkat salah | Diprediksi sebagai |
|---|---:|---:|---:|---|
| positif | 12 | 9 | **75,0%** | negatif 7, netral 2 |
| negatif | 81 | 4 | 4,9% | netral 4 |
| netral | 34 | 2 | 5,9% | negatif 2 |

Pada **test** (n = 129) polanya sama: dari 12 positif hanya 3 benar (8 menjadi negatif, 1 netral); dari 82 negatif 75 benar (6 menjadi netral); dari 35 netral 31 benar (4 menjadi negatif).

**Menurut jenis unit** (validation): post 6 salah dari 46 (13,0%), reply 8 dari 76 (10,5%), self-thread 1 dari 5. Rinciannya lebih informatif per kelas:

| Jenis unit | Positif salah | Negatif salah | Netral salah |
|---|---:|---:|---:|
| post | 3 dari 3 | 3 dari 15 | 0 dari 28 |
| reply | 6 dari 9 | 0 dari 64 | 2 dari 3 |
| self-thread | – | 1 dari 2 | 0 dari 3 |

Post netral (berita dan angka) hampir selalu benar, reply negatif tidak pernah salah, dan hampir semua positif salah, baik post maupun reply. Dukungan per sel kecil (beberapa sel hanya 2–3 unit), jadi pola ini indikatif.

## 3. Keyakinan model tidak menandai kesalahan

| `max_prob` | n | Salah | Tingkat salah |
|---|---:|---:|---:|
| < 0,6 | 3 | 1 | 33% |
| 0,6–0,8 | 9 | 2 | 22% |
| 0,8–0,9 | 35 | 5 | 14% |
| ≥ 0,9 | 80 | 7 | 9% |

Rata-rata keyakinan unit benar 0,90 dan unit salah 0,85. **14 dari 15 kesalahan punya keyakinan ≥ 0,6** dan 7 di atas 0,9, sehingga ambang keyakinan tidak dapat dipakai untuk menyaring prediksi yang salah. Implikasi untuk 2.560 unit yang diprediksi: kesalahan jenis yang sama tidak akan terlihat dari `max_prob`.

## 4. Kategori kesalahan (hasil pembacaan)

| Kategori | n | Benar → prediksi | Keterangan |
|---|---:|---|---|
| Dukungan ditulis sebagai bantahan atas kritik | 7 | positif → negatif | Unit mendukung program tetapi ditulis sebagai jawaban bagi pengkritik (membahas "dana pendidikan dipotong", "anggaran tidak dialihkan"). Kosakatanya sama dengan kritik, sehingga model membaca nada sengketa sebagai negatif. Enam reply dan satu post. |
| Kritik tersirat lewat fakta, angka, atau sindiran halus | 4 | negatif → netral | Penulis tidak memakai kata bernada negatif; kritik hanya terbaca dari penjajaran fakta (mis. hadiah turun sambil MBG jadi prioritas) atau daftar angka. Model memberi netral dengan keyakinan tinggi. |
| Pertanyaan atau penjelasan netral dengan kosakata kritik | 2 | netral → negatif | Reply yang bertanya spesifik atau menjelaskan dampak efisiensi, tetapi memuat "dipangkas", "anggaran pendidikan". |
| Berita/angka dengan sikap mendukung tersirat | 2 | positif → netral | Post berformat berita yang sikap mendukungnya hanya tersirat dari pilihan angka dan kerangka. Model memberi netral dengan keyakinan sangat tinggi (0,99). |

Contoh dalam bentuk parafrasa (tanpa kutipan, username, atau tautan): sebuah reply membantah tuduhan bahwa anggaran pendidikan dipotong untuk MBG dengan menyebut data bahwa yang dipotong adalah pos perjalanan dinas dan sejenisnya (dilabeli positif, diprediksi negatif); sebuah post menyebut hadiah olimpiade turun dari belasan juta menjadi tiga juta demi prioritas MBG (dilabeli negatif, diprediksi netral).

## 5. Tafsir dan implikasi

1. **Positif lemah karena bentuknya, bukan hanya karena sedikit.** Tujuh dari sembilan positif yang salah adalah pembelaan yang ditulis sebagai bantahan atas kritik. Model yang bersandar pada kosakata (pemotongan, pendidikan, dialihkan) tidak membedakan "mengkritik pemotongan" dari "membantah tuduhan pemotongan". Ini menjelaskan recall positif 25% dan mengapa porsi positif prediksi (4,1%) kemungkinan **terlalu rendah**.
2. **Negatif dan netral relatif andal**, tetapi kritik yang halus (sindiran, fakta) lolos sebagai netral; "netral" prediksi dapat memuat kritik tersirat, sehingga porsi negatif prediksi cenderung sedikit terlalu rendah.
3. **Kesalahan tidak dapat difilter dengan keyakinan** (§3). Sensitivitas dan interval, bukan ambang keyakinan, adalah cara menyatakan ketidakpastian.
4. **Dampak pada sentimen per topik:** kesalahan tersebar di hampir semua topik (terbanyak 4 dari 15 pada perdebatan dana pendidikan; 3 pada topik pagu vs kuliah gratis, yaitu post berita yang kritiknya tersirat atau dukungannya tersirat; 2 pada keracunan; 2 pada outlier). Kurang-hitung positif karena pembelaan berbentuk bantahan tidak khusus satu topik, sehingga persen positif per topik semuanya cenderung terlalu rendah.

## 6. Batasan yang harus ditulis

- Acuan adalah label AI; sebagian "kesalahan" mungkin kesalahan label (audit menunjukkan positif 2-dari-3 dan netral 2-dari-3 rapuh), bukan kesalahan model.
- Hanya 15 kesalahan pada validation dan dibaca oleh satu pembaca AI; kategori bersifat subjektif dan jumlah per kategori kecil.
- Hanya validation yang dibaca; kesalahan pada test tidak diperiksa unit demi unit (sengaja, agar test tetap terkunci).
- Tidak ada perbaikan model dari temuan ini (model tidak dilatih ulang).

## 7. Cara menulis di laporan

Satu tabel (kesalahan per kelas dan jenis unit, §2), satu gambar (confusion matrix validation dan test), satu paragraf kategori (§4) dan satu paragraf implikasi (§5, poin 1–3). Sebutkan bahwa pembaca satu AI, label acuan AI, dan hanya validation yang dibaca.

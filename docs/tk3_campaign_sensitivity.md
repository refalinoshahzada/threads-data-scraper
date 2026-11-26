# Sensitivitas: unit kampanye yang dikeluarkan (tahap 08)

Bahan untuk bagian Batasan dan Diskusi laporan. Skrip: `analysis/08_campaign_sensitivity_v1.py run`. Agregat: `reports/tk3_08_campaign_sensitivity_v1_{distribution,profile}.csv`; manifest: `metadata/analysis_08_campaign_sensitivity_v1_run_manifest.json`; prediksi per unit (privat): `data/analysis/08_campaign_sensitivity_v1/`.

## 1. Pertanyaan

Preprocessing membuang unit yang memuat tagar kampanye `#jagaindonesia` atau `#gizidanpendidikan` (1.354 unit bertanda; 1.079 lolos aturan lain dan benar-benar dibuang pada langkah itu). Jika unit tersebut bernada berbeda dari percakapan organik, membuangnya menggeser sebaran sentimen. Seberapa besar?

## 2. Himpunan yang diuji

Unit kampanye yang **tetap akan lolos** semua aturan lain (tidak duplikat, bukan akun bot, teksnya sendiri menyebut MBG/BGN): **1.068 unit**.

| Ukuran | Nilai |
|---|---:|
| Jumlah unit | 1.068 |
| Post / self-thread | 1.053 / 15 (tidak ada reply) |
| Terbit 30 September | 949 (88,9%) |
| Akun berbeda | 1.025 |
| Memuat `#jagaindonesia` / `#gizidanpendidikan` | 1.038 / 845 |

## 3. Isi unit kampanye (pembacaan)

Satu pembaca AI membaca 18 unit acak. Hampir semuanya adalah **unggahan bergaya siaran/penjelasan**, bukan opini organik: penjelasan bahwa MBG dan kuliah gratis tidak boleh dibandingkan mentah-mentah (sasaran dan hitungan berbeda), pemberitaan somasi KOSPI/MBG Watch yang menyebut kritik sebagai bagian dari demokrasi, penegasan bahwa pagu BGN 2027 adalah bukti komitmen negara, dan pemberitaan respons BGN atas kekhawatiran publik. Tidak satu pun menolak alokasi. Nadanya sebagian mendukung dan sebagian informatif. Bagian pembacaan ini bersifat deskriptif dan tidak dihitung.

## 4. Hasil

Label unit kampanye adalah **prediksi** ansambel IndoBERTweet tahap 04 (tidak dianotasi).

| Kelompok | n | Positif | Negatif | Netral |
|---|---:|---:|---:|---:|
| Unit kampanye | 1.068 | 0 (0,0%) | 2 (0,2%) | 1.066 (99,8%) |
| Korpus utama (dasar semua hasil) | 3.413 | 5,4% | 76,5% | 18,1% |
| **Korpus utama + unit kampanye** | 4.481 | 4,1% | **58,3%** | **37,6%** |

Keyakinan model pada unit kampanye sangat tinggi (rata-rata `max_prob` 0,97; 0,09% di bawah 0,6) karena format seragam.

## 5. Tafsir

1. **Besar pengaruhnya pada angka, kecil pada kesimpulan kualitatif.** Menyertakan unit kampanye menurunkan porsi negatif dari 76,5% menjadi 58,3% dan menggandakan netral (18,1% → 37,6%), tetapi negatif tetap mayoritas. Kesimpulan "percakapan organik didominasi negatif" bertahan; besarannya bergantung pada keputusan penyaringan.
2. **Arah bias penyaringan:** membuang unit kampanye membuat korpus **lebih kritis** daripada ruang percakapan penuh, karena yang dibuang bergaya siaran yang bernada informatif atau mendukung. Ini bias yang disengaja (konten tersinkronisasi bukan suara organik), tetapi harus dinyatakan.
3. **Model kemungkinan mengecilkan unsur positif pada unit kampanye.** Sebagian unit bernada mendukung tersirat (lihat kesalahan jenis "berita dengan sikap mendukung tersirat" di [tk3_error_analysis.md](tk3_error_analysis.md)); model yang dilatih pada unit organik memberi netral. Porsi positif 0% pada unit kampanye karena itu batas bawah, bukan estimasi.
4. **Tidak ada anotasi unit kampanye**, jadi angka §4 tidak setara dengan angka korpus utama (yang 853 unitnya dianotasi); perbandingan hanya indikatif.

## 6. Batasan

- Prediksi saja; pergeseran domain (teks seragam bergaya siaran vs data latih organik).
- Hanya sebaran sentimen; unit kampanye tidak diberi topik dan tidak dimasukkan ke sintesis topik × sentimen.
- Aturan kampanye (dua tagar) bersifat sementara; unggahan berformat serupa tanpa tagar tersebut tetap berada di korpus utama (terutama topik 4 di [tk3_topic_review.md](tk3_topic_review.md)).
- Pembacaan 18 unit tidak mewakili seluruh 1.068.

## 7. Cara menulis di laporan

Satu paragraf di Batasan: korpus utama tidak mencakup 1.068 unggahan bertagar kampanye yang dikeluarkan; unggahan itu bergaya siaran dan, menurut prediksi model, hampir seluruhnya netral; bila disertakan, porsi negatif turun dari 76,5% ke 58,3% dan netral naik ke 37,6%; negatif tetap mayoritas. Satu kalimat di Metodologi tentang alasan pengeluaran (konten tersinkronisasi, bukan opini organik).

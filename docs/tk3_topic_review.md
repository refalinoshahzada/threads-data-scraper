# Topik, aspek kebijakan, dan sentimen per topik (tahap 05–06)

Bahan untuk jawaban RQ2 (tema dominan) dan RQ3 (keterkaitan tema dan sentimen). Konfigurasi dan pemilihan: [tk3_plan.md](tk3_plan.md) §5; sintesis: §6. Nama dan aspek: `analysis/topic_names_v1.json` (satu-satunya sumber; skrip 05 dan 06 membacanya). Angka: `reports/tk3_05_topics_v1_topics.csv`, `tk3_05_topics_v1_weekly_share.csv`, `tk3_06_synthesis_v1_topic_sentiment.csv`.

## 1. Cara nama dan aspek ditetapkan

Dua lintasan oleh satu pembaca AI: (1) membaca 15 istilah teratas tiap topik; (2) membaca 10 unit per topik (5 berprobabilitas tertinggi dan 5 acak) dan memeriksa komposisi jenis unit. Nama kemudian disesuaikan dengan tujuan TK2: **tema atau aspek kebijakan dalam diskusi alokasi anggaran MBG 2027**. Tiap topik diberi nama pendek yang menyebut isu anggarannya, dan topik yang mengangkat isu anggaran yang sama dikelompokkan ke satu **aspek kebijakan** (enam aspek). **Nama dan aspek adalah penilaian peneliti/AI, bukan keluaran model**; mengubahnya cukup dengan menyunting berkas JSON lalu menjalankan ulang skrip 05 dan 06 (penugasan unit tidak berubah).

Peringatan umum: seluruh korpus membahas MBG dan anggaran, sehingga "mbg" dan "anggaran" muncul di hampir semua topik. Topik dibedakan oleh istilah pendamping (pendidikan, keracunan, triliun, bencana, efisiensi) dan oleh bentuk unit (post berita vs reply opini).

## 2. Topik dan sentimennya (3.413 unit; label gabungan anotasi dan prediksi)

| # | Topik | Aspek | n (%) | Jenis unit | Positif / negatif / netral (%) |
|---|---|---|---:|---|---|
| 0 | Prioritas anggaran: dana pendidikan dipakai untuk MBG | Prioritas antar sektor | 602 (17,6) | 83% reply | 9 / 85 / 6 |
| 1 | Pelaksanaan: keracunan dan kualitas MBG | Pelaksanaan dan efektivitas program | 392 (11,5) | 83% reply | 2 / 95 / 3 |
| 2 | Besaran pagu MBG/BGN 2027 dan pengesahan DPR | Besaran dan penetapan anggaran | 334 (9,8) | 50% post, 35% reply, 15% self-thread | 5 / 30 / 65 |
| 3 | Reaksi singkat bernada sindiran (banyak emoji) | Reaksi singkat tanpa argumen | 279 (8,2) | 91% reply | 7 / 92 / 1 |
| 4 | Besaran pagu BGN dibanding kuliah gratis (unggahan serupa) | Besaran dan penetapan anggaran | 200 (5,9) | 82% post | 2 / 13 / 86 |
| 5 | Sumber dana: efisiensi anggaran dialihkan ke MBG dan Kopdes | Sumber dana dan efisiensi | 168 (4,9) | 86% reply | 6 / 85 / 9 |
| 6 | Kritik umum: pemborosan APBN dan prioritas negara | Kritik umum dan penolakan | 161 (4,7) | 73% reply | 1 / 94 / 5 |
| 7 | Prioritas anggaran: dana bencana dipangkas demi MBG | Prioritas antar sektor | 154 (4,5) | 77% reply | 4 / 92 / 5 |
| 8 | Penolakan: seruan menghentikan MBG dan kritik ke pemerintah | Kritik umum dan penolakan | 128 (3,8) | 85% reply | 8 / 91 / 2 |
| −1 | Outlier (tanpa topik) | – | 995 (29,2) | – | 5 / 80 / 15 |

Persen dari `topic_sentiment.csv` (subset `all`, level `topic`); berkas itu juga memuat jumlah unit tiap sel dan sebaran untuk teranotasi saja, prediksi saja, post saja, reply saja, dan tanpa positif yang diperdebatkan. Outlier tidak masuk asosiasi dan peta panas.

## 3. Sentimen per aspek kebijakan

| Aspek | Topik | n | Positif / negatif / netral (%) | Post saja (n; % netral) | Reply saja (n; % negatif) |
|---|---|---:|---|---|---|
| Prioritas antar sektor | 0, 7 | 756 | 8 / 86 / 6 | 113; 20 | 621; 89 |
| Besaran dan penetapan anggaran | 2, 4 | 534 | 4 / 24 / **73** | 330; 89 | 134; 66 |
| Pelaksanaan dan efektivitas program | 1 | 392 | 2 / **95** / 3 | 54; 15 | 327; 98 |
| Kritik umum dan penolakan | 6, 8 | 289 | 4 / 93 / 4 | 48; 19 | 226; 95 |
| Reaksi singkat tanpa argumen | 3 | 279 | 7 / 92 / 1 | 22; 5 | 255; 92 |
| Sumber dana dan efisiensi | 5 | 168 | 6 / 85 / 9 | 16; 19 | 144; 90 |
| Tanpa topik (outlier) | – | 995 | 5 / 80 / 15 | 208; 50 | 727; 92 |

Bacaan: **aspek yang bersifat berita dan angka (besaran dan penetapan anggaran) didominasi netral, sedangkan semua aspek yang bersifat opini (prioritas antar sektor, pelaksanaan, sumber dana, kritik umum) 85–95% negatif.** Positif terbanyak ada pada prioritas antar sektor (8%), terutama topik dana pendidikan (9%), yang isinya pembelaan atas kritik. Pada reply saja, aspek besaran anggaran pun lebih negatif (66% negatif, 23% netral): netralnya aspek itu sebagian besar karena formatnya post berita, bukan karena pembaca netral.

## 4. Catatan per topik

- **0 Dana pendidikan.** Topik terbesar dan sumber unit positif terbanyak (56). Isinya perdebatan: pengkritik menyebut anggaran pendidikan dipotong untuk MBG, pembela membantah dengan data. Kosakata kedua kubu sama.
- **1 Keracunan.** Hampir semuanya reply negatif: kasus keracunan, kualitas makanan, korupsi dapur, dan usul mengalihkan dana ke pendidikan dan kesehatan. Ini isu pelaksanaan yang dikaitkan dengan anggaran lewat usul pengalihan dana.
- **2 Pagu dan DPR.** Campuran berita pengesahan pagu (kisaran Rp240 triliun), pertanyaan tentang angka, dan ulasan; satu-satunya topik dengan komposisi jenis unit seimbang.
- **3 Reaksi singkat.** Reply pendek dengan emoji tawa/tangis; sentimen jelas negatif tetapi isinya tipis. Kata kunci topik adalah emoji yang diubah menjadi teks.
- **4 Pagu vs kuliah gratis.** Unggahan hampir seragam (Rp240,2 triliun vs Rp93,7 triliun untuk kuliah gratis PTN), mayoritas post netral dengan nada penjelasan. Berasal dari banyak akun berbeda (1,13 unit per akun) dan mencapai 26% dari seluruh unit pada minggu terakhir. Pola ini mirip konten terkoordinasi tetapi **tidak dibuktikan**; tidak terkena aturan kampanye karena tidak memakai tagar kampanye ([tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md)).
- **5 Sumber dana dan efisiensi.** Argumen bahwa "efisiensi" sebenarnya pengalihan dana ke MBG dan Kopdes (termasuk dana desa dan tunjangan daerah); sebagian reply pembela yang menjelaskan sumber dana.
- **6 Kritik umum.** Kumpulan kritik luas: pemborosan, korupsi, ekonomi, bencana, pendidikan. Tumpang tindih kuat dengan topik 8.
- **7 Dana bencana.** Pemangkasan anggaran BNPB/BMKG dan mitigasi demi MBG; terdapat beberapa unit bantahan pemerintah yang ikut masuk.
- **8 Penolakan.** "Stop MBG", serangan pada pendukung/buzzer dan pemerintah, tuntutan pengalihan dana; sering menyebut guru. Tumpang tindih dengan topik 6.
- **Outlier.** Unit pendek, bercampur topik, atau menyentuh isu lain (stunting, ekonomi umum). Dilaporkan apa adanya.

## 5. Pola mingguan (`weekly_share`: persen unit per minggu ISO; W36 = 3–6 Sep, W40 = 28–30 Sep, keduanya parsial)

| Minggu | Pagu/DPR | Keracunan | Dana pendidikan | Dana bencana | Sumber dana | Pagu vs kuliah gratis |
|---|---:|---:|---:|---:|---:|---:|
| W36 (n = 620) | 7,7 | 14,8 | 13,2 | 8,6 | 7,3 | 1,4 |
| W37 (n = 758) | 7,5 | 14,6 | 18,9 | 7,3 | 5,5 | 0,4 |
| W38 (n = 815) | 12,0 | 9,7 | 17,3 | 3,1 | 5,6 | 1,4 |
| W39 (n = 728) | 8,9 | 9,9 | 26,1 | 1,1 | 3,3 | 6,6 |
| W40 (n = 492) | 13,4 | 7,7 | 9,4 | 2,6 | 2,2 | **26,2** |

Keracunan, dana bencana, dan sumber dana memudar sepanjang bulan; perdebatan dana pendidikan memuncak pada W39; topik pagu-vs-kuliah-gratis melonjak pada minggu terakhir, bertepatan dengan lonjakan 30 September. Penyebabnya tidak diuji (cakupan pencarian dan unggahan serupa dapat berperan).

## 6. Batasan

- Topik tidak stabil (ARI antar-seed 0,40) dan 29% unit tidak bertopik; batas antar topik tidak tajam, terutama 6 dan 8.
- Sembilan topik dan enam aspek adalah satu dari beberapa pembagian yang masuk akal; aspek adalah pengelompokan manual.
- Tidak semua topik membahas alokasi secara langsung: topik 1 (pelaksanaan) dan 3 (reaksi singkat) menyentuh anggaran secara tidak langsung (konsisten dengan temuan audit bahwa ±53% unit membahas alokasi).
- Persen sentimen per topik memakai label gabungan anotasi dan prediksi; label prediksi dan topik sama-sama diturunkan dari teks, dan sebaran teranotasi bukan prevalensi ([tk3_plan.md](tk3_plan.md) §6).
- Nama dan aspek dibuat satu pembaca AI; perlu persetujuan tim.

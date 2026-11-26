# Tinjauan topik dan nama topik (tahap 05–06)

Bahan untuk bagian topik dan sentimen per topik di laporan. Konfigurasi dan pemilihan: [tk3_plan.md](tk3_plan.md) §5; sintesis: §6. Nama topik: `analysis/topic_names_v1.json` (satu-satunya sumber nama; skrip 05 dan 06 membacanya). Angka: `reports/tk3_05_topics_v1_topics.csv`, `tk3_05_topics_v1_weekly_share.csv`, `tk3_06_synthesis_v1_topic_sentiment.csv`.

## 1. Cara nama ditetapkan

Dua lintasan oleh satu pembaca AI: (1) membaca 15 istilah teratas tiap topik; (2) membaca 10 unit per topik (5 berprobabilitas tertinggi dan 5 acak) lalu memeriksa komposisi jenis unit dan sentimennya. Nama yang tidak sesuai dengan unit diganti; topik 0, 1, 2, 3, 4, 5, 6, 8 dikoreksi pada lintasan kedua. **Nama adalah penilaian peneliti/AI, bukan keluaran model**, dan perlu disetujui anggota tim sebelum dipakai; mengubah nama cukup dengan menyunting berkas JSON lalu menjalankan ulang skrip 05 dan 06 (penugasan unit tidak berubah).

Peringatan umum: seluruh korpus membahas MBG dan anggaran, sehingga "mbg" dan "anggaran" muncul di hampir semua topik. Topik dibedakan oleh istilah pendamping (pendidikan, keracunan, triliun, bencana, efisiensi) dan oleh bentuk unit (post berita vs reply opini).

## 2. Ringkasan topik (3.413 unit; sentimen = label gabungan anotasi dan prediksi)

| # | Nama | n (%) | Jenis unit | Positif / negatif / netral (%) |
|---|---|---:|---|---|
| 0 | Perdebatan dana pendidikan dipakai untuk MBG | 602 (17,6) | 83% reply | 9 / 85 / 6 |
| 1 | Keracunan MBG dan kritik pelaksanaan | 392 (11,5) | 83% reply | 2 / 95 / 3 |
| 2 | Besaran pagu MBG/BGN 2027 dan pengesahan DPR | 334 (9,8) | 50% post, 35% reply, 15% self-thread | 5 / 30 / 65 |
| 3 | Komentar pendek bernada sindiran, banyak emoji | 279 (8,2) | 91% reply | 7 / 92 / 1 |
| 4 | Pagu BGN dibanding kuliah gratis (unggahan berformat serupa) | 200 (5,9) | 82% post | 2 / 13 / 86 |
| 5 | Efisiensi anggaran sebagai pengalihan dana ke MBG dan Kopdes | 168 (4,9) | 86% reply | 6 / 85 / 9 |
| 6 | Kritik umum: pemborosan APBN dan prioritas negara | 161 (4,7) | 73% reply | 1 / 94 / 5 |
| 7 | Pemangkasan anggaran bencana demi MBG | 154 (4,5) | 77% reply | 4 / 92 / 5 |
| 8 | Seruan menghentikan MBG dan kritik langsung ke pemerintah | 128 (3,8) | 85% reply | 8 / 91 / 2 |
| −1 | Outlier (tanpa topik) | 995 (29,2) | – | 5 / 80 / 15 (tidak dimasukkan ke asosiasi dan peta panas) |

Persen sentimen per topik dari `topic_sentiment.csv` (subset `all`); berkas itu juga memuat jumlah unit tiap sel dan sebaran untuk post saja, reply saja, teranotasi saja, dan prediksi saja.

## 3. Catatan per topik

- **0 Dana pendidikan.** Topik terbesar dan sumber unit positif terbanyak (56). Isinya perdebatan: pengkritik menyebut anggaran pendidikan dipotong untuk MBG, pembela membantah dengan data. Kosakata kedua kubu sama.
- **1 Keracunan.** Hampir semuanya reply bernada negatif: kasus keracunan, kualitas makanan, korupsi dapur, dan usul mengalihkan dana ke pendidikan dan kesehatan.
- **2 Pagu dan DPR.** Campuran berita pengesahan pagu (kisaran Rp240 triliun), pertanyaan tentang angka, dan ulasan; satu-satunya topik dengan komposisi jenis unit seimbang.
- **3 Sindiran.** Reply pendek dengan emoji tawa/tangis; sentimen jelas negatif tetapi isinya tipis. Kata kunci topik adalah emoji yang diubah menjadi teks.
- **4 Pagu vs kuliah gratis.** Unggahan hampir seragam (Rp240,2 triliun vs Rp93,7 triliun untuk kuliah gratis PTN), mayoritas post netral dengan nada penjelasan. Berasal dari banyak akun berbeda (1,13 unit per akun) dan mencapai 26% dari seluruh unit pada minggu terakhir. Pola ini mirip konten terkoordinasi tetapi **tidak dibuktikan**; tidak terkena aturan kampanye karena tidak memakai tagar kampanye (lihat [tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md)).
- **5 Efisiensi.** Argumen bahwa "efisiensi" sebenarnya pengalihan dana ke MBG dan Kopdes (termasuk dana desa dan tunjangan daerah); sebagian reply pembela yang menjelaskan sumber dana.
- **6 Kritik umum.** Kumpulan kritik luas: pemborosan, korupsi, ekonomi, bencana, pendidikan. Tumpang tindih kuat dengan topik 8.
- **7 Bencana.** Pemangkasan anggaran BNPB/BMKG dan mitigasi demi MBG; terdapat beberapa unit bantahan pemerintah yang ikut masuk.
- **8 Seruan menghentikan.** "Stop MBG", serangan pada pendukung/buzzer dan pemerintah, tuntutan pengalihan dana; sering menyebut guru. Tumpang tindih dengan topik 6.
- **Outlier.** Unit pendek, bercampur topik, atau menyentuh isu lain (stunting, ekonomi umum). Dilaporkan apa adanya.

## 4. Pola mingguan (`weekly_share`: persen unit per minggu ISO; W36 = 3–6 Sep, W40 = 28–30 Sep, keduanya parsial)

| Minggu | Pagu/DPR | Keracunan | Dana pendidikan | Bencana | Efisiensi | Pagu vs kuliah gratis |
|---|---:|---:|---:|---:|---:|---:|
| W36 (n = 620) | 7,7 | 14,8 | 13,2 | 8,6 | 7,3 | 1,4 |
| W37 (n = 758) | 7,5 | 14,6 | 18,9 | 7,3 | 5,5 | 0,4 |
| W38 (n = 815) | 12,0 | 9,7 | 17,3 | 3,1 | 5,6 | 1,4 |
| W39 (n = 728) | 8,9 | 9,9 | 26,1 | 1,1 | 3,3 | 6,6 |
| W40 (n = 492) | 13,4 | 7,7 | 9,4 | 2,6 | 2,2 | **26,2** |

Keracunan, bencana, dan efisiensi memudar sepanjang bulan; perdebatan dana pendidikan memuncak pada W39; topik pagu-vs-kuliah-gratis melonjak pada minggu terakhir, bertepatan dengan lonjakan 30 September. Penyebabnya tidak diuji (cakupan pencarian dan unggahan serupa dapat berperan).

## 5. Batasan

- Topik tidak stabil (ARI antar-seed 0,40) dan 29% unit tidak bertopik; batas antar topik tidak tajam, terutama 6 dan 8.
- Pembagian ke sembilan topik adalah satu dari beberapa partisi yang masuk akal.
- Persen sentimen per topik memakai label gabungan; label prediksi dan topik sama-sama diturunkan dari teks ([tk3_plan.md](tk3_plan.md) §6).
- Nama dibuat satu pembaca AI; perlu persetujuan tim.

# Rencana TK3: alur, keputusan final, dan struktur

Dokumen ini menetapkan **alur kerja, keputusan yang sudah final, dan tata letak repo** untuk TK3. Ia bukan hasil dan bukan draf laporan. Tahap preprocessing sudah selesai ([preprocessing_protocol.md](preprocessing_protocol.md)); bahan penulisan laporan ada di [tk3_report_notes.md](tk3_report_notes.md).

## 1. Alur

```text
 data/raw (9.368, beku)
     │
 [preprocessing]  preprocess_v3.py (pp3)  ──►  korpus final 3.413 unit        ✔ selesai
     │
 [01 data audit]  TK3 §3.1: struktur, nilai hilang, duplikat, kelengkapan, dampak penyaringan, bias   ✔ selesai
     │
 [02 descriptive] TK3 §3.2: karakteristik, temporal, konten, engagement, struktur thread + gambar     ✔ selesai
     │
 [03 annotation]  label sentimen (positif/negatif/netral) dari tiga persona AI; split train/val/test
     │            (sebagian data latih = label yang sudah ada; lihat §3)
 [04 sentiment]   baseline TF-IDF+LR → fine-tune IndoBERTweet → evaluasi sekali di test → prediksi unit tak berlabel
     │
 [05 topics]      topik pada seluruh 3.413 unit (BERTopic; NMF/LDA pembanding)
     │
 [06 synthesis]   gabung per unit_id → RQ1, RQ2, RQ3 + sensitivitas
     │
 [report]         laporan PDF pada template
```

## 2. Keputusan final

| # | Keputusan | Konsekuensi yang wajib ditulis di laporan |
|---|---|---|
| 1 | Threads saja; 3–30 September 2026 WIB; satuan = satu post/reply/self-thread | tidak ada klaim lintas-platform atau populasi |
| 2 | **Korpus = `pp3` final, 3.413 unit** (teks sendiri menyebut MBG/BGN; tanpa bot, kampanye, repetitif, duplikat); 9.368 baris tetap di interim | aturan diuji dengan audit baca; hanya ±53% unit final membahas alokasi |
| 3 | Reply yang relevan hanya lewat thread **tidak** dianalisis (opsi A); bisa menjadi analisis tambahan terpisah bila waktu ada | opini bersifat reaksi kurang terwakili |
| 4 | Anotator = tiga persona AI (`literal`, `contextual`, `skeptical`), bukan manusia; pedoman `tk3_v2` | label AI, bukan ground truth; pernyataan penggunaan AI wajib |
| 5 | Tiga kelas sentimen: positif, negatif, netral. Tanpa skor keyakinan dan tanpa kelas "di luar sasaran"; unit yang tak dapat dilabeli **disisihkan** | tingkat penyisihan dan kesepakatan antar persona dilaporkan |
| 6 | Label hanya untuk melatih model; unit tak berlabel diprediksi model tiga kelas; relevansi diserahkan ke model (tanpa kelas "tidak relevan") | "netral" prediksi dapat memuat unit yang tidak membahas alokasi; proporsi positif prediksi dapat bias |
| 7 | Topik dimodelkan pada seluruh 3.413 unit; BERTopic utama, NMF/LDA pembanding | nama topik ditetapkan kita/AI; proporsi outlier dilaporkan |
| 8 | RQ3 = gabungan per `unit_id` (label anotasi untuk berlabel, prediksi untuk sisanya) | tiap tabel menyebut denominator dan membedakan anotasi vs prediksi |
| 9 | Test set dikunci: satu evaluasi per model final; model dipilih lewat validation | tanpa tuning pada test |
| 10 | Tanpa oversampling atau data sintetis untuk positif | F1 positif dilaporkan dengan dukungan dan interval |
| 11 | Split per komponen thread/penulis/duplikat (tidak ada kebocoran) | dibuktikan dengan tes |
| 12 | Sentimen: IndoBERTweet bila lingkungan memungkinkan; baseline TF-IDF+LR selalu dijalankan dan menjadi cadangan yang sah | |

## 3. Label yang sudah ada dan cara memakainya

Percobaan anotasi sebelumnya (di repo lain, pedoman `tk3_v2`) menghasilkan 895 unit berlabel jelas dengan ID yang sama (ekspor mentah identik, hash `95c2af37…`); **847** di antaranya berada di korpus `pp3` (negatif 535, netral 248, positif 64). Pilihan yang diusulkan, karena pedoman, persona, dan prosedurnya sama dengan yang akan dipakai di sini:

- **Default:** tahap 01 mengimpor suara asli ketiga persona untuk 847 unit itu (berkas dibawa beserta hash-nya), mengulang konsensus 2-dari-3 dan pemeriksaan skema pada korpus `pp3`, lalu membuat split baru. Tidak perlu memanggil anotator lagi.
- Bila tim memilih memulai anotasi dari nol, tahap 01 memakai prosedur yang sama (sampel kandidat → tiga persona → konsensus) pada `pp3`.

Yang **tidak** dibawa: kode, konfigurasi, dan struktur repo lama; hanya artefak suara (ID, keputusan persona, alasan) dan templat instruksi anotator yang dibutuhkan agar prosedurnya tercatat.

## 4. Tata letak dan penamaan (mengikuti gaya repo ini)

Aturan repo: skrip bernomor versi, konstanta di bagian atas, beberapa fungsi sederhana per skrip; iterasi baru = skrip baru; keluaran memakai tag; manifest di `metadata/`; agregat di `reports/`; data per unit di `data/` (privat).

```text
preprocessing/preprocess_v1..v3.py          # sudah ada
analysis/
    tk3_common.py, tk3_charts.py            # pembantu bersama (hash, manifest, grafik SVG)   ✔
    01_data_audit_v1.py                     # TK3 §3.1 persiapan dan validasi data           ✔
    02_descriptive_v1.py                    # TK3 §3.2 analitika deskriptif                  ✔
    03_annotation_v1.py                     # impor/konsensus/split label
    04_sentiment_v1.py                      # baseline, fine-tune, prediksi
    05_topics_v1.py                         # pemodelan topik
    06_synthesis_v1.py                      # RQ1-RQ3 + sensitivitas
scripts/
    audit_collection.py, audit_relevance_pp3.py, verify_manifest.py
data/analysis/<NN>_<tahap>_v1/              # PRIVAT: per-unit (label, split, prediksi, topik)
reports/<NN>_<tahap>_v1_*.csv               # agregat (boleh dikutip)
reports/figures/                            # gambar untuk laporan
metadata/analysis_<NN>_<tahap>_v1_manifest.json
docs/                                       # protokol, rencana, catatan laporan, pedoman anotasi
tests/                                      # satu berkas uji per skrip
requirements-analysis.txt                   # pustaka ML yang dipin (torch, transformers, bertopic, ...)
```

Setiap skrip analisis: memverifikasi hash masukan (korpus `pp3` dan keluaran tahap sebelumnya), menulis manifest dengan skema yang sama seperti `preprocessing_manifest_pp3.json` (`pipeline`, `input`, `parameters`, `software`, `counts`, `outputs`), tidak menimpa keluaran yang sudah ada (cocokkan hash lalu berhenti, atau gagal), dan dapat diverifikasi oleh `scripts/verify_manifest.py` (diperluas untuk beberapa input). Model dan embedding dipin dengan ID dan revisi; seed dicatat; satu baris per run nyata ditambahkan ke `experiments/experiment_log.csv`.

## 5. Urutan pekerjaan dan kriteria selesai

Setiap langkah selesai bila `python scripts/verify_manifest.py` dan seluruh tes lolos.

| Langkah | Pekerjaan | Selesai bila |
|---|---|---|
| 0. Persiapan dan deskriptif | §3.1 dan §3.2 selesai ([tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md)): 21 pemeriksaan validitas, funnel, dampak penyaringan, bias sampling; 12 tabel deskriptif dan 8 gambar | **selesai**; keluaran identik saat diulang, manifest lolos |
| 1. Anotasi | impor label (§3), konsensus, split train/val/test per komponen kebocoran dan penyeimbangan kelas; ringkasan keandalan | split tanpa kebocoran terbukti oleh tes; jumlah per kelas dan kappa antar persona tercatat |
| 2. Lingkungan ML | `requirements-analysis.txt` (torch CUDA, transformers, bertopic, sentence-transformers, dll.) dipin; ID dan revisi IndoBERTweet serta model embedding dipin; ukur panjang token | uji impor dan deteksi GPU lolos |
| 3. Sentimen: baseline | TF-IDF + regresi logistik berbobot kelas; hyperparameter di validation; evaluasi test sekali | confusion matrix, P/R/F1, macro-F1, dukungan, interval bootstrap + manifest + baris log |
| 4. Sentimen: IndoBERTweet | fine-tune (batch kecil, fp16 untuk GPU 4 GB, bobot kelas, beberapa seed); evaluasi test sekali; analisis kesalahan | metrik sebanding dengan baseline; model dipilih lewat validation |
| 5. Prediksi | probabilitas dan label untuk unit tak berlabel; unit berlabel bertanda `annotated` | baris = 3.413, ID unik, penanda sumber benar |
| 6. Topik | BERTopic + NMF/LDA; beberapa konfigurasi kecil; koherensi, keragaman, outlier, stabilitas antar seed; telaah istilah dan dokumen representatif | satu konfigurasi terpilih dengan justifikasi tertulis |
| 7. Sintesis | RQ1, RQ2, RQ3 (tabel silang topik × sentimen), sensitivitas (anotasi vs prediksi; `in_clean` sebagai pembanding; tanpa 30 September; konteks ada vs hilang) | setiap ID tepat sekali pada join; audit jumlah sebelum/sesudah join |
| 8. Pengemasan | README TK3 (struktur, dependensi, langkah, konfigurasi); `experiment_log`; tinjau `git status` | tidak ada berkas privat terlacak; dokumen terkini |
| 9. Laporan | tulis pada template mengikuti `tk3_report_notes.md`; verifikasi pustaka; ekspor PDF | daftar periksa akhir terpenuhi |

## 6. Aturan tetap

- Teks asli tidak diubah; data per unit tidak pernah dikomit (`data/` diabaikan Git).
- Mengubah skrip atau konfigurasi setelah sebuah tahap berjalan berarti **menjalankan ulang** tahap itu dan memeriksa hash keluaran; perubahan metode = skrip versi baru.
- Berkas suara asli anotator tidak boleh dihapus atau disunting.
- Test set tidak disentuh selain satu evaluasi per model final.
- Tidak ada teks post, permalink, username, atau `author_hash` mentah di laporan, lampiran, atau commit.
- Berkas usang atau tidak sesuai alur dihapus saat ditemukan, dan referensinya diperbaiki.

## 7. Risiko dan cadangan

| Risiko | Cadangan |
|---|---|
| GPU 4 GB atau unduhan model gagal | baseline TF-IDF + regresi logistik tetap metode sentimen yang sah, dinyatakan di laporan |
| Positif sedikit (64 di label yang ada; sekitar belasan di test) | dukungan dan interval dilaporkan; validasi silang berkelompok sebagai pelengkap; tanpa oversampling |
| Topik sulit diinterpretasi atau banyak outlier | bandingkan NMF/LDA; laporkan outlier apa adanya |
| Hanya ±53% unit final membahas alokasi | dinyatakan sebagai batasan; sensitivitas anotasi vs prediksi |
| Waktu terbatas | prioritas: deskriptif → baseline sentimen → topik → sintesis → laporan; IndoBERTweet bila ada waktu |

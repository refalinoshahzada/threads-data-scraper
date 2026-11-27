# Panduan rekan tim: konteks, keputusan, cara memperbarui, dan reproduksi (TK3)

Baca ini pertama setelah [README.md](../README.md). Dokumen ini merangkum **posisi pekerjaan sekarang, keputusan yang diambil beserta alasannya, cara memperbarui bagian tertentu, dan cara mereproduksi hasil**. Rincian tiap tahap ada di dokumen yang ditautkan.

## 1. Posisi sekarang

- **Selesai:** koleksi data, preprocessing `pp3`, audit dan deskriptif (01–02), anotasi AI (03), model sentimen (04), topik (05), sintesis topik × sentimen (06), analisis kesalahan (07), sensitivitas unit kampanye (08). Semua terverifikasi (`python scripts/verify_manifest.py`, `python -m unittest discover -s tests`).
- **Belum:** validasi manusia atas label AI oleh empat anggota tim dan perbandingan metode (ketentuan mentor; protokol di [tk3_validation_protocol.md](tk3_validation_protocol.md), prompt di [tk3_prompts.md](tk3_prompts.md)); laporan (PDF, template ACM, 4.000–5.000 kata, tenggat **2 Desember 2026, 23:59:59 WIB**). Bahan dan peta bukti: [tk3_report_notes.md](tk3_report_notes.md).
- **Hasil utama:** 3.413 unit korpus; sentimen gabungan negatif 76,5%, netral 18,1%, positif 5,4%; 9 topik (29,2% outlier) dalam 6 aspek kebijakan; asosiasi topik–sentimen kuat (Cramér's V 0,52) tetapi sebagian besar mengikuti jenis unit; model sentimen macro-F1 test 0,704 (positif lemah: recall 3 dari 12). Angka lengkap: [tk3_plan.md](tk3_plan.md) §4–§7.
- **Nama topik dan aspek** ditetapkan oleh asisten AI atas persetujuan pemilik repo agar sejalan dengan tujuan TK2; tim boleh mengubahnya (§4).

## 2. Alur

```text
koleksi (manusia + Selenium) → data/raw (9.368 unit, beku)
  → preprocess_v3.py → korpus 3.413 unit (data/processed) + semua unit ber-flag (data/interim)
      → 01 audit, 02 deskriptif
      → 03 sample → [3 agen AI menganotasi] → 03 run → 853 unit berlabel (25%) + split 597/127/129
          → 04 finetune → 04 predict → sentimen 3.413 unit (853 anotasi + 2.560 prediksi)
      → 05 topik (seluruh 3.413 unit; tidak memakai label)
      → 06 sintesis = topik × sentimen
      → 07 kesalahan model (validation), 08 sensitivitas unit kampanye
  → laporan
```

Peta data (berkas privat, pembuat, pemakai) dan daftar langkah yang dikerjakan **AI atau manusia di luar skrip** (anotasi, pembacaan ulang positif, nama topik, kategori kesalahan, audit relevansi) ada di [tk3_plan.md](tk3_plan.md) §3. Prinsipnya: **skrip hanya memuat yang dikerjakan sistem**; langkah AI/manusia dicatat di dokumentasi dan keluarannya di-hash sebagai masukan.

## 3. Keputusan dan alasan

| Keputusan | Alasan | Konsekuensi untuk laporan |
|---|---|---|
| Threads saja, 3–30 September 2026 | tujuan TK2: respons pascapemaparan RKA BGN 2027; mengisi celah sumber data selain X/TikTok | tidak mewakili publik |
| Korpus = unit yang **teksnya sendiri** menyebut MBG/BGN (3.413 dari 9.368); bot, kampanye, akun repetitif, duplikat, teks kosong dikeluarkan | audit baca: reply yang relevan hanya lewat thread tidak membahas alokasi (0%); aturan dipilih dari bukti, bukan sentimen | hanya ±53% unit membahas alokasi |
| Semua baris tetap di `data/interim` dengan flag | flag bersifat sementara; perlu sensitivitas | tahap 08 menguji unit kampanye |
| Label sentimen dari **tiga agen AI**, bukan manusia (menyimpang dari rencana TK2) | keterbatasan waktu/tenaga; tiga sudut pandang berbeda dengan satu pedoman; kontrol mutu (kappa, audit baca ulang) | label AI, bukan ground truth; wajib dinyatakan |
| Kelas: positif, negatif, netral; unit yang tidak dapat dilabeli **disisihkan** | menghindari memaksa label pada kasus ambigu; tidak ada kelas "tidak relevan" | netral prediksi dapat memuat unit di luar sasaran |
| Data berlabel = **25% korpus (853 unit)**: semua 79 positif dipertahankan, negatif/netral dipotong acak dari 1.193 unit berlabel jelas | keputusan tim; positif langka | sebaran berlabel bukan prevalensi |
| Split 70/15/15 per komponen thread/penulis/duplikat, bertingkat per kelas; **test dikunci** | mencegah kebocoran antar partisi | positif di validation dan test masing-masing 12 |
| Model sentimen: **hanya IndoBERTweet** (3 laju belajar × 3 seed, ansambel 3 seed) | model bahasa khusus teks media sosial Indonesia (TK2); baseline TF-IDF dibuang karena tidak diperlukan | interval kepercayaan lebar; positif lemah |
| Pemilihan hyperparameter di validation saja; test dievaluasi sekali; bobot kelas, tanpa oversampling | menghindari kebocoran ke test | — |
| Sisa 2.560 unit (75%) **diprediksi** model; unit teranotasi mempertahankan label anotasi | satu label per unit untuk sintesis | tabel selalu membedakan anotasi vs prediksi |
| Topik: BERTopic pada **seluruh 3.413 unit**; konfigurasi dipilih aturan tetap (5–20 topik di setiap seed, ≤ 40% outlier, NPMI tertinggi); NMF pembanding dibuang | topik tidak bergantung pada label; satu model utama cukup | stabilitas rendah (ARI 0,40), outlier 29% |
| Nama topik dan 6 aspek kebijakan disusun manual mengikuti RQ TK2 (`analysis/topic_names_v1.json`) | RQ2/RQ3 menanyakan tema/aspek kebijakan alokasi anggaran | penilaian peneliti/AI |
| Sintesis = topik × sentimen per `unit_id`, dengan subset pemeriksa (anotasi saja, prediksi saja, post saja, reply saja, tanpa positif yang diperdebatkan) | menjawab "bagaimana sentimen di tiap topik"; jenis unit membaurkan asosiasi | bukan sebab-akibat |
| Engagement tidak dipakai sebagai bobot | sangat miring (59% tanpa like) | — |

## 4. Cara memperbarui

Setiap skrip memverifikasi hash masukannya dan menulis manifest; mengubah sesuatu berarti menjalankan ulang tahap yang terdampak dan semua turunannya, lalu `python scripts/verify_manifest.py` (termasuk pemeriksaan rantai antar tahap) dan `python -m unittest discover -s tests`.

| Jika mengubah | Jalankan ulang (berurutan) |
|---|---|
| nama/aspek topik (`analysis/topic_names_v1.json`) | 05, 06 |
| suara agen AI, `verifier.csv`, atau `docs/annotation_guide.md` | 03 `run`, 04 `finetune`, 04 `predict`, 06, 07, 08 |
| unit putaran 2 / seed sampel | 03 `sample`, lalu anotasi ulang oleh agen AI, 03 `run`, dst. |
| pengaturan model sentimen (`04_sentiment_v1.py`) | 04 `finetune`, 04 `predict`, 06, 07, 08 (08 membaca bobot di `runs/`) |
| `error_categories.csv` (hasil baca kesalahan) | 07 |
| pengaturan topik (`05_topics_v1.py`) | 05, 06 (nama topik harus cocok dengan konfigurasi terpilih; skrip berhenti bila tidak) |
| `tk3_common.py` | semua tahap 01–08 (ia tercatat sebagai pembantu di setiap manifest) |
| `tk3_charts.py` | 01, 02, 05, 06, 07 |
| preprocessing | `preprocess_v3.py`, lalu semua tahap |

Perubahan **metode** (bukan sekadar parameter) = skrip versi baru (`_v2`). Keadaan yang sudah digantikan ditimpa, tidak disimpan sebagai catatan (lihat [AGENTS.md](../AGENTS.md)).

## 5. Reproduksi

**Prasyarat** (privat, tidak ada di Git; setiap berkas di-hash di manifest):
- `data/raw/threads_units_2026-09_v1.csv` (ekspor koleksi beku);
- `data/analysis/03_annotation_v1/votes/` (suara asli tiga agen AI, dua putaran, dan `verifier.csv`);
- `data/analysis/07_error_analysis_v1/error_categories.csv` (kategori hasil baca kesalahan);
- `data/interim/relevance_audit_pp3/` (berkas penilai audit relevansi);
- cache model Hugging Face sesuai `analysis/ml_models.json` (set `HF_HOME`; model dipin dengan revisi) dan GPU CUDA untuk 04 dan 05 (RTX 2050 4 GB).

**Langkah** (Windows, dari akar repo):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-analysis.txt
.venv\Scripts\python preprocessing\preprocess_v3.py
.venv\Scripts\python analysis\01_data_audit_v1.py
.venv\Scripts\python analysis\02_descriptive_v1.py
.venv\Scripts\python analysis\03_annotation_v1.py sample
.venv\Scripts\python analysis\03_annotation_v1.py run
.venv\Scripts\python analysis\04_sentiment_v1.py finetune
.venv\Scripts\python analysis\04_sentiment_v1.py predict
.venv\Scripts\python analysis\05_topics_v1.py run
.venv\Scripts\python analysis\06_synthesis_v1.py run
.venv\Scripts\python analysis\07_error_analysis_v1.py run
.venv\Scripts\python analysis\08_campaign_sensitivity_v1.py run
.venv\Scripts\python scripts\verify_manifest.py
.venv\Scripts\python -m unittest discover -s tests
```

Lama: `finetune` dan `05` masing-masing ±10 menit. Anotasi AI terjadi antara `sample` dan `run` dan tidak diulang (memanggil ulang model tidak dijamin menghasilkan suara yang sama).

**Yang sudah diverifikasi:** `sample` menghasilkan unit putaran 2 dan berkas anotator yang identik byte-per-byte dengan yang dipakai; menjalankan ulang `run`, `finetune`, `predict`, dan 05 menghasilkan berkas identik (hash sama; hanya durasi pelatihan di `finetune_runs.csv` berubah). Pelatihan GPU tidak dijamin identik di mesin lain; `predict` direproduksi persis dari probabilitas tersimpan.

**Keterbatasan reproduksi:** pemilihan 926 unit putaran 1 mendahului pipeline ini dan tidak dapat direproduksi dengan skrip (hanya hasilnya yang terekam); langkah AI/manusia tidak dapat dijalankan ulang oleh skrip; pembacaan 18 unit kampanye tidak direkam.

## 6. Aturan repositori

- Jangan commit `data/`, `runs/`, `profiles/`, `output/`, `state/`, `logs/`, `recon/`, `config_local.py`. Periksa `git status` sebelum commit; jangan push tanpa izin pemilik repo.
- Tidak ada teks post, permalink, username, atau `author_hash` mentah di laporan, lampiran, atau commit. Riwayat Git lama mungkin memuat teks; tinjau sebelum repositori dipublikasikan.
- Tes harus lolos sebelum commit. Komentar kode: satu baris penjelasan di bawah nama fungsi; tanpa komentar inline.
- Label sentimen (anotasi maupun prediksi) tidak pernah disebut ground truth manusia.

## 7. Peta dokumen

| Dokumen | Isi |
|---|---|
| [README.md](../README.md) | gambaran proyek, perintah, koleksi data |
| [tk3_plan.md](tk3_plan.md) | alur, keputusan, metode tiap tahap, hasil, peta data dan langkah non-skrip |
| [tk3_annotation.md](tk3_annotation.md), [annotation_guide.md](annotation_guide.md) | ketentuan anotasi AI, mutu, hasil; definisi label |
| [tk3_prompts.md](tk3_prompts.md) | prompt LLM (templat, persona, rancangan), lapisan validasi output |
| [tk3_validation_protocol.md](tk3_validation_protocol.md) | validasi manusia (4 orang), label akhir, perbandingan metode, jadwal |
| [preprocessing_protocol.md](preprocessing_protocol.md) | preprocessing dan audit relevansi |
| [tk3_data_audit_and_descriptive.md](tk3_data_audit_and_descriptive.md) | audit data dan deskriptif (01–02) |
| [tk3_topic_review.md](tk3_topic_review.md) | topik, aspek, sentimen per topik |
| [tk3_error_analysis.md](tk3_error_analysis.md), [tk3_campaign_sensitivity.md](tk3_campaign_sensitivity.md) | tahap 07 dan 08 |
| [tk3_report_notes.md](tk3_report_notes.md) | bahan penulisan laporan: jawaban RQ, batas klaim, peta bukti, pustaka |

# Threads MBG 2027: collection and preprocessing

Proyek Analitika Media Sosial UI ini mengumpulkan post dan reply Threads tentang anggaran Makan Bergizi Gratis (MBG) 2027, diterbitkan **3–30 September 2026 WIB**. RQ1 membahas sentimen, RQ2 tema, dan RQ3 hubungan keduanya. Repo ini menyiapkan data dan analisis TK3. **Korpus analisis = `pp3` (3.413 unit)**; anotasi AI, model sentimen (IndoBERTweet), pemodelan topik, dan sintesis topik × sentimen sudah dijalankan; laporan belum ditulis (rencana dan hasil: [docs/tk3_plan.md](docs/tk3_plan.md); bahan laporan: [docs/tk3_report_notes.md](docs/tk3_report_notes.md)).

## Alur singkat

1. **Koleksi**: `scraper.py` (Selenium + Chrome login) mencari 12 kueri di `keywords.txt`, meng-crawl reply, lalu menulis `output/threads_raw.csv` (17 kolom) dan `output/threads_dataset.csv` (6 kolom). Pengaturan dan perintah koleksi ada di bagian Scraper di bawah dan di `collection/config.py`.
2. **Pembekuan**: ekspor disalin ke `data/raw/` dan hash-nya dicatat di `metadata/`.
3. **Preprocessing**: `preprocessing/preprocess_v3.py` (iterasi 3) menambah flag, relevansi, dan teks model, lalu menulis **satu** dataset final untuk IndoBERTweet (`data/processed/`). `preprocess_v1.py` dan `preprocess_v2.py` adalah iterasi sebelumnya (keluarannya `pp1`/`pp2` tidak diubah). Protokol lengkap dan bukti: **[docs/preprocessing_protocol.md](docs/preprocessing_protocol.md)**. Bagian awal TK3 (§3.1 persiapan/validasi dan §3.2 deskriptif): `analysis/01_data_audit_v1.py` dan `analysis/02_descriptive_v1.py`; hasil dan interpretasi di **[docs/tk3_data_audit_and_descriptive.md](docs/tk3_data_audit_and_descriptive.md)**.

Data (teks, permalink, anotasi) bersifat privat dan **tidak** ada di repo publik; yang dipublikasikan hanya kode, dokumentasi, dan ringkasan agregat.

## Input privat

`data/raw/threads_units_2026-09_v1.csv` adalah ekspor beku 9.368 unit dengan 17 kolom, SHA-256 `95c2af37f13bbacbebff1a04c7ac311c6e972e2c5cb67ce64b85e3d882d728df`. Ini ekspor terstruktur, bukan observasi JSONL paling awal. Nama file di spesifikasi memiliki prefiks angka yang tidak ada pada file lokal; konstanta di [preprocessing/](preprocessing/) memakai nama lokal. `data/raw/threads_team_export_2026-09_v1.csv` adalah proyeksi enam kolom untuk tim, bukan input preprocessing. Data diperoleh melalui handoff privat.

## Menjalankan preprocessing (Windows)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python preprocessing\preprocess_v3.py
.venv\Scripts\python analysis\01_data_audit_v1.py        # TK3 3.1: audit persiapan dan validasi data
.venv\Scripts\python analysis\02_descriptive_v1.py       # TK3 3.2: analitika deskriptif + gambar
.venv\Scripts\python scripts\verify_manifest.py          # periksa ulang semua hash input/skrip/keluaran
.venv\Scripts\python -m unittest discover -s tests
```

Preprocessing dan tahap 01–02 tidak mengunduh model maupun melatih apa pun. Alurnya `data/raw` → `data/interim` → `data/processed`; masalah kualitas (bot, kampanye, akun repetitif, teks identik, teks kosong) hanya diberi flag sehingga analisis dapat dijalankan dengan (`in_all`) dan tanpa (`in_clean`) data tersebut. Teks model mengikuti format IndoBERTweet (`@USER`, `HTTPURL`, emoji jadi teks, negasi dipertahankan). Detail, iterasi, dan bukti: [protokol preprocessing](docs/preprocessing_protocol.md). Jejak reproduksi: manifest di `metadata/` dan `python scripts/verify_manifest.py`.

| Keluaran privat | Isi |
|---|---|
| `data/interim/threads_2026-09_pp1_*.csv`, `pp2_flagged.csv`, `pp3_flagged.csv` | Hasil antara tiap iterasi: semua 9.368 unit + semua flag (`pp3` menambah `relevance_basis`, `in_final`). |
| `data/processed/threads_2026-09_pp3_final.csv` | **Satu** dataset final TK3: **3.413 unit** yang teks sendirinya menyebut MBG/BGN dan lolos semua flag; kolom `text_model` dan metadata. (`pp2_final.csv`: 8.759 unit, iterasi sebelumnya.) |
| `reports/*_pp3.csv` | Funnel, ringkasan flag, teks kosong, dan `relevance_audit_pp3.csv` (hasil audit baca, agregat). |
| `metadata/preprocessing_manifest_pp3.json`, `relevance_audit_pp3_manifest.json` | Hash, parameter, versi library, commit git (tanpa teks). |

Run saat ini (`pp3`): **9.368 unit** → **8.759 `in_all`** → **6.762 `in_clean`** → **3.413 `in_final`** (teks sendiri menyebut MBG/BGN; aturan diuji dengan audit baca, lihat protokol); 818 balasan dari satu akun otomatis, 1.354 unit kampanye (1.205 pada 30 September), 100 unit dari satu akun repetitif, 507 salinan teks identik dibuang. Flag bersifat sementara, bukan bukti identitas atau koordinasi.

## TK3: anotasi, sentimen, topik, sintesis

Konteks, keputusan, cara memperbarui, dan reproduksi: [docs/handoff.md](docs/handoff.md).

Untuk perbandingan sentimen, lihat [hasil IndoBERTweet dan IndoBERT pada split yang sama](docs/tk3_sentiment_comparison.md).

Tahap berikut memerlukan paket ML (`pip install -r requirements-analysis.txt`, CUDA) dan dua model di cache lokal (`analysis/ml_models.json`; set `HF_HOME`). Di Windows torch harus dimuat sebelum pandas (sudah ditangani di skrip).

```powershell
.venv\Scripts\python analysis\03_annotation_v1.py sample     # unit putaran 2 yang dianotasi agen AI
.venv\Scripts\python analysis\03_annotation_v1.py run        # setelah anotasi AI: konsensus, 25% data berlabel, split
.venv\Scripts\python analysis\04_sentiment_v1.py finetune    # IndoBERTweet; lalu: predict
.venv\Scripts\python analysis\05_topics_v1.py run
.venv\Scripts\python analysis\06_synthesis_v1.py run
.venv\Scripts\python analysis\07_error_analysis_v1.py run       # analisis kesalahan model (validation)
.venv\Scripts\python analysis\08_campaign_sensitivity_v1.py run  # sensitivitas unit kampanye
```

Anotasi 25% korpus (853 unit) oleh tiga agen AI ([ketentuan dan hasil](docs/tk3_annotation.md), [pedoman label](docs/annotation_guide.md)); IndoBERTweet di-fine-tune pada 597 unit dan memberi label pada 2.560 sisanya; BERTopic memberi 9 topik + outlier pada seluruh 3.413 unit; tahap 06 menggabungkan topik dan sentimen (sentimen di tiap topik) di `reports/tk3_06_*` dan gambar di `reports/figures/`; tahap 07 menganalisis kesalahan model ([docs/tk3_error_analysis.md](docs/tk3_error_analysis.md)) dan tahap 08 menguji unit kampanye yang dikeluarkan ([docs/tk3_campaign_sensitivity.md](docs/tk3_campaign_sensitivity.md)); nama dan tinjauan topik di [docs/tk3_topic_review.md](docs/tk3_topic_review.md). Rencana, aturan pemilihan, dan hasil: [docs/tk3_plan.md](docs/tk3_plan.md); batasan untuk laporan: [docs/tk3_report_notes.md](docs/tk3_report_notes.md).

## Keputusan terbuka

Akun `80ac16d6…` diberi flag sebagai bot Meta AI karena 818 balasannya; identitasnya sudah dicek pada 3 permalink publik (halaman bernama Meta AI, @meta.ai); 114 dari 120 induk reply yang terkumpul men-tag @meta.ai dan jawaban muncul median 26 detik kemudian. 81 teks kosong sudah diperiksa pada halaman publik dan seluruhnya berisi media tanpa caption (satu halaman tidak tersedia), sehingga dikeluarkan. Berikutnya: menulis laporan TK3.

## Scraper

`scraper.py` adalah pintu masuk kompatibel ke `collection/scraper.py`. Untuk melanjutkan run akun A, pemilik repo harus memiliki salt asli dalam `config_local.py`, `state/`, dan `output/` dari handoff privat serta memeriksa fingerprint `6888537f`:

```powershell
.venv\Scripts\python scraper.py --profile account_a --keywords keywords.txt --resume
```

Login manual di Chrome. Jika exit code 2, baca log dan tunggu beberapa jam sebelum resume; jangan bypass challenge atau mengurangi jeda. Checkpoint/log final tidak ada di checkout ini, sehingga kelengkapan semua pencarian belum dapat dibuktikan. Kualitas data dan batasnya: [protokol preprocessing](docs/preprocessing_protocol.md) dan [audit data TK3](docs/tk3_data_audit_and_descriptive.md).

Data, laporan berisi teks, anotasi, profil, salt, log, dan output scraping tidak boleh di-commit. Riwayat Git lama mungkin masih memuat teks; lihat [bahan laporan TK3](docs/tk3_report_notes.md) §2 untuk catatan etika dan privasi.

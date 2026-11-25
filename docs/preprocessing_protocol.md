# Protokol preprocessing (iterasi `pp3`)

Dokumen ini menjelaskan **apa yang dilakukan `preprocessing/preprocess_v3.py`, mengapa, dan bukti di baliknya**. Versi sebelumnya (`preprocess_v1.py`, `preprocess_v2.py`) tetap ada dan tidak diubah; masing-masing menulis keluaran bertag `pp1`/`pp2`.

## 1. Tujuan dan keputusan akhir

Preprocessing menyiapkan **satu korpus analisis** untuk TK3 (sentimen terhadap alokasi anggaran MBG/BGN 2027, tema diskusi, dan hubungan keduanya).

**Korpus final = 3.413 unit** (`data/processed/threads_2026-09_pp3_final.csv`): unit yang **teks sendirinya menyebut MBG/BGN**, bukan bot, bukan kampanye, bukan penulis repetitif, dan bukan duplikat. Seluruh 9.368 baris tetap ada di `data/interim/threads_2026-09_pp3_flagged.csv` dengan semua flag; tidak ada baris yang dihapus tanpa jejak, dan setiap pengecualian terhitung di `reports/funnel_pp3.csv`.

## 2. Alur dan masukan

```text
data/raw/threads_units_2026-09_v1.csv   (beku, 9.368 unit, SHA-256 diverifikasi saat dijalankan)
   │  step1 muat + validasi         ID digit, unik; waktu valid; teks asli disimpan di text_raw
   │  step2 bersihkan + flag        teks kosong, jendela waktu, bot, kampanye, menyebut MBG, off-topic, tanpa kata
   │  step3 duplikat                teks model identik (satu dipertahankan) + penulis sama
   │  step3b penulis repetitif      akun yang menyalin teksnya sendiri berulang kali
   │  step4 konteks thread          thread_root_id, teks parent/root untuk reply tanpa MBG
   │  step4b relevansi (BARU, pp3)  relevan = teks sendiri menyebut MBG/BGN; in_final = in_clean AND relevan
   │  step5 teks model              huruf kecil, @USER/HTTPURL, emoji jadi teks; flag_short_text (BARU)
   ▼
data/interim/threads_2026-09_pp3_flagged.csv        (semua 9.368 baris + semua flag; privat)
data/processed/threads_2026-09_pp3_final.csv        (3.413 baris, 12 kolom; privat)
reports/funnel_pp3.csv, flag_summary_pp3.csv, missing_text_check_pp3.csv, relevance_audit_pp3.csv
metadata/preprocessing_manifest_pp3.json, relevance_audit_pp3_manifest.json
```

Menjalankan: `python preprocessing/preprocess_v3.py`. Memverifikasi: `python scripts/verify_manifest.py`. Tes: `python -m unittest discover -s tests`.

## 3. Funnel (9.368 → 3.413)

| Langkah | Sebelum | Dikeluarkan | Sesudah | Sifat |
|---|---:|---:|---:|---|
| Teks kosong | 9.368 | 81 | 9.287 | cacat data (kemungkinan hanya gambar) |
| Tanpa kata setelah masking | 9.287 | 16 | 9.271 | cacat data |
| Off-topic ("MBG 2027" Malaysia) | 9.271 | 5 | 9.266 | bukan topik |
| Di luar 3–30 Sep WIB | 9.266 | 0 | 9.266 | |
| Teks model identik (simpan satu) | 9.266 | 507 | **8.759** (`in_all`) | duplikat |
| Bot Meta AI | 8.759 | 818 | 7.941 | bukan opini organik |
| Hashtag kampanye | 7.941 | 1.079 | 6.862 | koordinasi |
| Penulis repetitif | 6.862 | 100 | **6.762** (`in_clean`) | satu akun menyalin teksnya |
| **Teks sendiri tidak menyebut MBG/BGN** | 6.762 | 3.349 | **3.413** (`in_final`) | target sikap tidak terbaca |

Angka berurutan: jumlah yang tersaring pada suatu langkah bukan total semua baris berflag tersebut (mis. 1.354 unit berhashtag kampanye, tetapi 1.079 yang keluar pada langkah kampanye karena sisanya sudah keluar sebagai duplikat).

## 4. Keputusan preprocessing dan justifikasinya

| Keputusan | Alasan | Dampak yang perlu diketahui |
|---|---|---|
| Teks asli tidak pernah diubah (`text_raw == text`) | dasar penelusuran | semua tes memeriksa ini |
| **Flag, bukan hapus** pada interim | sensitivitas dan penelusuran | `in_all`, `in_clean`, `in_final` memberi tiga populasi bertingkat |
| Duplikat: kunci = teks model (huruf kecil, URL/mention dimasker) | mencegah salinan lintas split model | 507 salinan; satu dipertahankan (yang tidak berflag, lalu tertua) |
| Bot Meta AI (satu `author_hash`, 818 reply) dikeluarkan | identitas dicek pada 3 permalink publik; 114 dari 120 induk men-tag @meta.ai | bukan opini manusia |
| Hashtag kampanye (`#jagaindonesia`, `#gizidanpendidikan`) dikeluarkan | 1.354 unit, 1.205 di antaranya pada 30 September; posting seragam | dilaporkan sebagai temuan, bukan dibuang diam-diam |
| Penulis repetitif (Jaccard ≥ 0,4, ≥ 10 salinan) dikeluarkan | satu akun menghasilkan 100 unit hampir identik | 100 unit |
| **Relevansi = teks sendiri menyebut MBG/BGN** (pp3) | sikap terhadap alokasi hanya terbaca bila topiknya ada di teks; lihat §5 | 3.349 unit keluar; 3.413 tersisa |
| Teks model: huruf kecil, `@USER`/`HTTPURL`, emoji → teks, negasi dan urutan kata dipertahankan, tanpa stemming/stopword/slang | cocok untuk IndoBERTweet **uncased** (`indolem/indobertweet-base-uncased`); bila model *cased* dipakai, langkah huruf kecil harus ditinjau | token emoji berbentuk `:nama_emoji:` perlu diuji pada tokenizer |
| `flag_short_text` (< 5 kata) | topik dan sentimen pada teks sangat pendek tidak stabil | 23 unit di korpus final; dipertahankan |
| Tanpa split di preprocessing | pembagian dilakukan saat pemodelan, per `thread_root_id` | mencegah kebocoran antar-thread |

## 5. Bukti untuk aturan relevansi (audit baca)

`pp2` menyisakan 6.762 unit `in_clean`, tetapi 2.015 di antaranya (hampir semua reply) tidak menyebut MBG atau anggaran di teksnya dan 38% kurang dari 5 kata. Sebuah prototipe aturan lain ("reply dengan induk MBG dan satu kata petunjuk topik") menghasilkan 1.344 unit tambahan. Aturan mana yang benar diuji dengan **audit baca**: 60 unit acak per kelompok (seed 42), dua penilai AI membaca secara terpisah tanpa melihat kelompok (`scripts/audit_relevance_pp3.py`). Pertanyaan: apakah unit membahas alokasi anggaran MBG/BGN 2027, berdasarkan teks sendiri dan berdasarkan teks bersama konteks.

| Kelompok | n | Dinilai membahas alokasi oleh **kedua** penilai (teks sendiri) | CI 95% | Dengan konteks |
|---|---:|---:|---|---:|
| Menyebut MBG sendiri (dipertahankan) | 60 | 32 (**53%**) | 41–65% | 32 (53%) |
| Reply "induk MBG + kata petunjuk" (ditolak) | 60 | 2 (**3%**) | 1–11% | 7 (12%) |
| Reply relevan hanya lewat thread (dikeluarkan) | 60 | 0 (**0%**) | 0–6% | 0 (0%) |

Kappa antar penilai 0,57–0,68 (kecuali kelompok ketiga pada teks sendiri, di mana tidak ada jawaban "ya"). Kesimpulan: aturan teks-sendiri-menyebut-MBG adalah yang paling tepat di antara ketiganya; menambah syarat "ada kata anggaran" hampir tidak mengubah hasil (7 dari 60 unit `own_mention` berbeda). Detail pemilihan ini juga tercatat di docstring `preprocess_v3.py`.

**Batas bukti.** Penilai adalah AI, bukan manusia; sampel 60 per kelompok memberi interval lebar. Hanya ±53% unit final yang dinilai membahas alokasi; sisanya menyebut MBG tetapi membahas pelaksanaan program (kualitas makanan, keracunan, sekolah). Aturan berbasis kata tidak dapat memisahkannya lebih jauh; sisa penyaringan itu menjadi tanggung jawab tahap anotasi/sentimen.

## 6. Reproduksibilitas dan keterlacakan

- **Deterministik:** dijalankan ulang, keenam keluaran (`flagged`, `final`, `audit_sample`, tiga laporan) identik byte-per-byte.
- **Manifest** `metadata/preprocessing_manifest_pp3.json`: SHA-256 input, skrip, dan setiap keluaran; seluruh parameter (jendela waktu, hashtag, ambang repetitif, token model, aturan relevansi, seed audit); versi Python/pandas/emoji; Git commit dan status dirty.
- **`scripts/verify_manifest.py`** menghitung ulang semua hash dan gagal bila ada yang berbeda. Hash skrip toleran terhadap CRLF/LF.
- **Kesinambungan:** semua flag `pp1`/`pp2` identik per kolom di `pp3` (dicek); keluaran `pp1`/`pp2` tidak berubah (manifestnya tetap lolos verifikasi).
- **Batas:** audit baca dinilai AI dan jawaban penilai adalah artefak privat (`data/interim/relevance_audit_pp3/`); memanggil ulang model tidak dijamin menghasilkan jawaban yang sama, sehingga yang direproduksi adalah **agregasi dari jawaban yang tersimpan**.

## 7. Keterbatasan yang harus dinyatakan

1. Korpus mewakili **wacana yang menyebut MBG/BGN secara eksplisit** pada sampel Threads berbasis kata kunci; bukan semua percakapan, bukan reaksi (reply tanpa kata MBG), bukan populasi Indonesia.
2. **Konteks reply tidak lengkap:** dari 2.622 reply/self-thread di korpus final, parent tidak ada di data pada 1.944 (74%) dan root pada 2.043 (78%).
3. Lonjakan **30 September** (324 unit, 9,5% korpus final; 22% dari `in_all`) mencerminkan cakupan pencarian dan kampanye, bukan hanya aktivitas publik; dipertahankan dan ditandai lewat tanggal.
4. Aturan bot, kampanye, dan penulis repetitif adalah keputusan operasional sementara, bukan ground truth.
5. Log/checkpoint akhir koleksi tidak ada di checkout ini sehingga kelengkapan pencarian tidak dapat diklaim.

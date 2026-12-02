# Anotasi TK3 (tahap 03): 25% korpus, tiga agen AI, tiga kelas

**Alur singkat.** Sebanyak **25% korpus (853 dari 3.413 unit)** dianotasi oleh **tiga agen AI** dengan satu pedoman. Kelasnya `positif`, `negatif`, `netral`; unit yang tidak dapat dilabeli disisihkan. 853 unit berlabel itu menjadi data latih, validasi, dan uji untuk fine-tuning **IndoBERTweet** ([tahap 04](tk3_plan.md)); 75% sisanya (2.560 unit) diberi label oleh model. **Semua label adalah label AI, bukan ground truth manusia**, dan laporan wajib menyatakan penggunaan alat bantu AI.

Prompt yang diberikan ke agen: [tk3_prompts.md](tk3_prompts.md). Validasi oleh empat anggota tim: [tk3_validation_protocol.md](tk3_validation_protocol.md). Definisi label: [annotation_guide.md](annotation_guide.md) (`tk3_v2`, di-hash di manifest). Skrip: `python analysis/03_annotation_v1.py sample` (menulis 1.411 unit yang dianotasi, tanpa label, ke `sample/units.csv`) lalu, setelah agen AI selesai, `python analysis/03_annotation_v1.py run`, yang dihitung ulang dari suara asli di `data/analysis/03_annotation_v1/votes/` (privat). Agregat: `reports/tk3_03_annotation_v1_*.csv`; manifest: `metadata/analysis_03_annotation_v1_run_manifest.json`. Verifikasi: `python scripts/verify_manifest.py`.

## 1. Ketentuan anotasi

**Pelaksana.** Subagen AI (alat Agent Claude Code, jenis `general-purpose`). Model tiap subagen mengikuti model sesi dan **ID-nya tidak dicatat alat** (keterbatasan penelusuran). Putaran 2 dan audit dijalankan pada 25 November 2026; tidak ada insiden isolasi yang dilaporkan. Tiga agen yang berbeda sudut pandangnya membaca unit yang sama dengan definisi label yang sama; agen hanya mengubah *cara memeriksa*, bukan *apa yang dianggap positif/negatif/netral*:

| Agen | Mandat | Menyisihkan bila | Kesalahan yang dihindari |
|---|---|---|---|
| `literal` | menilai sikap yang **tertulis eksplisit** terhadap alokasi anggaran 2027 | sikap terhadap alokasi tidak tertulis | membaca "niat" yang tidak ada di teks |
| `contextual` | memakai `parent_text`/`root_text` untuk memahami rujukan reply, **tanpa mewarisi sikap parent/root** | rujukan tetap tidak jelas setelah konteks dibaca | menyalin sikap parent; menganggap "setuju" selalu setuju dengan anggaran |
| `skeptical` | mencari ambiguitas, sarkasme, dan target yang keliru | ragu (memilih `sisihkan` daripada menebak), tetapi tidak menyisihkan sikap yang tertulis jelas | menyisihkan berlebihan |

**Aturan kerja bersama.**
1. **Isolasi:** hanya membaca pedoman dan berkas sampel yang disamarkan (`unit_id, unit_type, text, parent_text, root_text, context_status`); tidak boleh membuka suara agen lain, konsensus, atau laporan.
2. **Dibaca, bukan dihitung:** tiap unit dibaca satu per satu; tanpa aturan kata, regex, atau pengklasifikasi.
3. **Satu keputusan per unit:** `positif`, `negatif`, `netral`, atau `sisihkan` (dengan alasan penyisihan); **tanpa skor keyakinan**.
4. **Keluaran:** satu CSV delapan kolom per bagian (±250 unit), urutan sama dengan sampel; `reason` berupa parafrasa singkat tanpa username, permalink, atau kutipan verbatim.
5. **Suara asli tidak boleh disunting atau dihapus.** Memanggil ulang model tidak dijamin menghasilkan suara yang sama.

**Label akhir:** keputusan minimal 2 dari 3 agen yang bukan `sisihkan` ([guide](annotation_guide.md) §7); selain itu unit disisihkan dengan alasan tercatat (`tanpa_mayoritas` bila ketiganya berbeda).

**Templat instruksi** (hanya `{AGEN}`, `{PERSONA}`, bagian dan rentang baris yang berubah):

```text
You are annotator `{AGEN}` (persona: {PERSONA}) in a research annotation task. Work independently.
STRICT ISOLATION: open ONLY docs/annotation_guide.md and the blind sample file; nothing else under data/ or reports/.
1. Follow the guide's definitions exactly (positif / negatif / netral / sisihkan). No confidence score. netral = clearly
   about the 2027 allocation but the author states NO evaluative stance; use sisihkan (not netral) for unclear,
   out-of-scope, context-missing or undecidable-direction units.
2. Read every unit yourself (rows {MULAI}-{AKHIR-1}, zero-based); do NOT use keyword/regex rules or any classifier.
3. Write exactly one CSV (same order, 8-column header from the guide, QUOTE_ALL, UTF-8). reason = short Indonesian
   paraphrase naming the evidence; no usernames, permalinks or verbatim quotes.
4. Modify no other repo file. Final reply: only counts of decisions and a confirmation.
```

`{PERSONA}`: `literal` = judge the author's EXPLICIT stance toward the 2027 MBG/BGN budget allocation, never infer an unwritten stance; `contextual` = use parent_text/root_text to resolve what a reply refers to but NEVER inherit the parent's stance; `skeptical` = actively look for ambiguity, sarcasm and wrong targets, choose `sisihkan` rather than guess, but do NOT set aside a stance that is plainly written.

## 2. Dari sampel ke 25% data berlabel

1.411 unit korpus `pp3` dibaca ketiga agen dalam dua putaran: 926 unit putaran 1 (sampel purposif yang diperkaya positif) dan 485 unit putaran 2 (150 acak sederhana dari unit yang belum terbaca, ditambah 335 unit yang teksnya memuat kata sinyal dukungan; kata itu hanya untuk memilih unit yang dibaca, bukan label). Unit putaran 2 ditarik ulang secara persis dari seed 20261201; `run` memeriksa bahwa urutan suara putaran 2 sama dengan tarikan itu. Seluruh 1.411 unit, sebagaimana dilihat agen, ada di `sample/units.csv`. Unit putaran 1 hanya dikenal dari berkas suaranya: pemilihannya mendahului pipeline ini dan tidak dapat direproduksi dengan skrip. Semua 1.411 unit yang dibaca ada di `consensus.csv` (putaran, kerangka, label). Hasil konsensus menjadi **1.193 unit berlabel** dan 218 disisihkan. Agar data berlabel = 25% korpus, semua 79 positif dipertahankan dan negatif/netral dipotong secara acak dengan rasio yang sama (seed 20261203). Lalu dibagi **70/15/15** per komponen thread/penulis/duplikat (tanpa kebocoran antarpartisi) dan bertingkat per kelas; test dikunci.

| Kelas | Konsensus | Dipakai (25%) | Train | Validation | Test |
|---|---:|---:|---:|---:|---:|
| Positif | 79 | 79 | 55 | 12 | 12 |
| Negatif | 781 | 543 | 380 | 81 | 82 |
| Netral | 333 | 231 | 162 | 34 | 35 |
| **Total** | **1.193** | **853** | **597** | **127** | **129** |

Alasan 218 unit disisihkan: di luar sasaran 115, arah tak terputuskan 82, konteks kurang 14, tanpa mayoritas 7. Ketidakseimbangan kelas ditangani dengan bobot kelas saat pelatihan.

## 3. Mutu

Ambang tidak diubah setelah melihat hasil (`reports/tk3_03_annotation_v1_quality_gates.csv`):

| Gerbang | Standar | Semua (1.411 unit) |
|---|---|---:|
| Fleiss κ (4 kategori) | ≥ 0,70 | 0,865 ✔ |
| κ berpasangan minimum | ≥ 0,60 | 0,856 ✔ |
| Tingkat penyisihan | 5–20% | 15,5% ✔ |
| Rasio penyisihan antar-agen | ≤ 2,0 | 1,52 ✔ |

Dua gerbang gagal bila dihitung per putaran (rincian di berkas laporan): penyisihan putaran 2 sebesar 28,7%, sebagian besar `di_luar_sasaran`, karena unitnya belum disaring kerelevanannya (konsisten dengan audit relevansi preprocessing: hanya ±53% unit final membahas alokasi; kesepakatan tetap tinggi); dan rasio agen putaran 1 sebesar 2,02 (`skeptical` menyisihkan 11,6%, `contextual` 5,7%, sesuai desain agen).

**Audit baca ulang.** Satu pembaca terpisah (pedoman sama, tanpa melihat label) membaca ulang setiap unit positif konsensus dan 30 unit acak yang hanya disepakati 2-dari-3 (`reports/tk3_03_annotation_v1_audit.csv`):

| Pemeriksaan | n | Dikonfirmasi |
|---|---:|---:|
| Positif konsensus | 79 | 65 (82,3%); 14 diperdebatkan: 9 dinilai `sisihkan`, 5 netral |
| Acak 2-dari-3 | 30 | 19 (63,3%); negatif 14 dari 16, **netral 5 dari 14** |

Label yang disepakati ketiga agen dapat diandalkan; yang hanya 2-dari-3 rapuh, terutama netral (pembaca terpisah sering menilainya `sisihkan`, sejalan dengan peringatan pedoman bahwa netral rawan dipakai untuk membuang kasus sulit). 14 positif yang diperdebatkan **dipertahankan tetapi ditandai** (`positive_contested`: 10 di train, 1 di validation, 3 di test); sensitivitas tanpa unit itu ada di tahap 06. Audit hanya oleh satu pembaca AI: ukuran kerapuhan, bukan kebenaran.

## 4. Batas yang harus dilaporkan

1. Pemilihan unit putaran 1 (926 dari 1.193 unit berlabel) tidak dapat direproduksi dengan skrip; hanya hasilnya yang terekam.
2. Penilai AI satu keluarga model; kesalahan sistematis dibagi bersama agen, jadi kesepakatan tinggi bukan validasi kebenaran.
3. Sampel diperkaya positif dan tidak representatif; sebaran label berlabel bukan prevalensi. Positif di validation dan test hanya 12 per partisi: laporkan jumlah per kelas dan interval kepercayaan.
4. Label netral dan positif 2-dari-3 rapuh menurut audit.
5. Konteks reply sering hilang (74% parent tidak ada di data), sehingga banyak reply hanya dinilai dari teksnya sendiri.
6. Tidak ada skor keyakinan; ketidakpastian tercermin pada tingkat penyisihan dan kesepakatan antar agen.

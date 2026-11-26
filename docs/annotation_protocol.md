# Protokol anotasi TK3: persona, standar kerja, dan gerbang mutu

Pedoman label: [annotation_guide.md](annotation_guide.md) (`tk3_v2`). Dokumen ini menetapkan **standar tiap persona anotator, prosedur kerja, gerbang mutu, dan rekam eksekusi**. Penilai adalah subagen AI (alat Agent Claude Code), **bukan manusia**; peralihan dari rencana penilai manusia (TK2) diputuskan tim dan dinyatakan terbuka di laporan, termasuk pernyataan penggunaan alat bantu AI.

## 1. Standar tiap persona

Tiga persona membaca sampel yang sama, secara terpisah, dengan definisi label yang sama. Persona mengatur *cara memeriksa*, bukan *apa yang dianggap positif/negatif/netral*.

| Persona | Mandat | Cara membaca | Kapan menyisihkan | Kesalahan yang harus dihindari |
|---|---|---|---|---|
| `literal` | menilai **sikap yang tertulis eksplisit** | hanya apa yang ada di `text`; tidak menyimpulkan sikap yang tidak tertulis; `parent_text`/`root_text` dipakai sebatas memahami rujukan | bila sikap terhadap alokasi tidak tertulis | membaca "niat" penulis yang tidak ada di teks; mengisi dukungan atau kritik dari nada umum |
| `contextual` | menyelesaikan **rujukan reply** dengan konteks | memakai `parent_text`/`root_text` untuk tahu apa yang dibicarakan reply, **tanpa mewarisi sikap parent/root**; menilai hanya penulis unit | bila rujukan tetap tidak jelas setelah konteks dibaca | menyalin sikap parent ke reply; menganggap "setuju" selalu setuju dengan anggaran |
| `skeptical` | mencari **ambiguitas, sarkasme, dan target yang keliru** | sengaja menguji kemungkinan unit bukan tentang alokasi atau berarti sebaliknya | cenderung memilih `sisihkan` daripada menebak, **tetapi tidak menyisihkan sikap yang tertulis jelas** | menyisihkan berlebihan; menjadikan setiap kalimat ambigu |

Persona satu model **tidak independen secara statistik** (kesalahan berkorelasi): kesepakatan tinggi antar persona bukan validasi kebenaran. Kesepakatan dan perbedaan perilaku tiap persona dilaporkan sebagai ukuran keandalan, bukan bukti ketepatan.

## 2. Standar kerja bersama

1. **Isolasi.** Anotator hanya membaca berkas sampel yang disamarkan (`unit_id, unit_type, text, parent_text, root_text, context_status`) dan pedoman. Kolom grup kandidat, bagian, probabilitas inklusi, dan petunjuk pemilihan **tidak ditampilkan**. Tidak boleh membuka berkas anotator lain, konsensus, atau laporan; folder kerja sementara terpisah per agen.
2. **Dibaca, bukan dihitung.** Tiap unit dibaca satu per satu; tidak boleh memakai aturan kata, regex, atau pengklasifikasi untuk memutuskan label.
3. **Satu keputusan per unit** dari empat nilai di pedoman; `reason` memuat bukti yang dipakai (parafrasa, tanpa kutipan verbatim, username, atau permalink).
4. **Bagian bernomor.** Sampel dibagi bagian berurutan (±250 unit). Tiap anotator mengerjakan satu bagian dan menulis tepat satu CSV delapan kolom ke `annotations/parts/<agen>_<bagian>.csv` (satu baris per unit, urutan sampel).
5. **Berkas suara asli tidak boleh disunting atau dihapus.** Tahap selanjutnya (gabung, konsensus) dihitung ulang dari berkas itu; memanggil ulang model **tidak dijamin menghasilkan suara identik**.

## 3. Gerbang mutu (periksa sebelum suara dipakai)

| Gerbang | Standar | Bila gagal |
|---|---|---|
| Skema dan cakupan | 100% baris valid: nilai `decision`/`set_aside_reason`/`evidence_cue` sah, satu baris per `unit_id`, urutan sesuai sampel, `reason` ≥ 3 karakter | berkas ditolak; bagian itu dikerjakan ulang |
| Kesepakatan | Fleiss κ (empat kategori) ≥ **0,70** dan κ berpasangan ≥ 0,60 | < 0,60: tinjau pedoman dan ulang bagian terdampak; 0,60–0,70: lapor sebagai keterbatasan |
| Tingkat penyisihan | 5–20% unit | > 25%: periksa sampel dan pedoman sebelum dipakai |
| Perilaku persona | porsi `sisihkan` tiap persona tidak lebih dari 2× persona lain pada bagian yang sama | periksa pergeseran ambang; laporkan |
| Audit positif | **setiap unit berlabel positif oleh konsensus dibaca ulang** oleh satu pembaca terpisah dengan pedoman yang sama | unit yang tidak disetujui ditandai dan dilaporkan; kelas positif langka sehingga satu salah-positif sangat berpengaruh |
| Pemeriksaan sampel | 30 unit acak yang disepakati 2-dari-3 dibaca ulang | temuan dicatat di laporan mutu |

Semua nilai gerbang dihitung oleh skrip dan ditulis ke laporan agregat (`reports/`), bukan dinilai dengan mata.

## 4. Agregasi

Label akhir = keputusan yang dipilih **minimal dua dari tiga** persona dan bukan `sisihkan`. Selain itu unit disisihkan dengan alasan tercatat (`tanpa_mayoritas` bila ketiganya berbeda). Tidak ada skor keyakinan. Jumlah suara setuju (2 atau 3) disimpan per unit.

## 5. Templat instruksi anotator

Teks berikut dikirim ke setiap subagen; yang berubah hanya `{AGEN}`, `{PERSONA}`, `{BAGIAN}`, `{MULAI}`, `{AKHIR}`, dan folder kerja.

```text
You are annotator `{AGEN}` (persona: {PERSONA}) in a research annotation task. Work independently.

STRICT ISOLATION: open ONLY (1) docs/annotation_guide.md and (2) the blind sample file.
Do NOT open anything else under data/ or reports/ (no other annotators' files, no consensus, no sample with
group columns). Scratch files only in your own folder: <scratchpad>\anno_{AGEN}_{BAGIAN}\.

1. Read the guide fully and follow its definitions exactly (positif / negatif / netral / sisihkan). There is NO
   confidence score. netral = clearly about the 2027 allocation but the author states NO evaluative stance;
   use sisihkan (not netral) for unclear / out-of-scope / context-missing / undecidable-direction units.
2. Your units: rows {MULAI}-{AKHIR-1} (zero-based; {AKHIR} exclusive) of the blind sample (pandas, dtype str,
   keep order). Print ~40 rows at a time and read each unit yourself. Decide by reading; do NOT use keyword
   or regex rules or any classifier.
3. Write exactly one CSV (same order) to annotations/parts/{AGEN}_{BAGIAN}.csv with the 8-column header from the
   guide (QUOTE_ALL, UTF-8, newline=''). Validate: unique ids in expected order, allowed values only.
   reason = short Indonesian paraphrase naming the evidence; no usernames, permalinks or verbatim quotes.
4. Modify no other repo file. Final reply: only counts of decision and set_aside_reason and confirmation.
```

`{PERSONA}` per persona: `literal` = judge the author's EXPLICIT stance toward the 2027 MBG/BGN budget allocation, never infer an unwritten stance; `contextual` = use parent_text/root_text to resolve what a reply refers to but NEVER inherit the parent's/root's stance, judge only the author of the unit; `skeptical` = actively look for ambiguity, sarcasm, and cases where the 2027-budget target is wrong or unclear, choose `sisihkan` rather than guess, but do NOT set aside a stance that is plainly written.

## 6. Rekam eksekusi (diisi saat anotasi berjalan)

Setiap run mencatat: tanggal, jumlah agen dan bagian, mekanisme (alat Agent Claude Code, jenis `general-purpose`), model (tidak ada override per agen sehingga mengikuti model sesi; **ID model tiap subagen tidak dicatat alat**, keterbatasan penelusuran yang dinyatakan terbuka), hash berkas suara asli, dan hasil gerbang mutu (§3). Hash dicatat di manifest tahap anotasi.

## 7. Keterbatasan yang harus dilaporkan

- Penilai AI satu keluarga model; kesalahan sistematis dibagi bersama persona.
- Sampel label **diperkaya positif** dan dipilih dari beberapa kerangka (acak seragam, sinyal dukungan, label yang sudah ada); hanya kerangka acak seragam yang boleh dipakai untuk estimasi proporsi.
- Menghapus skor keyakinan tidak menghilangkan ketidakpastian; ia tercermin pada tingkat penyisihan dan kesepakatan antar persona.
- Konteks reply sering hilang (74% parent tidak ada di data), sehingga banyak reply hanya dapat dinilai dari teksnya sendiri.

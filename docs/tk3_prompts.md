# Prompt LLM untuk anotasi sentimen dan validasi outputnya (TK3)

Dokumen ini menjawab ketentuan mentor untuk penggunaan LLM pada analisis sentimen: **(1) prompt yang dipakai harus dijelaskan, (2) output prompt harus divalidasi, (3) beberapa metode dibandingkan**. Dokumen ini mencakup (1) dan ringkasan lapisan validasi (2); validasi oleh empat orang dan perbandingan metode ada di [tk3_validation_protocol.md](tk3_validation_protocol.md). Ketentuan anotasi lengkap, mutu, dan hasil: [tk3_annotation.md](tk3_annotation.md); definisi label: [annotation_guide.md](annotation_guide.md).

## 1. Gambaran

- **Peran LLM:** memberi label sentimen (positif, negatif, netral, atau sisihkan) terhadap sikap penulis unit pada **alokasi anggaran MBG/BGN 2027**. Label ini menjadi data latih IndoBERTweet; LLM tidak dipakai untuk memprediksi 75% sisa korpus (itu tugas IndoBERTweet).
- **Pelaksana:** subagen AI (alat Agent Claude Code, jenis `general-purpose`). Tidak ada penggantian model per agen, sehingga model mengikuti model sesi; **ID model tiap subagen dan parameter dekode tidak dapat dicatat** oleh alat.
- **Susunan:** tiga agen berbeda sudut pandang (`literal`, `contextual`, `skeptical`) membaca **unit yang sama** dengan **pedoman yang sama**. Sampel dibagi enam bagian (±250 unit) dan satu subagen mengerjakan satu agen pada satu bagian: 18 subagen anotasi, ditambah satu pembaca ulang (verifikator) untuk audit.
- **Mode:** zero-shot berpedoman. Tidak ada contoh berlabel (few-shot) di dalam prompt; definisi, bukti minimal, dan aturan kasus sulit semuanya ada di pedoman.

## 2. Apa yang diterima agen

| Masukan | Isi | Catatan |
|---|---|---|
| Pedoman `docs/annotation_guide.md` (`tk3_v2`) | definisi tiga label dan `sisihkan`, bukti minimal, uji satu pertanyaan per label, aturan kasus sulit, format keluaran, aturan agregasi | **badan prompt**; di-hash di manifest; perubahan isi = versi baru |
| Berkas sampel disamarkan | kolom `unit_id, unit_type, text, parent_text, root_text, context_status` | tanpa kerangka sampel, nomor bagian, label, metadata penulis, atau engagement; konteks parent/root hanya untuk reply yang membutuhkannya |
| Instruksi (templat §3) | peran, isolasi, aturan keputusan, format keluaran | hanya `{AGEN}`, `{PERSONA}`, dan rentang baris yang berubah |

Contoh satu baris masukan (data sintetis, bukan unit nyata):

```text
unit_id=U001 | unit_type=reply | text="anggarannya segitu besar, tapi dana sekolah dipotong?" |
parent_text="Pagu BGN 2027 Rp240 triliun disetujui DPR." | root_text="" | context_status=available
```

## 3. Prompt (templat dan tiga persona)

Templat yang dipakai untuk setiap subagen anotasi (bahasa Inggris, karena instruksi ke model; keluaran `reason` berbahasa Indonesia):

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

Nilai `{PERSONA}` (satu per agen; hanya ini yang berbeda antar agen):

| `{AGEN}` | `{PERSONA}` |
|---|---|
| `literal` | judge the author's EXPLICIT stance toward the 2027 MBG/BGN budget allocation, never infer an unwritten stance |
| `contextual` | use parent_text/root_text to resolve what a reply refers to but NEVER inherit the parent's stance |
| `skeptical` | actively look for ambiguity, sarcasm and wrong targets, choose `sisihkan` rather than guess, but do NOT set aside a stance that is plainly written |

Prompt akhir tiap agen = templat dengan `{AGEN}`, `{PERSONA}`, dan rentang baris bagian itu diisi, ditambah isi pedoman yang dibaca agen dari berkas. Teks pesan yang persis terkirim pada tiap pemanggilan tidak diarsipkan per pemanggilan; yang dapat diverifikasi adalah templat ini, persona di atas, dan pedoman yang di-hash di manifest.

## 4. Mengapa prompt dirancang begini

| Unsur | Tujuan | Risiko yang dicegah |
|---|---|---|
| Definisi label hanya di pedoman; agen hanya mengubah *cara memeriksa* | ketiga agen mengukur konstruk yang sama; perbedaan suara berasal dari ketelitian, bukan definisi | agen yang diam-diam memakai definisi sendiri |
| Objek sentimen = alokasi anggaran 2027, bukan program secara umum | sesuai RQ (sikap pada alokasi) | memberi positif pada pujian rasa makanan atau negatif pada keracunan tanpa kaitan dana |
| Uji satu pertanyaan per label ("apakah penulis menginginkan alokasi ini tetap/naik/dibenarkan?") | keputusan dapat diperiksa ulang oleh manusia | label intuitif tanpa kriteria |
| Opsi `sisihkan` dengan tiga alasan, tanpa skor keyakinan | ketidakpastian menjadi keputusan eksplisit; unit sulit tidak dipaksa menjadi label | netral dipakai sebagai tempat membuang kasus sulit; skor keyakinan LLM yang tidak terkalibrasi |
| "Dibaca, bukan dihitung" (tanpa regex atau pengklasifikasi) | label berasal dari pembacaan, bukan heuristik kata kunci | label yang sebenarnya hasil aturan kata |
| Larangan mewarisi sikap parent/root | reply dinilai dari penulisnya | menyalin sikap parent |
| Isolasi berkas dan tanpa melihat suara agen lain | independensi suara untuk kappa | pengaruh antar-agen |
| Keluaran CSV tetap delapan kolom; `reason` parafrasa tanpa kutipan | dapat divalidasi otomatis dan diaudit; privasi pengguna terjaga | keluaran bebas yang sulit diperiksa; kebocoran teks atau username |
| Tiga persona + suara terbanyak (≥ 2 dari 3) | mengurangi kesalahan satu sudut pandang dan memberi ukuran keandalan | bias satu pembaca |

## 5. Keluaran yang diharapkan

CSV delapan kolom per bagian: `unit_id, agent_id, guide_version, sample_version, decision, set_aside_reason, evidence_cue, reason` (`sample_version` = `anno` untuk putaran 1, `b2` untuk putaran 2). Contoh (sintetis):

```text
"U001","contextual","tk3_v2","b2","negatif","","implisit_konteks","Mengkritik anggaran besar sambil menyebut dana sekolah dipotong."
"U002","literal","tk3_v2","b2","sisihkan","di_luar_sasaran","","Hanya memuji rasa makanan, tanpa kaitan dengan dana."
```

## 6. Lapisan validasi output

| Lapisan | Pemeriksaan | Pelaksana | Hasil |
|---|---|---|---|
| 1. Skema (otomatis) | kolom persis, identitas agen, versi pedoman dan sampel, nilai `decision`/`set_aside_reason`/`evidence_cue` sah, `set_aside_reason` terisi jika dan hanya jika `sisihkan`, `reason` terisi, satu baris per `unit_id`, cakupan sama dengan sampel; skrip berhenti bila salah | `analysis/03_annotation_v1.py run` | semua berkas lolos |
| 2. Statistik antar agen | Fleiss κ ≥ 0,70, κ berpasangan ≥ 0,60, tingkat penyisihan 5–20%, rasio penyisihan antar-agen ≤ 2,0 (ambang tetap sebelum melihat hasil) | skrip + [tk3_annotation.md](tk3_annotation.md) §3 | κ 0,865; penyisihan 15,5% |
| 3. Audit baca ulang | pembaca terpisah (pedoman sama, tanpa label) membaca ulang semua positif konsensus dan 30 unit acak 2-dari-3 | verifikator AI | positif 82,3% terkonfirmasi; netral 2-dari-3 rapuh |
| 4. **Validasi manusia** | empat anggota tim membagi seluruh hasil AI, menilai ulang, dan menetapkan kesimpulan akhir; keandalan manusia dan kesepakatan AI-manusia diukur | tim | [tk3_validation_protocol.md](tk3_validation_protocol.md); **belum dijalankan** |
| 5. Kesalahan model hilir | pembacaan kesalahan IndoBERTweet pada validation | [tk3_error_analysis.md](tk3_error_analysis.md) | positif lemah |

Lapisan 1–3 dan 5 adalah pemeriksaan yang melibatkan AI; hanya lapisan 4 yang menghasilkan label dengan pengesahan manusia.

## 7. Prompt verifikator (audit baca ulang)

Verifikator memakai pedoman yang sama dan **tidak melihat label agen mana pun**. Instruksinya mengikuti templat agen di atas tanpa persona: baca setiap unit pada berkas pembacaan ulang yang disamarkan, putuskan dengan definisi pedoman, tulis satu CSV dengan format yang sama, jangan mengubah berkas lain. Teks pesan persis verifikator tidak diarsipkan terpisah dari templat ini. Hasilnya di `data/analysis/03_annotation_v1/votes/verifier.csv` (di-hash di manifest) dan dibandingkan dengan konsensus pada [tk3_annotation.md](tk3_annotation.md) §3.

## 8. Keterbatasan prompt dan reproduksi

1. Pemanggilan ulang model **tidak dijamin menghasilkan suara yang sama**; suara asli disimpan, di-hash, dan tidak disunting; semua tahap sesudahnya dihitung ulang dari suara itu.
2. ID model, suhu, dan parameter dekode subagen tidak tercatat.
3. Ketiga agen berasal dari satu keluarga model; kesepakatan tinggi bukan bukti kebenaran (karena itu lapisan 4).
4. Prompt tanpa contoh (zero-shot): kualitas bergantung pada kejelasan pedoman, yang diperiksa lewat kappa, audit, dan validasi manusia.
5. Perubahan pedoman atau templat berarti versi baru (`tk3_v3`) dan anotasi ulang.

## 9. Cara menulis di laporan

Satu paragraf metode: LLM (subagen AI) dipakai sebagai anotator zero-shot berpedoman dengan tiga persona dan suara terbanyak. Tempatkan **templat prompt dan tiga persona (§3) di lampiran**, dan sebutkan ukuran validasi (κ, penyisihan, audit, validasi manusia) dengan angkanya. Nyatakan keterbatasan §8 dan bahwa label belum dianggap ground truth sebelum validasi manusia selesai.

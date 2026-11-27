# Protokol validasi manusia (4 orang) dan perbandingan metode (TK3)

Memenuhi dua ketentuan mentor untuk analisis sentimen berbasis LLM: **output prompt harus divalidasi** dan **beberapa metode sebaiknya dibandingkan**. Prompt yang divalidasi: [tk3_prompts.md](tk3_prompts.md). Ketentuan dan mutu anotasi AI: [tk3_annotation.md](tk3_annotation.md); definisi label: [annotation_guide.md](annotation_guide.md).

**Status:** protokol disusun dan menunggu persetujuan tim; **validasi belum dijalankan**, kodenya (`validate`) belum dibuat. Sebelum validasi selesai, semua label tetap disebut **label AI**; setelah selesai, label akhir disebut *dianotasi AI dan divalidasi empat anggota tim*. Hasil validasi menggantikan label AI sebagai label akhir.

## 1. Tujuan

1. Mengukur seberapa jauh label AI sesuai dengan penilaian manusia (kesepakatan AI–manusia).
2. Menetapkan **kesimpulan akhir anotasi** oleh manusia untuk setiap unit yang dipakai sebagai data latih, validasi, dan uji.
3. Mengukur keandalan antar-manusia, supaya angka kesepakatan AI–manusia dapat ditafsirkan.
4. Menyediakan label manusia sebagai acuan untuk membandingkan metode sentimen (§6).

## 2. Cakupan dan pembagian kerja

**Cakupan wajib:** seluruh **853 unit berlabel** (data latih, validasi, uji; label AI dan alasan tiap agen sudah ada). Cakupan tambahan opsional: sampel acak 60 dari 218 unit yang disisihkan AI, untuk memeriksa apakah penyisihan wajar.

Komposisi 853 unit menurut label AI dan jumlah suara setuju:

| Label AI | Disepakati 3 dari 3 | Disepakati 2 dari 3 | Total |
|---|---:|---:|---:|
| positif | 55 | 24 | 79 |
| negatif | 516 | 27 | 543 |
| netral | 205 | 26 | 231 |
| **Total** | **776** | **77** | **853** |

**Pembagian ke empat validator (V1–V4):**

| Himpunan | Unit | Siapa yang menilai | Fungsi |
|---|---:|---|---|
| **Tumpang tindih** | 80 | **keempat validator**, tanpa melihat label AI | keandalan antar-manusia dan kesepakatan AI–manusia |
| Bagian V1 / V2 / V3 / V4 | 193 / 193 / 193 / 194 | satu validator per unit | validasi seluruh sisa 773 unit |
| **Beban tiap validator** | 273–274 | | ±1,5–2 jam bila ±20 detik per unit |

Aturan pemilihan (seed tetap, dibuat skrip sehingga dapat direproduksi):
- **Tumpang tindih 80 unit**, bertingkat menurut label dan suara setuju: positif 20 (10 dari 3-dari-3, 10 dari 2-dari-3), negatif 30 (20 + 10), netral 30 (20 + 10). Kasus 2-dari-3 sengaja diperbanyak karena paling rapuh menurut audit; akibatnya kesepakatan pada himpunan ini lebih rendah daripada pada korpus penuh dan harus dibaca demikian.
- **Sisa 773 unit** dibagi rata dengan menjaga satu komponen thread/penulis/duplikat tetap pada satu validator (komponen yang sama dengan pembagian train/validation/test) dan menyeimbangkan label serta jenis unit antar-validator.
- Pembagian dicatat di `data/analysis/03_annotation_v1/validation/assignment.csv` (privat) dan di-hash di manifest.

## 3. Prosedur

1. **Kalibrasi (sebelum menilai).** Semua validator membaca pedoman `tk3_v2` dan membahas bersama 10 contoh yang **bukan** bagian dari sampel (dibuat atau dipilih oleh tim) sampai tafsir definisi seragam. Pedoman tidak diubah.
2. **Penilaian buta pada tumpang tindih.** Tiap validator mengisi `keputusan_awal` untuk 80 unit tanpa melihat label AI, tanpa berdiskusi. Tampilan unit sama dengan yang dilihat agen AI (`unit_type, text, parent_text, root_text, context_status`).
3. **Pemeriksaan keandalan.** Skrip menghitung Fleiss κ empat validator. Bila κ < 0,70, tim membahas perbedaan tafsir (tanpa mengubah pedoman), lalu hanya tumpang tindih diulang oleh keempatnya dengan 20 unit pengganti. Penilaian bagian masing-masing dimulai setelah ambang tercapai.
4. **Penilaian buta pada bagian sendiri.** Tiap validator mengisi `keputusan_awal` untuk 193–194 unit bagiannya, tanpa melihat label AI.
5. **Pengungkapan dan keputusan akhir.** Setelah tiap unit dikirim, kolom `label_ai`, suara tiap agen, dan alasan agen dibuka **hanya untuk unit yang `keputusan_awal`-nya berbeda dari label AI**. Validator membaca alasan agen lalu mengisi `keputusan_akhir` (mempertahankan penilaiannya atau menerima label AI) dengan `catatan` singkat tanpa kutipan. Pengungkapan setelah penilaian buta mencegah label AI menjangkar keputusan awal sambil tetap memberi manusia kesempatan menilai ulang.
6. **Kesimpulan akhir.** Aturan di §4.
7. **Pemeriksaan silang.** Tiap validator menilai ulang secara buta 10 unit acak dari bagian validator lain; kesepakatan di bawah 80% memicu pembahasan tim.

## 4. Menetapkan label akhir

| Situasi | Label akhir |
|---|---|
| Unit pada bagian satu validator | `keputusan_akhir` validator tersebut |
| Unit tumpang tindih, ≥ 3 dari 4 validator memberi keputusan awal sama | keputusan mayoritas itu |
| Unit tumpang tindih, 2–2 atau tanpa mayoritas | dibahas tim; bila tetap tidak sepakat → `sisihkan` (`tanpa_konsensus_manusia`) |
| Label akhir `sisihkan` | unit keluar dari data berlabel; **tidak diganti** unit lain, jadi jumlah berlabel dapat turun di bawah 853 dan dilaporkan |
| Label akhir berbeda dari label AI | label manusia dipakai; perbedaan dicatat di `catatan` dan dihitung pada §5 |

Penanda `positive_contested` dari audit AI tetap tersimpan sebagai informasi, tidak menentukan label akhir.

## 5. Format berkas dan ukuran yang dilaporkan

Berkas per validator (privat, berisi teks, dibagikan lewat jalur privat tim dan tidak masuk Git): `validation/V1.csv` … `V4.csv`, kolom: `unit_id, himpunan (tumpang_tindih|bagian), unit_type, text, parent_text, root_text, context_status, keputusan_awal, alasan_sisihkan, keputusan_akhir, catatan`. Kolom `label_ai`, `literal`, `contextual`, `skeptical`, dan alasan agen disisipkan pada langkah 5.

Rencana keluaran agregat (`reports/tk3_03_annotation_v1_validation_*.csv`, tanpa teks):

| Ukuran | Dasar | Gerbang |
|---|---|---|
| Fleiss κ empat validator | 80 unit tumpang tindih | ≥ 0,70 (langkah 3) |
| **Utama:** label AI konsensus vs **keputusan awal buta** manusia: akurasi, Cohen κ, precision/recall/F1 per kelas, confusion matrix | 853 unit (setiap unit dinilai buta oleh minimal satu validator) | κ ≥ 0,60 dianggap cukup; di bawahnya dilaporkan apa adanya dan label manusia dipakai |
| Pembanding: label AI konsensus vs `keputusan_akhir` | 853 unit | dilaporkan; lebih tinggi daripada ukuran utama karena pengungkapan alasan agen |
| Kesepakatan tiap agen (`literal`, `contextual`, `skeptical`) vs keputusan awal buta | 853 unit | dilaporkan |
| Label AI vs mayoritas manusia | 80 unit tumpang tindih | dilaporkan |
| Jumlah dan jenis perubahan (mis. netral → negatif, positif → sisihkan) | 853 unit | dilaporkan; kelas positif dan netral 2-dari-3 diperiksa khusus |
| Konfirmasi penyisihan | 60 unit disisihkan (bila dikerjakan) | dilaporkan |

Pemeriksaan skema otomatis (nilai sah, satu baris per unit, cakupan penuh, `keputusan_akhir` terisi) dilakukan skrip, serupa `validate_votes` untuk suara agen.

## 6. Perbandingan metode (ketentuan mentor)

Semua metode dievaluasi pada **himpunan uji yang sama dengan label akhir manusia** (validation untuk memilih hyperparameter, test sekali).

| Metode | Deskripsi | Status |
|---|---|---|
| M1. TF-IDF + regresi logistik | baseline klasik, bobot kelas | **dibuang dari kode** (tahap 04 sekarang hanya IndoBERTweet); perlu dihidupkan kembali bila dipakai |
| M2. IndoBERTweet fine-tuned | model bahasa khusus media sosial Indonesia, ansambel tiga seed | ada; dilatih pada label AI, **perlu dilatih ulang pada label akhir manusia** |
| M3. LLM zero-shot sederhana | satu prompt singkat tanpa pedoman dan tanpa persona | belum ada |
| M4. LLM berpedoman + tiga persona | prompt [tk3_prompts.md](tk3_prompts.md), suara terbanyak | ada (label AI pada seluruh 1.411 unit yang dibaca) |

M3 dan M4 menunjukkan manfaat pedoman dan persona (ablasi prompt); M1 dan M2 membandingkan pendekatan klasik dan model terlatih. Ukuran: macro-F1, precision/recall/F1 per kelas, confusion matrix, dan interval kepercayaan bootstrap; selisih antar-metode dengan bootstrap berpasangan. Dukungan kelas positif sangat kecil (12 pada test), sehingga kesimpulan tentang positif harus berhati-hati.

Rekomendasi minimal bila waktu terbatas: **M1, M2, dan M4** pada test berlabel manusia. M3 menambah ablasi prompt (±1 jam untuk 129 unit test). Keputusan mana yang dikerjakan ada pada tim.

## 7. Dampak pada alur analisis

Bila label akhir manusia berbeda dari label AI untuk sebagian unit: jalankan ulang `03 run` (memakai label akhir), `04 finetune`, `04 predict`, 06, 07, 08. Pembagian train/validation/test tidak diubah; unit dengan label akhir `sisihkan` keluar dari partisi. **Kategori kesalahan model** (`error_categories.csv`, tahap 07) harus dibuat ulang karena kesalahan validation berubah. Tabel di laporan menyebut label sebagai "label akhir hasil validasi manusia" dan memisahkannya dari label prediksi model.

## 8. Jadwal usulan (tenggat laporan 2 Desember 2026, 23:59:59)

| Tanggal | Pekerjaan |
|---|---|
| 27 Nov | persetujuan protokol; skrip pembagi dan berkas validator; kalibrasi tim |
| 28–29 Nov | validator menilai tumpang tindih lalu bagian masing-masing |
| 29–30 Nov | impor hasil, hitung κ dan perubahan; jalankan ulang tahap 03–08 (±1 jam kerja mesin) |
| 30 Nov–1 Des | perbandingan metode; tulis laporan |
| 2 Des | pemeriksaan akhir dan unggah PDF |

## 9. Etika dan privasi

- Unit berisi teks publik pengguna; berkas validator berisi teks dan hanya dibagikan di antara empat anggota tim lewat jalur privat; tidak masuk Git, laporan, atau lampiran.
- Di laporan hanya agregat dan contoh parafrasa tanpa username atau tautan.
- Identitas validator tidak dicatat di berkas; cukup `V1`–`V4`.

## 10. Keterbatasan

1. Empat validator adalah anggota tim peneliti, bukan penilai independen; mereka mengetahui tujuan penelitian.
2. Pengungkapan alasan agen pada langkah 5 dapat memengaruhi `keputusan_akhir`; karena itu ukuran kesepakatan utama AI–manusia memakai **keputusan awal buta**, bukan keputusan akhir.
3. Tumpang tindih sengaja memperbanyak kasus rapuh, sehingga κ manusia lebih rendah daripada pada data penuh.
4. Bagian per validator dinilai oleh satu orang; keandalan per orang diperkirakan dari tumpang tindih dan pemeriksaan silang.

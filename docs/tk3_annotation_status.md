# Status anotasi TK3 (tahap 03, pedoman `tk3_v2`)

Hasil anotasi sentimen oleh tiga persona AI (`literal`, `contextual`, `skeptical`) pada korpus `pp3`. **Semua label adalah label AI, bukan ground truth manusia.** Standar: [annotation_guide.md](annotation_guide.md) dan [annotation_protocol.md](annotation_protocol.md). Skrip: `analysis/03_annotation_v1.py`. Data per unit privat di `data/analysis/03_annotation_v1/`; agregat di `reports/tk3_03_annotation_v1_*.csv`; manifest di `metadata/analysis_03_annotation_v1_*_manifest.json`. Verifikasi: `python scripts/verify_manifest.py`.

## Keputusan tim

- **Sampel anotasi diambil 25% dari korpus siap pakai** (853 dari 3.413 unit). Pemilihannya **acak** (150 unit acak sederhana dari sisa korpus; negatif dan netral dipotong secara acak, seed 20261203), ditambah **pencarian terarah untuk kelas positif** yang seluruhnya (79 unit) dipertahankan. Sisanya, 75% (2.560 unit), diprediksi oleh model sentimen.
- Pembagian 70/15/15 (train/validation/test) per komponen thread/penulis/duplikat dan bertingkat per kelas; test dikunci.
- Rumusan untuk laporan: *"Tim memutuskan mengambil 25% korpus sebagai sampel anotasi, dipilih secara acak dengan pencarian terarah untuk kelas positif; 75% sisanya diprediksi oleh model."*

## 1. Sampel: apa yang dibaca dan bagaimana dipilih

Total **1.411 unit** dibaca oleh tiga persona subagen yang sama dengan pedoman yang sama (semua unit ada di korpus `pp3`). Sampelnya tersusun dari tiga komponen:

| Komponen | Unit | Cara pemilihan | Boleh dipakai untuk estimasi proporsi? |
|---|---:|---|---|
| Komponen 1 | 926 | **Sampel purposif yang diperkaya positif**: gabungan unit yang sudah dinilai relevan (diambil acak dari kelompok itu) dan unit yang dipilih karena sinyal dukungan atau kemiripan dengan contoh positif. Dianotasi dengan pedoman dan protokol yang sama (`tk3_v2`). Hanya unit yang ID-nya ada di korpus sekarang yang diimpor (926 dari 1.000 unit di berkas suara) | **Tidak** |
| Komponen 2, `uniform_random` | 150 | **Acak sederhana** dari 2.487 unit yang belum terbaca (probabilitas inklusi 150/2.487 = 6,03%; seed 20261201) | **Ya** (sampel acak murni dari sisa korpus) |
| Komponen 2, `support_cue` | 335 | **Semua** unit sisa yang teksnya memuat kata sinyal dukungan (setuju, dukung, bagus, penting, wajar, dst.); kata hanya untuk memilih unit yang dibaca, bukan label | **Tidak** |

## 2. Hasil konsensus (≥ 2 dari 3 persona, bukan `sisihkan`)

| Kerangka | Dibaca | Berlabel | Positif | Negatif | Netral | Disisihkan |
|---|---:|---:|---:|---:|---:|---:|
| Komponen 1 (purposif) | 926 | 847 | 64 | 535 | 248 | 79 |
| Komponen 2 `support_cue` | 335 | 241 | 10 | 166 | 65 | 94 |
| Komponen 2 `uniform_random` | 150 | 105 | 5 | 80 | 20 | 45 |
| **Total** | **1.411** | **1.193** | **79** | **781** | **333** | **218** |

Positif 79 (6,6% dari berlabel) naik dari 64, sesuai perkiraan 75–95. Alasan penyisihan: komponen 1: arah tak terputuskan 41, di luar sasaran 25, konteks kurang 8, tanpa mayoritas 5; `support_cue`: 28 / 65 / 1 / 0; `uniform_random`: 13 / 25 / 5 / 2.

**Sampel acak sederhana (komponen 2 uniform, n = 150):** 105 unit (70,0%; CI 95% Wilson ≈ 62–77%) dapat dilabeli; 30,0% disisihkan, 16,7% di antaranya karena di luar sasaran. Di antara 105 yang berlabel: negatif 76,2%, netral 19,0%, positif 4,8% (CI lebar karena n kecil). Angka ini **indikatif** untuk sisa korpus yang belum terbaca, bukan untuk seluruh korpus, dan bergantung pada ambang penyisihan penilai AI.

## 3. Gerbang mutu

Ambang tidak diubah setelah melihat hasil. Dua gerbang tidak lolos, dengan hasil penyelidikan:

| Kelompok | Fleiss κ (≥ 0,70) | κ berpasangan min. (≥ 0,60) | Tingkat penyisihan (5–20%) | Rasio penyisihan persona (≤ 2,0) |
|---|---:|---:|---:|---:|
| Komponen 1 | 0,880 ✔ | 0,870 ✔ | 8,5% ✔ | **2,02 ✘** |
| Komponen 2 | 0,832 ✔ | 0,805 ✔ | **28,7% ✘** | 1,30 ✔ |
| Semua | 0,865 ✔ | 0,856 ✔ | 15,5% ✔ | 1,52 ✔ |

- **Komponen 2, penyisihan 28,7%.** Hampir sama pada kedua kerangka (acak seragam 30,0%; bersinyal dukungan 28,1%) dan sebagian besar `di_luar_sasaran`. Komponen 1 hanya 8,5% karena unitnya sudah dipilih dari unit yang dianggap relevan, sedangkan komponen 2 berasal dari unit yang belum pernah disaring. Ini **cerminan kerangka sampel**, bukan kerusakan anotasi (kesepakatan tetap tinggi). Konsisten dengan audit relevansi preprocessing (hanya ±53% unit final membahas alokasi).
- **Komponen 1, rasio persona 2,02.** Selisih tipis dari ambang: `skeptical` menyisihkan 11,6% dan `contextual` 5,7%, sesuai desain persona. Dicatat sebagai keterbatasan.

## 4. Audit pembacaan ulang (pembaca terpisah, pedoman sama)

Setiap unit positif (79) dan 30 unit acak yang hanya disepakati 2-dari-3 dibaca ulang tanpa melihat label.

| Pemeriksaan | n | Dikonfirmasi | Catatan |
|---|---:|---:|---|
| Positif konsensus | 79 | **65 (82,3%)** | 14 diperdebatkan: 9 dinilai `sisihkan`, 5 netral |
| Positif disepakati 3 dari 3 | 55 | 51 (92,7%) | |
| Positif disepakati 2 dari 3 | 24 | 14 (58,3%) | kelompok paling rapuh |
| Acak 2-dari-3 | 30 | 19 (63,3%) | negatif 14 dari 16; **netral 5 dari 14** |

Temuan: (1) label positif yang disepakati ketiga persona dapat diandalkan, yang hanya 2-dari-3 tidak; (2) **label netral dengan dukungan 2-dari-3 adalah yang paling lemah**: pembaca terpisah sering menilainya `sisihkan` (5 dari 14), sejalan dengan peringatan pedoman bahwa netral rawan dipakai sebagai tempat membuang kasus sulit. Menurut protokol, 14 positif yang diperdebatkan **dipertahankan tetapi ditandai** (`positive_contested`); analisis sensitivitas tanpa unit itu dilaporkan di tahap 06 (`tk3_06_synthesis_v1_rq3_association.csv`). Pemeriksaan ini dilakukan oleh satu pembaca AI, jadi ia ukuran kerapuhan, bukan kebenaran.

## 5. Pemilihan data berlabel dan split (`python analysis/03_annotation_v1.py split`)

Keputusan tim: data berlabel dipakai **25% dari korpus siap pakai** (853 dari 3.413 unit); **75% (2.560 unit) diprediksi model**. Pemotongan hanya dari negatif dan netral; **semua 79 positif dipertahankan**.

| Kelas | Berlabel jelas | Dipakai |
|---|---:|---:|
| Positif | 79 | 79 |
| Negatif | 781 | 543 |
| Netral | 333 | 231 |
| **Total** | **1.193** | **853** |

Negatif dan netral dikurangi secara acak dengan rasio yang sama (seed 20261203).

**Split 70/15/15** per komponen thread/penulis/duplikat dan bertingkat per kelas (tidak ada kebocoran; dibuktikan tes). Test dikunci.

| Partisi | Positif | Negatif | Netral | Total |
|---|---:|---:|---:|---:|
| Train | 55 | 380 | 162 | 597 |
| Validation | 12 | 81 | 34 | 127 |
| Test (dikunci) | 12 | 82 | 35 | 129 |
| **Total** | **79** | **543** | **231** | **853** |

Positif yang diperdebatkan pada audit ditandai `positive_contested` (10 di train, 1 di validation, 3 di test). Ketidakseimbangan kelas ditangani dengan bobot kelas saat pelatihan.

## 6. Anotasi oleh subagen: ketentuan dan rekam eksekusi

**Pelaksana.** Subagen AI (alat Agent Claude Code, jenis `general-purpose`), bukan manusia. Hasilnya label AI dan harus dinyatakan begitu di laporan, termasuk pernyataan penggunaan alat bantu AI. Standar lengkap: [annotation_guide.md](annotation_guide.md) (definisi label) dan [annotation_protocol.md](annotation_protocol.md) (persona, templat instruksi, gerbang mutu).

**Susunan.** Tiga persona subagen menganotasi seluruh sampel (1.411 unit) dengan pedoman dan persona yang sama. Unit dibagi menjadi 6 bagian berurutan (±240 unit) dan satu subagen mengerjakan satu persona pada satu bagian: 6 bagian × 3 persona = 18 subagen, ditambah 1 verifikator untuk audit. Hasil ketiga persona digabung menjadi satu kumpulan konsensus.

| Persona | Mandat |
|---|---|
| `literal` | menilai sikap yang **tertulis eksplisit** terhadap alokasi 2027; tidak menyimpulkan sikap yang tidak tertulis |
| `contextual` | memakai `parent_text`/`root_text` untuk memahami rujukan reply, **tanpa mewarisi sikap parent/root** |
| `skeptical` | mencari ambiguitas, sarkasme, dan target yang keliru; memilih `sisihkan` daripada menebak, tetapi tidak menyisihkan sikap yang tertulis jelas |

**Ketentuan yang mengikat setiap subagen.**
1. **Isolasi:** hanya membaca pedoman dan berkas sampel yang disamarkan (tanpa kolom kerangka sampel, bagian, atau petunjuk pemilihan); tidak boleh membuka suara persona lain, konsensus, atau laporan; folder kerja sementara terpisah.
2. **Satu keputusan per unit:** `positif`, `negatif`, `netral`, atau `sisihkan`; **tanpa skor keyakinan**. Unit yang tidak dapat dilabeli disisihkan, bukan dipaksa jadi label.
3. **Dibaca, bukan dihitung:** tiap unit dibaca satu per satu; dilarang memakai aturan kata, regex, atau pengklasifikasi untuk memutuskan label.
4. **Keluaran:** tepat satu CSV delapan kolom per bagian, satu baris per unit dengan urutan sampel; `reason` berupa parafrasa singkat yang menyebut bukti, tanpa username, permalink, atau kutipan verbatim.
5. **Tidak mengubah berkas repo lain**, dan melapor hanya jumlah keputusan (tanpa menampilkan teks post).

**Agregasi.** Label akhir = keputusan yang dipilih minimal 2 dari 3 persona dan bukan `sisihkan`; selain itu unit disisihkan dengan alasan tercatat.

**Pemeriksaan mutu** (ambang tidak diubah setelah melihat hasil): Fleiss κ ≥ 0,70, κ berpasangan ≥ 0,60, tingkat penyisihan 5–20%, rasio penyisihan antar-persona ≤ 2,0; setiap unit positif dibaca ulang oleh verifikator terpisah, ditambah 30 unit acak yang hanya disepakati 2-dari-3. Hasilnya di §3 dan §4.

**Rekam eksekusi.** Komponen 2 dan audit dijalankan pada 25 November 2026. Tidak ada override model per agen sehingga mengikuti model sesi; **ID model tiap subagen tidak dicatat alat** (keterbatasan penelusuran). Tidak ada insiden isolasi yang dilaporkan. Suara asli (komponen 1 dan komponen 2, serta berkas verifikator) di-hash di manifest dan tidak boleh disunting atau dihapus; memanggil ulang model tidak dijamin menghasilkan suara yang sama. Dari 1.000 unit di berkas suara komponen 1, 926 ada di korpus sekarang dan diimpor (`reports/tk3_03_annotation_v1_batch1_import.csv`).

## 7. Batas yang harus dilaporkan

1. Penilai AI satu keluarga model; kesepakatan tinggi bukan validasi kebenaran.
2. Sampel diperkaya positif; hanya 150 unit acak yang boleh dipakai untuk proporsi (dan hanya untuk sisa korpus yang belum terbaca).
3. Label netral 2-dari-3 dan positif 2-dari-3 rapuh menurut audit; sensitivitas wajib dilaporkan.
4. Positif di validation dan test hanya 12 per partisi: laporkan jumlah per kelas dan interval kepercayaan.
5. Banyak reply hanya dapat dinilai dari teksnya sendiri karena parent hilang (50% unit komponen 2 berstatus konteks hilang).

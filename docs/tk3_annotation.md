# Data berlabel TK3

Eksperimen sentimen memakai `split.csv` dari tahap 03. Isinya 853 dari 3.413 unit, dengan kelas `positif`, `negatif`, dan `netral`. Kedua model sentimen memakai partisi yang sama. Untuk melatih model, ambil berkas split asli dari handoff privat tim. Prosedur untuk membentuk ulang split dari arsip keputusan ada di [panduan reproduksi](handoff.md).

## 1. Ketentuan anotasi

Tiga anotator berbasis LLM menghasilkan keputusan di luar pipeline. Mereka membaca sampel yang disamarkan secara independen, dengan fokus pada sikap eksplisit, konteks reply, dan ambiguitas. Ketiganya memakai [pedoman label yang sama](annotation_guide.md). Versi model per anotator tidak tercatat. Untuk memasukkan unit ke data berlabel, tahap 03 memerlukan dua keputusan yang sama dari tiga anotator pada salah satu kelas sentimen.

## 2. Dari sampel ke 25% data berlabel

1.411 unit korpus `pp3` dibaca ketiga agen dalam dua putaran: 926 unit putaran 1 (sampel purposif yang diperkaya positif) dan 485 unit putaran 2 (150 acak sederhana dari unit yang belum terbaca, ditambah 335 unit yang teksnya memuat kata sinyal dukungan; kata itu hanya untuk memilih unit yang dibaca, bukan label). Tahap `sample` menulis `sample/units.csv` yang memuat kedua putaran dalam urutan anotasi, tanpa label atau penanda kerangka. Tahap `run` menarik ulang putaran kedua (seed 20261201) untuk memeriksa urutan suara. Unit putaran 1 hanya dikenal dari berkas suaranya: pemilihannya mendahului pipeline ini dan tidak dapat direproduksi dengan skrip. Semua 1.411 unit yang dibaca ada di `consensus.csv` (putaran, kerangka, label). Hasil konsensus menjadi **1.193 unit berlabel** dan 218 disisihkan. Agar data berlabel = 25% korpus, semua 79 positif dipertahankan dan negatif/netral dipotong secara acak dengan rasio yang sama (seed 20261203). Lalu dibagi **70/15/15** per komponen thread/penulis/duplikat (tanpa kebocoran, dibuktikan tes) dan bertingkat per kelas; test dikunci.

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

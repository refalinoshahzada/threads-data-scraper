# Pedoman anotasi TK3 (versi `tk3_v2`): standar label positif, negatif, netral

Pedoman ini adalah **satu-satunya definisi label**. Ia dipakai sama persis oleh ketiga persona anotator; persona hanya mengubah sudut pemeriksaan, bukan definisi ([annotation_protocol.md](annotation_protocol.md)). Penilai adalah subagen AI, bukan manusia; hasilnya label AI dan tidak boleh disebut ground truth. Mengubah isi pedoman setelah anotasi berjalan berarti versi baru (`tk3_v3`); berkas ini di-hash di manifest.

## 1. Apa yang dinilai

**Sikap penulis unit terhadap alokasi anggaran MBG/BGN 2027**: besar atau kenaikannya, sumber pendanaan, prioritas dibanding sektor lain (pendidikan, kesehatan, bencana, program lain), efisiensi dan pemangkasan, transparansi dan penggunaan dana.

Bukan yang dinilai: sikap terhadap manfaat atau pelaksanaan program tanpa kaitan dana (rasa makanan, keracunan sebagai kejadian), sikap terhadap tokoh, dan sikap parent/root. `parent_text` dan `root_text` hanya membantu memahami rujukan reply; **sikap parent tidak boleh diwariskan** ke penulis unit. Popularitas, metadata penulis, dan dugaan identitas penulis tidak dipakai.

## 2. Keputusan yang tersedia (tepat satu per unit)

`positif`, `negatif`, `netral`, atau `sisihkan`. **Tidak ada skor keyakinan**, tidak ada kelas "tidak jelas" sebagai label, dan tidak ada kelas "di luar sasaran" sebagai label. Ketidakpastian dinyatakan dengan `sisihkan`: unit itu keluar dari data berlabel, bukan dipaksa menjadi label.

## 3. Standar tiap label

### 3.1 `positif`: penulis mendukung *alokasi*

**Bukti minimal (cukup satu, dan harus tertulis atau jelas tersirat dari teks unit):**
1. menyetujui atau membenarkan besarnya anggaran atau kenaikannya;
2. membenarkan pendanaan dengan alasan (gizi anak, kualitas SDM, ekonomi lokal) **yang dikaitkan dengan dana/alokasi**;
3. membela alokasi dari kritik atau pemangkasan;
4. menyerukan agar anggaran dipertahankan, ditambah, atau dicairkan;
5. mengapresiasi keputusan alokasi atau penetapan anggaran.

**Uji:** *"Apakah penulis menginginkan alokasi ini tetap, naik, atau dibenarkan?"* Ya, jelas → positif.

**Bukan positif (→ `sisihkan` / `di_luar_sasaran`):** memuji manfaat program tanpa kaitan pendanaan ("anak-anak senang makan gratis"); seruan umum "MBG harus lanjut" **tanpa** menyebut atau menyiratkan dana. Seruan mempertahankan program dihitung positif hanya bila teks atau konteks langsung menunjuk pendanaan (mis. menolak pemangkasan, "anggarannya jangan dikurangi").

**Pola yang sering keliru:** (a) kata "setuju", "bagus", "mantap" tanpa objek yang jelas; (b) dukungan terhadap tujuan program bersama kritik terhadap besar anggaran (itu **negatif**); (c) mengutip pejabat yang membela anggaran tanpa menyatakan setuju (itu **netral**).

### 3.2 `negatif`: penulis mengkritik atau menolak *alokasi*

**Bukti minimal (cukup satu):**
1. menyatakan terlalu besar, tidak layak, atau tidak realistis;
2. menyatakan mengorbankan sektor lain (pendidikan, kesehatan, bencana, subsidi, gaji guru);
3. menuduh boros, tidak efisien, tidak transparan, atau rawan korupsi dalam penggunaan dana;
4. menuntut dipangkas, dialihkan, ditinjau ulang, atau dihentikan;
5. sarkasme yang arah kritiknya terhadap anggaran jelas.

**Uji:** *"Apakah penulis menginginkan alokasi ini dikurangi, dikoreksi, atau dikritik?"* Ya, jelas → negatif.

**Bukan negatif:** keluhan pelaksanaan (keracunan, rasa, porsi) tanpa kaitan dengan besar atau penggunaan anggaran (→ `sisihkan`); bila dikaitkan ("anggaran sebesar itu tapi anak keracunan") → negatif. Pertanyaan retoris yang arah kritiknya jelas ("anggaran segini besar, katanya efisien?") adalah negatif, bukan netral.

### 3.3 `netral`: jelas membahas alokasi, tetapi penulis tidak menilai

Netral adalah posisi yang **teramati** (tidak ada penilaian evaluatif), **bukan** "tidak tahu" atau "tidak jelas". Unit harus jelas membahas alokasi anggaran 2027.

**Bentuk yang sah (cukup satu):**
1. melaporkan fakta, angka, atau berita tanpa komentar menilai (termasuk judul berita);
2. mengutip atau meneruskan pernyataan pihak lain tanpa menyatakan setuju atau tidak;
3. bertanya untuk informasi ("dari pos mana dananya?") tanpa nada menyindir;
4. menjelaskan mekanisme atau hitungan anggaran secara deskriptif;
5. memaparkan dua sisi seimbang tanpa condong.

**Uji:** *"Dapatkah pembaca mengetahui apakah penulis ingin alokasi dipertahankan atau dikurangi?"* Tidak dapat, **karena penulis memang tidak menilai** → netral.

**Bukan netral (→ `sisihkan`):** unit yang tidak dipahami, konteks hilang, sarkasme ambigu, atau reaksi satu kata tanpa objek. Netral tidak boleh dipakai sebagai tempat membuang kasus sulit.

## 4. Kapan unit disisihkan (`sisihkan`)

Isi `set_aside_reason` dengan **satu** nilai:

| Nilai | Kapan |
|---|---|
| `di_luar_sasaran` | tidak membahas alokasi anggaran 2027 (manfaat program tanpa dana, kejadian pelaksanaan tanpa kaitan dana, isu lain) |
| `konteks_kurang` | reply yang rujukannya tidak dapat dipastikan dari teks sendiri maupun parent/root yang tersedia |
| `arah_tak_terputuskan` | membahas anggaran 2027 tetapi arah sikapnya tidak dapat ditentukan (sarkasme ambigu, sikap bercampur tanpa dominan) |

## 5. Aturan penentu untuk kasus sulit

| Kasus | Keputusan |
|---|---|
| Mendukung tujuan program tetapi mengkritik besar anggaran | `negatif` |
| Mengkritik pelaksanaan tetapi membela besar anggaran | `positif` |
| Bersyarat ("setuju asal transparan") | ikuti sikap terhadap alokasi bila dominan terbaca; bila syarat sama kuat dengan dukungan → `sisihkan` (`arah_tak_terputuskan`) |
| Sikap campuran | nilai sikap **dominan** terhadap alokasi; bila tidak ada yang dominan → `sisihkan` |
| Kutipan sikap pihak lain tanpa penegasan penulis | `netral` |
| Dibagikan dengan komentar setuju/tidak setuju | ikuti komentar penulis |
| Sarkasme | nilai arah yang jelas; bila arah tidak pasti → `sisihkan` |
| Reply satu kata ("setuju", "bener") | hanya bila teks sendiri menyebut objeknya; selain itu `sisihkan` (`konteks_kurang`) |
| Klaim yang meragukan/hoaks tentang angka | nilai sikap penulis, bukan kebenaran klaim |

## 6. Format keluaran per anotator

CSV (QUOTE_ALL, UTF-8), delapan kolom: `unit_id,agent_id,guide_version,sample_version,decision,set_aside_reason,evidence_cue,reason`.

- `decision`: `positif|negatif|netral|sisihkan`.
- `set_aside_reason`: kosong kecuali `decision=sisihkan`; maka salah satu dari tiga nilai di §4.
- `evidence_cue` (jenis bukti pada teks, bukan skor keyakinan): `eksplisit|implisit_konteks|sarkasme_jelas|informatif|pertanyaan|kutipan`; kosong bila `sisihkan`.
- `reason`: parafrasa singkat berbahasa Indonesia (≥ 3 karakter) yang menyebut bukti yang dipakai; **tanpa username, permalink, atau kutipan verbatim**.

## 7. Agregasi

Label akhir = keputusan yang dipilih **minimal dua dari tiga** persona dan bukan `sisihkan`. Unit tanpa mayoritas, atau yang mayoritasnya `sisihkan`, disisihkan dengan alasan tercatat dan tidak masuk data berlabel. Jumlah suara setuju (2 atau 3), tingkat penyisihan, dan kappa antar persona dilaporkan sebagai ukuran keandalan.

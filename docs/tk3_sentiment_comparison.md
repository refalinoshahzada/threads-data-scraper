# Perbandingan model sentimen TK3

Eksperimen ini membandingkan dua model BERT untuk klasifikasi sentimen Threads, yaitu IndoBERTweet dan IndoBERT. Keduanya memakai korpus, label konsensus, split, dan anggaran fine-tuning yang sama. SHA-256 korpus dan split cocok dengan manifest asli. Pembagian data mencakup 597 unit train, 127 validation, dan 129 test. [Manifest IndoBERTweet](../metadata/analysis_04_sentiment_v1_finetune_manifest.json)

| Model | Macro-F1 validation | Macro-precision test | Macro-recall test | Macro-F1 test | 95% CI macro-F1 test | F1 positif | F1 negatif | F1 netral |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| IndoBERTweet (ansambel) | 0,7370 | 0,8093 | 0,6834 | 0,7040 | 0,5739–0,8098 | 0,3750 | 0,8876 | 0,8493 |
| IndoBERT (ansambel) | 0,7166 | 0,6429 | 0,6238 | 0,6189 | 0,5439–0,7047 | 0,1250 | 0,8706 | 0,8611 |

Pada test, IndoBERTweet unggul 8,51 poin macro-F1 dari IndoBERT. Selisih paling besar ada pada F1 kelas positif (0,375 vs. 0,125). IndoBERTweet mengenali 3 dari 12 contoh positif dan IndoBERT 1. IndoBERT salah mengklasifikasikan 10 dari 12 contoh positif sebagai negatif. IndoBERT memiliki F1 netral tertinggi, dengan jumlah netral yang benar sama dengan IndoBERTweet (31 dari 35) dan lebih sedikit prediksi netral yang keliru. [Metrik dua Transformer](../reports/tk3_04_sentiment_indobert_comparison_v1_metrics.csv) · [Confusion matrix dua Transformer](../reports/tk3_04_sentiment_indobert_comparison_v1_confusion.csv)

Hasil mendukung penggunaan IndoBERTweet untuk analisis sentimen korpus ini, dengan perhatian khusus pada recall positif yang masih rendah. Pretraining IndoBERTweet pada teks media sosial Indonesia memberi alasan untuk mengujinya pada Threads. Eksperimen ini membandingkan checkpoint beserta tokenizer masing-masing, sehingga sumber selisihnya belum terisolasi. Interval di tabel berlaku per model. Jumlah contoh positif di test kecil, dan evaluasi mengukur kecocokan dengan label konsensus AI. [Paper IndoBERTweet](https://aclanthology.org/2021.emnlp-main.833/)

## Menjalankan IndoBERT

Pembanding Transformer memakai `indolem/indobert-base-uncased`, model bahasa Indonesia umum yang menjadi dasar eksperimen IndoBERTweet. Skrip memakai `text_model` pp3, label konsensus, split, dan anggaran pelatihan yang sama dengan run IndoBERTweet. Setiap model memakai tokenizernya sendiri. Sembilan run per model mencakup tiga laju belajar (2e-5, 3e-5, 5e-5) × tiga seed dengan batch 16, batas 128 token, maksimal lima epoch, dan loss berbobot kelas. Epoch dan laju belajar dipilih dengan macro-F1 validation. Probabilitas tiga seed pada laju belajar terpilih dirata-ratakan untuk evaluasi test. [IndoBERT](https://aclanthology.org/2020.coling-main.66/) · [IndoBERTweet](https://aclanthology.org/2021.emnlp-main.833/)

1. Letakkan `data/processed/threads_2026-09_pp3_final.csv` dan `data/analysis/03_annotation_v1/split.csv` asli di path tersebut. Skrip memeriksa keduanya terhadap manifest IndoBERTweet sebelum training. Jika hanya memiliki ekspor mentah, jalankan preprocessing pp3 sesuai [README](../README.md) untuk menghasilkan korpus final. Split berasal dari handoff anotasi tim.
2. Gunakan environment analisis yang didokumentasikan di [README](../README.md). CUDA memakai fp16 autocast seperti run asli. CPU juga didukung dengan fp32 dan dicatat di manifest. Dari PowerShell, jalankan perintah berikut. Unduhan memuat checkpoint publik dan tokenizer.

```powershell
python analysis/04_sentiment_indobert_comparison_v1.py --check-inputs
hf download indolem/indobert-base-uncased config.json pytorch_model.bin vocab.txt tokenizer_config.json special_tokens_map.json added_tokens.json --revision 7ccb3cd0f5b08ffbaa465aade22328e8600e23eb
python analysis/04_sentiment_indobert_comparison_v1.py
python scripts/verify_manifest.py metadata/analysis_04_sentiment_indobert_comparison_v1_manifest.json
```

Fine-tuning IndoBERT selesai pada GPU Tesla T4 Kaggle dengan PyTorch 2.11.0+cu130 dan Transformers 5.13.0. Rata-rata macro-F1 validation dari tiga seed memilih laju belajar 5e-5. Hasil IndoBERTweet berasal dari run TK3 yang sudah disimpan dan memakai lingkungan GPU yang berbeda. Keluaran Kaggle diverifikasi terhadap manifest run sebelum disalin ke repo. [Skrip yang dipakai di Kaggle](https://github.com/refalinoshahzada/threads-data-scraper/blob/cb1ba7b/analysis/04_sentiment_indobert_comparison_v1.py) · [Sembilan run IndoBERT](../reports/tk3_04_sentiment_indobert_comparison_v1_runs.csv) · [Notebook privat Kaggle dan manifest run](https://www.kaggle.com/code/andharuhanif/tk3-indobert-vs-indobertweet?scriptVersionId=377065215)

## Validasi anotasi untuk laporan

Fleiss κ mencapai 0,865. Audit baca ulang oleh anotator LLM terpisah mengonfirmasi 65 dari 79 positif konsensus dan 19 dari 30 kasus sampel dengan persetujuan 2 dari 3. Pemeriksaan ini mengukur kesepakatan dan kerapuhan label. Validasi dengan penilai manusia masih terbuka. [Metode anotasi](tk3_annotation.md)

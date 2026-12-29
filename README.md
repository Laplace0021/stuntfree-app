# Stuntfree

Aplikasi Flask untuk memantau pertumbuhan anak, mencatat pengukuran, memperkirakan status pertumbuhan, dan menghasilkan rekomendasi adaptif dengan Gemma AI.

## Fitur

- Registrasi dan login melalui Appwrite serta Flask-Login.
- Manajemen data anak berdasarkan pengguna yang login.
- Perhitungan usia anak dalam bulan berdasarkan tanggal lahir.
- Pengukuran berat dan tinggi dengan validasi server.
- Status pertumbuhan: Normal, Pendek, atau Sangat Pendek.
- Estimasi pemulihan dalam bulan.
- Riwayat pengukuran dalam tabel untuk setiap anak.
- Rekomendasi adaptif Gemma AI dengan fallback offline.
- CSRF protection dan logout berbasis POST.

## Struktur Root

```text
.
├── app/
│   ├── blueprints/
│   ├── models/
│   ├── services/
│   └── templates/
├── docs/
├── tests/
├── main.py
├── run.py
├── wsgi.py
├── requirements.txt
├── vercel.json
├── .env.example
└── .vercelignore
```

## Menjalankan Lokal

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

Aplikasi tersedia di `http://127.0.0.1:5000`.

## Environment Variables

Isi nilai rahasia pada `.env` lokal atau environment variables Vercel. Jangan commit `.env`.

| Variable | Fungsi |
| --- | --- |
| `FLASK_SECRET_KEY` | Menandatangani sesi Flask |
| `APPWRITE_ENDPOINT` | Endpoint Appwrite |
| `APPWRITE_PROJECT_ID` | Project ID Appwrite |
| `APPWRITE_API_KEY` | Server API key Appwrite |
| `APPWRITE_DATABASE_ID` | Database ID Appwrite |
| `GEMINI_API_KEY` | API key Google Gemini Developer |
| `GEMMA_MODEL` | Model AI utama, default `gemini-3.1-flash-lite` |
| `GEMMA_FALLBACK_MODEL` | Model cadangan teks, default `gemma-4-26b-a4b-it`. Isi kosong untuk menonaktifkan. |
| `GEMMA_TIMEOUT_MS` | Timeout per panggilan teks dalam milidetik, 1000–15000, default 10000. |
| `CHAT_FALLBACK_MODEL`, `SUMMARY_FALLBACK_MODEL` | Opsional. Mengganti cadangan umum khusus untuk chat atau ringkasan. Rekomendasi memakai `SUMMARY_FALLBACK_MODEL` jika disetel. |
| `RECOMMENDATION_FALLBACK_MODEL` | Opsional. Mengganti model cadangan khusus rekomendasi. |

Setiap permintaan teks mencoba maksimal dua model berbeda, masing-masing satu kali.
Rekomendasi yang ditolak validator hanya bisa diperbaiki oleh model cadangan jika belum dipakai.
Jika masih memakai `GEMMA_LAST_RESORT_MODEL`, nilainya menjadi cadangan saat `GEMMA_FALLBACK_MODEL` belum disetel.
Periksa variabel lama di server dan mulai ulang aplikasi setelah mengubah konfigurasi.
Pengukuran tetap tersimpan saat layanan AI gagal. Tombol **Coba lagi** memulai permintaan baru.

## Menjalankan Tes

```bash
python -m unittest discover -s tests -v
# Dengan pytest, sertakan juga pengujian model dan validasi.
python -m pytest -q tests ml_handoff/tests -o pythonpath=ml_handoff
```

## Deploy Vercel

Root Directory Vercel harus menggunakan root repository (kosong/default), karena
`vercel.json`, `main.py`, dan `requirements.txt` berada di root repo. Runtime
Python disetel ke 3.12 melalui `.python-version`.

1. Hubungkan repository GitHub ke Vercel.
2. Pastikan Root Directory kosong atau menunjuk ke root repository.
3. Masukkan environment variable yang dibutuhkan di Project Settings. `GEMINI_API_KEY`
   mengaktifkan fitur AI; konfigurasi Appwrite diperlukan untuk login dan data.
4. Deploy; `vercel.json` memakai `main.py` sebagai entrypoint function.
5. Setelah deployment berstatus **Ready**, cek `/` dan `/health` pada domain produksi.
   **Ready** menandakan build selesai, bukan bahwa Flask berhasil start saat request.

Sebelum deploy, verifikasi dependency pada environment bersih. `requirements.txt`
harus memuat semua library yang diimpor saat startup, termasuk `numpy` dan `pandas`
yang dipakai oleh rule engine. `requirements-ml.txt` tidak dipasang otomatis oleh
Vercel.

```bash
python3 -m venv /tmp/stuntfree-vercel-check
/tmp/stuntfree-vercel-check/bin/pip install -r requirements.txt
/tmp/stuntfree-vercel-check/bin/python scripts/verify_vercel_runtime.py
```

Pemeriksaan ini memuat dependency aplikasi dan tabel referensi klasifikasi, lalu
memastikan `/` dan `/health` mengembalikan HTTP 200. Kalau gagal karena import,
tambahkan dependency yang hilang ke `requirements.txt` dalam commit yang sama
dengan kode yang membutuhkannya. Kalau gagal karena file referensi, pastikan file
tersebut ikut masuk deployment dan tidak dikecualikan oleh `.vercelignore` atau
`excludeFiles`.

## Dokumentasi

Lihat [docs/README.md](docs/README.md) dan [docs/CHANGELOG.md](docs/CHANGELOG.md).

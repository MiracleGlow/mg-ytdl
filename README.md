# MG-YTDL (Flask Web UI)

Versi web ringan dari MG-YTDL yang berjalan di server Linux biasa menggunakan **Flask + HTML/CSS/JS** (tanpa Gradio).

## Fitur
- Tema terang sederhana dan responsif (tanpa gradasi berlebihan).
- Pilihan tombol dinamis:
  - **Mode Video**: menampilkan pilihan Codec Video (`Otomatis`, `H.264 + AAC`, `VP9`, `AV1`), Container (`MKV`, `MP4`, `WEBM`), dan Resolusi (`Terbaik` sampai `144p`).
  - **Mode Audio**: menampilkan pilihan Codec Audio (`OPUS (Original)`, `MP3 (192 kbps)`, `M4A / AAC`, `Otomatis`).
- **Fallback otomatis ke codec auto**: jika codec/format yang diminta tidak tersedia, aplikasi otomatis mengganti ke format terbaik yang tersedia dan menampilkan pemberitahuan singkat beserta detail file hasilnya (format, ukuran, durasi, resolusi, codec video/audio, bahasa).
- Pembersihan otomatis file sementara: file langsung dihapus segera setelah selesai diunduh oleh klien, ditambah background auto-cleanup (default tiap 30 detik) untuk menghapus file yang tidak jadi diunduh atau terputus setelah 5 menit.

## Persiapan di Server Linux

1. Install FFmpeg (wajib untuk merge video/audio dan konversi MP3):
   ```bash
   sudo apt update && sudo apt install -y ffmpeg python3-venv
   ```
   *(Opsional)* Beberapa format YouTube terbaru menyarankan runtime JavaScript seperti `deno` agar semua format tersedia.

2. Buat virtual environment dan install dependensi:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -U pip
   pip install -r requirements.txt
   ```

## Menjalankan Aplikasi

### Development / Langsung
```bash
python3 app.py
```
Buka `http://IP_SERVER:5000` di browser.

### Production (Gunicorn)
```bash
gunicorn -w 1 --threads 4 -b 0.0.0.0:5000 --timeout 600 app:app
```
> Catatan: Gunakan `-w 1 --threads 4` agar daftar file sementara di memori (`FILES`) selalu sinkron antar request.

## Variabel Lingkungan (Opsional)
- `HOST` (default: `0.0.0.0`)
- `PORT` (default: `5000`)
- `DOWNLOAD_DIR` (default: `./downloads`)
- `FILE_TTL_SECONDS` (default: `300`, yaitu 5 menit untuk fallback file yang tidak jadi diunduh atau terputus)
- `CLEANUP_INTERVAL_SECONDS` (default: `30`, interval pengecekan background auto-cleanup dalam detik)
- `FLASK_DEBUG` (default: `0`)

## Privasi, Ketentuan & Disclaimer
Lihat [PRIVACY_AND_TERMS.md](PRIVACY_AND_TERMS.md) (juga tersedia langsung di halaman `/privacy` saat aplikasi berjalan). Disarankan untuk mengisi kontak admin/takedown dan menggunakan aplikasi ini untuk kebutuhan pribadi, edukasi, atau jaringan internal. Dokumen tersebut merupakan template informasi umum, bukan nasihat hukum resmi.

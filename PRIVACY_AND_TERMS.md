# Kebijakan Privasi & Ketentuan Penggunaan (Privacy & Terms)

> **Catatan:** Dokumen ini adalah template informasi umum untuk aplikasi **MG-YTDL**, bukan nasihat hukum resmi. Pengelola server (deployer) disarankan menyesuaikan ketentuan ini dengan hukum dan regulasi yang berlaku di wilayah masing-masing (termasuk UU ITE, UU Hak Cipta, GDPR, atau DMCA).

---

## 1. Disclaimer & Non-Afiliasi
- **MG-YTDL** adalah perangkat lunak alat bantu teknis sumber terbuka yang tidak berafiliasi, tidak didukung, dan tidak disponsori oleh YouTube, Google LLC, maupun penyedia platform media lainnya.
- Aplikasi ini hanya bertindak sebagai antarmuka teknis untuk memproses tautan yang **dimasukkan secara sukarela oleh pengguna**.

## 2. Tanggung Jawab Pengguna & Hak Cipta
Dengan menggunakan aplikasi ini, pengguna menyatakan dan setuju bahwa:
1. Pengguna **bertanggung jawab penuh** atas setiap tautan yang dikirimkan dan konten yang diunduh.
2. Pengguna hanya akan mengunduh konten yang:
   - Merupakan milik sendiri,
   - Berada di domain publik (public domain),
   - Menggunakan lisensi yang mengizinkan pengunduhan (mis. Creative Commons), atau
   - Telah memperoleh izin tertulis dari pemegang hak cipta.
3. Pengguna wajib mematuhi hukum hak cipta yang berlaku serta **Terms of Service (Ketentuan Layanan)** dari platform sumber konten.
4. Dilarang menggunakan aplikasi ini untuk pembajakan, distribusi ulang tanpa izin, pelanggaran hak kekayaan intelektual, atau aktivitas melanggar hukum lainnya.

## 3. Kebijakan Privasi
- **Tidak ada akun atau pelacakan pribadi:** Aplikasi ini tidak meminta registrasi, login, nama, email, kata sandi, atau data pembayaran.
- **Penyimpanan sementara:** File media yang diproses disimpan sementara di server (`DOWNLOAD_DIR`) hanya untuk memungkinkan pengguna mengunduhnya kembali.
- **Penghapusan otomatis:** File langsung dihapus dari server segera setelah selesai diunduh oleh klien. File yang tidak jadi diunduh atau terputus dibersihkan otomatis di latar belakang setelah batas waktu fallback `FILE_TTL_SECONDS` (default: **5 menit**).
- **Tidak dibagikan ke pihak ketiga:** Aplikasi tidak menjual, menyewakan, atau membagikan URL maupun file yang diproses kepada pihak ketiga.
- **Log server standar:** Pengelola server atau web server/reverse proxy (misalnya Nginx/Gunicorn) mungkin mencatat log teknis standar (seperti alamat IP, waktu akses, dan status HTTP) semata-mata untuk keamanan, pemeliharaan, dan pencegahan penyalahgunaan.

## 4. Batasan Tanggung Jawab (Limitation of Liability)
- Perangkat lunak ini disediakan **apa adanya ("AS IS")** tanpa jaminan dalam bentuk apa pun, baik tersurat maupun tersirat.
- Pengembang maupun pengelola server (deployer) tidak bertanggung jawab atas:
  - Pelanggaran hukum atau hak cipta yang dilakukan oleh pengguna,
  - Kerugian langsung maupun tidak langsung akibat penggunaan atau ketidakmampuan menggunakan aplikasi,
  - Perubahan kebijakan, pembatasan, atau pemblokiran dari platform sumber pihak ketiga.

## 5. Permintaan Penghapusan & Kontak (Takedown)
Apabila Anda adalah pemegang hak cipta atau pihak berwenang yang memiliki keberatan terkait penggunaan instance ini, silakan hubungi pengelola server:
- **Pengelola / Admin Server:** `[Isi Nama / Organisasi]`
- **Email Kontak:** `[Isi Email Admin Server]`
- **Tindakan:** Pengelola dapat memblokir tautan/akses tertentu atau mematikan layanan apabila ditemukan indikasi penyalahgunaan.

## 6. Rekomendasi untuk Pengelola Server (Deployer)
- Gunakan aplikasi ini untuk **kebutuhan pribadi, edukasi, atau jaringan internal (private/self-hosted)**.
- Jika dibuka ke publik, pertimbangkan menambahkan pembatasan laju (rate limiting), autentikasi akses, dan pengisian informasi kontak admin di halaman `/privacy`.
- Jangan menyimpan file unduhan pengguna secara permanen atau mengindeks ulang konten untuk didistribusikan ke publik.

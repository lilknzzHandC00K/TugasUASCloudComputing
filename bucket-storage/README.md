# Bucket Storage

Simulasi object storage (bucket -> folder -> file) berbasis web untuk UAS Cloud Computing.

## Fitur
- Buat dan hapus bucket (5 bucket awal: akademik, dosen, materi, administrasi, arsip)
- Folder bertingkat, breadcrumb, buat dan hapus folder
- Unggah file lewat tombol atau drag and drop (PDF, DOCX, XLSX, JPG; maks. 25 MB)
- Pencarian nama file/folder (tidak peka huruf besar-kecil, bisa semua bucket)
- Unduh/buka file, hapus file, total pemakaian

## Struktur
```
server.js        backend Express (REST API + file statis)
public/          frontend (index.html, style.css, app.js)
tools/           make_samples.py, seed.js, e2e_test.py
samples/         contoh file untuk data awal
deploy/          nginx.conf, bucket-storage.service
Dockerfile       alternatif deploy
DEPLOY.md        panduan deploy ke cloud server
```

## Menjalankan lokal
```bash
npm install
npm start                 # http://localhost:3000
node tools/seed.js        # isi 5 bucket + folder + file contoh lewat API
```

## API
| Metode | Endpoint | Fungsi |
|---|---|---|
| GET | `/api/buckets` | Daftar bucket + total pemakaian |
| POST | `/api/buckets` | Buat bucket `{name}` |
| DELETE | `/api/buckets/:b` | Hapus bucket |
| GET | `/api/buckets/:b/list?prefix=` | Isi folder |
| POST | `/api/buckets/:b/folders` | Buat folder `{path}` |
| POST | `/api/buckets/:b/upload?prefix=` | Unggah file (multipart `files`) |
| GET | `/api/buckets/:b/search?q=&all=1` | Cari nama |
| GET | `/api/buckets/:b/file?path=&download=1` | Buka/unduh file |
| DELETE | `/api/buckets/:b/object?path=` | Hapus file/folder |

Pengujian otomatis: `python3 tools/e2e_test.py` (butuh Playwright + Chrome).

Catatan: aplikasi ini simulasi tanpa autentikasi, sesuai soal ("akses publik"). Untuk produksi
tambahkan login dan batasi akses tulis.

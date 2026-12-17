"""Membuat laporan praktikum PDF. Jalankan: python3 tools/make_report.py <output.pdf>"""
import sys, json
from pathlib import Path
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                Image, PageBreak, KeepTogether, Preformatted)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

ROOT = Path(__file__).resolve().parent.parent
SS = ROOT / "docs" / "screenshots"
OUT = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "Laporan_UAS_Cloud_Computing.pdf")
BLUE = colors.HexColor("#1F6FEB")

st = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=st["Heading1"], textColor=BLUE, fontSize=15, spaceBefore=10, spaceAfter=6, keepWithNext=1)
H2 = ParagraphStyle("H2", parent=st["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=4, keepWithNext=1)
B = ParagraphStyle("B", parent=st["BodyText"], fontSize=10, leading=14, spaceAfter=4)
CAP = ParagraphStyle("CAP", parent=B, fontSize=8.5, textColor=colors.HexColor("#555555"), alignment=1)
CODE = ParagraphStyle("CODE", fontName="Courier", fontSize=8, leading=10)
TITLE = ParagraphStyle("T", parent=st["Title"], fontSize=22, textColor=BLUE, leading=27)
CELL = ParagraphStyle("CELL", parent=B, fontSize=8.5, leading=11, spaceAfter=0)


def P(t, s=B): return Paragraph(t, s)
def bullets(items): return [P("&bull; " + i) for i in items]


def table(rows, widths, header=True):
    t = Table([[P(str(c), CELL) for c in r] for r in rows], colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#bbbbbb")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8F0FE"))]
    t.setStyle(TableStyle(style))
    return t


def shot(name, caption, w=15.5 * cm):
    im = PILImage.open(SS / name); r = im.height / im.width
    return KeepTogether([Image(str(SS / name), width=w, height=w * r), P(caption, CAP), Spacer(1, 6)])


def box(d, x, y, w, h, title, lines, fill):
    d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=fill, strokeColor=colors.HexColor("#334155"), strokeWidth=1))
    d.add(String(x + w / 2, y + h - 14, title, textAnchor="middle", fontName="Helvetica-Bold", fontSize=9))
    for i, l in enumerate(lines):
        d.add(String(x + w / 2, y + h - 28 - i * 10.5, l, textAnchor="middle", fontName="Helvetica", fontSize=7.5))


def arrow(d, x1, y, x2, label):
    d.add(Line(x1, y, x2, y, strokeColor=colors.HexColor("#334155"), strokeWidth=1.3))
    d.add(Polygon([x2, y, x2 - 6, y + 3.5, x2 - 6, y - 3.5], fillColor=colors.HexColor("#334155"), strokeColor=None))
    d.add(String((x1 + x2) / 2, y + 6, label, textAnchor="middle", fontName="Helvetica", fontSize=7))


def architecture():
    d = Drawing(16.5 * cm, 6.2 * cm)
    y, h = 55, 95
    box(d, 0, y, 92, h, "Administrator", ["Browser", "(Chrome/Edge)"], colors.HexColor("#F1F5F9"))
    box(d, 118, y, 105, h, "Nginx", ["port 80/443", "reverse proxy", "batas unggah 50 MB"], colors.HexColor("#FEF3C7"))
    box(d, 252, y, 112, h, "Node.js + Express", ["REST API /api/*", "multer (upload)", "validasi nama & path", "file statis (frontend)"], colors.HexColor("#DBEAFE"))
    box(d, 392, y, 78, h, "Disk server", ["DATA_DIR/", "bucket/folder/", "file"], colors.HexColor("#DCFCE7"))
    arrow(d, 92, y + 50, 118, "HTTP")
    arrow(d, 223, y + 50, 252, "proxy")
    arrow(d, 364, y + 50, 392, "fs")
    d.add(String(235, 38, "Frontend (index.html, style.css, app.js) disajikan Express dan berjalan di browser;", textAnchor="middle", fontName="Helvetica", fontSize=7.5))
    d.add(String(235, 27, "app.js memanggil REST API memakai fetch(). Proses dijalankan systemd (auto-restart).", textAnchor="middle", fontName="Helvetica", fontSize=7.5))
    return d


def flow():
    d = Drawing(16.5 * cm, 2.2 * cm)
    steps = ["Buat bucket", "Buat folder", "Unggah file", "Cari file", "Deploy"]
    w = 80
    for i, s in enumerate(steps):
        x = i * 94
        d.add(Rect(x, 14, w, 30, rx=5, ry=5, fillColor=colors.HexColor("#E8F0FE"), strokeColor=BLUE))
        d.add(String(x + w / 2, 26, s, textAnchor="middle", fontName="Helvetica-Bold", fontSize=8.5))
        if i < 4:
            d.add(Line(x + w, 29, x + 94, 29, strokeColor=BLUE, strokeWidth=1.2))
    return d


def footer(c, doc):
    c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.grey)
    c.drawString(2 * cm, 1.2 * cm, "UAS Cloud Computing - Bucket Storage")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Halaman {doc.page}")
    c.restoreState()


results = json.loads((SS / "hasil_uji.json").read_text())
doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                        title="Laporan UAS Cloud Computing - Bucket Storage", author="")
S = []

# ---- sampul
S += [Spacer(1, 3 * cm), P("LAPORAN DOKUMENTASI PRAKTIKUM", ParagraphStyle("s", parent=B, alignment=1, fontSize=11)),
      P("Membangun Infrastruktur Cloud Computing:<br/>Aplikasi Bucket Storage", TITLE), Spacer(1, 1 * cm),
      P("Ujian Akhir Semester Gasal TA 2026/2027", ParagraphStyle("s2", parent=B, alignment=1, fontSize=12)),
      P("Mata Kuliah Cloud Computing (3 SKS) - Sistem Informasi S-1<br/>Fakultas Ilmu Komputer, Universitas Pamulang", ParagraphStyle("s3", parent=B, alignment=1)),
      Spacer(1, 1.2 * cm),
      table([["Nama", "[ISI NAMA MAHASISWA]"], ["NIM", "[ISI NIM]"], ["Kelas", "[ISI KELAS]"],
             ["Dosen Pengampu", "Subarkah Abdullah, S.Kom., M.Kom."], ["Tanggal", "15 Desember 2026"],
             ["URL aplikasi (publik)", "[ISI URL SETELAH DEPLOY]"]], [5 * cm, 10 * cm], header=False),
      PageBreak()]

# ---- 1
S += [P("1. Pendahuluan", H1),
      P("Institusi pendidikan membutuhkan penyimpanan dokumen akademik berbasis cloud karena selama ini berkas tersebar di komputer "
        "masing-masing bagian. Proyek ini membangun simulasi <b>Bucket Storage</b> (konsep object storage seperti Amazon S3) yang memungkinkan "
        "administrator mengelola bucket, membuat folder, mengunggah file, mencari file, dan menghapus bucket yang tidak diperlukan."),
      P("Pekerjaan dibagi lima tahap sesuai soal:"), flow(), Spacer(1, 4),
      table([["Tahap", "Bobot", "Wujud di aplikasi"],
             ["1. Membuat bucket", "15%", "5 bucket wajib: bucket-akademik, -dosen, -materi, -administrasi, -arsip"],
             ["2. Struktur folder", "20%", "Folder per bucket sesuai kebutuhan data (contoh pada soal diikuti persis)"],
             ["3. Upload file", "15%", "Tombol Unggah file dan drag and drop; 16 file PDF/DOCX/XLSX/JPG, minimal 3 per bucket"],
             ["4. Pencarian", "20%", "Cari nama file/folder, tanpa membedakan huruf besar/kecil, opsi semua bucket"],
             ["5. Deploy", "30%", "Cloud server (VM) dengan Node.js + Nginx, dapat diakses publik"]],
            [3.6 * cm, 1.6 * cm, 11.8 * cm])]

# ---- 2
S += [P("2. Arsitektur Sistem", H1), architecture(),
      P("Gambar 1. Diagram alur arsitektur sistem", CAP),
      P("Alur permintaan: administrator membuka aplikasi di browser; Nginx meneruskan permintaan ke Express; Express memvalidasi masukan, "
        "lalu membaca atau menulis ke direktori penyimpanan. Bucket dipetakan ke direktori tingkat teratas, folder ke subdirektori, dan objek ke berkas."),
      P("Pemetaan konsep:", H2),
      table([["Konsep", "Implementasi"], ["Bucket", "Direktori <font face='Courier'>DATA_DIR/&lt;nama-bucket&gt;</font>"],
             ["Folder", "Subdirektori di dalam bucket"], ["Objek (file)", "Berkas dengan nama aslinya"],
             ["Total terpakai", "Jumlah ukuran seluruh berkas di semua bucket (dihitung server)"]], [4 * cm, 13 * cm])]

# ---- 3
S += [P("3. Implementasi Komponen", H1),
      P("3.1 Backend (server.js)", H2),
      P("Node.js 22 dengan Express 5 dan multer. Seluruh data disimpan di sistem berkas sehingga tidak memerlukan database."),
      table([["Metode", "Endpoint", "Fungsi"],
             ["GET", "/api/buckets", "Daftar bucket, jumlah file, ukuran, total terpakai"],
             ["POST", "/api/buckets", "Buat bucket (409 bila sudah ada)"],
             ["DELETE", "/api/buckets/:b", "Hapus bucket beserta isinya"],
             ["GET", "/api/buckets/:b/list?prefix=", "Isi folder (folder lebih dulu, lalu file)"],
             ["POST", "/api/buckets/:b/folders", "Buat folder"],
             ["POST", "/api/buckets/:b/upload?prefix=", "Unggah satu atau banyak file (multipart)"],
             ["GET", "/api/buckets/:b/search?q=&amp;all=1", "Cari nama secara rekursif; all=1 untuk semua bucket"],
             ["GET", "/api/buckets/:b/file?path=", "Buka atau unduh file"],
             ["DELETE", "/api/buckets/:b/object?path=", "Hapus file atau folder"]], [1.8 * cm, 6.2 * cm, 9 * cm]),
      Spacer(1, 4),
      P("Pengamanan dasar: nama bucket divalidasi (huruf kecil, angka, minus; 3-63 karakter); setiap path dibersihkan dan segmen "
        "<font face='Courier'>..</font> ditolak untuk mencegah path traversal; batas ukuran file 25 MB; nama file berbahasa non-Latin dipulihkan ke UTF-8."),
      P("3.2 Frontend (public/)", H2),
      P("HTML, CSS, dan JavaScript murni tanpa framework. Tata letak mengikuti tampilan pada soal: bilah atas (judul, bucket aktif, kolom "
        "<i>Cari nama...</i>, Folder baru, Unggah file, Hapus bucket), sidebar daftar bucket dengan tombol Buat bucket dan total terpakai, serta area "
        "<i>drop zone</i>. Konten dirender dengan DOM API (bukan innerHTML) sehingga nama file tidak dapat menyisipkan skrip (XSS). "
        "Penghapusan selalu meminta konfirmasi."),
      P("3.3 Data awal dan konfigurasi", H2),
      P("<font face='Courier'>tools/seed.js</font> mengisi data awal melalui API (bukan menyalin berkas langsung), sehingga proses upload ikut teruji. "
        "Konfigurasi deploy: <font face='Courier'>deploy/nginx.conf</font>, <font face='Courier'>deploy/bucket-storage.service</font> (systemd), "
        "<font face='Courier'>Dockerfile</font>, dan <font face='Courier'>DEPLOY.md</font>."),
      PageBreak()]

# ---- 4
S += [P("4. Hasil Pengujian per Tahap", H1),
      P("Pengujian dijalankan otomatis dengan Playwright pada browser Chrome (<font face='Courier'>tools/e2e_test.py</font>). Berikut bukti tangkapan layar."),
      P("4.1 Bucket Storage (bobot 15%)", H2),
      shot("01_daftar_bucket.png", "Gambar 2. Lima bucket tampil di sidebar beserta jumlah file, ukuran, dan total terpakai."),
      P("4.2 Struktur Folder (bobot 20%)", H2),
      shot("02_struktur_folder_akademik.png", "Gambar 3. Folder pada bucket-akademik: Data_Mahasiswa, Data_Nilai, Kartu_Rencana_Studi, Transkrip_Nilai."),
      shot("03_struktur_folder_dosen.png", "Gambar 4. Folder pada bucket-dosen: Data_Dosen, RPS, Materi_Pengajaran."),
      shot("12_isi_folder_data_nilai.png", "Gambar 5. Isi folder Data_Nilai dengan breadcrumb navigasi."),
      P("Isi lengkap data awal:", H2),
      table([["Bucket", "Folder", "File"],
             ["bucket-akademik", "Data_Mahasiswa, Data_Nilai, Kartu_Rencana_Studi, Transkrip_Nilai",
              "Data_Mahasiswa_SI_2026.xlsx, Rekap_Nilai_Cloud_Computing.xlsx, KRS_Semester_5_Andi_Pratama.pdf, Transkrip_Nilai_Andi_Pratama.pdf"],
             ["bucket-dosen", "Data_Dosen, RPS, Materi_Pengajaran", "Data_Dosen_Prodi_SI.xlsx, RPS_Cloud_Computing.docx, Pengantar_Cloud_Computing.pdf"],
             ["bucket-materi", "Modul, Slide, Tugas", "Modul_Praktikum_Bucket_Storage.docx, Diagram_Arsitektur_Cloud.jpg, Soal_Latihan_Cloud_Computing.pdf"],
             ["bucket-administrasi", "Surat_Menyurat, Keuangan, Formulir", "Surat_Edaran_UAS_2026.docx, Rekap_Anggaran_2026.xlsx, Formulir_Cuti_Akademik.pdf"],
             ["bucket-arsip", "Arsip_2025, Dokumentasi", "Arsip_Nilai_Ganjil_2025.xlsx, Laporan_Akademik_2025.pdf, Foto_Kegiatan_Wisuda_2025.jpg"]],
            [3.2 * cm, 5.4 * cm, 8.4 * cm]),
      P("Seluruh isi file adalah data fiktif untuk simulasi.", CAP),
      P("4.3 Upload File (bobot 15%)", H2),
      P("Setiap bucket berisi minimal 3 file (total 16) dengan format PDF, DOCX, XLSX, dan JPG, masing-masing di folder yang sesuai. "
        "Selain data awal, diuji pula unggahan lewat tombol dan drag and drop; isi file yang diunduh kembali identik dengan aslinya."),
      shot("04_folder_kosong.png", "Gambar 6. Folder baru yang masih kosong."),
      shot("05_drag_drop_aktif.png", "Gambar 7. Drop zone menyala saat file diseret."),
      shot("06_hasil_upload.png", "Gambar 8. Hasil unggah lewat tombol (xlsx) dan drag and drop (pdf)."),
      P("4.4 Fitur Pencarian (bobot 20%)", H2),
      P("Pencarian bekerja pada nama file dan folder, rekursif, tidak peka huruf besar/kecil, menyorot kata kunci, dan menampilkan lokasi lengkap tiap hasil."),
      shot("07_pencarian_nilai.png", "Gambar 9. Kata kunci \"nilai\": 4 hasil, semuanya mengandung kata kunci."),
      shot("08_pencarian_krs.png", "Gambar 10. Kata kunci \"KRS\" (huruf besar) menemukan KRS_Semester_5_Andi_Pratama.pdf."),
      shot("09_pencarian_semua_bucket.png", "Gambar 11. Kata kunci \"arsip\" dengan opsi Semua bucket."),
      P("4.5 Fitur Pengelolaan Bucket", H2),
      shot("10_bucket_baru.png", "Gambar 12. Bucket baru (bucket-uji) berhasil dibuat; total menjadi 6 bucket."),
      shot("11_konfirmasi_hapus_bucket.png", "Gambar 13. Dialog konfirmasi sebelum bucket dihapus."),
      PageBreak()]

# ---- 5
S += [P("5. Deploy ke Cloud Server (bobot 30%)", H1),
      P("Aplikasi menyimpan file di disk server sehingga dideploy pada VM/VPS (misalnya Sumopod, Google Compute Engine, atau Alibaba ECS). "
        "Platform serverless seperti Vercel tidak cocok karena disknya sementara. Langkah rinci ada di <font face='Courier'>DEPLOY.md</font>; ringkasnya:"),
      table([["No", "Langkah", "Perintah / berkas"],
             ["1", "Pasang Node.js 22 dan Nginx", "apt install nginx nodejs"],
             ["2", "Unggah project ke server dan tempatkan di direktori web server", "scp, unzip ke /var/www/bucket-storage"],
             ["3", "Pasang dependensi dan atur hak akses", "npm ci --omit=dev; chown www-data"],
             ["4", "Jalankan sebagai service", "deploy/bucket-storage.service (systemd, auto-restart)"],
             ["5", "Konfigurasi web server (reverse proxy)", "deploy/nginx.conf: port 80 ke 127.0.0.1:3000"],
             ["6", "Buka port 80/443 pada firewall penyedia cloud", "Security group / firewall"],
             ["7", "Isi data awal dan uji dari luar jaringan server", "node tools/seed.js; python3 tools/e2e_test.py http://IP"]],
            [1 * cm, 8 * cm, 8 * cm]),
      Spacer(1, 8),
      P("Hasil deploy", H2),
      P("<b>URL publik:</b> [ISI URL, mis. http://IP_SERVER/ atau https://domain-anda]"),
      P("<b>Penyedia cloud / spesifikasi VM:</b> [ISI]"),
      table([["[TEMPEL SCREENSHOT: panel/console cloud yang menampilkan VM berjalan]"],
             ["[TEMPEL SCREENSHOT: aplikasi terbuka di browser memakai URL publik (alamat terlihat)]"],
             ["[TEMPEL SCREENSHOT: hasil systemctl status bucket-storage dan nginx -t]"]],
            [17 * cm], header=False),
      Spacer(1, 6),
      P("Catatan: bagian ini harus diisi dari server milik mahasiswa; seluruh konfigurasi di atas sudah diuji lokal (Bagian 4) dan disiapkan agar dapat dipakai langsung."),
      PageBreak()]

# ---- 6
rows = [["No", "Skenario uji", "Hasil"]] + [[str(i + 1), r["uji"], "Lulus" if r["lulus"] else "GAGAL"] for i, r in enumerate(results)]
ok = sum(1 for r in results if r["lulus"])
S += [P("6. Ringkasan Hasil Uji Otomatis", H1), table(rows, [1 * cm, 13.2 * cm, 2.8 * cm]), Spacer(1, 6),
      P(f"<b>{ok} dari {len(results)} skenario lulus</b> pada pengujian lokal."),
      P("7. Kesimpulan", H1),
      P("Aplikasi Bucket Storage memenuhi seluruh fungsi yang diminta soal: pengelolaan bucket, struktur folder, unggah file (tombol dan drag and drop), "
        "pencarian, serta hapus bucket, disertai konfigurasi untuk deploy ke cloud server. Pengembangan lanjutan yang disarankan: autentikasi dan "
        "pembagian hak akses, kuota per bucket, pratinjau file, HTTPS, dan pemindahan penyimpanan ke object storage terkelola."),
      P("Lampiran: struktur proyek", H2),
      Preformatted("bucket-storage/\n  server.js            backend Express\n  public/              index.html, style.css, app.js\n"
                   "  tools/               make_samples.py, seed.js, e2e_test.py, make_report.py\n  samples/             16 file contoh\n"
                   "  deploy/              nginx.conf, bucket-storage.service\n  Dockerfile, DEPLOY.md, README.md, package.json\n"
                   "  docs/screenshots/    bukti pengujian", CODE)]

doc.build(S, onFirstPage=footer, onLaterPages=footer)
print("OK", OUT)

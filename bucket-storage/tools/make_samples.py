"""Membuat contoh file (PDF, DOCX, XLSX, JPG) berisi data fiktif untuk pengujian.
Hasil: folder samples/<bucket>/<folder>/<file>
Jalankan: python3 tools/make_samples.py
"""
import os, random
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from PIL import Image, ImageDraw, ImageFont

random.seed(7)
OUT = Path(__file__).resolve().parent.parent / "samples"
NAMES = ["Andi Pratama", "Siti Rahma", "Budi Santoso", "Dewi Lestari", "Rizky Ramadhan",
         "Putri Anggraini", "Fajar Nugroho", "Nur Aisyah", "Agus Setiawan", "Maya Sari"]


def path(bucket, folder, name):
    p = OUT / bucket / folder
    p.mkdir(parents=True, exist_ok=True)
    return p / name


def xlsx(p, title, header, rows):
    wb = Workbook(); ws = wb.active; ws.title = title[:30]
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F6FEB")
    for r in rows: ws.append(r)
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(len(str(c.value or "")) for c in col) + 4
    wb.save(p)


def docx(p, title, paragraphs):
    d = Document(); d.add_heading(title, 1)
    for t in paragraphs: d.add_paragraph(t)
    d.save(p)


def pdf(p, title, paragraphs, table=None):
    ss = getSampleStyleSheet()
    story = [Paragraph(title, ss["Title"]), Spacer(1, 12)]
    story += [Paragraph(t, ss["BodyText"]) for t in paragraphs]
    if table:
        story.append(Spacer(1, 12))
        t = Table(table, hAlign="LEFT")
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F6FEB")),
                               ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("GRID", (0, 0), (-1, -1), .4, colors.grey)]))
        story.append(t)
    SimpleDocTemplate(str(p), pagesize=A4).build(story)


def jpg(p, title, subtitle, color):
    im = Image.new("RGB", (1200, 700), color); dr = ImageDraw.Draw(im)
    try:
        f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
        f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
    except OSError:
        f1 = f2 = ImageFont.load_default()
    for i, (x, y) in enumerate([(150, 330), (450, 230), (750, 330)]):
        dr.rounded_rectangle([x, y, x + 280, y + 140], 18, fill="white", outline="#333", width=3)
        dr.text((x + 30, y + 50), ["Client", "Server", "Bucket"][i], fill="#222", font=f2)
    dr.line([430, 400, 450, 330], fill="#222", width=4); dr.line([730, 300, 750, 400], fill="#222", width=4)
    dr.text((60, 60), title, fill="white", font=f1); dr.text((60, 140), subtitle, fill="white", font=f2)
    im.save(p, quality=90)


# ---------- bucket-akademik ----------
xlsx(path("bucket-akademik", "Data_Mahasiswa", "Data_Mahasiswa_SI_2026.xlsx"), "Mahasiswa",
     ["NIM", "Nama", "Program Studi", "Angkatan"],
     [[f"2023{i:04d}", n, "Sistem Informasi", 2023] for i, n in enumerate(NAMES, 1)])
xlsx(path("bucket-akademik", "Data_Nilai", "Rekap_Nilai_Cloud_Computing.xlsx"), "Nilai",
     ["NIM", "Nama", "Tugas", "UTS", "UAS", "Nilai Akhir"],
     [[f"2023{i:04d}", n, (t := random.randint(70, 95)), (u := random.randint(60, 95)), (a := random.randint(60, 98)),
       round(.3 * t + .3 * u + .4 * a, 1)] for i, n in enumerate(NAMES, 1)])
pdf(path("bucket-akademik", "Kartu_Rencana_Studi", "KRS_Semester_5_Andi_Pratama.pdf"), "Kartu Rencana Studi - Semester 5",
    ["Nama: Andi Pratama | NIM: 20230001 | Program Studi: Sistem Informasi S-1"],
    [["Kode", "Mata Kuliah", "SKS"], ["SI501", "Cloud Computing", "3"], ["SI502", "Keamanan Sistem Informasi", "3"],
     ["SI503", "Data Warehouse", "3"]])
pdf(path("bucket-akademik", "Transkrip_Nilai", "Transkrip_Nilai_Andi_Pratama.pdf"), "Transkrip Nilai",
    ["Nama: Andi Pratama | NIM: 20230001", "IPK sementara: 3,52 (data contoh untuk simulasi)."],
    [["Mata Kuliah", "SKS", "Nilai"], ["Basis Data", "3", "A"], ["Jaringan Komputer", "3", "A-"], ["Cloud Computing", "3", "A"]])

# ---------- bucket-dosen ----------
xlsx(path("bucket-dosen", "Data_Dosen", "Data_Dosen_Prodi_SI.xlsx"), "Dosen", ["NIDN", "Nama Dosen", "Jabatan"],
     [["0403028301", "Dr. Ahmad Fauzi, M.Kom.", "Lektor"], ["0418089102", "Rina Marlina, M.T.", "Asisten Ahli"],
      ["0415078803", "Hendra Wijaya, M.Kom.", "Lektor Kepala"]])
docx(path("bucket-dosen", "RPS", "RPS_Cloud_Computing.docx"), "Rencana Pembelajaran Semester - Cloud Computing",
     ["Mata kuliah: Cloud Computing (3 SKS), Semester 5.", "Pertemuan 1: Pengantar Cloud Computing dan model layanan IaaS, PaaS, SaaS.",
      "Pertemuan 5: Object storage dan bucket.", "Pertemuan 8: Deployment aplikasi ke cloud server."])
pdf(path("bucket-dosen", "Materi_Pengajaran", "Pengantar_Cloud_Computing.pdf"), "Pengantar Cloud Computing",
    ["Cloud computing adalah penyediaan sumber daya komputasi sesuai permintaan melalui internet.",
     "Karakteristik utama: on-demand self-service, broad network access, resource pooling, rapid elasticity, measured service."])

# ---------- bucket-materi ----------
docx(path("bucket-materi", "Modul", "Modul_Praktikum_Bucket_Storage.docx"), "Modul Praktikum Bucket Storage",
     ["Tujuan: memahami konsep bucket, folder, dan objek.", "Langkah 1: buat bucket. Langkah 2: buat folder. Langkah 3: unggah file."])
jpg(path("bucket-materi", "Slide", "Diagram_Arsitektur_Cloud.jpg"), "Arsitektur Cloud Storage", "Client - Server - Bucket", "#1F6FEB")
pdf(path("bucket-materi", "Tugas", "Soal_Latihan_Cloud_Computing.pdf"), "Soal Latihan Cloud Computing",
    ["1. Jelaskan perbedaan IaaS, PaaS, dan SaaS.", "2. Sebutkan tiga keunggulan object storage.", "3. Jelaskan langkah deploy aplikasi web ke cloud server."])

# ---------- bucket-administrasi ----------
docx(path("bucket-administrasi", "Surat_Menyurat", "Surat_Edaran_UAS_2026.docx"), "Surat Edaran Ujian Akhir Semester",
     ["Nomor: 012/FIK/XI/2026", "Perihal: Pelaksanaan UAS Semester Gasal 2026/2027.", "Mohon seluruh dosen menyiapkan soal sesuai jadwal."])
xlsx(path("bucket-administrasi", "Keuangan", "Rekap_Anggaran_2026.xlsx"), "Anggaran", ["Pos", "Anggaran (Rp)", "Realisasi (Rp)"],
     [["Operasional", 50000000, 41250000], ["Laboratorium", 35000000, 28900000], ["Kegiatan Mahasiswa", 20000000, 15600000]])
pdf(path("bucket-administrasi", "Formulir", "Formulir_Cuti_Akademik.pdf"), "Formulir Pengajuan Cuti Akademik",
    ["Nama: ____________   NIM: ____________", "Alasan cuti: ____________________________", "Tanda tangan mahasiswa dan dosen wali."])

# ---------- bucket-arsip ----------
xlsx(path("bucket-arsip", "Arsip_2025", "Arsip_Nilai_Ganjil_2025.xlsx"), "Arsip Nilai", ["NIM", "Nama", "IPS"],
     [[f"2022{i:04d}", n, round(random.uniform(2.8, 3.9), 2)] for i, n in enumerate(NAMES, 1)])
pdf(path("bucket-arsip", "Arsip_2025", "Laporan_Akademik_2025.pdf"), "Laporan Akademik Tahun 2025",
    ["Ringkasan kegiatan akademik tahun 2025: jumlah mahasiswa aktif, kelulusan, dan capaian pembelajaran."],
    [["Indikator", "Nilai"], ["Mahasiswa aktif", "412"], ["Lulusan", "86"], ["Rata-rata IPK lulusan", "3,41"]])
jpg(path("bucket-arsip", "Dokumentasi", "Foto_Kegiatan_Wisuda_2025.jpg"), "Dokumentasi Wisuda 2025", "Arsip kegiatan akademik", "#805AD5")

print("Selesai:", sum(1 for _ in OUT.rglob("*") if _.is_file()), "file di", OUT)

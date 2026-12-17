"""Pengujian end-to-end (Playwright) + screenshot bukti.
Pemakaian: python3 tools/e2e_test.py [BASE_URL] [OUT_DIR]
"""
import sys, json, urllib.request, urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "docs" / "screenshots")
SAMPLES = Path(__file__).resolve().parent.parent / "samples"
OUT.mkdir(parents=True, exist_ok=True)
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL"), "-", name, detail)


def http(method, path):
    req = urllib.request.Request(BASE + path, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1280, "height": 760})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(BASE)
    pg.wait_for_selector("#bucketList li")

    # 1. Bucket
    names = [t.strip() for t in pg.locator(".bucket-list .bname").all_inner_texts()]
    want = ["bucket-akademik", "bucket-dosen", "bucket-materi", "bucket-administrasi", "bucket-arsip"]
    check("1. Lima bucket wajib tampil", all(w in names for w in want), str(names))
    check("1. Total terpakai ditampilkan", "di 5 bucket" in pg.inner_text("#totalUsage"), pg.inner_text("#totalUsage"))
    pg.screenshot(path=str(OUT / "01_daftar_bucket.png"))

    # 2. Folder
    pg.click("[data-bucket=bucket-akademik]")
    pg.wait_for_selector("tbody tr")
    folders = pg.locator("tbody tr .nm button.link").all_inner_texts()
    check("2. Folder bucket-akademik sesuai soal",
          set(["Data_Mahasiswa", "Data_Nilai", "Kartu_Rencana_Studi", "Transkrip_Nilai"]) <= set(folders), str(folders))
    pg.screenshot(path=str(OUT / "02_struktur_folder_akademik.png"))
    pg.click("[data-bucket=bucket-dosen]")
    pg.wait_for_selector("tr[data-name=Data_Dosen]")
    folders = pg.locator("tbody tr .nm button.link").all_inner_texts()
    check("2. Folder bucket-dosen sesuai soal", set(["Data_Dosen", "RPS", "Materi_Pengajaran"]) <= set(folders), str(folders))
    pg.screenshot(path=str(OUT / "03_struktur_folder_dosen.png"))

    # 4. Pencarian
    pg.click("[data-bucket=bucket-akademik]")
    pg.wait_for_selector("tbody tr")
    pg.fill("#searchInput", "nilai")
    pg.wait_for_selector(".search-info")
    pg.wait_for_function("document.querySelector('.search-info').textContent.includes('hasil untuk \"nilai\"')")
    rows = pg.locator("tbody tr").all()
    hits = [r.get_attribute("data-name") for r in rows]
    check("4. Cari 'nilai' di bucket-akademik: semua hasil mengandung kata kunci",
          hits and all("nilai" in h.lower() for h in hits), str(hits))
    check("4. Hasil mencakup file & folder yang cocok",
          {"Rekap_Nilai_Cloud_Computing.xlsx", "Data_Nilai", "Transkrip_Nilai", "Transkrip_Nilai_Andi_Pratama.pdf"} <= set(hits), str(hits))
    check("4. Kata kunci disorot", pg.locator(".mark").count() > 0)
    pg.screenshot(path=str(OUT / "07_pencarian_nilai.png"))

    pg.fill("#searchInput", "KRS")
    pg.wait_for_selector("tr[data-name='KRS_Semester_5_Andi_Pratama.pdf']")
    check("4. Pencarian tidak peka huruf besar/kecil",
          pg.locator("tr[data-name='KRS_Semester_5_Andi_Pratama.pdf']").count() == 1)
    pg.screenshot(path=str(OUT / "08_pencarian_krs.png"))

    pg.fill("#searchInput", "zzzxyz")
    pg.wait_for_selector(".empty")
    check("4. Tanpa kecocokan -> pesan kosong", "Tidak ada file yang cocok" in pg.inner_text("#listing"))

    pg.fill("#searchInput", "arsip")
    pg.check("#searchAll")
    pg.wait_for_function("document.querySelector('.search-info') && document.querySelector('.search-info').textContent.includes('semua bucket')")
    txt = pg.inner_text("#listing")
    check("4. Cari di semua bucket menemukan bucket-arsip", "bucket-arsip" in txt)
    pg.screenshot(path=str(OUT / "09_pencarian_semua_bucket.png"))
    pg.uncheck("#searchAll")
    pg.fill("#searchInput", "")
    pg.wait_for_selector(".search-info", state="detached")

    # buat folder baru lewat UI
    pg.click("[data-bucket=bucket-materi]")
    pg.click("#btnFolder")
    pg.fill("#modalInput", "Uji_Upload")
    pg.click("#modalOk")
    pg.wait_for_selector("tr[data-name=Uji_Upload]")
    check("2. Tombol 'Folder baru' membuat folder", pg.locator("tr[data-name=Uji_Upload]").count() == 1)

    # 3. Upload: tombol + drag & drop
    pg.click("tr[data-name=Uji_Upload] .nm button.link")
    pg.wait_for_selector(".empty")
    check("3. Folder kosong menampilkan pesan", "Folder ini kosong" in pg.inner_text("#listing"))
    pg.screenshot(path=str(OUT / "04_folder_kosong.png"))
    pg.set_input_files("#fileInput", str(SAMPLES / "bucket-akademik/Data_Nilai/Rekap_Nilai_Cloud_Computing.xlsx"))
    pg.wait_for_selector("tr[data-name='Rekap_Nilai_Cloud_Computing.xlsx']")
    check("3. Upload lewat tombol 'Unggah file'", True)

    pdf_bytes = (SAMPLES / "bucket-dosen/Materi_Pengajaran/Pengantar_Cloud_Computing.pdf").read_bytes()
    dt = pg.evaluate_handle(
        """(arr) => { const dt = new DataTransfer();
            dt.items.add(new File([new Uint8Array(arr)], 'Hasil_Drag_Drop.pdf', {type:'application/pdf'})); return dt; }""",
        list(pdf_bytes))
    pg.dispatch_event("#dropzone", "dragenter", {"dataTransfer": dt})
    check("3. Dropzone menyala saat file diseret", "over" in pg.get_attribute("#dropzone", "class"))
    pg.screenshot(path=str(OUT / "05_drag_drop_aktif.png"))
    pg.dispatch_event("#dropzone", "drop", {"dataTransfer": dt})
    pg.wait_for_selector("tr[data-name='Hasil_Drag_Drop.pdf']")
    check("3. Upload lewat drag and drop", True)
    pg.wait_for_timeout(400)
    pg.screenshot(path=str(OUT / "06_hasil_upload.png"))

    # file tersimpan di folder yang benar (verifikasi via API)
    st, d = http("GET", "/api/buckets/bucket-materi/list?prefix=Uji_Upload")
    check("3. File tersimpan di folder yang sesuai", sorted(i["name"] for i in d["items"]) ==
          ["Hasil_Drag_Drop.pdf", "Rekap_Nilai_Cloud_Computing.xlsx"], str([i["name"] for i in d["items"]]))
    # isi file utuh (unduh dan bandingkan)
    with urllib.request.urlopen(BASE + "/api/buckets/bucket-materi/file?path=Uji_Upload/Hasil_Drag_Drop.pdf") as r:
        check("3. Isi file terunduh utuh", r.read() == pdf_bytes)

    # hapus file lewat UI
    pg.click("[data-bucket=bucket-materi]")
    pg.click("tr[data-name=Uji_Upload] .nm button.link")
    pg.wait_for_selector("tr[data-name='Hasil_Drag_Drop.pdf']")
    pg.click("tr[data-name='Hasil_Drag_Drop.pdf'] button.danger")
    pg.click("#modalOk")
    pg.wait_for_selector("tr[data-name='Hasil_Drag_Drop.pdf']", state="detached")
    check("Hapus file berfungsi", True)

    # bucket baru + hapus bucket
    pg.click("#btnNewBucket")
    pg.fill("#modalInput", "bucket-uji")
    pg.click("#modalOk")
    pg.wait_for_selector("[data-bucket=bucket-uji].active")
    check("Buat bucket baru lewat UI", "6 bucket" in pg.inner_text("#totalUsage"))
    pg.screenshot(path=str(OUT / "10_bucket_baru.png"))
    pg.click("#btnDeleteBucket")
    pg.screenshot(path=str(OUT / "11_konfirmasi_hapus_bucket.png"))
    pg.click("#modalOk")
    pg.wait_for_selector("[data-bucket=bucket-uji]", state="detached")
    check("Hapus bucket lewat UI", "di 5 bucket" in pg.inner_text("#totalUsage"))

    # bersihkan folder uji
    http("DELETE", "/api/buckets/bucket-materi/object?path=Uji_Upload")

    # tampilan akhir
    pg.click("[data-bucket=bucket-akademik]")
    pg.click("tr[data-name=Data_Nilai] .nm button.link")
    pg.wait_for_selector("tr[data-name='Rekap_Nilai_Cloud_Computing.xlsx']")
    pg.screenshot(path=str(OUT / "12_isi_folder_data_nilai.png"))
    check("Tidak ada error JavaScript di konsol", not errors, str(errors))
    b.close()

# API: keamanan dasar
st, _ = http("POST", "/api/buckets/bucket-akademik/folders")
st, _ = http("GET", "/api/buckets/bucket-akademik/file?path=../../server.js")
check("API: path traversal ditolak", st == 400, f"status {st}")
st, _ = http("GET", "/api/buckets/..%2f..%2fetc/list")
check("API: nama bucket ilegal ditolak", st in (400, 404), f"status {st}")
st, _ = http("POST", "/api/buckets")
check("API: bucket tanpa nama ditolak", st == 400, f"status {st}")

ok = sum(1 for _, c, _ in results if c)
print(f"\nHASIL: {ok}/{len(results)} lulus")
(OUT / "hasil_uji.json").write_text(json.dumps([{"uji": n, "lulus": c, "detail": d} for n, c, d in results], ensure_ascii=False, indent=2))
sys.exit(0 if ok == len(results) else 1)

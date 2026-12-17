/**
 * Mengisi data awal LEWAT API (bukan menyalin file langsung):
 * membuat 5 bucket, struktur folder, lalu mengunggah file dari folder samples/.
 * Pemakaian: node tools/seed.js [BASE_URL]   (default http://localhost:3000)
 */
const fs = require('fs');
const path = require('path');

const BASE = process.argv[2] || 'http://localhost:3000';
const SAMPLES = path.join(__dirname, '..', 'samples');

const BUCKETS = {
  'bucket-akademik': ['Data_Mahasiswa', 'Data_Nilai', 'Kartu_Rencana_Studi', 'Transkrip_Nilai'],
  'bucket-dosen': ['Data_Dosen', 'RPS', 'Materi_Pengajaran'],
  'bucket-materi': ['Modul', 'Slide', 'Tugas'],
  'bucket-administrasi': ['Surat_Menyurat', 'Keuangan', 'Formulir'],
  'bucket-arsip': ['Arsip_2025', 'Dokumentasi'],
};

const MIME = { '.pdf': 'application/pdf', '.jpg': 'image/jpeg',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' };

async function call(method, url, body, isJson = true) {
  const res = await fetch(BASE + url, {
    method,
    headers: isJson && body ? { 'Content-Type': 'application/json' } : undefined,
    body: isJson && body ? JSON.stringify(body) : body,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok && res.status !== 409) throw new Error(`${method} ${url} -> ${res.status} ${data.error || ''}`);
  return res.status;
}

(async () => {
  let total = 0;
  for (const [bucket, folders] of Object.entries(BUCKETS)) {
    const st = await call('POST', '/api/buckets', { name: bucket });
    console.log(`${st === 409 ? '=' : '+'} ${bucket}`);
    for (const folder of folders) {
      await call('POST', `/api/buckets/${bucket}/folders`, { path: folder });
      const dir = path.join(SAMPLES, bucket, folder);
      if (!fs.existsSync(dir)) continue;
      const fd = new FormData();
      for (const f of fs.readdirSync(dir)) {
        const buf = fs.readFileSync(path.join(dir, f));
        fd.append('files', new Blob([buf], { type: MIME[path.extname(f).toLowerCase()] }), f);
        total++;
      }
      await call('POST', `/api/buckets/${bucket}/upload?prefix=${encodeURIComponent(folder)}`, fd, false);
      console.log(`    ${folder}/  (${fs.readdirSync(dir).length} file)`);
    }
  }
  console.log(`Selesai. ${total} file diunggah ke ${BASE}`);
})().catch((e) => { console.error(e.message); process.exit(1); });

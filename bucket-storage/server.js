/**
 * Bucket Storage - backend (Node.js + Express)
 * Simulasi object storage ala S3: bucket -> folder -> file.
 * Data disimpan di sistem berkas pada direktori DATA_DIR.
 */
const express = require('express');
const multer = require('multer');
const fs = require('fs');
const fsp = fs.promises;
const path = require('path');

const PORT = process.env.PORT || 3000;
const DATA_DIR = path.resolve(process.env.DATA_DIR || path.join(__dirname, 'data'));
const MAX_FILE_MB = Number(process.env.MAX_FILE_MB || 25);

fs.mkdirSync(DATA_DIR, { recursive: true });

const app = express();
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: MAX_FILE_MB * 1024 * 1024, files: 50 },
});

/* ---------- helper ---------- */
const BUCKET_RE = /^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$/;

class HttpError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

function bucketDir(name) {
  if (!BUCKET_RE.test(name || '')) {
    throw new HttpError(400, 'Nama bucket tidak valid (huruf kecil, angka, tanda minus; 3-63 karakter).');
  }
  return path.join(DATA_DIR, name);
}

/** Bersihkan path relatif di dalam bucket dan cegah path traversal. */
function cleanRel(p) {
  const parts = String(p || '').split(/[\\/]+/).filter(Boolean);
  for (const part of parts) {
    if (part === '.' || part === '..' || /[\x00-\x1f<>:"|?*]/.test(part)) {
      throw new HttpError(400, 'Path atau nama tidak valid.');
    }
  }
  return parts.join('/');
}

function resolveIn(bucket, rel) {
  const root = bucketDir(bucket);
  const full = path.join(root, cleanRel(rel));
  if (full !== root && !full.startsWith(root + path.sep)) throw new HttpError(400, 'Path tidak valid.');
  return { root, full };
}

async function requireBucket(name) {
  const dir = bucketDir(name);
  try {
    const st = await fsp.stat(dir);
    if (!st.isDirectory()) throw new Error();
  } catch {
    throw new HttpError(404, `Bucket "${name}" tidak ditemukan.`);
  }
  return dir;
}

async function dirStats(dir) {
  let size = 0, files = 0;
  for (const e of await fsp.readdir(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) {
      const s = await dirStats(p);
      size += s.size; files += s.files;
    } else if (e.isFile()) {
      size += (await fsp.stat(p)).size; files += 1;
    }
  }
  return { size, files };
}

async function walk(dir, rel = '') {
  const out = [];
  for (const e of await fsp.readdir(dir, { withFileTypes: true })) {
    const r = rel ? `${rel}/${e.name}` : e.name;
    const p = path.join(dir, e.name);
    const st = await fsp.stat(p);
    if (e.isDirectory()) {
      out.push({ name: e.name, path: r, type: 'folder', size: 0, modified: st.mtimeMs });
      out.push(...(await walk(p, r)));
    } else if (e.isFile()) {
      out.push({ name: e.name, path: r, type: 'file', size: st.size, modified: st.mtimeMs });
    }
  }
  return out;
}

const wrap = (fn) => (req, res, next) => fn(req, res, next).catch(next);

/* ---------- API: bucket ---------- */
app.get('/api/buckets', wrap(async (req, res) => {
  const entries = await fsp.readdir(DATA_DIR, { withFileTypes: true });
  const buckets = [];
  for (const e of entries) {
    if (!e.isDirectory() || !BUCKET_RE.test(e.name)) continue;
    const s = await dirStats(path.join(DATA_DIR, e.name));
    buckets.push({ name: e.name, size: s.size, files: s.files });
  }
  buckets.sort((a, b) => a.name.localeCompare(b.name));
  res.json({
    buckets,
    totalSize: buckets.reduce((a, b) => a + b.size, 0),
    totalBuckets: buckets.length,
  });
}));

app.post('/api/buckets', wrap(async (req, res) => {
  const name = String((req.body && req.body.name) || '').trim();
  const dir = bucketDir(name);
  if (fs.existsSync(dir)) throw new HttpError(409, `Bucket "${name}" sudah ada.`);
  await fsp.mkdir(dir);
  res.status(201).json({ name });
}));

app.delete('/api/buckets/:bucket', wrap(async (req, res) => {
  const dir = await requireBucket(req.params.bucket);
  await fsp.rm(dir, { recursive: true, force: true });
  res.json({ deleted: req.params.bucket });
}));

/* ---------- API: isi bucket ---------- */
app.get('/api/buckets/:bucket/list', wrap(async (req, res) => {
  await requireBucket(req.params.bucket);
  const prefix = cleanRel(req.query.prefix);
  const { full } = resolveIn(req.params.bucket, prefix);
  let entries;
  try { entries = await fsp.readdir(full, { withFileTypes: true }); }
  catch { throw new HttpError(404, 'Folder tidak ditemukan.'); }
  const items = [];
  for (const e of entries) {
    if (!e.isDirectory() && !e.isFile()) continue;
    const st = await fsp.stat(path.join(full, e.name));
    const rel = prefix ? `${prefix}/${e.name}` : e.name;
    if (e.isDirectory()) {
      const s = await dirStats(path.join(full, e.name));
      items.push({ name: e.name, path: rel, type: 'folder', size: s.size, files: s.files, modified: st.mtimeMs });
    } else {
      items.push({ name: e.name, path: rel, type: 'file', size: st.size, modified: st.mtimeMs });
    }
  }
  items.sort((a, b) => (a.type === b.type ? a.name.localeCompare(b.name) : a.type === 'folder' ? -1 : 1));
  res.json({ bucket: req.params.bucket, prefix, items });
}));

app.post('/api/buckets/:bucket/folders', wrap(async (req, res) => {
  await requireBucket(req.params.bucket);
  const rel = cleanRel(req.body && req.body.path);
  if (!rel) throw new HttpError(400, 'Nama folder wajib diisi.');
  const { full } = resolveIn(req.params.bucket, rel);
  if (fs.existsSync(full)) throw new HttpError(409, 'Folder sudah ada.');
  await fsp.mkdir(full, { recursive: true });
  res.status(201).json({ path: rel });
}));

app.post('/api/buckets/:bucket/upload', upload.array('files'), wrap(async (req, res) => {
  await requireBucket(req.params.bucket);
  const prefix = cleanRel(req.query.prefix);
  const { full } = resolveIn(req.params.bucket, prefix);
  await fsp.mkdir(full, { recursive: true });
  const saved = [];
  for (const f of req.files || []) {
    // multer membaca nama file sebagai latin1; ubah kembali ke UTF-8
    const name = cleanRel(Buffer.from(f.originalname, 'latin1').toString('utf8').replace(/[\\/]/g, '_'));
    if (!name) continue;
    await fsp.writeFile(path.join(full, name), f.buffer);
    saved.push({ name, size: f.size, path: prefix ? `${prefix}/${name}` : name });
  }
  if (!saved.length) throw new HttpError(400, 'Tidak ada file yang diunggah.');
  res.status(201).json({ uploaded: saved });
}));

app.get('/api/buckets/:bucket/search', wrap(async (req, res) => {
  const q = String(req.query.q || '').trim().toLowerCase();
  if (!q) return res.json({ query: q, results: [] });
  const names = req.query.all === '1'
    ? (await fsp.readdir(DATA_DIR, { withFileTypes: true })).filter((e) => e.isDirectory() && BUCKET_RE.test(e.name)).map((e) => e.name)
    : [req.params.bucket];
  const results = [];
  for (const b of names) {
    const dir = await requireBucket(b);
    for (const item of await walk(dir)) {
      if (item.name.toLowerCase().includes(q)) results.push({ ...item, bucket: b });
    }
  }
  results.sort((a, b) => a.bucket.localeCompare(b.bucket) || a.path.localeCompare(b.path));
  res.json({ query: q, results });
}));

app.get('/api/buckets/:bucket/file', wrap(async (req, res) => {
  await requireBucket(req.params.bucket);
  const { full } = resolveIn(req.params.bucket, req.query.path);
  let st;
  try { st = await fsp.stat(full); } catch { throw new HttpError(404, 'File tidak ditemukan.'); }
  if (!st.isFile()) throw new HttpError(400, 'Bukan file.');
  if (req.query.download === '1') return res.download(full, path.basename(full));
  res.sendFile(full);
}));

app.delete('/api/buckets/:bucket/object', wrap(async (req, res) => {
  await requireBucket(req.params.bucket);
  const rel = cleanRel(req.query.path);
  if (!rel) throw new HttpError(400, 'Path wajib diisi.');
  const { full } = resolveIn(req.params.bucket, rel);
  if (!fs.existsSync(full)) throw new HttpError(404, 'Objek tidak ditemukan.');
  await fsp.rm(full, { recursive: true, force: true });
  res.json({ deleted: rel });
}));

app.get('/healthz', (req, res) => res.json({ status: 'ok' }));

/* ---------- error handler ---------- */
app.use((err, req, res, next) => {
  if (err instanceof multer.MulterError) {
    const msg = err.code === 'LIMIT_FILE_SIZE' ? `Ukuran file melebihi ${MAX_FILE_MB} MB.` : err.message;
    return res.status(413).json({ error: msg });
  }
  const status = err.status || 500;
  if (status === 500) console.error(err);
  res.status(status).json({ error: status === 500 ? 'Terjadi kesalahan pada server.' : err.message });
});

if (require.main === module) {
  app.listen(PORT, '0.0.0.0', () => console.log(`Bucket Storage berjalan di http://0.0.0.0:${PORT} (data: ${DATA_DIR})`));
}
module.exports = app;

/* Bucket Storage - frontend (vanilla JS) */
const $ = (id) => document.getElementById(id);
const state = { bucket: null, prefix: '', buckets: [], searchQuery: '' };

/* ---------- util ---------- */
function fmtSize(n) {
  if (n < 1024) return `${n} B`;
  const u = ['KB', 'MB', 'GB', 'TB'];
  let i = -1;
  do { n /= 1024; i++; } while (n >= 1024 && i < u.length - 1);
  return `${n.toFixed(n >= 10 ? 0 : 1)} ${u[i]}`;
}
function fmtDate(ms) {
  return new Date(ms).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' });
}
function extOf(name) {
  const m = /\.([a-z0-9]+)$/i.exec(name);
  const e = m ? m[1].toLowerCase() : '';
  return e === 'jpeg' ? 'jpg' : e;
}
function el(tag, props = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') n.className = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) n.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k != null) n.append(k.nodeType ? k : document.createTextNode(k));
  return n;
}
/** Sorot kata kunci pada teks tanpa memakai innerHTML. */
function highlight(text, q) {
  if (!q) return text;
  const i = text.toLowerCase().indexOf(q.toLowerCase());
  if (i < 0) return text;
  return [text.slice(0, i), el('span', { class: 'mark' }, text.slice(i, i + q.length)), text.slice(i + q.length)];
}
let toastTimer;
function toast(msg, isErr = false) {
  const t = $('toast');
  t.textContent = msg;
  t.className = `toast show${isErr ? ' err' : ''}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.className = 'toast'), 3200);
}
async function api(url, opts = {}) {
  const res = await fetch(url, opts);
  let data = {};
  try { data = await res.json(); } catch { /* bukan JSON */ }
  if (!res.ok) throw new Error(data.error || `Permintaan gagal (${res.status})`);
  return data;
}
const enc = encodeURIComponent;

/* ---------- modal ---------- */
function dialog({ title, text = '', input = null, okLabel = 'OK', danger = false }) {
  return new Promise((resolve) => {
    const m = $('modal'), inp = $('modalInput'), ok = $('modalOk');
    $('modalTitle').textContent = title;
    $('modalText').textContent = text;
    inp.hidden = input === null;
    inp.value = input || '';
    inp.placeholder = input === '' ? '' : '';
    ok.textContent = okLabel;
    ok.className = `btn ${danger ? 'danger' : 'primary'}`;
    m.hidden = false;
    (input === null ? ok : inp).focus();
    const done = (v) => {
      m.hidden = true;
      $('modalForm').onsubmit = null;
      $('modalCancel').onclick = null;
      m.onclick = null;
      resolve(v);
    };
    $('modalForm').onsubmit = (e) => { e.preventDefault(); done(input === null ? true : inp.value.trim()); };
    $('modalCancel').onclick = () => done(null);
    m.onclick = (e) => { if (e.target === m) done(null); };
  });
}
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('modal').hidden) $('modalCancel').click(); });

/* ---------- render ---------- */
async function loadBuckets() {
  const d = await api('/api/buckets');
  state.buckets = d.buckets;
  if (!state.bucket || !d.buckets.some((b) => b.name === state.bucket)) {
    state.bucket = d.buckets.length ? d.buckets[0].name : null;
    state.prefix = '';
  }
  const ul = $('bucketList');
  ul.replaceChildren(...d.buckets.map((b) => el('li', {},
    el('button', { class: b.name === state.bucket ? 'active' : '', 'data-bucket': b.name, onclick: () => selectBucket(b.name) },
      el('span', { class: 'bname' }, b.name),
      el('span', { class: 'bmeta' }, `${b.files} file · ${fmtSize(b.size)}`)))));
  $('totalUsage').textContent = `Total terpakai: ${fmtSize(d.totalSize)} di ${d.totalBuckets} bucket`;
  $('currentBucket').textContent = state.bucket || '';
  $('btnDeleteBucket').disabled = $('btnFolder').disabled = $('btnUpload').disabled = !state.bucket;
}

function renderBreadcrumb() {
  const nav = $('breadcrumb');
  nav.replaceChildren();
  if (!state.bucket) return;
  const parts = state.prefix ? state.prefix.split('/') : [];
  nav.append(parts.length || state.searchQuery
    ? el('button', { onclick: () => goTo('') }, state.bucket)
    : el('span', { class: 'cur' }, state.bucket));
  parts.forEach((p, i) => {
    nav.append('/');
    const target = parts.slice(0, i + 1).join('/');
    nav.append(i === parts.length - 1 && !state.searchQuery
      ? el('span', { class: 'cur' }, p)
      : el('button', { onclick: () => goTo(target) }, p));
  });
}

function icon(item) {
  if (item.type === 'folder') return el('span', { class: 'ico folder' }, 'DIR');
  const e = extOf(item.name);
  return el('span', { class: `ico ${['pdf', 'docx', 'xlsx', 'jpg'].includes(e) ? e : ''}` }, (e || 'file').slice(0, 4).toUpperCase());
}

function rowFor(item, { bucket = state.bucket, showPath = false, q = '' } = {}) {
  const isFolder = item.type === 'folder';
  const nameNode = isFolder
    ? el('button', { class: 'link', onclick: () => openFolder(bucket, item.path) }, highlight(item.name, q))
    : el('a', { href: `/api/buckets/${enc(bucket)}/file?path=${enc(item.path)}`, target: '_blank', rel: 'noopener' }, highlight(item.name, q));
  const where = showPath ? el('div', { class: 'path' }, `${bucket}/${item.path}`) : null;
  const actions = [];
  if (!isFolder) {
    actions.push(el('a', { class: 'btn sm', href: `/api/buckets/${enc(bucket)}/file?path=${enc(item.path)}&download=1` }, 'Unduh'), ' ');
  }
  actions.push(el('button', { class: 'btn sm danger', onclick: () => deleteObject(bucket, item) }, 'Hapus'));
  return el('tr', { 'data-name': item.name },
    el('td', {}, el('div', { class: 'nm' }, icon(item), el('div', {}, nameNode, where))),
    el('td', { class: 'num' }, isFolder ? (item.files != null ? `${item.files} file` : 'Folder') : fmtSize(item.size)),
    el('td', { class: 'num hide-sm' }, fmtDate(item.modified)),
    el('td', { class: 'act' }, ...actions));
}

function tableOf(rows) {
  return el('table', {},
    el('thead', {}, el('tr', {},
      el('th', {}, 'Nama'), el('th', { class: 'num' }, 'Ukuran'),
      el('th', { class: 'num hide-sm' }, 'Diubah'), el('th', {}))),
    el('tbody', {}, rows));
}

async function refresh() {
  await loadBuckets();
  renderBreadcrumb();
  const box = $('listing');
  if (!state.bucket) {
    $('dropHint').textContent = '';
    box.replaceChildren(el('div', { class: 'empty' }, 'Belum ada bucket. Klik "Buat bucket" untuk memulai.'));
    return;
  }
  const where = `${state.bucket}/${state.prefix ? state.prefix + '/' : ''}`;
  $('dropHint').textContent = `Seret file ke sini untuk mengunggah ke ${where}`;

  if (state.searchQuery) return renderSearch();

  const d = await api(`/api/buckets/${enc(state.bucket)}/list?prefix=${enc(state.prefix)}`);
  box.replaceChildren(d.items.length
    ? tableOf(d.items.map((i) => rowFor(i)))
    : el('div', { class: 'empty' }, 'Folder ini kosong. Unggah file atau buat folder baru.'));
}

async function renderSearch() {
  const q = state.searchQuery;
  const all = $('searchAll').checked ? 1 : 0;
  const d = await api(`/api/buckets/${enc(state.bucket)}/search?q=${enc(q)}&all=${all}`);
  if (q !== state.searchQuery) return; // hasil usang
  const box = $('listing');
  const info = el('div', { class: 'search-info' },
    `${d.results.length} hasil untuk "${q}" ${all ? 'di semua bucket' : `di ${state.bucket}`}`);
  box.replaceChildren(info, d.results.length
    ? tableOf(d.results.map((r) => rowFor(r, { bucket: r.bucket, showPath: true, q })))
    : el('div', { class: 'empty' }, 'Tidak ada file yang cocok dengan kata kunci.'));
}

/* ---------- aksi ---------- */
function selectBucket(name) { state.bucket = name; state.prefix = ''; clearSearch(); refresh(); }
function goTo(prefix) { state.prefix = prefix; clearSearch(); refresh(); }
function openFolder(bucket, path) { state.bucket = bucket; state.prefix = path; clearSearch(); refresh(); }
function clearSearch() { state.searchQuery = ''; $('searchInput').value = ''; }

async function guard(fn) {
  try { await fn(); } catch (e) { toast(e.message, true); }
}

$('btnNewBucket').onclick = () => guard(async () => {
  const name = await dialog({ title: 'Buat bucket', text: 'Huruf kecil, angka, dan tanda minus (contoh: bucket-akademik).', input: '', okLabel: 'Buat' });
  if (!name) return;
  await api('/api/buckets', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) });
  state.bucket = name; state.prefix = ''; clearSearch();
  toast(`Bucket ${name} dibuat.`);
  await refresh();
});

$('btnDeleteBucket').onclick = () => guard(async () => {
  const b = state.bucket;
  const ok = await dialog({ title: 'Hapus bucket', text: `Bucket "${b}" beserta seluruh isinya akan dihapus permanen.`, okLabel: 'Hapus', danger: true });
  if (!ok) return;
  await api(`/api/buckets/${enc(b)}`, { method: 'DELETE' });
  toast(`Bucket ${b} dihapus.`);
  state.bucket = null;
  await refresh();
});

$('btnFolder').onclick = () => guard(async () => {
  const name = await dialog({ title: 'Folder baru', text: `Lokasi: ${state.bucket}/${state.prefix ? state.prefix + '/' : ''}`, input: '', okLabel: 'Buat' });
  if (!name) return;
  const path = state.prefix ? `${state.prefix}/${name}` : name;
  await api(`/api/buckets/${enc(state.bucket)}/folders`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path }) });
  toast(`Folder ${name} dibuat.`);
  await refresh();
});

async function deleteObject(bucket, item) {
  await guard(async () => {
    const ok = await dialog({ title: item.type === 'folder' ? 'Hapus folder' : 'Hapus file', text: `"${item.path}" akan dihapus permanen.`, okLabel: 'Hapus', danger: true });
    if (!ok) return;
    await api(`/api/buckets/${enc(bucket)}/object?path=${enc(item.path)}`, { method: 'DELETE' });
    toast('Berhasil dihapus.');
    await refresh();
  });
}

async function uploadFiles(files) {
  if (!state.bucket || !files.length) return;
  await guard(async () => {
    const fd = new FormData();
    for (const f of files) fd.append('files', f);
    toast(`Mengunggah ${files.length} file...`);
    const d = await api(`/api/buckets/${enc(state.bucket)}/upload?prefix=${enc(state.prefix)}`, { method: 'POST', body: fd });
    clearSearch();
    toast(`${d.uploaded.length} file berhasil diunggah.`);
    await refresh();
  });
}

$('btnUpload').onclick = () => $('fileInput').click();
$('fileInput').onchange = (e) => { uploadFiles([...e.target.files]); e.target.value = ''; };

/* drag & drop */
const dz = $('dropzone');
let dragDepth = 0;
dz.addEventListener('dragenter', (e) => { e.preventDefault(); dragDepth++; dz.classList.add('over'); });
dz.addEventListener('dragover', (e) => e.preventDefault());
dz.addEventListener('dragleave', () => { if (--dragDepth <= 0) { dragDepth = 0; dz.classList.remove('over'); } });
dz.addEventListener('drop', (e) => {
  e.preventDefault(); dragDepth = 0; dz.classList.remove('over');
  uploadFiles([...e.dataTransfer.files]);
});
window.addEventListener('dragover', (e) => e.preventDefault());
window.addEventListener('drop', (e) => e.preventDefault());

/* pencarian (debounce) */
let searchTimer;
function onSearch() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.searchQuery = $('searchInput').value.trim();
    guard(async () => { renderBreadcrumb(); await refresh(); });
  }, 200);
}
$('searchInput').addEventListener('input', onSearch);
$('searchAll').addEventListener('change', () => { if ($('searchInput').value.trim()) onSearch(); });

guard(refresh);

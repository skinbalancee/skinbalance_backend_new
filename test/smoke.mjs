// Uji asap (smoke test) seluruh API. Jalankan setelah server hidup:
//   node test/smoke.mjs                      (default http://localhost:3000)
//   BASE=http://localhost:3100 node test/smoke.mjs
// Setiap kali jalan memakai email acak baru, jadi aman diulang.

const BASE = process.env.BASE ?? 'http://localhost:3000';
const run = Date.now();
let passed = 0;
let failed = 0;

async function call(method, path, { token, json, form } = {}) {
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  let body;
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(json);
  } else if (form) {
    body = form;
  }
  const res = await fetch(BASE + path, { method, headers, body });
  const type = res.headers.get('content-type') ?? '';
  const data = type.includes('json') ? await res.json() : await res.arrayBuffer();
  return { status: res.status, body: data, data: data?.data, type };
}

function check(name, condition, detail) {
  if (condition) {
    passed++;
    console.log(`  ok   ${name}`);
  } else {
    failed++;
    console.log(`  GAGAL ${name}${detail !== undefined ? ' -> ' + JSON.stringify(detail) : ''}`);
  }
}

// PNG 1x1 valid
const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
  'base64',
);
const photoForm = (buf, type, name, age) => {
  const f = new FormData();
  f.append('image', new Blob([buf], { type }), name);
  if (age !== undefined) f.append('age', String(age));
  return f;
};

console.log(`\nMenguji ${BASE}\n`);

console.log('[Auth]');
const email = `uji${run}@example.com`;
let r = await call('POST', '/auth/register', { json: { name: 'Uji Coba', email, password: 'rahasia123' } });
check('register -> 201 + token', r.status === 201 && !!r.data?.accessToken, r.body);
check('respons tidak membocorkan password', !JSON.stringify(r.body).includes('passwordHash') && !JSON.stringify(r.body).includes('rahasia123'));
const token = r.data?.accessToken;
r = await call('POST', '/auth/register', { json: { name: 'Uji', email, password: 'rahasia123' } });
check('email kembar -> 409', r.status === 409, r.body);
r = await call('POST', '/auth/register', { json: { name: 'Uji', email: 'bukan-email', password: 'rahasia123' } });
check('email tidak valid -> 400', r.status === 400);
r = await call('POST', '/auth/register', { json: { name: 'Uji', email: `a${run}@example.com`, password: 'pendek' } });
check('password < 8 karakter -> 400', r.status === 400);
r = await call('POST', '/auth/register', { json: { name: 'Uji', email: `b${run}@example.com`, password: 'rahasia123', role: 'admin' } });
check('field tidak dikenal -> 400', r.status === 400);
r = await call('POST', '/auth/login', { json: { email, password: 'salah-salah' } });
check('login password salah -> 401', r.status === 401);
r = await call('POST', '/auth/login', { json: { email: `tidakada${run}@example.com`, password: 'rahasia123' } });
check('login email tak terdaftar -> 401 (pesan sama)', r.status === 401);
r = await call('POST', '/auth/login', { json: { email: email.toUpperCase(), password: 'rahasia123' } });
check('login (email huruf besar) -> 200', r.status === 200 && !!r.data?.accessToken, r.body);
r = await call('GET', '/users/me');
check('tanpa token -> 401', r.status === 401);
r = await call('GET', '/users/me', { token: 'token.palsu.sekali' });
check('token palsu -> 401', r.status === 401);

console.log('[Profil]');
r = await call('GET', '/users/me', { token });
check('GET /users/me', r.status === 200 && r.data.email === email && r.data.age === null, r.body);
r = await call('PATCH', '/users/me', { token, json: { name: 'Moli', age: 21, gender: 'Perempuan' } });
check('PATCH profil', r.status === 200 && r.data.age === 21 && r.data.name === 'Moli', r.body);
r = await call('PATCH', '/users/me', { token, json: { age: 5 } });
check('usia 5 -> 400 (10-90)', r.status === 400);
r = await call('PATCH', '/users/me', { token, json: { gender: 'lainnya' } });
check('gender tidak valid -> 400', r.status === 400);

console.log('[Scan]');
const scanIds = [];
const expected = [
  ['Berminyak', ['Berjerawat', 'Pori besar']],
  ['Berminyak', ['Pori besar']],
  ['Normal', ['Kusam', 'Dehidrasi']],
  ['Sensitif', ['Iritasi']],
];
for (let i = 0; i < 4; i++) {
  r = await call('POST', '/scans', { token, form: i === 1 ? photoForm(PNG, 'image/png', 'wajah.png', 23) : undefined });
  const ok =
    r.status === 201 &&
    r.data.skinType === expected[i][0] &&
    JSON.stringify(r.data.problems) === JSON.stringify(expected[i][1]) &&
    r.data.analyzer === 'mock';
  check(`scan ${i + 1} (${i === 1 ? 'dengan foto' : 'tanpa foto'}) -> ${expected[i][0]}`, ok, r.body);
  scanIds.push(r.data?.id);
  if (i === 0) {
    check('detail memuat bahan aktif + deskripsi', r.data.ingredients.length >= 3 && r.data.problemInfo.length === 2 && r.data.skinTypeDescription.length > 0, r.data);
    check('usia diambil dari profil (21)', r.data.age === 21, r.data.age);
    check('ageNote untuk usia 21', typeof r.data.ageNote === 'string');
  }
  if (i === 1) {
    check('usia dari form (23) mengalahkan profil', r.data.age === 23, r.data.age);
    check('imageUrl terisi', r.data.imageUrl === `/scans/${r.data.id}/image`, r.data.imageUrl);
  }
}
r = await call('POST', '/scans', { token, form: photoForm(Buffer.from('ini bukan gambar sama sekali'), 'image/jpeg', 'palsu.jpg') });
check('file palsu (mimetype jpeg, isi teks) -> 400', r.status === 400, r.body);
r = await call('POST', '/scans', { token, form: photoForm(Buffer.from('GIF89a....'), 'image/gif', 'a.gif') });
check('format gif -> 400', r.status === 400, r.body);
r = await call('POST', '/scans', { token, form: photoForm(Buffer.alloc(6 * 1024 * 1024, 1), 'image/png', 'besar.png') });
check('file > 5 MB -> ditolak (413/400)', r.status === 413 || r.status === 400, r.status);
r = await call('POST', '/scans', { token, form: photoForm(PNG, 'image/png', 'a.png', 200) });
check('usia 200 -> 400', r.status === 400);

r = await call('GET', '/scans', { token });
check('riwayat: 4 scan, terbaru dulu', r.status === 200 && r.data.total === 4 && r.data.items[0].id === scanIds[3], r.data);
r = await call('GET', '/scans/latest', { token });
check('latest = scan ke-4', r.data?.id === scanIds[3] && r.data.ingredients.length > 0);
r = await call('GET', `/scans/${scanIds[0]}`, { token });
check('detail scan', r.status === 200 && r.data.id === scanIds[0]);
r = await call('GET', '/scans/bukan-uuid', { token });
check('id bukan UUID -> 400', r.status === 400);
r = await call('GET', '/scans/00000000-0000-4000-8000-000000000000', { token });
check('id tidak ada -> 404', r.status === 404);
r = await call('GET', `/scans/compare?beforeId=${scanIds[0]}&afterId=${scanIds[3]}`, { token });
check('compare: tren + masalah', r.status === 200 && r.data.comparison.trend === 'improved' && r.data.comparison.resolvedProblems.length === 2 && r.data.comparison.skinTypeChanged === true, r.data);
r = await call('GET', `/scans/compare?beforeId=${scanIds[0]}&afterId=${scanIds[0]}`, { token });
check('compare scan yang sama -> 400', r.status === 400);
r = await call('GET', `/scans/${scanIds[0]}/recommendations?topK=3`, { token });
check('rekomendasi dari scan (<= 3 produk)', r.status === 200 && r.data.items.length > 0 && r.data.items.length <= 3 && 'shopeeUrl' in r.data.items[0], r.data);

console.log('[Foto & isolasi antar-user]');
r = await call('GET', `/scans/${scanIds[1]}/image`, { token });
check('foto bisa diambil pemilik (image/png)', r.status === 200 && r.type.includes('image/png') && Buffer.from(r.body).equals(PNG), r.status);
r = await call('GET', `/scans/${scanIds[0]}/image`, { token });
check('scan tanpa foto -> 404', r.status === 404);
r = await call('POST', '/auth/register', { json: { name: 'Orang Lain', email: `lain${run}@example.com`, password: 'rahasia123' } });
const token2 = r.data.accessToken;
r = await call('GET', `/scans/${scanIds[1]}`, { token: token2 });
check('user lain tidak bisa lihat scan -> 404', r.status === 404);
r = await call('GET', `/scans/${scanIds[1]}/image`, { token: token2 });
check('user lain tidak bisa lihat foto -> 404', r.status === 404);
r = await call('DELETE', `/scans/${scanIds[1]}`, { token: token2 });
check('user lain tidak bisa hapus scan -> 404', r.status === 404);
r = await call('GET', '/scans', { token: token2 });
check('riwayat user lain kosong', r.data.total === 0);
r = await call('DELETE', `/scans/${scanIds[1]}`, { token });
check('hapus scan -> 204', r.status === 204);
r = await call('GET', `/scans/${scanIds[1]}/image`, { token });
check('setelah dihapus foto 404', r.status === 404);

console.log('[Produk, rekomendasi, bahan aktif]');
r = await call('GET', '/products?limit=5', { token });
check('GET /products', r.status === 200 && r.data.total === 69 && r.data.items.length === 5, r.data?.total);
r = await call('GET', '/products?skinType=Berminyak&concern=Berjerawat', { token });
check('filter kulit berminyak + jerawat', r.status === 200 && r.data.total > 0 && r.data.items.every((p) => p.untukKulit === 'berminyak' && p.masalahKulit === 'jerawat'), r.data);
r = await call('GET', '/products?q=somethinc&type=serum', { token });
check('cari "somethinc" + serum', r.status === 200 && r.data.items.every((p) => p.brand === 'somethinc' && p.jenisProduk === 'serum'));
r = await call('GET', '/products?q=%25', { token });
check('q berisi % dicari apa adanya (bukan wildcard)', r.status === 200 && r.data.total > 0 && r.data.total < 69 && r.data.items.every((p) => p.produk.includes('%')), r.data?.total);
const pid = (await call('GET', '/products?limit=1', { token })).data.items[0].id;
r = await call('GET', `/products/${pid}`, { token });
check('GET /products/:id', r.status === 200 && r.data.id === pid);
r = await call('GET', '/recommendations?skinType=Berminyak&problems=Berjerawat,Pori%20besar', { token });
check('rekomendasi: <= 6 produk, maks 2 per jenis di 6 teratas', r.status === 200 && r.data.items.length <= 6 && r.data.items.length > 0, r.data);
{
  const per = {};
  r.data.items.forEach((p) => (per[p.jenisProduk] = (per[p.jenisProduk] ?? 0) + 1));
  check('variatif: tiap jenis <= 2', Object.values(per).every((n) => n <= 2), per);
}
r = await call('GET', '/recommendations?skinType=berminyak&problems=jerawat', { token });
check('kunci model (huruf kecil) juga diterima', r.status === 200 && r.data.items.length > 0, r.body);
r = await call('GET', '/recommendations?skinType=Kering&problems=Flek%20hitam', { token });
check('tanpa kombinasi persis -> catatan pelonggaran', r.status === 200 && typeof r.data.catatan === 'string', r.data);
r = await call('GET', '/recommendations?skinType=Aneh', { token });
check('jenis kulit tidak valid -> 400', r.status === 400);
r = await call('GET', '/recommendations?skinType=Normal&problems=Ngawur', { token });
check('masalah tidak valid -> 400', r.status === 400);
r = await call('GET', '/ingredients', { token });
check('GET /ingredients (14, urut app)', r.status === 200 && r.data.length === 14 && r.data[0].name === 'Niacinamide', r.data?.length);
r = await call('GET', '/ingredients/recommend?skinType=Berminyak&problems=Berjerawat&age=30', { token });
check('bahan aktif untuk berjerawat: salicylic dulu', r.status === 200 && r.data.ingredients[0].name === 'Salicylic acid' && r.data.ageNote !== null, r.data);

console.log('[Pengingat]');
r = await call('GET', '/reminders', { token });
check('4 pengingat bawaan, urut pagi/malam/rutin/scan', r.status === 200 && r.data.map((x) => x.key).join() === 'pagi,malam,rutin,scan', r.data);
const rid = r.data[2].id;
r = await call('PATCH', `/reminders/${rid}`, { token, json: { enabled: true, hour: 18, minute: 30, days: [6, 3] } });
check('ubah pengingat', r.status === 200 && r.data.enabled === true && r.data.hour === 18 && r.data.days.join() === '3,6', r.body);
r = await call('PATCH', `/reminders/${rid}`, { token, json: { hour: 25 } });
check('jam 25 -> 400', r.status === 400);
r = await call('PATCH', `/reminders/${rid}`, { token, json: { days: [1, 1] } });
check('hari kembar -> 400', r.status === 400);
r = await call('PATCH', `/reminders/${rid}`, { token: token2, json: { enabled: false } });
check('pengingat user lain -> 404', r.status === 404);

console.log('[Tidur]');
r = await call('PUT', '/sleep-logs', { token, json: { hours: 7.5, quality: 'Baik' } });
check('simpan tidur hari ini', r.status === 200 && r.data.hours === 7.5 && r.data.quality === 'Baik', r.body);
r = await call('PUT', '/sleep-logs', { token, json: { hours: 6, quality: 'Cukup' } });
check('simpan lagi tanggal sama = menimpa', r.status === 200 && r.data.hours === 6);
r = await call('PUT', '/sleep-logs', { token, json: { date: '2000-01-01', hours: 8, quality: 'Baik' } });
check('tanggal lampau boleh', r.status === 200);
r = await call('PUT', '/sleep-logs', { token, json: { date: '2999-01-01', hours: 8, quality: 'Baik' } });
check('tanggal masa depan -> 400', r.status === 400);
r = await call('PUT', '/sleep-logs', { token, json: { date: '2026-02-31', hours: 8, quality: 'Baik' } });
check('tanggal tidak ada di kalender -> 400', r.status === 400);
r = await call('PUT', '/sleep-logs', { token, json: { hours: 30, quality: 'Baik' } });
check('30 jam -> 400', r.status === 400);
r = await call('PUT', '/sleep-logs', { token, json: { hours: 7, quality: 'Mantap' } });
check('kualitas tidak valid -> 400', r.status === 400);
r = await call('GET', '/sleep-logs?days=7', { token });
check('riwayat 7 hari: 1 catatan, rata-rata 6', r.status === 200 && r.data.items.length === 1 && r.data.averageHours === 6, r.data);

console.log('[Makan]');
r = await call('POST', '/diet-logs', { token, json: { mealTime: 'Sarapan', note: '  Oatmeal dan pisang  ' } });
check('tambah catatan makan (di-trim)', r.status === 201 && r.data.note === 'Oatmeal dan pisang', r.body);
const did = r.data?.id;
await call('POST', '/diet-logs', { token, json: { mealTime: 'Camilan', note: 'Apel' } });
r = await call('GET', '/diet-logs', { token });
check('daftar hari ini: 2 item berurutan', r.status === 200 && r.data.items.length === 2 && r.data.items[0].mealTime === 'Sarapan', r.data);
r = await call('POST', '/diet-logs', { token, json: { mealTime: 'Sarapan', note: '   ' } });
check('catatan kosong -> 400', r.status === 400);
r = await call('POST', '/diet-logs', { token, json: { mealTime: 'Brunch', note: 'x' } });
check('waktu makan tidak valid -> 400', r.status === 400);
r = await call('DELETE', `/diet-logs/${did}`, { token: token2 });
check('hapus catatan user lain -> 404', r.status === 404);
r = await call('DELETE', `/diet-logs/${did}`, { token });
check('hapus catatan -> 204', r.status === 204);
r = await call('GET', '/diet-logs', { token });
check('tersisa 1', r.data.items.length === 1);

console.log('[Air putih]');
r = await call('GET', '/water', { token });
check('awal 0 gelas', r.status === 200 && r.data.glasses === 0 && r.data.milliliters === 0, r.data);
r = await call('PUT', '/water', { token, json: { glasses: 5 } });
check('set 5 gelas = 1250 ml', r.status === 200 && r.data.glasses === 5 && r.data.milliliters === 1250, r.data);
r = await call('PUT', '/water', { token, json: { glasses: 13 } });
check('13 gelas -> 400 (maks 12)', r.status === 400);
r = await call('GET', '/water', { token });
check('tersimpan 5', r.data.glasses === 5);
r = await call('GET', '/water', { token: token2 });
check('user lain tetap 0', r.data.glasses === 0);

console.log('[Chatbot]');
r = await call('POST', '/chatbot', { token: token2, json: { message: 'bagaimana hasil scan saya?' } });
check('user tanpa scan: diarahkan scan dulu', r.status === 200 && r.data.reply.includes('belum punya hasil scan'), r.data);
r = await call('POST', '/chatbot', { token, json: { message: 'Hasil scan saya' } });
check('memakai scan terakhir (Sensitif)', r.status === 200 && r.data.reply.includes('kulit sensitif') && r.data.reply.includes('Iritasi'), r.data);
r = await call('POST', '/chatbot', { token, json: { message: 'apa itu niacinamide?' } });
check('tanya bahan aktif', r.status === 200 && r.data.reply.startsWith('Niacinamide:'), r.data);
r = await call('POST', '/chatbot', { token, json: { message: 'kulitku jerawatan' } });
check('tanya masalah jerawat', r.status === 200 && r.data.reply.startsWith('Untuk berjerawat'), r.data);
r = await call('POST', '/chatbot', { token, json: { message: 'bla bla' } });
check('pertanyaan tak dikenal', r.status === 200 && r.data.reply.startsWith('Aku belum paham'));
r = await call('POST', '/chatbot', { token, json: { message: '' } });
check('pesan kosong -> 400', r.status === 400);

console.log(`\nHasil: ${passed} lulus, ${failed} gagal\n`);
process.exit(failed === 0 ? 0 : 1);

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ispu, dailyMean, sourceStats, nearestPlace, nearStations, shortAnswer, whyNow, windPhrase } from './story.js';

const load = f => JSON.parse(readFileSync(new URL(`../data/days/2023-08-15/${f}`, import.meta.url)));
const plumes = load('plumes.json');
const day15 = { cams: load('cams.json'), plumes, back: load('back.json'), stations: load('stations.json') };

test('ispu bands', () => {
  assert.equal(ispu(15.5).key, 'good'); assert.equal(ispu(15.6).key, 'moderate');
  assert.equal(ispu(55.5).key, 'unhealthy'); assert.equal(ispu(150.5).key, 'very');
  assert.equal(ispu(251).key, 'hazardous'); assert.equal(ispu(null).key, 'nodata');
  assert.equal(ispu(89).label, 'Unhealthy (Tidak Sehat)');
});

test('dailyMean skips nulls', () => {
  assert.deepEqual(dailyMean([10, null, 20]), { mean: 15, n: 2 });
  assert.deepEqual(dailyMean([null, null]), { mean: null, n: 0 });
});

test('sourceStats on 2023-08-15', () => {
  const s = sourceStats(plumes.jk, 'so2');
  assert.equal(s[0].name, 'Cikarang');
  assert.ok(s[0].max >= 5);
  assert.ok(s.find(x => x.name === 'Suralaya').max < 2);
  assert.ok(s[0].from <= 3 && s[0].to <= 8);
});

test('sourceStats applies scale', () => {
  const a = sourceStats(plumes.jk, 'so2')[0].total;
  const b = sourceStats(plumes.jk, 'so2', () => 2)[0].total;
  assert.ok(Math.abs(b - 2 * a) < 1e-6);
});

test('nearestPlace', () => {
  assert.equal(nearestPlace(-6.29, 107.14), 'Cikarang');
  assert.equal(nearestPlace(-5.6, 106.9), 'over the Java Sea');
});

test('nearStations filters distance and hours', () => {
  const st = [{ lat: -6.18, lon: 106.83, pm25: Array(24).fill(30) },
              { lat: -6.41, lon: 106.86, pm25: Array(24).fill(90) },
              { lat: -6.19, lon: 106.84, pm25: [1, 2, 3, 4, 5].concat(Array(19).fill(null)) }];
  assert.equal(nearStations(st).length, 1);
});

test('shortAnswer 2023-08-15', () => {
  const s = shortAnswer(day15).join(' ');
  assert.match(s, /Cikarang/);
  assert.match(s, /Suralaya.*never reached/);
  assert.match(s, /overestimates/);
  assert.match(s, /Model estimate .*— see Limits\.$/);
  assert.doesNotMatch(s, /%/);
});

test('shortAnswer with nothing arriving', () => {
  const quiet = structuredClone(day15);
  for (const k in quiet.plumes.jk) quiet.plumes.jk[k].so2 = Array(24).fill(0);
  assert.match(shortAnswer(quiet)[1], /^Most of today's SO₂ was likely local/);
});

test('shortAnswer with null hours and no stations', () => {
  const gap = structuredClone(day15);
  gap.cams.pm[10] = gap.cams.pm[10].map((v, i) => (i < 8 ? null : v));
  gap.stations = { stations: [] };
  const s = shortAnswer(gap).join(' ');
  assert.match(s, /from 16 of 24 hours/);
  assert.doesNotMatch(s, /Measured at/);
});

test('whyNow 07:00 SO2', () => {
  const w = whyNow(day15, 7, 'so2', () => 1);
  assert.equal(w.value, 56); assert.equal(w.category, null);
  assert.match(w.plumes, /Cikarang/);
  assert.match(w.path, /12 hours ago/);
});

test('whyNow PM2.5 has ISPU and regional note', () => {
  const w = whyNow(day15, 7, 'pm', () => 1);
  assert.equal(w.category.key, 'unhealthy');
  assert.match(w.local, /regional/);
});

test('whyNow handles a 7-source day name', () => {
  const d = structuredClone(day15);
  d.plumes.jk['Jawa 9 & 10'] = { so2: Array(24).fill(3), nox: Array(24).fill(3) };
  assert.match(whyNow(d, 7, 'so2', () => 1).plumes, /Jawa 9 & 10/);
});

test('whyNow CO is not attributed', () => {
  const w = whyNow(day15, 7, 'co', () => 1);
  assert.match(w.local, /CO isn't traced/);
  assert.doesNotMatch(w.local, /PM2\.5/);
});

test('whyNow path reads naturally for inland and sea points', () => {
  const w = whyNow(day15, 7, 'pm', () => 1);
  assert.doesNotMatch(w.path, /over inland|over over/);
  assert.match(w.path, /^Air arriving now was (inland|over [A-Z]|over the Java Sea)/);
});

test('station names are trimmed in text', () => {
  const d = structuredClone(day15);
  d.stations = { stations: [{ name: 'Lab. Lingkungan ', lat: -6.18, lon: 106.83, pm25: Array(24).fill(40) }] };
  assert.match(shortAnswer(d)[0], /Measured at Lab\. Lingkungan: 40/);
  assert.match(whyNow(d, 7, 'pm', () => 1).measured, /Lab\. Lingkungan 40/);
});

test('nearStations keeps a reference to the original station', () => {
  const st = [{ name: 'A', lat: -6.18, lon: 106.83, pm25: Array(24).fill(30) }];
  assert.equal(nearStations(st)[0].src, st[0]);
});

test('short answer says it uses the central estimate', () => {
  assert.match(shortAnswer(day15).at(-1), /central emission estimate/);
});

test('overshoot only in the afternoon is not called overnight', () => {
  const d = structuredClone(day15);
  for (const k in d.plumes.jk) d.plumes.jk[k].so2 = Array(24).fill(0);
  d.plumes.jk.Cikarang.so2 = Array.from({ length: 24 }, (_, h) => (h >= 13 && h <= 16 ? 200 : 6));
  const s = shortAnswer(d).join(' ');
  assert.match(s, /overestimates/);
  assert.doesNotMatch(s, /overnight/);
});

test('a clean day says below the WHO guideline, never 0x', () => {
  const d = structuredClone(day15);
  d.cams.pm[10] = Array(24).fill(3);
  const s = shortAnswer(d)[0];
  assert.doesNotMatch(s, /0×/);
  assert.match(s, /below WHO's daily guideline/);
});

test('WHO ratio is not inflated on mildly polluted days', () => {
  const d = structuredClone(day15);
  d.cams.pm[10] = Array(24).fill(18);
  assert.match(shortAnswer(d)[0], /about 1\.2× WHO's daily guideline/);
});

test('CO panel does not talk about PM2.5', () => {
  const w = whyNow(day15, 3, 'co', () => 1);
  assert.doesNotMatch(w.plumes, /PM2\.5/);
  assert.doesNotMatch(w.local, /PM2\.5/);
});

test('NO2 panel never claims overestimate from NOx vs NO2', () => {
  const w = whyNow(day15, 2, 'no2', () => 1);
  assert.doesNotMatch(w.local || '', /overestimates/);
});

test('source window is one contiguous run, not first-to-last', () => {
  const s = Array(24).fill(0); s[2] = 10; s[3] = 10; s[20] = 9; s[21] = 9;
  const [st] = sourceStats({ A: { so2: s, nox: s } }, 'so2');
  assert.ok(st.to - st.from <= 1, `${st.from}-${st.to}`);
  assert.equal(st.from, 2);
});

test('windPhrase handles missing direction and speed', () => {
  assert.equal(windPhrase(5, null), 'wind 5 km/h');
  assert.equal(windPhrase(null, 90), '');
  assert.equal(windPhrase(5, 0), 'wind 5 km/h from the north');
});

test('sea breeze only claims cleaner air when the air got cleaner', () => {
  const d = structuredClone(day15);
  d.cams.pm[10] = Array.from({ length: 24 }, (_, h) => (h >= 13 && h <= 17 ? 90 : 40));
  const s = shortAnswer(d).join(' ');
  assert.doesNotMatch(s, /brought cleaner air/);
  assert.match(s, /sea breeze from the north/);
});

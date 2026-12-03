// Pure text logic for the Jakarta pollution page: no DOM, no network.
// Used by index.html in the browser and by story.test.mjs in Node.

export const JK = [-6.18, 106.83];
export const CELL_JAKARTA = 10;
export const WHO = { pm: 15, no2: 25, so2: 40, co: 4000 };   // WHO 2021 24-hour guidelines, µg/m³

const ISPU_PM25 = [   // BMKG / KLHK P.14/2020, PM2.5 µg/m³ upper bounds
  [15.5, 'good', 'Good (Baik)'],
  [55.4, 'moderate', 'Moderate (Sedang)'],
  [150.4, 'unhealthy', 'Unhealthy (Tidak Sehat)'],
  [250.4, 'very', 'Very unhealthy (Sangat Tidak Sehat)'],
  [Infinity, 'hazardous', 'Hazardous (Berbahaya)'],
];

export function ispu(pm25) {
  if (pm25 == null || Number.isNaN(pm25)) return { key: 'nodata', label: 'No data' };
  const v = Math.round(pm25 * 10) / 10;
  for (const [hi, key, label] of ISPU_PM25) if (v <= hi) return { key, label };
}

export function dailyMean(series) {
  const v = (series || []).filter(x => x != null);
  return { mean: v.length ? v.reduce((a, b) => a + b, 0) / v.length : null, n: v.length };
}

export function sourceStats(jk, pol, scale = () => 1) {
  return Object.entries(jk).map(([name, d]) => {
    const s = (d[pol] || []).map(v => (v || 0) * scale(name));
    const max = Math.max(0, ...s);
    const total = s.reduce((a, b) => a + b, 0);
    const hot = s.map((v, h) => (max > 0 && v >= 0.5 * max ? h : -1)).filter(h => h >= 0);
    return { name, max, total, from: hot.length ? hot[0] : -1, to: hot.length ? hot[hot.length - 1] : -1 };
  }).sort((a, b) => b.total - a.total);
}

export function kmBetween(a, b) {
  return Math.hypot((a[0] - b[0]) * 111, (a[1] - b[1]) * 111 * Math.cos(a[0] * Math.PI / 180));
}

const PLACES = [
  ['Jakarta Bay', -6.05, 106.85], ['Tangerang', -6.18, 106.63], ['Serang', -6.12, 106.15],
  ['Cilegon', -6.0, 106.05], ['Bekasi', -6.24, 107.0], ['Cikarang', -6.3, 107.15],
  ['Karawang', -6.32, 107.33], ['Depok', -6.4, 106.82], ['Bogor', -6.6, 106.8],
  ['Puncak', -6.7, 106.95], ['Purwakarta', -6.55, 107.44],
];

export function nearestPlace(lat, lon) {
  let best = null, bd = Infinity;
  for (const [n, la, lo] of PLACES) {
    const d = kmBetween([lat, lon], [la, lo]);
    if (d < bd) { bd = d; best = n; }
  }
  if (bd <= 15) return best;
  return lat > -6.05 ? 'over the Java Sea' : 'inland';
}

export function nearStations(stations, maxKm = 15, minHours = 6) {
  return (stations || [])
    .map(s => ({ ...s, km: kmBetween([s.lat, s.lon], JK) }))
    .filter(s => s.km <= maxKm && (s.pm25 || []).filter(v => v != null).length >= minHours)
    .sort((a, b) => a.km - b.km);
}

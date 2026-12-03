// Pure text logic for the Jakarta pollution page: no DOM, no network.
// Used by index.html in the browser and by story.test.mjs in Node.

export const JK = [-6.18, 106.83];
export const CELL_JAKARTA = 10;
export const WHO = { pm: 15, no2: 25, so2: 40, co: 4000 };   // WHO 2021 24-hour guidelines, µg/m³

// Thresholds behind the generated sentences. METHODS.md lists these; js/methods.test.mjs keeps them in sync.
export const RULES = {
  arrived: 5,        // µg/m³: a source "reached the city" if its modelled SO₂ over Jakarta hit this in any hour
  never: 2,          // µg/m³: a source "never reached the city" if it stayed below this all day
  now: 2,            // µg/m³: a plume counts as "over the city now" at or above this
  windowShare: 0.5,  // the "mostly HH–HH" window: longest run of hours at or above this share of the source's peak
  overHours: 3,      // hours where modelled outside SO₂ > CAMS SO₂ before we say the model probably overestimates
  localHours: 12,    // hours where modelled outside SO₂ < half of CAMS SO₂ before we say most of the rest is local
  stationKm: 15,     // a ground station counts as "measured in Jakarta" within this distance of the centre
  stationHours: 6,   // ...and only if it reported at least this many hours that day
  placeKm: 15,       // the air path names a place only within this distance of it
};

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
    let from = -1, to = -1, start = -1;          // longest contiguous run at or above half the peak
    for (let h = 0; h <= s.length; h++) {
      const hot = h < s.length && max > 0 && s[h] >= RULES.windowShare * max;
      if (hot && start < 0) start = h;
      if (!hot && start >= 0) { if (h - 1 - start > to - from || from < 0) { from = start; to = h - 1; } start = -1; }
    }
    return { name, max, total, from, to };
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
  if (bd <= RULES.placeKm) return best;
  return lat > -6.05 ? 'over the Java Sea' : 'inland';
}

export function nearStations(stations, maxKm = RULES.stationKm, minHours = RULES.stationHours) {
  return (stations || [])
    .map(s => ({ ...s, src: s, name: String(s.name || 'station').trim(), km: kmBetween([s.lat, s.lon], JK) }))
    .filter(s => s.km <= maxKm && (s.pm25 || []).filter(v => v != null).length >= minHours)
    .sort((a, b) => a.km - b.km);
}

const pad = h => String(h).padStart(2, '0');
const r0 = v => Math.round(v);
const listJoin = a => (a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]);
const GAS_LABEL = { so2: 'SO₂', nox: 'NOₓ' };

function outsideByHour(jk, gas, scale = () => 1) {
  return Array.from({ length: 24 }, (_, h) =>
    Object.entries(jk).reduce((s, [n, d]) => s + ((d[gas] || [])[h] || 0) * scale(n), 0));
}

function meanDirection(dirs) {
  const v = dirs.filter(d => d != null);
  if (!v.length) return null;
  const x = v.reduce((s, d) => s + Math.sin(d * Math.PI / 180), 0);
  const y = v.reduce((s, d) => s + Math.cos(d * Math.PI / 180), 0);
  return (Math.atan2(x, y) * 180 / Math.PI + 360) % 360;
}

function windSentence(ws, wd, pm) {
  const night = dailyMean(ws.slice(0, 6)).mean, aft = dailyMean(ws.slice(13, 18)).mean;
  const dir = meanDirection(wd.slice(13, 18));
  if (night == null || aft == null || dir == null) return null;
  const fromNorth = dir >= 300 || dir <= 60;
  if (!(aft > night && fromNorth)) return null;
  const pmNight = dailyMean(pm.slice(0, 6)).mean, pmAft = dailyMean(pm.slice(13, 18)).mean;
  return pmNight != null && pmAft != null && pmAft < pmNight
    ? 'A sea breeze from the north brought cleaner air in the afternoon.'
    : 'A sea breeze from the north set in during the afternoon.';
}

export function shortAnswer(day) {
  const { cams, plumes } = day;
  const out = [];
  const pm = cams.pm[CELL_JAKARTA];
  const { mean, n } = dailyMean(pm);
  if (mean == null) {
    out.push('No PM2.5 model data for this day.');
  } else {
    let worst = -1;
    pm.forEach((v, h) => { if (v != null && (worst < 0 || v > pm[worst])) worst = h; });
    const ratio = Math.round((mean / WHO.pm) * 2) / 2;
    const vsWho = mean <= WHO.pm ? "below WHO's daily guideline" : `about ${mean / WHO.pm < 2 ? (mean / WHO.pm).toFixed(1) : ratio}× WHO's daily guideline`;
    let s = `PM2.5 averaged ${r0(mean)} µg/m³${n < 18 ? ` (from ${n} of 24 hours)` : ''}, ${vsWho}; worst at ${pad(worst)}:00 (${pm[worst]}).`;
    const st = nearStations(day.stations && day.stations.stations);
    if (st.length) s += ` Measured at ${st[0].name}: ${r0(dailyMean(st[0].pm25).mean)} µg/m³.`;
    out.push(s);
  }
  const stats = sourceStats(plumes.jk, 'so2');
  const arrived = stats.filter(s => s.max >= RULES.arrived);
  const never = stats.filter(s => s.max < RULES.never).map(s => s.name);
  if (!arrived.length) {
    out.push("Most of today's SO₂ was likely local: none of the big outside sources reached the city.");
  } else {
    const [a, ...rest] = arrived;
    out.push(`Main outside source of SO₂: ${a.name}, mostly ${pad(a.from)}:00–${pad(a.to)}:00` +
      (rest.length ? `; smaller share from ${listJoin(rest.map(s => s.name))}` : '') + '.');
  }
  if (never.length && arrived.length) out.push(`Smoke from ${listJoin(never)} never reached the city.`);
  const wind = windSentence(cams.ws[CELL_JAKARTA], cams.wd[CELL_JAKARTA], pm);
  if (wind) out.push(wind);
  if (arrived.length) {
    const outside = outsideByHour(plumes.jk, 'so2'), c = cams.so2[CELL_JAKARTA];
    const overH = outside.map((v, h) => (c[h] != null && v > c[h] ? h : -1)).filter(h => h >= 0);
    const over = overH.length, nightOver = overH.filter(h => h <= 6 || h >= 19).length;
    const under = outside.filter((v, h) => c[h] != null && v < 0.5 * c[h]).length;
    if (over >= RULES.overHours) out.push(nightOver >= RULES.overHours ? 'The model probably overestimates the overnight plume.' : 'The model probably overestimates the plume for a few hours.');
    else if (under >= RULES.localHours) out.push("Most of the rest of the SO₂ is likely the city's own traffic, port and industry.");
  }
  out.push('Model estimate using the central emission estimate — see Limits.');
  return out;
}

export function whyNow(day, h, pol, scale = () => 1) {
  const { cams, plumes, back } = day;
  const value = cams[pol][CELL_JAKARTA][h];
  const gas = pol === 'no2' ? 'nox' : 'so2';
  const traced = pol === 'no2' || pol === 'so2';
  const p = (back && back[h]) || [];
  const at = k => (p[k] ? nearestPlace(p[k][0], p[k][1]) : null);
  const p12 = at(12), p6 = at(6);
  const where = pl => (pl === 'inland' ? 'inland' : pl.startsWith('over ') ? pl : `over ${pl}`);
  const path = p12 && p6 ? `Air arriving now was ${where(p12)} 12 hours ago and ${where(p6)} 6 hours ago.` : 'No air path for this hour.';
  const now = Object.entries(plumes.jk)
    .map(([n, d]) => ({ n, v: ((d[gas] || [])[h] || 0) * scale(n) }))
    .filter(o => o.v >= RULES.now).sort((a, b) => b.v - a.v);
  let pl = now.length
    ? `Plumes over the city now: ${now.map(o => `${o.n} ≈ ${r0(o.v)}`).join(', ')} µg/m³ ${GAS_LABEL[gas]}.`
    : 'No outside plume over the city this hour.';
  if (pol === 'pm') pl = 'SO₂ plumes (SO₂ partly turns into PM2.5 over hours): ' + pl;
  else if (pol === 'co') pl = 'SO₂ plumes (for reference; CO is not modelled as a plume): ' + pl;
  let local = null;
  if (!traced) {
    local = pol === 'co'
      ? "CO isn't traced to sources in this model."
      : "Most PM2.5 is regional and can't be traced to one source here.";
  } else {
    const c = cams[pol][CELL_JAKARTA][h], o = outsideByHour(plumes.jk, gas, scale)[h];
    // NOₓ (NO + NO₂) is always larger than NO₂, so an "overestimate" can only be judged for SO₂
    if (gas === 'so2' && c != null && o > c) local = 'The model probably overestimates the plume this hour.';
    else if (c != null && o < 0.5 * c) local = `Most of the ${GAS_LABEL[gas]} now is likely local: traffic, port and the city's own industry.`;
  }
  const st = nearStations(day.stations && day.stations.stations).slice(0, 2);
  const measured = st.length
    ? 'Measured PM2.5: ' + st.map(s => `${s.name} ${s.pm25[h] == null ? 'no data' : s.pm25[h]} (model ${cams.pm[CELL_JAKARTA][h] ?? 'no data'})`).join(' · ')
    : null;
  return { value, unit: 'µg/m³', category: pol === 'pm' ? ispu(value) : null, path, plumes: pl, local, measured };
}

const COMPASS = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'];
export function windPhrase(ws, wd) {
  if (ws == null) return '';
  return wd == null ? `wind ${ws} km/h` : `wind ${ws} km/h from the ${COMPASS[Math.round(wd / 45) % 8]}`;
}

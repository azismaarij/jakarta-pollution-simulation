#!/usr/bin/env python3
"""Build one day (or a range of days) of data for the Jakarta pollution simulation.

For each date D (local time, WIB) it writes <out>/<D>/:
  cams.json      CAMS pollution + ERA5 10 m wind on the 0.4 deg map grid, hourly
  stations.json  ground PM2.5 from OpenAQ (needs OPENAQ_API_KEY; skipped without it)
  back.json      24-hour back-trajectories of the air arriving in Jakarta, one per hour
  plumes.json    Gaussian puff model: puffs per hour and SO2/NOx over Jakarta by source

Only the Python standard library is used.

  python pipeline/pipeline.py --start 2023-08-14 --end 2023-08-16 --out data/days
  python pipeline/pipeline.py --out days            # default: the day 6 days ago (ERA5 lag)
"""
import argparse, datetime as dt, json, math, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = 'Asia/Jakarta'
JK = (-6.18, 106.83)
MAP_BBOX = (105.35, -7.45, 108.25, -5.35)          # lon0, lat0, lon1, lat1
# 0.4 deg display grid (CAMS resolution): 5 x 7 points
CAMS_PTS = [(round(-5.6 - 0.4 * i, 1), round(105.6 + 0.4 * j, 1)) for i in range(5) for j in range(7)]
# 0.2 deg wind grid for trajectories and puffs: 9 x 13 points
LAT0, LON0, DG, NI, NJ = -5.6, 105.6, 0.2, 9, 13
WIND_PTS = [(round(LAT0 - DG * i, 1), round(LON0 + DG * j, 1)) for i in range(NI) for j in range(NJ)]

# ------------------------------------------------------------------ fetching
def get_json(url, headers=None, tries=5):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'jakarta-pollution-simulation', **(headers or {})})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as e:          # network hiccup or rate limit: back off and retry
            last = e
            time.sleep(5 * (k + 1))
    raise RuntimeError(f'failed after {tries} tries: {url[:120]} ({last})')

def open_meteo(base, pts, params):
    q = {'latitude': ','.join(str(p[0]) for p in pts), 'longitude': ','.join(str(p[1]) for p in pts), 'timezone': TZ, **params}
    r = get_json(base + '?' + urllib.parse.urlencode(q))
    return r if isinstance(r, list) else [r]

def fetch_cams_range(start, end):
    """CAMS + ERA5 10 m wind on the display grid for start..end; returns {date: day dict}."""
    a, b = start.isoformat(), end.isoformat()
    aq = open_meteo('https://air-quality-api.open-meteo.com/v1/air-quality', CAMS_PTS,
                    {'hourly': 'nitrogen_dioxide,sulphur_dioxide,carbon_monoxide,pm2_5', 'start_date': a, 'end_date': b})
    wx = open_meteo('https://archive-api.open-meteo.com/v1/archive', CAMS_PTS,
                    {'hourly': 'wind_speed_10m,wind_direction_10m', 'start_date': a, 'end_date': b})
    rnd = lambda xs: [None if v is None else round(v) for v in xs]
    out, n = {}, (end - start).days + 1
    for k in range(n):
        sl = slice(24 * k, 24 * k + 24)
        d = {'pts': [list(p) for p in CAMS_PTS]}
        for key, v in (('no2', 'nitrogen_dioxide'), ('so2', 'sulphur_dioxide'), ('co', 'carbon_monoxide'), ('pm', 'pm2_5')):
            d[key] = [rnd(p['hourly'][v][sl]) for p in aq]
        d['ws'] = [rnd(p['hourly']['wind_speed_10m'][sl]) for p in wx]
        d['wd'] = [rnd(p['hourly']['wind_direction_10m'][sl]) for p in wx]
        out[start + dt.timedelta(days=k)] = d
    return out

def fetch_wind_range(start, end):
    """ERA5 wind (10 m, 100 m, m/s) and boundary-layer height for start-1..end on the 0.2 deg grid.
    Returns {date: W} where W covers that day and the day before (48 hours)."""
    r = open_meteo('https://archive-api.open-meteo.com/v1/archive', WIND_PTS,
                   {'hourly': 'wind_speed_10m,wind_direction_10m,wind_speed_100m,wind_direction_100m,boundary_layer_height',
                    'wind_speed_unit': 'ms', 'start_date': (start - dt.timedelta(days=1)).isoformat(), 'end_date': end.isoformat()})
    def arr(key, t0):
        a = [[[0.0] * NJ for _ in range(NI)] for _ in range(48)]
        for k, p in enumerate(r):
            i, j = divmod(k, NJ)
            for t in range(48):
                v = p['hourly'][key][t0 + t]
                a[t][i][j] = 0.0 if v is None else float(v)
        return a
    out = {}
    for k in range((end - start).days + 1):
        t0 = 24 * k
        s10, d10, s100, d100, blh = (arr(key, t0) for key in ('wind_speed_10m', 'wind_direction_10m', 'wind_speed_100m', 'wind_direction_100m', 'boundary_layer_height'))
        def uv(s, d):
            U = [[[-s[t][i][j] * math.sin(math.radians(d[t][i][j])) for j in range(NJ)] for i in range(NI)] for t in range(48)]
            V = [[[-s[t][i][j] * math.cos(math.radians(d[t][i][j])) for j in range(NJ)] for i in range(NI)] for t in range(48)]
            return U, V
        U10, V10 = uv(s10, d10); U100, V100 = uv(s100, d100)
        out[start + dt.timedelta(days=k)] = {'nt': 48, 'U10': U10, 'V10': V10, 'U100': U100, 'V100': V100, 'BLH': blh}
    return out

# ------------------------------------------------------------------ OpenAQ
class OpenAQ:
    BASE = 'https://api.openaq.org/v3'
    def __init__(self, key):
        self.key = key; self.cache = {}; self.locs = None
    def get(self, path, **q):
        time.sleep(1.1)                                  # stay under 60 requests/minute
        return get_json(f'{self.BASE}{path}?{urllib.parse.urlencode(q)}', {'X-API-Key': self.key})
    def locations(self):
        if self.locs is None:
            lon0, lat0, lon1, lat1 = MAP_BBOX
            self.locs = self.get('/locations', bbox=f'{lon0},{lat0},{lon1},{lat1}', limit=1000).get('results', [])
        return self.locs
    def sensor_hours(self, sid, start, end):
        """Hourly values keyed by local 'YYYY-MM-DDTHH', fetched once per sensor for the whole run range."""
        if sid in self.cache:
            return self.cache[sid]
        vals, page = {}, 1
        f = (dt.datetime.combine(start, dt.time()) - dt.timedelta(hours=7)).isoformat() + 'Z'
        t = (dt.datetime.combine(end + dt.timedelta(days=1), dt.time()) - dt.timedelta(hours=7)).isoformat() + 'Z'
        while True:
            r = self.get(f'/sensors/{sid}/hours', datetime_from=f, datetime_to=t, limit=1000, page=page)
            res = r.get('results', [])
            for x in res:
                v = x.get('value')
                if v is not None and 0 <= v < 1000:
                    vals[x['period']['datetimeFrom']['local'][:13]] = round(v)
            if len(res) < 1000:
                break
            page += 1
        self.cache[sid] = vals
        return vals

def fetch_stations(oaq, day, start, end):
    out = []
    for loc in oaq.locations():
        first = (loc.get('datetimeFirst') or {}).get('utc', '')[:10]
        last = (loc.get('datetimeLast') or {}).get('utc', '')[:10]
        if not first or first > day.isoformat() or last < day.isoformat():
            continue
        sensors = [s for s in loc.get('sensors', []) if s['parameter']['name'] == 'pm25']
        if not sensors:
            continue
        vals = oaq.sensor_hours(sensors[0]['id'], start, end)
        series = [vals.get(f'{day.isoformat()}T{h:02d}') for h in range(24)]
        if sum(v is not None for v in series) < 6:
            continue
        lat, lon = loc['coordinates']['latitude'], loc['coordinates']['longitude']
        cell = min(range(len(CAMS_PTS)), key=lambda k: (CAMS_PTS[k][0] - lat) ** 2 + (CAMS_PTS[k][1] - lon) ** 2)
        out.append({'name': loc.get('name') or 'station', 'provider': (loc.get('provider') or {}).get('name', ''),
                    'lat': round(lat, 4), 'lon': round(lon, 4), 'cell': cell, 'pm25': series})
    return {'stations': out}

# ------------------------------------------------------------------ physics helpers
def interp(F, t, lat, lon, nt):
    t = min(max(t, 0), nt - 1.0001); t0 = int(t); ft = t - t0
    fi = min(max((LAT0 - lat) / DG, 0), NI - 1.0001); fj = min(max((lon - LON0) / DG, 0), NJ - 1.0001)
    i0, j0 = int(fi), int(fj); di, dj = fi - i0, fj - j0
    def sp(G):
        return (G[i0][j0] * (1 - di) * (1 - dj) + G[i0 + 1][j0] * di * (1 - dj)
                + G[i0][j0 + 1] * (1 - di) * dj + G[i0 + 1][j0 + 1] * di * dj)
    return sp(F[t0]) * (1 - ft) + sp(F[min(t0 + 1, nt - 1)]) * ft

def km(a, b, c, d):
    return math.hypot((a - c) * 111.0, (b - d) * 111.0 * math.cos(math.radians(a)))

def back_trajectories(W):
    """Air arriving in Jakarta at each hour of D, traced back 24 h with the 100 m wind. Hourly points."""
    nt, out = W['nt'], []
    for h in range(24):
        lat, lon, t = JK[0], JK[1], 24 + h
        pts = [[round(lat, 2), round(lon, 2)]]
        for step in range(24 * 12):                      # 5-minute steps
            u = interp(W['U100'], t, lat, lon, nt); v = interp(W['V100'], t, lat, lon, nt)
            lat -= v * 300 / 111000.0
            lon -= u * 300 / (111000.0 * math.cos(math.radians(lat)))
            t -= 300 / 3600
            if (step + 1) % 12 == 0:
                pts.append([round(lat, 2), round(lon, 2)])
            if t < 0:
                break
        out.append(pts)
    return out

# ------------------------------------------------------------------ Gaussian puff model
ZI_FLOOR = 250.0                                      # m, minimum mixed-layer depth
LOSS = {'so2': (0.03, 0.01), 'nox': (0.15, 0.02)}     # fraction lost per hour (day, night)
REC = [(JK[0] + a * 0.08, JK[1] + b * 0.08) for a in (-1, 0, 1) for b in (-1, 0, 1)]   # ~18 km city box

def sigmas(x, day):
    if day:   # Pasquill-Gifford class B (Briggs rural)
        return 0.16 * x / math.sqrt(1 + 0.0001 * x), 0.12 * x
    return 0.06 * x / math.sqrt(1 + 0.0001 * x), 0.03 * x / (1 + 0.0003 * x)   # class E

def ground_conc(M, sy, sz, H, zi, d_km):
    """Ground-level concentration (ug/m3) from a puff of mass M (ug) at horizontal distance d_km."""
    sy = max(sy, 50.0); sz = max(sz, 10.0)
    horiz = math.exp(-0.5 * (d_km * 1000.0 / sy) ** 2) / (2 * math.pi * sy * sy)
    if H > zi:                     # puff above the mixed layer: no ground contact yet
        return 0.0
    if sz > 0.8 * zi:              # well mixed through the boundary layer
        return M * horiz / zi
    return M * horiz * 2 * math.exp(-0.5 * (H / sz) ** 2) / (math.sqrt(2 * math.pi) * sz)

def emissions_for(day):
    E = json.load(open(os.path.join(HERE, 'emissions.json')))
    for p in E['periods']:
        if p['from'] <= day.isoformat() <= p['to']:
            return p
    raise ValueError(f'no emission period covers {day}')

def plume_model(W, period, DT=600, AGE=24):
    nt, SRC = W['nt'], period['sources']
    puffs, out_puffs = [], {h: [] for h in range(24)}
    jk = {s: {'so2': [0.0] * 24, 'nox': [0.0] * 24} for s in SRC}
    t = 0.0
    for step in range(int((nt - 1) * 3600 / DT) + 1):
        for name, s in SRC.items():
            q = {p: s[p]['mid'] * 1e12 / (365 * 24 * 3600) * DT for p in ('so2', 'nox')}   # t/yr -> ug per step
            puffs.append({'src': name, 'rel': t, 'lat': s['lat'], 'lon': s['lon'], 'x': 0.0, 'sy': s.get('sy0', 300.0), 'sz': 0.0, 'H': s['H'], 'M': q, 'zi': ZI_FLOOR})
        day = 7 <= (t % 24) < 18
        for p in puffs:
            # ERA5 night-time boundary layer over the city is unrealistically shallow (urban heat keeps it deeper)
            p['zi'] = max(interp(W['BLH'], t, p['lat'], p['lon'], nt), ZI_FLOOR)
            u100 = interp(W['U100'], t, p['lat'], p['lon'], nt); v100 = interp(W['V100'], t, p['lat'], p['lon'], nt)
            if p['H'] > 60:          # tall stacks ride the 100 m wind
                u, v = u100, v100
            else:                    # low stacks: mean wind through the lowest ~100 m
                u = 0.5 * (u100 + interp(W['U10'], t, p['lat'], p['lon'], nt))
                v = 0.5 * (v100 + interp(W['V10'], t, p['lat'], p['lon'], nt))
            p['lat'] += v * DT / 111000.0
            p['lon'] += u * DT / (111000.0 * math.cos(math.radians(p['lat'])))
            p['x'] += math.hypot(u, v) * DT + 1.0 * DT
            sy, sz = sigmas(p['x'], day)
            age_h = t - p['rel'] + DT / 3600
            p['sy'] = max(p['sy'], sy, 1000.0 * math.sqrt(age_h))   # wind-meander floor
            p['sz'] = max(p['sz'], sz)
            for pol, (kd, kn) in LOSS.items():
                p['M'][pol] *= (1 - (kd if day else kn)) ** (DT / 3600)
        t += DT / 3600
        puffs = [p for p in puffs if t - p['rel'] <= AGE + 0.01]
        hr = t - 24
        if abs(hr - round(hr)) < 1e-6 and 0 <= round(hr) < 24:
            h = int(round(hr))
            for p in puffs:
                for pol in ('so2', 'nox'):
                    jk[p['src']][pol][h] += sum(ground_conc(p['M'][pol], p['sy'], p['sz'], p['H'], p['zi'], km(p['lat'], p['lon'], *r)) for r in REC) / len(REC)
                age = t - p['rel']
                if abs(age - round(age)) < 1e-6 and round(age) >= 1 and MAP_BBOX[0] < p['lon'] < MAP_BBOX[2] and MAP_BBOX[1] < p['lat'] < MAP_BBOX[3]:
                    peak = ground_conc(p['M']['so2'], p['sy'], p['sz'], p['H'], p['zi'], 0.0)
                    out_puffs[h].append([p['src'], int(round(age)), round(p['lat'], 2), round(p['lon'], 2),
                                         round(p['sy'] / 1000.0, 1), round(peak), 1 if p['H'] <= p['zi'] else 0])
    return {'p': out_puffs, 'jk': {s: {pol: [round(x, 1) for x in v] for pol, v in d.items()} for s, d in jk.items()},
            'emissions': {'basis': period['basis'], 'sources': SRC}}

# ------------------------------------------------------------------ driver
def write(path, obj):
    with open(path, 'w') as f:
        json.dump(obj, f, separators=(',', ':'))

def build_day(day, out_dir, oaq, start, end, cams, W):
    d = os.path.join(out_dir, day.isoformat())
    os.makedirs(d, exist_ok=True)
    write(os.path.join(d, 'cams.json'), cams)
    write(os.path.join(d, 'back.json'), back_trajectories(W))
    write(os.path.join(d, 'plumes.json'), plume_model(W, emissions_for(day)))
    st = {'stations': []}
    if oaq:
        try:
            st = fetch_stations(oaq, day, start, end)
        except Exception as e:
            print(f'  stations skipped: {e}', file=sys.stderr)
    write(os.path.join(d, 'stations.json'), st)
    print(f'{day}: ok, {len(st["stations"])} stations', flush=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start'); ap.add_argument('--end')
    ap.add_argument('--out', required=True)
    ap.add_argument('--lag-days', type=int, default=6, help='ERA5 appears ~5 days late')
    ap.add_argument('--skip-existing', action='store_true')
    a = ap.parse_args()
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date()
    end = dt.date.fromisoformat(a.end) if a.end else today - dt.timedelta(days=a.lag_days)
    start = dt.date.fromisoformat(a.start) if a.start else end
    key = os.environ.get('OPENAQ_API_KEY', '').strip()
    oaq = OpenAQ(key) if key else None
    if not oaq:
        print('OPENAQ_API_KEY not set: ground stations skipped', file=sys.stderr)
    failed = []
    cs = start
    while cs <= end:                                   # month-sized chunks: one download per chunk
        ce = min(cs + dt.timedelta(days=30), end)
        todo = [cs + dt.timedelta(days=k) for k in range((ce - cs).days + 1)]
        if a.skip_existing:
            todo = [d for d in todo if not os.path.exists(os.path.join(a.out, d.isoformat(), 'plumes.json'))]
        if todo:
            try:
                cams = fetch_cams_range(todo[0], todo[-1]); winds = fetch_wind_range(todo[0], todo[-1])
            except Exception as e:
                print(f'{todo[0]}..{todo[-1]}: download FAILED {e}', file=sys.stderr)
                failed += [d.isoformat() for d in todo]; cs = ce + dt.timedelta(days=1); continue
            for day in todo:
                try:
                    build_day(day, a.out, oaq, start, end, cams[day], winds[day])
                except Exception as e:
                    print(f'{day}: FAILED {e}', file=sys.stderr); failed.append(day.isoformat())
        cs = ce + dt.timedelta(days=1)
    if failed:
        print('failed days: ' + ', '.join(failed), file=sys.stderr)
        sys.exit(1 if len(failed) == (end - start).days + 1 else 0)

if __name__ == '__main__':
    main()

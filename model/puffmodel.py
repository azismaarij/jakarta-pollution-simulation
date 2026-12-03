"""Gaussian puff model for 4 sources around Jakarta, 15 Aug 2023.

Inputs (same folder): w2.json (ERA5 wind 10 m/100 m, 9x13 grid, 14-15 Aug, hourly, local time),
blh.json (boundary-layer height, same grid), emis.json (t/yr per source per pollutant).
Output: model_out.json with puff states per hour and Jakarta concentration by source.
"""
import json, math
import numpy as np

W = json.load(open('w2.json')); B = json.load(open('blh.json')); E = json.load(open('emis.json'))
LAT0, LON0, DG, NI, NJ, NT = -5.6, 105.6, 0.2, 9, 13, 48

def grid(key, src):
    a = np.zeros((NT, NI, NJ))
    for k, p in enumerate(src):
        i, j = divmod(k, NJ)
        a[:, i, j] = p['hourly'][key][:NT]
    return a

def uv(level):
    s = grid(f'wind_speed_{level}', W); d = np.radians(grid(f'wind_direction_{level}', W))
    return -s * np.sin(d), -s * np.cos(d)          # m/s, toward east / north

U100, V100 = uv('100m'); U10, V10 = uv('10m'); BLH = grid('boundary_layer_height', B)

def interp(F, t, lat, lon):
    t = min(max(t, 0), NT - 1.0001); t0 = int(t); ft = t - t0
    fi = min(max((LAT0 - lat) / DG, 0), NI - 1.0001); fj = min(max((lon - LON0) / DG, 0), NJ - 1.0001)
    i0, j0 = int(fi), int(fj); di, dj = fi - i0, fj - j0
    def sp(G):
        return (G[i0, j0] * (1 - di) * (1 - dj) + G[i0 + 1, j0] * di * (1 - dj)
                + G[i0, j0 + 1] * (1 - di) * dj + G[i0 + 1, j0 + 1] * di * dj)
    return sp(F[t0]) * (1 - ft) + sp(F[min(t0 + 1, NT - 1)]) * ft

def daytime(t):
    hr = t % 24
    return 7 <= hr < 18

# Pasquill-Gifford (Briggs rural) sigma growth, x in metres
def sig(x, day):
    if day:   # class B
        return 0.16 * x / math.sqrt(1 + 0.0001 * x), 0.12 * x
    return 0.06 * x / math.sqrt(1 + 0.0001 * x), 0.03 * x / (1 + 0.0003 * x)   # class E

LOSS = {'so2': (0.03, 0.01), 'nox': (0.15, 0.02)}   # fraction lost per hour (day, night)
SRC = E['sources']
REL0, DT = 0, 600                                     # release from 14 Aug 00:00, 10-min steps
AGE = 24
JK = (-6.18, 106.83)
REC = [(JK[0] + a * 0.08, JK[1] + b * 0.08) for a in (-1, 0, 1) for b in (-1, 0, 1)]   # 3x3 points, ~18 km city box

def km(a, b, c, d):
    return math.hypot((a - c) * 111.0, (b - d) * 111.0 * math.cos(math.radians(a)))

def puff_conc_ground(M, sy, sz, H, zi, d_km):
    """Ground-level concentration (ug/m3) from a puff of mass M (ug) at horizontal distance d."""
    sy = max(sy, 50.0); sz = max(sz, 10.0)
    horiz = math.exp(-0.5 * (d_km * 1000.0 / sy) ** 2) / (2 * math.pi * sy * sy)
    if H > zi:                     # puff sits above the mixed layer: no ground contact
        return 0.0
    if sz > 0.8 * zi:              # well mixed through the boundary layer
        return M * horiz / zi
    vert = 2 * math.exp(-0.5 * (H / sz) ** 2) / (math.sqrt(2 * math.pi) * sz)
    return M * horiz * vert

def run():
    puffs = []   # each: dict(src, rel, lat, lon, x, sy, sz, M{pol})
    out_puffs = {h: [] for h in range(24)}
    jk = {s: {'so2': [0.0] * 24, 'nox': [0.0] * 24} for s in SRC}
    t = REL0
    nsteps = int((NT - 1) * 3600 / DT)
    for step in range(nsteps + 1):
        # release a puff from every source each 10 min
        for name, s in SRC.items():
            q = {p: s[p]['mid'] * 1e12 / (365 * 24 * 3600) * DT for p in ('so2', 'nox')}  # t/yr -> ug per step
            puffs.append(dict(src=name, rel=t, lat=s['lat'], lon=s['lon'], x=0.0, sy=0.0, sz=0.0,
                              H=s['H'], M=q))
        day = daytime(t)
        # advect, grow, decay
        for p in puffs:
            zi = max(interp(BLH, t, p['lat'], p['lon']), 100.0)   # ERA5 night BLH over the city is too shallow; floor 100 m
            use100 = p['H'] > 60
            u = interp(U100 if use100 else U10, t, p['lat'], p['lon']); v = interp(V100 if use100 else V10, t, p['lat'], p['lon'])
            p['lat'] += v * DT / 111000.0
            p['lon'] += u * DT / (111000.0 * math.cos(math.radians(p['lat'])))
            p['x'] += math.hypot(u, v) * DT + 1.0 * DT      # +1 m/s turbulent spread floor
            sy, sz = sig(p['x'], day)
            age_h = t - p['rel'] + DT / 3600
            p['sy'] = max(p['sy'], sy, 1000.0 * math.sqrt(age_h)); p['sz'] = max(p['sz'], sz)   # wind-meander floor
            for pol, (kd, kn) in LOSS.items():
                p['M'][pol] *= (1 - (kd if day else kn)) ** (DT / 3600)
            # tall-stack plume gets mixed down once the morning boundary layer grows past it (fumigation)
            p['zi'] = zi
        t += DT / 3600
        puffs = [p for p in puffs if t - p['rel'] <= AGE + 0.01]
        # record on the hour for 15 Aug
        hr = t - 24
        if abs(hr - round(hr)) < 1e-6 and 0 <= round(hr) < 24:
            h = int(round(hr))
            for p in puffs:
                c = {pol: sum(puff_conc_ground(p['M'][pol], p['sy'], p['sz'], p['H'], p['zi'],
                                           km(p['lat'], p['lon'], *r)) for r in REC) / len(REC) for pol in ('so2', 'nox')}
                for pol in c: jk[p['src']][pol][h] += c[pol]
                age = t - p['rel']
                if abs(age - round(age)) < 1e-6 and round(age) >= 1:   # keep hourly puffs for drawing
                    peak = puff_conc_ground(p['M']['so2'], p['sy'], p['sz'], p['H'], p['zi'], 0.0)
                    out_puffs[h].append([p['src'], int(round(age)), round(p['lat'], 3), round(p['lon'], 3),
                                         round(p['sy'] / 1000.0, 2), round(peak, 1),
                                         1 if p['H'] <= p['zi'] else 0])
    return out_puffs, jk

if __name__ == '__main__':
    pf, jk = run()
    for s in jk:
        print(s, 'SO2 at Jakarta', [round(x) for x in jk[s]['so2']])
    for s in jk:
        print(s, 'NOx at Jakarta', [round(x) for x in jk[s]['nox']])
    json.dump({'puffs': pf, 'jk': {s: {p: [round(x, 1) for x in v] for p, v in d.items()} for s, d in jk.items()}},
              open('model_out.json', 'w'), separators=(',', ':'))

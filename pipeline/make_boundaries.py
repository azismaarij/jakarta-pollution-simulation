#!/usr/bin/env python3
"""Build data/boundaries.json: regency (kabupaten) and city (kota) borders around Jakarta for the map.

Source: geoBoundaries IDN ADM2 (simplified), from BPS – Statistics Indonesia via OCHA / HDX, CC BY 3.0 IGO.
Run once (borders rarely change):

  curl -L -o adm2.geojson "$(curl -s https://www.geoboundaries.org/api/current/gbOpen/IDN/ADM2/ | python3 -c 'import sys,json;print(json.load(sys.stdin)["simplifiedGeometryGeoJSON"])')"
  python3 pipeline/make_boundaries.py adm2.geojson data/boundaries.json
"""
import json, math, sys

MAP = (105.35, -7.45, 108.25, -5.35)      # lon0, lat0, lon1, lat1 (same as the page)
TOL = 0.004                               # simplification tolerance in degrees (~400 m)
SKIP = {'Waduk Cirata'}                   # a reservoir, not an administrative area

def dp(points, tol):
    """Douglas–Peucker line simplification."""
    if len(points) < 3:
        return points
    (x0, y0), (x1, y1) = points[0], points[-1]
    dx, dy = x1 - x0, y1 - y0
    norm = math.hypot(dx, dy) or 1e-12
    best, idx = 0.0, 0
    for i in range(1, len(points) - 1):
        x, y = points[i]
        d = abs(dy * x - dx * y + x1 * y0 - y1 * x0) / norm
        if d > best:
            best, idx = d, i
    if best <= tol:
        return [points[0], points[-1]]
    return dp(points[:idx + 1], tol)[:-1] + dp(points[idx:], tol)

def ring(r):
    pts = [(round(x, 3), round(y, 3)) for x, y in r]
    # A closed ring starts and ends at the same point, which Douglas–Peucker can't use as a baseline:
    # split it at the point farthest from the start and simplify the two halves.
    far = max(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - pts[0][0], pts[i][1] - pts[0][1]))
    s = dp(pts[:far + 1], TOL)[:-1] + dp(pts[far:], TOL) if 0 < far < len(pts) - 1 else dp(pts, TOL)
    out = []
    for p in s:
        if not out or p != out[-1]:
            out.append([p[0], p[1]])
    if out and out[0] != out[-1]:
        out.append(out[0])
    return out if len(out) >= 4 else None

def touches(cs):
    xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
    return max(xs) >= MAP[0] and min(xs) <= MAP[2] and max(ys) >= MAP[1] and min(ys) <= MAP[3]

def main(src, dst):
    feats = []
    for f in json.load(open(src))['features']:
        name = f['properties']['shapeName']
        g = f['geometry']
        polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        if name in SKIP or not touches([c for p in polys for r in p for c in r]):
            continue
        new = []
        for p in polys:
            if not touches([c for r in p for c in r]):
                continue
            rings = [x for x in (ring(r) for r in p) if x]
            if rings:
                new.append(rings)
        if not new:
            continue
        kind = 'kota' if name.startswith('Kota ') else 'kabupaten'
        feats.append({'type': 'Feature', 'properties': {'name': name, 'kind': kind},
                      'geometry': {'type': 'MultiPolygon', 'coordinates': new}})
    out = {'type': 'FeatureCollection',
           'source': 'geoBoundaries IDN ADM2 (2020), from BPS – Statistics Indonesia via OCHA / HDX',
           'license': 'CC BY 3.0 IGO', 'features': feats}
    with open(dst, 'w') as fh:
        json.dump(out, fh, separators=(',', ':'))
    print(f'{len(feats)} areas written to {dst}')

if __name__ == '__main__':
    main(*sys.argv[1:3])

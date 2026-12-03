// The map's regency/city borders: small, inside the map area, and labelled.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';

const url = new URL('../data/boundaries.json', import.meta.url);
const geo = JSON.parse(readFileSync(url, 'utf8'));
const MAP = { lon0: 105.35, lat0: -7.45, lon1: 108.25, lat1: -5.35 };

function* coords(g) {
  const polys = g.type === 'MultiPolygon' ? g.coordinates : [g.coordinates];
  for (const p of polys) for (const ring of p) for (const c of ring) yield c;
}

test('border file is small enough to load on a phone', () => {
  assert.ok(statSync(url).size < 300 * 1024, `${statSync(url).size} bytes`);
});

test('every border has a name, a kind and touches the map area', () => {
  assert.equal(geo.type, 'FeatureCollection');
  assert.ok(geo.features.length >= 30);
  for (const f of geo.features) {
    assert.ok(f.properties.name, 'name');
    assert.ok(['kota', 'kabupaten', 'other'].includes(f.properties.kind), f.properties.name);
    const cs = [...coords(f.geometry)];
    const lons = cs.map(c => c[0]), lats = cs.map(c => c[1]);
    assert.ok(Math.max(...lons) >= MAP.lon0 && Math.min(...lons) <= MAP.lon1 && Math.max(...lats) >= MAP.lat0 && Math.min(...lats) <= MAP.lat1, f.properties.name);
  }
});

test('Jakarta and its neighbours are present', () => {
  const names = geo.features.map(f => f.properties.name);
  for (const n of ['Kota Jakarta Pusat', 'Kota Bekasi', 'Bekasi', 'Kota Depok', 'Kota Tangerang', 'Karawang', 'Kota Cilegon'])
    assert.ok(names.includes(n), n);
});

test('coordinates are rounded to 3 decimals', () => {
  const c = [...coords(geo.features[0].geometry)][0];
  assert.equal(c[0], Math.round(c[0] * 1000) / 1000);
});

test('the file credits its source', () => {
  assert.match(geo.source, /BPS/);
  assert.match(geo.license, /CC BY 3\.0 IGO/);
});

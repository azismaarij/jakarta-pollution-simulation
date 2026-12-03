import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ispu, dailyMean, sourceStats, nearestPlace, nearStations } from './story.js';

const load = f => JSON.parse(readFileSync(new URL(`../data/days/2023-08-15/${f}`, import.meta.url)));
const plumes = load('plumes.json');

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

// Keeps METHODS.md honest: every number it declares must match the code that uses it.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { RULES, WHO } from './story.js';

const read = p => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8');
const methods = read('METHODS.md');
const pipeline = read('pipeline/pipeline.py');
const siteIndex = read('pipeline/site_index.py');
const emissions = JSON.parse(read('pipeline/emissions.json'));

// A row of the "Numbers used by the model" table: | `name` | value | ... |
const row = name => {
  const m = methods.match(new RegExp('^\\|\\s*`' + name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '`\\s*\\|\\s*([^|]+)\\|', 'm'));
  assert.ok(m, `METHODS.md has no table row for \`${name}\``);
  return m[1].trim();
};
const num = s => parseFloat(String(s).replace(/,/g, ''));
const py = re => { const m = pipeline.match(re); assert.ok(m, `pipeline.py: ${re}`); return m; };

test('text rules in METHODS.md match js/story.js', () => {
  for (const [k, v] of Object.entries(RULES)) assert.equal(num(row(`RULES.${k}`)), v, `RULES.${k}`);
});

test('WHO guideline values in METHODS.md match js/story.js', () => {
  for (const [k, v] of Object.entries(WHO)) assert.equal(num(row(`WHO.${k}`)), v, `WHO.${k}`);
});

test('plume-model constants in METHODS.md match pipeline.py', () => {
  assert.equal(num(row('ZI_FLOOR')), num(py(/^ZI_FLOOR = ([\d.]+)/m)[1]));
  const loss = py(/LOSS = \{'so2': \(([\d.]+), ([\d.]+)\), 'nox': \(([\d.]+), ([\d.]+)\)\}/);
  assert.equal(num(row('LOSS.so2.day')), num(loss[1]) * 100);
  assert.equal(num(row('LOSS.so2.night')), num(loss[2]) * 100);
  assert.equal(num(row('LOSS.nox.day')), num(loss[3]) * 100);
  assert.equal(num(row('LOSS.nox.night')), num(loss[4]) * 100);
  assert.equal(num(row('DT')), num(py(/def plume_model\(W, period, DT=(\d+), AGE=(\d+)\)/)[1]) / 60);
  assert.equal(num(row('AGE')), num(py(/def plume_model\(W, period, DT=(\d+), AGE=(\d+)\)/)[2]));
  assert.equal(num(row('REC')), num(py(/REC = \[\(JK\[0\] \+ a \* ([\d.]+)/)[1]));
  assert.equal(num(row('lag-days')), num(py(/'--lag-days', type=int, default=(\d+)/)[1]));
  assert.equal(num(row('keep-days')), num(siteIndex.match(/'--keep-days', type=int, default=(\d+)/)[1]));
});

test('estate starting width in METHODS.md matches emissions.json', () => {
  const sy0 = emissions.periods.at(-1).sources.Cikarang.sy0;
  assert.equal(num(row('sy0.estate')), sy0 / 1000);
});

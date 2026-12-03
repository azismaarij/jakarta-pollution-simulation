# Page Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild `index.html` as "short answer → map → hour controls → why-right-now panel → charts → collapsible notes", with health context, separate colour systems, and phone-readable text.

**Architecture:** All text-generating logic (categories, short answer, why-now panel) moves into a pure ES module `js/story.js` with no DOM access, unit-tested with Node's built-in test runner against the real 2023-08-15 data. `index.html` keeps the D3 rendering and imports `js/story.js` as a module. The daily pipeline and data formats do not change.

**Tech Stack:** Plain HTML/CSS/JS, D3 7.8.5 and topojson-client 3.1.0 from jsdelivr, Node 22 `node --test` (no npm packages).

**Spec:** `docs/superpowers/specs/2026-12-03-page-redesign-design.md`

## Global Constraints

- Static GitHub Pages site, no build step; only CDN scripts already in use.
- Must work for every day file: 6 or 7 sources (Jawa 9 & 10 from 2025-03-01), 0–N stations, `null` CAMS hours.
- Light and dark mode via `prefers-color-scheme`.
- ISPU PM2.5 (µg/m³): Good ≤ 15.5 · Moderate 15.6–55.4 · Unhealthy 55.5–150.4 · Very unhealthy 150.5–250.4 · Hazardous > 250.4; labels "Good (Baik)", "Moderate (Sedang)", "Unhealthy (Tidak Sehat)", "Very unhealthy (Sangat Tidak Sehat)", "Hazardous (Berbahaya)"; hourly values marked "indicative".
- WHO 2021 24-hour guidelines: PM2.5 15, NO₂ 25, SO₂ 40 µg/m³, CO 4,000 µg/m³.
- Arrived threshold: source's modelled value over Jakarta ≥ 5 µg/m³ in any hour; never arrived: max < 2; "now" threshold: ≥ 2.
- Short answer uses the **central** estimate; map, panel and chart 2 follow the scenario switch.
- Attribution wording is scoped to SO₂ (NOₓ when NO₂ is selected); never percentages; never "pollution" for an SO₂ claim.
- Stations shown only if within 15 km of (-6.18, 106.83) with ≥ 6 non-null hours.
- Square shading is a fixed absolute scale: NO₂ 120, SO₂ 85, CO 4,200, PM2.5 145 µg/m³; neutral ramp, same for every pollutant.
- Rendered SVG text ≥ 11 px; buttons, selects and checkbox rows ≥ 44 px tall.
- Running text names sources in ink colour with a coloured dot (no coloured text).

## Review Focus

1. A day with **no stations** (159 of 365 days): no "measured" text, no empty labels, no errors.
2. A day where **no outside source arrives**: short answer leads with "Most of today's SO₂ was likely local."
3. **`null` CAMS hours**: pill "no data", blank square, chart gap, mean computed from available hours with a note if fewer than 18.
4. A **7-source day** (e.g. 2026-11-27, includes "Jawa 9 & 10"): name with spaces and "&" renders and matches in text.
5. **Model above CAMS** on calm nights (2023-08-15, 00:00–04:00): the "probably overestimates" clause appears instead of a local claim.

---

### Task 1: Story module — categories, means, source stats, places

**Files:**
- Create: `js/story.js`
- Test: `js/story.test.mjs`

**Interfaces:**
- Produces (all exported from `js/story.js`):
  - `JK = [-6.18, 106.83]`, `CELL_JAKARTA = 10`
  - `WHO = {pm:15, no2:25, so2:40, co:4000}`
  - `ispu(pm25: number|null) -> {key:'good'|'moderate'|'unhealthy'|'very'|'hazardous'|'nodata', label:string}`
  - `dailyMean(series: (number|null)[]) -> {mean: number|null, n: number}`
  - `sourceStats(jk, pol:'so2'|'nox', scale?: (name)=>number) -> Array<{name, max, total, from:number, to:number}>` sorted by `total` desc; `from`/`to` = first/last hour where value ≥ 50 % of that source's max.
  - `kmBetween([lat,lon],[lat,lon]) -> number`
  - `nearestPlace(lat, lon) -> string` (place list below; > 15 km from all places: "over the Java Sea" if lat > -6.05, else "inland")
  - `nearStations(stations, maxKm=15, minHours=6) -> station[]` sorted by distance

Place list (name, lat, lon): Jakarta Bay −6.05 106.85 · Tangerang −6.18 106.63 · Serang −6.12 106.15 · Cilegon −6.0 106.05 · Bekasi −6.24 107.0 · Cikarang −6.3 107.15 · Karawang −6.32 107.33 · Depok −6.4 106.82 · Bogor −6.6 106.8 · Puncak −6.7 106.95 · Purwakarta −6.55 107.44.

- [ ] **Step 1: Write the failing tests** in `js/story.test.mjs` (load fixtures with `JSON.parse(readFileSync('data/days/2023-08-15/plumes.json'))` etc.):

```js
test('ispu bands', () => {
  assert.equal(ispu(15.5).key, 'good'); assert.equal(ispu(15.6).key, 'moderate');
  assert.equal(ispu(55.5).key, 'unhealthy'); assert.equal(ispu(150.5).key, 'very');
  assert.equal(ispu(251).key, 'hazardous'); assert.equal(ispu(null).key, 'nodata');
  assert.equal(ispu(89).label, 'Unhealthy (Tidak Sehat)');
});
test('dailyMean skips nulls', () => {
  assert.deepEqual(dailyMean([10, null, 20]), {mean: 15, n: 2});
  assert.deepEqual(dailyMean([null, null]), {mean: null, n: 0});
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
  const st = [{lat:-6.18, lon:106.83, pm25:Array(24).fill(30)},
              {lat:-6.41, lon:106.86, pm25:Array(24).fill(90)},
              {lat:-6.19, lon:106.84, pm25:[1,2,3,4,5].concat(Array(19).fill(null))}];
  assert.equal(nearStations(st).length, 1);
});
```

- [ ] **Step 2: Run and see it fail**
Run: `node --test js/`
Expected: FAIL, cannot find module `./story.js`.

- [ ] **Step 3: Implement the exports above in `js/story.js`** (plain ES module, no imports, no DOM).

- [ ] **Step 4: Run and see it pass**
Run: `node --test js/`
Expected: all tests pass.

- [ ] **Step 5: Commit**
```bash
git add js/story.js js/story.test.mjs
git commit -m "Add story module: ISPU, means, source stats, places"
```

### Task 2: Story module — short answer and why-right-now text

**Files:**
- Modify: `js/story.js`
- Test: `js/story.test.mjs`

**Interfaces:**
- Consumes: everything from Task 1.
- Produces:
  - `shortAnswer(day) -> string[]` — `day = {cams, plumes, back, stations}` as loaded from one day folder; 2–5 sentences, always ending with `'Model estimate — see Limits.'`; uses central estimate (no scale).
  - `whyNow(day, h:number, pol:'no2'|'so2'|'co'|'pm', scale:(name)=>number) -> {value:number|null, unit:'µg/m³', category: ReturnType<ispu>|null, path:string, plumes:string, local:string|null, measured:string|null}` — `category` only when `pol==='pm'`.

Sentence rules (copy fixed by the spec; wording within these is the implementer's):
1. How bad: `PM2.5 averaged {mean} µg/m³, about {mean/15 rounded to 0.5}× WHO's daily guideline; worst at {HH}:00 ({max}).` If `n < 18`: append ` (from {n} of 24 hours)`. If `nearStations` non-empty: append ` Measured at {station name}: {its mean} µg/m³.`
2. Arrived (SO₂, central): `Main outside source of SO₂: {A}, mostly {from}:00–{to}:00` (+ `; smaller share from {B}` for the rest that arrived).
3. Never arrived: `Smoke from {list} never reached the city.` (omit if empty).
4. Wind: if mean speed 13–17 h > mean speed 0–5 h and afternoon mean direction is within 300°–60° (through north): `A sea breeze from the north brought cleaner air in the afternoon.`
5. Local: if ≥ 3 hours where outside SO₂ total > CAMS SO₂: `The model probably overestimates the overnight plume.` Else if ≥ 12 hours where outside < 50 % of CAMS SO₂: `Most of the rest of the SO₂ is likely the city's own traffic, port and industry.`
6. If nothing arrived: first attribution sentence becomes `Most of today's SO₂ was likely local: none of the big outside sources reached the city.`

`whyNow` fields: `path` from `back[h]` points 6 and 12 (`Air arriving now was over {place12} 12 hours ago and {place6} 6 hours ago.`); `plumes` lists sources ≥ 2 µg/m³ at hour h with scaled values for the matching gas (`nox` when `pol==='no2'`, else `so2`), or `No outside plume over the city this hour.`; `local` uses rule 5 for this hour only; for `pol==='pm'` or `'co'` `plumes` is prefixed by `SO₂ plumes (SO₂ partly turns into PM2.5 over hours): ` and `local` is `Most PM2.5 is regional and can't be traced to one source here.`; `measured` names up to 2 `nearStations` with `{name} {value} (model {cams})`, else `null`.

- [ ] **Step 1: Write the failing tests**

```js
test('shortAnswer 2023-08-15', () => {
  const s = shortAnswer(day15).join(' ');
  assert.match(s, /Cikarang/);
  assert.match(s, /Suralaya.*never reached/);
  assert.match(s, /overestimates/);                    // model > CAMS overnight
  assert.match(s, /Model estimate — see Limits\.$/);
  assert.doesNotMatch(s, /%/);
});
test('shortAnswer with nothing arriving', () => {
  const quiet = structuredClone(day15);
  for (const k in quiet.plumes.jk) quiet.plumes.jk[k].so2 = Array(24).fill(0);
  assert.match(shortAnswer(quiet)[1], /^Most of today's SO₂ was likely local/);
});
test('shortAnswer with null hours and no stations', () => {
  const gap = structuredClone(day15);
  gap.cams.pm[10] = gap.cams.pm[10].map((v, i) => i < 8 ? null : v);
  gap.stations = {stations: []};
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
  d.plumes.jk['Jawa 9 & 10'] = {so2: Array(24).fill(3), nox: Array(24).fill(3)};
  assert.match(whyNow(d, 7, 'so2', () => 1).plumes, /Jawa 9 & 10/);
});
```

- [ ] **Step 2: Run and see it fail** — `node --test js/` → FAIL, `shortAnswer is not a function`.
- [ ] **Step 3: Implement `shortAnswer` and `whyNow` in `js/story.js`.**
- [ ] **Step 4: Run and see it pass** — `node --test js/` → all pass.
- [ ] **Step 5: Commit** — `git commit -am "Add short answer and why-now text"`

### Task 3: Page structure — answer card, map hero, controls, why-now panel, details

**Files:**
- Modify: `index.html` (body markup, script becomes `<script type="module">` importing `./js/story.js`)

**Interfaces:**
- Consumes: `shortAnswer`, `whyNow`, `ispu`, `nearStations`, `JK`, `CELL_JAKARTA` from Tasks 1–2.
- Produces DOM ids used by Tasks 4–6: `#answer`, `#map`, `#controls` (contains `#play`, `#hr`, `#hrout`, `#pol`), `#why`, `#legend`, `#chart1`, `#split`, `#scen`.

Order inside `<main>`: `h1#title` → day row → `p#updated` → `div#answer.card` → `#map` → `#controls` → `#why.card` → `#legend` → `h2` + `#chart1` → `h2` + `#scen` + `#split` + note → `<details>` ×4 (How the model works · Emission estimates (with `#emtab`, `#embasis`) · Limits · Data and updates), each with the existing text.

- [ ] **Step 1:** Move markup into the order above; `#answer` filled with `shortAnswer(day)` sentences (source names get a coloured dot before them, text in ink); `#why` filled from `whyNow(...)` on every `draw()`; remove `#plread`, `#read`, `#sread`, `#lg`.
- [ ] **Step 2: Verify in the browser** — `python3 -m http.server 8766` after assembling a test site as in the README (examples + a copy of 2026-11-27); check 2023-08-15 and 2026-11-27: answer card shows, map sits directly under it, slider under the map, why panel updates while dragging, `<details>` open/close, no console errors.
- [ ] **Step 3: Commit** — `git commit -am "Restructure page: answer, map first, why-now panel"`

### Task 4: Charts — µg/m³ with health bands; source chart moves the scenario switch

**Files:**
- Modify: `index.html` (timeline chart code → `#chart1`; split chart)

- [ ] **Step 1:** Chart 1 plots only the selected pollutant in µg/m³ (y from 0 to max(day max, guideline) × 1.1), gaps for `null`, wind strip below as today. PM2.5: shaded ISPU bands with text labels at the right edge; others: one dashed WHO line labelled `WHO daily guideline {v}`.
- [ ] **Step 2:** Chart 2: line legend `CAMS model total (coarse 44 km grid)`; note under the chart `On calm nights the plume model can exceed the CAMS total: it keeps narrow plumes that CAMS spreads over a 44 km square.`; `#scen` buttons labelled `Emission estimate: Low · Central · High` placed above chart 2.
- [ ] **Step 3: Verify** — 2023-08-15 PM2.5 shows bands with the line crossing into "Unhealthy" around 07:00; SO₂ shows the WHO 40 line; an hour with `null` (edit a local copy) leaves a gap.
- [ ] **Step 4: Commit** — `git commit -am "Charts: real units, health bands, clearer source chart"`

### Task 5: Colour

**Files:**
- Modify: `index.html` (CSS variables, square fill, legend, text)

- [ ] **Step 1:** Squares: neutral ramp from `--neutral` to `--ink` (opacity by value / fixed max), same for every pollutant; `null` hours drawn with a light hatch pattern.
- [ ] **Step 2:** `.note` uses `--ink2`; muted grey only for axis ticks and timestamps; source names in text use ink + 10 px dot.
- [ ] **Step 3:** `#legend` merged into three groups: Model squares (ramp with 0 and max values + unit) · Plumes by source (dots, "dashed = aloft") · Air path & markers.
- [ ] **Step 4: Verify** — in light mode, check with the browser: note text contrast ≥ 4.5 (`#52514e` on `#fcfcfb`); selecting NO₂ no longer turns squares blue.
- [ ] **Step 5: Commit** — `git commit -am "Separate colour systems; merged legend"`

### Task 6: Phones and accessibility

**Files:**
- Modify: `index.html`

- [ ] **Step 1:** `fontScale = Math.max(1, 680 / svg.clientWidth)` recomputed on `resize`; every SVG `font-size` and label offset multiplied by it (map, chart 1, chart 2).
- [ ] **Step 2:** Below 600 px width: hide town labels and the in-map credit line; station labels show the value only.
- [ ] **Step 3:** Buttons, `select`, and checkbox labels `min-height: 44px`; checkboxes 20 px; play/pause as inline SVG icons.
- [ ] **Step 4:** Map and chart SVGs get `role="img"`; map `aria-label` = current `whyNow` plumes + path text.
- [ ] **Step 5: Verify** — browser at 375×812: no SVG text renders below 11 px (`[...document.querySelectorAll('svg text')].every(t => t.getBoundingClientRect().height >= 11)`), all controls ≥ 44 px tall, no horizontal scroll.
- [ ] **Step 6: Commit** — `git commit -am "Readable on phones; larger touch targets; accessible SVGs"`

### Task 7: Ship

**Files:**
- Modify: `.github/workflows/daily.yml` (add `push: branches: [main], paths: ['index.html','js/**']` trigger so page changes deploy)
- Modify: `README.md` (mention `js/story.js` and `node --test js/`)

- [ ] **Step 1:** Add the push trigger and a `node --test js/` step before "Build days" (uses `actions/setup-node@v4`, node 22).
- [ ] **Step 2:** `git push origin main`; watch the run: `gh run watch --exit-status`.
- [ ] **Step 3: Verify live** — https://ajamil.xyz/jakarta-pollution-simulation/?date=2023-08-15 and the newest day: answer card, map, why panel, no console errors; repeat at 375 px width.
- [ ] **Step 4: Commit** (if anything changed while verifying) and push.

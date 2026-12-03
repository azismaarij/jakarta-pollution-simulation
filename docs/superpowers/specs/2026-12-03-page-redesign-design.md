# Page redesign: "why is Jakarta's air bad, and where did it come from?"

Date: 2026-12-03 · Page: `index.html` (live at ajamil.xyz/jakarta-pollution-simulation/)

## Intent

The visitors are people who already know the air is bad ("ok, today is bad") and want to go deeper:
**why** it is bad and **where the pollutants came from**. The current page has the right data but makes
them dig for the answer, has no health context, is unreadable on phones, and mixes two colour systems.

Success: a visitor landing on any day, on a phone or a laptop, can within ~10 seconds say (1) how bad the air
was, (2) which outside sources reached the city and when, (3) which did not, and (4) roughly how much is
probably the city's own pollution — and can then scrub through the hours to see it happen.

## Goals

1. A short written answer for the selected day at the top (generated from that day's data).
2. The map is the hero, directly under the answer, with the hour controls right under it.
3. A "why right now" panel under the controls that rewrites itself for the selected hour.
4. Real units (µg/m³) with health context instead of "% of daily peak".
5. Readable on phones: rendered chart/map text ≥ 11 px, controls ≥ 44 px tall.
6. One colour system per meaning: neutral ramp for the CAMS model squares, distinct hues for sources only.
7. One merged legend for the map; plain-language labels throughout.

## Non-goals

- No new data sources and no changes to the plume model physics.
- No change to the daily pipeline's file formats unless a field is genuinely missing (see "Data needed").
- Not removing existing features: emission scenarios, source chart, stations, back-path, day picker all stay.

## Anti-goals (failure even if it "works")

- Presenting model numbers as more precise than they are (no exact "38% from Cikarang" headlines).
- Alarmism: health labels must follow published categories, not invented ones.
- Hiding uncertainty: the caveats stay visible, one click away at most.

## Constraints

- Static GitHub Pages site, single `index.html`, D3 + topojson from jsdelivr, no build step.
- Must work for every day the pipeline produces (rolling 365 days + the 2023 examples), including days with
  zero stations, missing CAMS hours (`null`), and 6 or 7 sources (Jawa 9 & 10 from March 2025).
- Light and dark mode both supported (`prefers-color-scheme`).

## Approaches considered

| | Layout | Trade-off |
|---|---|---|
| A | Story first: written answer + three "chapters" (night / rush hour / afternoon) with small maps, explorer below | Very readable, but fixed chapters don't fit every day, and the explorer gets pushed far down |
| **B** | **Map first with a per-hour "why right now" panel** | Cause sits next to the map at every hour; needs good generated text |
| C | Source breakdown bar first, then map | Quick "who", but the percentages imply false precision |

**Chosen (by the owner): B, with A's one-paragraph short answer on top.**

## Page structure (top to bottom)

1. **Header** — title "Where did Jakarta's air come from on {date}?"; day row: ‹ [date select] › + "Example case"
   tag; one muted line "Updated daily · newest day …".
2. **Short answer card** (generated, 2–4 sentences) — see rules below. Ends with "Model estimate — see Limits."
3. **Map** (hero) — CAMS squares, wind arrows, source plumes, back-path of Jakarta's air, stations, labels.
4. **Hour controls** directly under the map: ▶/❚❚ (SVG icon), slider, "07:00 WIB". Pollutant selector
   (NO₂ / SO₂ / CO / PM2.5) on the same block, it controls which pollutant the squares and the chart show.
5. **Why right now panel** — per hour, see rules below.
6. **Merged legend** (one block, grouped: Model squares · Plumes by source · Air path & markers).
7. **Chart 1: selected pollutant over the day, in µg/m³**, with health bands; wind strip under it; cursor synced.
8. **Chart 2: SO₂ over Jakarta by source** (existing), line renamed "CAMS model total (coarse 44 km grid)" and a
   one-line note explaining why the model bars can exceed it on calm nights. Emission scenario switch moves here,
   labelled "Emission estimate: low / central / high".
9. **Collapsible sections** (`<details>`): How the model works · Emission estimates · Limits · Data and updates.

## Short answer rules (generated in the browser from the day's JSON)

Inputs: `cams.json` (Jakarta cell index 10), `plumes.json` (`jk` per source), `back.json`, `stations.json`.

- **How bad**: PM2.5 daily mean in the Jakarta cell → category and comparison with WHO's 24-hour guideline
  (15 µg/m³), e.g. "PM2.5 averaged 58 µg/m³, about 4× WHO's daily guideline; worst at 07:00 (89)."
  If a station within 15 km of Jakarta reported ≥ 12 hours, add "measured at Central Jakarta: …" next to it.
- **Outside sources that arrived**: sources whose modelled SO₂ over Jakarta reached ≥ 5 µg/m³ in any hour,
  ordered by daily total, each with the hour window where it was ≥ 50 % of its own peak ("Cikarang, mostly
  00:00–07:00"). Wording is qualitative ("main outside source", "smaller share"), never percentages.
- **Sources that never arrived**: daily max < 2 µg/m³ → "Smoke from Suralaya, Jawa 7, Labuan and Lontar never
  reached the city."
- **Wind story**: one clause from the Jakarta wind — e.g. afternoon wind from N/NE/NW stronger than the night
  wind → "a sea breeze from the north cleared the air in the afternoon".
- **Local share**: hours where modelled outside SO₂ < 50 % of CAMS SO₂ → "most of the rest is likely the city's
  own traffic, port and industry". If the model exceeds CAMS for ≥ 3 hours, say "the model probably overestimates
  the overnight plume" instead.
- No outside source arrived at all → lead with "Most of today's pollution was likely local."

## Why right now panel rules (per hour)

- **Level now**: selected pollutant's CAMS value in µg/m³ with a coloured category pill (see Health context).
- **Where this air came from**: from `back.json[h]`, name the nearest place to the path point 6 h and 12 h back
  (place list: Java Sea / Jakarta Bay when over sea, Tangerang, Serang, Bekasi, Cikarang, Karawang, Depok, Bogor,
  Puncak) → "Air arriving now was over Cikarang 12 hours ago and passed south of Depok overnight."
- **Plumes over the city**: sources ≥ 2 µg/m³ now, with values (as today's `plread`).
- **Local remainder**: same rule as above, for this hour.
- **Measured**: up to 2 nearest stations with values (and the model value in brackets), plain words.

## Health context

- **PM2.5**: Indonesian ISPU categories (24-hour basis, µg/m³): Good ≤ 15.5 · Moderate 15.6–55.4 · Unhealthy
  55.5–150.4 · Very unhealthy 150.5–250.4 · Hazardous > 250.4. Shown as shaded bands on chart 1 and as the
  pill colour. Hourly values are labelled "indicative" (the categories are defined for 24-hour averages).
  These match BMKG's published PM2.5 categories (bmkg.go.id, "Konsentrasi Partikulat (PM2.5)"), which follow
  KLHK regulation P.14/2020. Labels in English with the Indonesian name in brackets (e.g. "Unhealthy (Tidak Sehat)").
- **NO₂, SO₂, CO**: a single dashed line for WHO 2021 24-hour guidelines (NO₂ 25, SO₂ 40 µg/m³, CO 4 mg/m³);
  no category pills for these.

## Colour

- **CAMS squares**: one neutral sequential ramp (light: near-white → dark grey; dark: near-black → light grey),
  same for every pollutant. Pollutant hue no longer used on the map.
- **Sources**: keep current per-source hues; in running text use a coloured dot + the name in normal ink colour
  (fixes Labuan 2.1:1 and Karawang 3.85:1 contrast).
- **Chart 1** line in ink colour; health bands use the status palette (good/moderate/unhealthy…), always with
  text labels, never colour alone.
- Muted note text: use the secondary ink (≥ 4.5:1 in both modes).

## Mobile and accessibility

- Text inside SVGs scales so its rendered size is ≥ 11 px (scale factor = 680 / rendered width) — or charts get a
  narrower base width on small screens; builder's choice.
- Map keeps the full region (Banten to Bandung) so the "never arrived" sources stay visible; on narrow screens it
  hides town labels and the in-map credit line, and shortens station labels.
- All buttons, selects and checkbox rows ≥ 44 px tall; checkboxes enlarged.
- SVGs get `role="img"` and an `aria-label` summarising the current hour (e.g. the why-now text).

## Data needed

Everything above can be computed from the existing per-day files. No pipeline change is required.

## Decisions from the builder review (my calls, owner to check)

1. **Scenario**: the short answer always uses the **central** emission estimate (a stable headline) and says so.
   The map plumes, the why-now panel and chart 2 follow the low / central / high switch.
2. **What the source attribution covers**: the plume model only tracks **SO₂ and NOₓ** from the six/seven
   sources. "Arrived / never arrived / local remainder" sentences are scoped to those: SO₂ when SO₂ or PM2.5 is
   selected (stated as "for SO₂"), NOₓ when NO₂ is selected. CO and PM2.5 have no source split; when PM2.5 is
   selected the panel says the plumes show SO₂, which also turns into PM2.5 particles over hours, and that most
   PM2.5 is regional and can't be traced to one source here. Never say "pollution" when the claim is about SO₂.
3. **Stations vs CAMS**: CAMS leads the "how bad" line (it covers every day and hour). A measured value is shown
   next to it when a station within 15 km of central Jakarta has ≥ 6 hours that day; otherwise nothing is shown.
4. **Square shading** uses a fixed absolute scale per pollutant (as today: NO₂ 120, SO₂ 85, CO 4,200,
   PM2.5 145 µg/m³), so bad days look bad and days are comparable; the legend shows real values.
5. **ISPU breakpoints**: verified against BMKG (see Health context); ship them.
6. **Missing CAMS hours (`null`)**: no interpolation. That hour's square stays blank (hatched), the pill reads
   "no data", the chart line has a gap, and daily means use only available hours (and say so if fewer than 18).

## Left to the builder

- Exact sizes, spacing, and breakpoints; whether chart text scales or charts use a narrow base width.
- Exact wording of generated sentences within the rules above.
- Place list coordinates and the "nearest place" rule (e.g. within 15 km, otherwise "over the sea" / "inland").
- Whether the pollutant selector sits above or beside the slider.

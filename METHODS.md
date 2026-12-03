# Methods and limitations

**Model version:** 2026-12-03 · **Page:** [ajamil.xyz/jakarta-pollution-simulation](https://ajamil.xyz/jakarta-pollution-simulation/) · **Code and data:** [github.com/azismaarij/jakarta-pollution-simulation](https://github.com/azismaarij/jakarta-pollution-simulation)

## In short

- This is a **simplified model built to explain** where Jakarta's air comes from on a given day. It is **not official
  air-quality monitoring, not a forecast, and not health or policy advice.**
- The pollution levels on the map come from a **global computer model (CAMS)**, not from measurements.
- The smoke plumes come from **our own simple model** using estimated yearly emissions. Treat them as **direction,
  timing and rough size**; the amounts can be off by **2–3 times**.
- Only **SO₂ and NOₓ** are traced to sources, and only from **seven big sources** (six before March 2025). Jakarta's
  own traffic, port and households are not modelled as plumes.
- For official readings use **BMKG** ([bmkg.go.id](https://www.bmkg.go.id/kualitas-udara/)) and the
  **ISPU** network of the Ministry of Environment.

## 1. What each part of the page shows

| Part | What it is | Measured or modelled? |
|---|---|---|
| Grey squares | Pollution level in each ~44 km square, hour by hour | Modelled (CAMS) |
| Wind arrows | Wind 10 m above the ground | Reanalysis (ERA5), i.e. a model fitted to observations |
| Coloured puffs | Where each source's smoke is, released every 10 minutes over the last 24 hours | Our plume model |
| Dashed path | Where the air arriving in Jakarta was over the previous 24 hours | Traced from ERA5 wind |
| Station circles | PM2.5 from ground monitors that reported to OpenAQ that day (hover or tap for the name and value) | Measured |
| Thin grey lines and italic names | Province, regency (kabupaten) and city (kota) borders, for orientation | Official boundaries (BPS, 2020) |
| Short answer and "why right now" | Sentences generated from the above by fixed rules (section 6) | Derived |

## 2. Data sources

| Data | Source | Detail | Update / delay | Known weaknesses |
|---|---|---|---|---|
| NO₂, SO₂, CO, PM2.5 | CAMS global atmospheric composition, via Open-Meteo | ~0.4° (~44 km) grid, hourly | Daily | A model, not measurements. One square covers all of central Jakarta. Its own emission inputs may be out of date. |
| Wind (10 m, 100 m), mixed-layer depth | ERA5 reanalysis (ECMWF / Copernicus C3S), via Open-Meteo | Sampled every 0.2° (~22 km), hourly | About 5 days late | Night-time mixed layer over the city is often unrealistically shallow (see section 4). Sea breezes are smoothed. |
| Ground PM2.5 | OpenAQ (US Embassy / AirNow, AirGradient and others) | Individual stations | Daily | Patchy: no station on many days. Low-cost sensors can read high in humid air. No SO₂ or NO₂ stations are available. |
| SO₂ from the Suralaya area | NASA global catalogue of large SO₂ sources (satellite) | Yearly total per cluster | Yearly | Sees Suralaya, Jawa 7, Jawa 9 & 10 and Cilegon's industry as one cluster. Cannot see sources under ~8,000 t/yr. |
| Other emissions | EDGAR v8.1 (European Commission JRC), year 2022 | 0.1° grid, by sector | Yearly, with a lag | National totals spread over the map by proxies; can put emissions in the wrong place (see section 3). |
| Plant locations and sizes | Global Energy Monitor, company and government announcements | Per plant | As published | Labuan's exact position is approximate. |

## 3. Emission assumptions

| Source | Type | SO₂ t/yr (low – central – high) | Basis |
|---|---|---|---|
| Suralaya | Coal power, tall stacks | before Mar 2025: 130k – 159k – 281k · from Mar 2025: 100k – 120k – 230k | NASA cluster total minus the other plants in the cluster |
| Jawa 9 & 10 (from Mar 2025) | Coal power, tall stacks | 3k – 6k – 15k | Plant size, with flue-gas cleaning assumed |
| Jawa 7 | Coal power, tall stacks | 5k – 20k – 40k | EDGAR cell, plant size |
| Labuan | Coal power, tall stacks | 8k – 13k – 21k | EDGAR cell, plant size; position approximate |
| Lontar | Coal power, tall stacks | 17k – 30k – 46k | EDGAR cell, plant size |
| Cikarang | Industrial estate, low stacks | 30k – 55k – 87k | EDGAR industry cells over the estate |
| Karawang | Industrial estate, low stacks | 8k – 14k – 19k | EDGAR industry cells over the estate |

Full values, including NOₓ, are in [`pipeline/emissions.json`](pipeline/emissions.json).

- Each source emits at **one steady rate all year**: no day/night, weekday, seasonal or outage variation.
- The **short answer always uses the central estimate.** The map, the "why right now" panel and the source chart follow
  the low / central / high switch.
- How NASA's Suralaya cluster is split between plants is **our judgment**, based on plant size and pollution controls.
- **Cikarang and Karawang** are hundreds of factory boilers. Each is drawn as one point whose smoke starts about 4 km wide.
- EDGAR places about **450,000 t/yr of power-sector SO₂ near Labuan (Pandeglang)** that NASA's satellites do not see.
  We treat that as an allocation error and leave it out.
- No inventory covers 2023 or later for these sites. EDGAR 2022 stands in for later years; it is reviewed once a year.

## 4. How the plume model works, and what it simplifies

The model is a **Gaussian puff model**, the kind used for quick screening, not a full chemistry-transport model.

1. Every 10 minutes each source releases a puff holding that period's share of its yearly emissions.
2. Puffs are carried by the hourly ERA5 wind, interpolated in space and time: tall power-plant stacks use the 100 m wind,
   low factory stacks the average of the 10 m and 100 m wind.
3. Puffs widen with standard Pasquill–Gifford rates: fast in daytime (07:00–18:00, stability class B), slow at night (class E).
4. A puff only touches the ground when its height is inside the mixed layer near the surface. A tall stack's plume stays
   aloft at night and is mixed down in the morning.
5. SO₂ and NOₓ are lost at fixed rates per hour (turning into particles or other gases).
6. "Over Jakarta" means the average over a 3 × 3 grid of points spaced 0.08° apart (a box of roughly 18 km).
7. Back-paths trace the air arriving in Jakarta backwards for 24 hours with the 100 m wind.

**Not included:** terrain (the Bogor–Puncak mountains), rain washing pollution out, deposition to the ground, sea-breeze
fronts smaller than the wind grid, chemistry that creates PM2.5, ozone or NO₂ concentrations, plume rise that changes with
the weather, and smoke older than 24 hours.

**Known behaviour:** on calm nights the model can put more SO₂ over Jakarta than CAMS does, because it keeps narrow plumes
that CAMS spreads over a 44 km square, and because the night-time mixed layer is uncertain. The page says so when it happens.

## 5. What is not traced to sources

- **Jakarta's own emissions:** traffic, the port of Tanjung Priok, households, open waste burning, local industry.
- **Other regional sources:** other factories and power plants, shipping, forest and peat fires, and volcanoes
  (Anak Krakatau's SO₂ is large in some years).
- **PM2.5 and CO** are not attributed to sources at all. Some SO₂ turns into PM2.5 over hours, but most PM2.5 is regional.

## 6. How the sentences are generated

The short answer and the "why right now" panel are written by fixed rules in [`js/story.js`](js/story.js):

- **How bad:** the PM2.5 daily mean in the CAMS Jakarta square, compared with the WHO daily guideline. If fewer than
  18 hours have data, the sentence says how many.
- **Health category:** for PM2.5, Indonesia's ISPU categories as published by BMKG (Good ≤ 15.5, Moderate ≤ 55.4,
  Unhealthy ≤ 150.4, Very unhealthy ≤ 250.4, Hazardous above). The official categories are defined for **24-hour
  averages**; the page applies them to single hours and labels them "indicative".
- **Arrived / never arrived / mostly HH–HH / local / overestimate:** the thresholds in section 7.
- **For NO₂**, the model tracks NOₓ (NO + NO₂), which is always larger than NO₂, so the page never claims the model
  overestimates NO₂; it only says when most NO₂ is likely local.
- **Measured values** appear only for stations close to central Jakarta that reported enough hours.
- **Air path:** names the nearest of a fixed list of places within the distance in section 7, otherwise "over the Java Sea"
  or "inland".
- Sentences never give percentage shares, and SO₂ claims always say "SO₂", not "pollution".

## 7. Numbers used by the model

These rows are checked against the code by an automated test (`js/methods.test.mjs`), so they cannot silently drift.

| Name | Value | Meaning |
|---|---|---|
| `RULES.arrived` | 5 µg/m³ | A source "reached the city" if its modelled SO₂ over Jakarta hit this in any hour |
| `RULES.never` | 2 µg/m³ | A source "never reached the city" if it stayed below this all day |
| `RULES.now` | 2 µg/m³ | A plume counts as "over the city now" at or above this |
| `RULES.windowShare` | 0.5 | "Mostly HH–HH" is the longest run of hours at or above this share of the source's own peak |
| `RULES.overHours` | 3 hours | Hours with modelled outside SO₂ above CAMS SO₂ before the page says the model probably overestimates |
| `RULES.localHours` | 12 hours | Hours with modelled outside SO₂ below half of CAMS SO₂ before the page says most of the rest is local |
| `RULES.stationKm` | 15 km | A station counts as "measured in Jakarta" within this distance of the centre |
| `RULES.stationHours` | 6 hours | …and only if it reported at least this many hours that day |
| `RULES.placeKm` | 15 km | The air path names a place only within this distance of it |
| `WHO.pm` | 15 µg/m³ | WHO 2021 daily guideline, PM2.5 |
| `WHO.no2` | 25 µg/m³ | WHO 2021 daily guideline, NO₂ |
| `WHO.so2` | 40 µg/m³ | WHO 2021 daily guideline, SO₂ |
| `WHO.co` | 4,000 µg/m³ | WHO 2021 daily guideline, CO (4 mg/m³) |
| `ZI_FLOOR` | 250 m | Minimum mixed-layer depth (ERA5's night-time value over the city is often too shallow) |
| `LOSS.so2.day` | 3 % per hour | SO₂ lost by day |
| `LOSS.so2.night` | 1 % per hour | SO₂ lost at night |
| `LOSS.nox.day` | 15 % per hour | NOₓ lost by day |
| `LOSS.nox.night` | 2 % per hour | NOₓ lost at night |
| `DT` | 10 minutes | Time step and puff release interval |
| `AGE` | 24 hours | Puffs older than this are dropped |
| `REC` | 0.08° | Spacing of the 3 × 3 points averaged for "over Jakarta" |
| `sy0.estate` | 4 km | Starting width of smoke from the industrial estates (power plants: 0.3 km) |
| `lag-days` | 6 days | The newest day on the page is this many days ago (ERA5 delay) |
| `keep-days` | 365 days | Days kept on the page, plus the 14–16 Aug 2023 example |

## 8. How good is it?

- **Not validated against measured SO₂ or NO₂**, because no such stations publish to OpenAQ for Jakarta.
- Compared with **CAMS only, on a handful of days**: plume timing and direction are consistent with CAMS and the wind;
  amounts over Jakarta can be **2–3 times higher than CAMS on calm nights**.
- Measured PM2.5 at the US Embassy station was **lower than CAMS** on the example day (34 vs 89 µg/m³ at 07:00), so CAMS
  values for the city can also be off.
- Treat every number as an **order-of-magnitude estimate** that explains direction and timing, not as a measurement.

## 9. Changes

| Date | Change |
|---|---|
| 2026-12-03 | Added faint province, regency and city borders with area names. |
| 2026-12-03 | Redesigned page: short answer, map first, "why right now" panel, health categories, this document. |
| 2026-12-03 | Industrial estates start ~4 km wide; low stacks use the mean of 10 m and 100 m wind; mixed-layer floor raised from 100 m to 250 m (calm-night pile-ups were unrealistic). |
| 2026-12-03 | Added Jawa 7, Labuan, and Jawa 9 & 10 (in the model from 1 Mar 2025; commercial operation began 5 Mar 2025). Daily updates, 365-day window. |

## 10. Report a problem

Found an error, a better emission figure, or a missing source? Open an issue at
[github.com/azismaarij/jakarta-pollution-simulation/issues](https://github.com/azismaarij/jakarta-pollution-simulation/issues).

## 11. Credits and licences

- **CAMS:** Contains modified Copernicus Atmosphere Monitoring Service information 2023–2026. Neither the European
  Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.
- **ERA5:** ECMWF Reanalysis v5 (ERA5), © European Centre for Medium-Range Weather Forecasts, Copernicus Climate Change
  Service, licensed under CC BY 4.0; modified (interpolated and used to drive the plume model).
- **Open-Meteo:** [Weather and air-quality data by Open-Meteo.com](https://open-meteo.com/), CC BY 4.0. This is a
  non-commercial site using Open-Meteo's free API.
- **OpenAQ:** ground station data accessed via [OpenAQ](https://openaq.org/); original providers include the U.S.
  Department of State (AirNow) and AirGradient. Each provider's own licence applies.
- **NASA:** Fioletov, V. et al. (2023), *Version 2 of the global catalogue of large anthropogenic and volcanic SO₂ sources
  and emissions derived from satellite measurements*, Earth System Science Data 15, 75–93; NASA MEaSUREs SO₂ data.
- **EDGAR:** Emissions Database for Global Atmospheric Research v8.1, air pollutants, European Commission Joint Research
  Centre ([dataset page](https://edgar.jrc.ec.europa.eu/dataset_ap81)), used under its conditions of use.
- **Health categories:** BMKG PM2.5 categories (Ministry of Environment and Forestry regulation P.14/2020);
  WHO Global Air Quality Guidelines (2021).
- **Area borders:** regency and city boundaries from BPS – Statistics Indonesia, via OCHA / HDX and
  [geoBoundaries](https://www.geoboundaries.org/) (IDN ADM2, 2020), CC BY 3.0 IGO; simplified for the web.
- **Coastline and provinces:** datamaps / Natural Earth.

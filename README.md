# Jakarta pollution simulation

An interactive, hour-by-hour map of where Jakarta's air came from, updated every day.
Live at **https://ajamil.xyz/jakarta-pollution-simulation/**

## What it shows

- Modelled NO₂, SO₂, CO and PM2.5 over Banten, Jakarta and West Java (CAMS global, ~44 km grid)
- Hourly wind (ERA5) and the path the air arriving in Jakarta travelled over the previous 24 hours
- Smoke plumes from the region's big sources — Suralaya, Jawa 7, Jawa 9 & 10 (from 2025), Labuan and
  Lontar coal plants in Banten, and the Cikarang and Karawang industrial estates — sized by estimated emissions
- SO₂ over Jakarta split by source, with low / central / high emission scenarios
- Ground PM2.5 stations that reported to OpenAQ that day

## How it updates

| What | Where | Kept |
|---|---|---|
| Example case: 14–16 Aug 2023 (Jakarta's pollution crisis) | `data/days/` on `main` | Always |
| Rolling days | `days/` on the `data` branch | Last 365 days |

The **Daily update** workflow (`.github/workflows/daily.yml`) runs at 06:17 WIB, with a backup run at 10:17 WIB in case GitHub skips the first. It builds the day six days
earlier (the ERA5 weather record appears about five days late), fills any gaps from the last 12 days, drops
days older than 365 days, rewrites the `data` branch as a single commit (so the repo does not grow), and
redeploys the site with GitHub Pages. Each day is about 120 KB.

To backfill or rebuild, run the workflow by hand (Actions → Daily update → Run workflow) with a start date.

Ground stations need an OpenAQ API key stored as the repository secret `OPENAQ_API_KEY`
(Settings → Secrets and variables → Actions). Without it the stations are skipped.

## Run locally

```bash
OPENAQ_API_KEY=... python3 pipeline/pipeline.py --start 2023-08-15 --end 2023-08-15 --out data/days
python3 pipeline/site_index.py --rolling days --examples data/days --index data/index.json
python3 -m http.server
```

Only the Python standard library is needed. The page's text logic (short answer, why-right-now panel, health
categories) lives in `js/story.js`; test it with `node --test js/story.test.mjs` (Node 22, no packages).

## Methods and limitations

See [METHODS.md](METHODS.md) (also shown on the site as `methods.html`). Its table of numbers is checked against the
code by `node --test js/methods.test.mjs`, so update both together.

## Data

| What | Source |
|---|---|
| Pollution fields | CAMS global atmospheric composition, via Open-Meteo |
| Wind, mixed-layer depth | ERA5 reanalysis, via Open-Meteo |
| Ground PM2.5 | OpenAQ (US Embassy/AirNow, AirGradient and others) |
| Suralaya cluster SO₂ | NASA Global SO₂ source catalogue (Fioletov et al., 2023) |
| Other emissions | EDGAR v8.1 (European Commission JRC), year 2022 |

Emission estimates live in `pipeline/emissions.json`, by date period. Review them once a year when NASA or EDGAR
publish new numbers.

## Model

`pipeline/pipeline.py` downloads one day, traces 24-hour back-trajectories from Jakarta, and runs a Gaussian puff
model (Pasquill–Gifford spreading, mixed-layer contact, SO₂/NOₓ loss). It is a simple screening model: use it for
direction, timing and rough size, not exact concentrations. See "Limits" on the page.

# Jakarta pollution simulation — 15 August 2023

An interactive, hour-by-hour map of one dry-season day during Jakarta's August 2023 pollution crisis.
Live at **https://ajamil.xyz/jakarta-pollution-simulation/**

## What it shows

- Modelled NO₂, SO₂, CO and PM2.5 over Banten, Jakarta and West Java (CAMS global, ~44 km grid)
- Hourly wind (ERA5) and the path the air arriving in Jakarta travelled over the previous 24 hours
- Smoke plumes from six large sources — Suralaya, Jawa 7, Labuan, Lontar (coal power, Banten) and the Cikarang and Karawang industrial estates — sized by estimated emissions
- SO₂ over Jakarta split by source, with low / central / high emission scenarios
- Two ground PM2.5 stations that reported that day (via OpenAQ)

## Data

| What | Source |
|---|---|
| Pollution fields | CAMS global atmospheric composition, via Open-Meteo |
| Wind, mixed-layer depth | ERA5 reanalysis, via Open-Meteo |
| Ground PM2.5 | US Embassy Jakarta (AirNow) and AirGradient, via OpenAQ |
| Suralaya cluster SO₂ | NASA Global SO₂ source catalogue (Fioletov et al., 2023) |
| Other emissions | EDGAR v8.1 (European Commission JRC), year 2022 |

## Model

`model/` holds the scripts: back-trajectories (`traj.py`), a Gaussian puff model with Pasquill–Gifford
spreading, mixed-layer contact and SO₂/NOₓ loss (`puffmodel.py`), the EDGAR reader (`edgar_pick.py`)
and the emission estimates (`emis.json`). It is a simple screening model: use it for direction, timing
and rough size, not exact concentrations. See the "Limits" section on the page.

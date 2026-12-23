# Player Intelligence — Danish Superliga 2026/27

**North Analytics · Project 002 · Exploratory scouting analysis**

A reproducible, non-commercial portfolio project exploring what public match-level player statistics can reveal about attacking contribution beyond raw totals.

## Research question

Which Superliga players show strong attacking output relative to their playing time, and how sensitive is a shortlist to role classification and minimum-minute thresholds?

This is a descriptive scouting-support exercise. It does not claim to identify the "best" players, predict future performance, or replace video review and football expertise.

## Current data snapshot

- Competition: Danish Superliga, 2026/27
- Upstream repository: [open-matchday](https://github.com/oladeeayo/open-matchday)
- Snapshot commit: `e673aa84045d421698eac0c563f709a24d7da12c`
- Upstream refresh timestamp: 23 December 2026
- Player-match data coverage: 1 August–7 December 2026
- Source file: `data/DEN_1_superliga/players_2627.csv`
- Fields used: player ID, team, date, gameweek, position, minutes, goals, assists, shots and shots on target.

The source snapshot contains 3,018 player-match rows, 315 distinct player IDs and 12 teams. The source file currently covers through 7 December (round 17); a repository refresh date must not be confused with the last match date.

## First-pass findings

Using player-club aggregation, a 450-minute minimum and broad outfield role classification:

| Player | Team | Goals | Assists | Minutes | G+A / 90 |
|---|---|---:|---:|---:|---:|
| Alexander Lind | FC Nordsjælland | 8 | 5 | 964 | 1.21 |
| Friday Etim | FC Midtjylland | 7 | 3 | 781 | 1.15 |
| Mads Søndergaard | Viborg FF | 5 | 4 | 828 | 0.98 |
| Ibrahim Adel | FC Nordsjælland | 6 | 4 | 934 | 0.96 |
| Oliver Ross | Silkeborg IF | 7 | 2 | 864 | 0.94 |

These are preliminary descriptive rates from the pinned source snapshot, not official league rankings. The 450-minute threshold is a design choice and should be stress-tested. Position labels are match-level codes; the analysis assigns each player-club record the broad role with the most recorded minutes, excluding substitute/blank labels from role assignment.

## Method

1. Validate the required schema and report missing values, duplicate player-match keys, date coverage, teams and gameweeks.
2. Aggregate player-match rows by player ID and club. This keeps a player who changed clubs as separate club-season records.
3. Assign a broad role from the position code with the most recorded minutes. Substitute and blank codes do not determine the role.
4. Calculate goals + assists, goals, assists, shots and shots on target per 90 minutes.
5. Calculate shot accuracy as shots on target / shots, only when shots are recorded.
6. Filter goalkeepers and unknown roles from outfield comparisons.
7. Test 300, 450, 600 and 900-minute thresholds to expose sample-size sensitivity.

### Core metric

`Goals + assists per 90 = (goals + assists) × 90 / minutes`

It is an output-rate measure, not a measure of chance quality. This dataset does **not** contain player-level xG, xA, progressive passes, carries, pressures, tracking or event-level actions. We must not imply otherwise.

## Run locally

Requires Python 3.10+.

```bash
cd football-intelligence
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/football_intelligence.py
pytest -q
streamlit run app.py
```

The app fetches a pinned CSV snapshot at runtime. Raw data is not committed to this repository. Generated CSV outputs are written to `outputs/` locally and should not be committed without checking the source terms.

## Deploy the interactive dashboard

The app is structured for Streamlit Community Cloud. To publish it, sign in to Streamlit Community Cloud with the GitHub account that has admin access to this repository, create an app, and use:

- Repository: `abdu08099-arch/north-analytics-portfolio`
- Branch: `main`
- Main file path: `football-intelligence/app.py`
- Requirements file: `football-intelligence/requirements.txt`
- Suggested app subdomain: `north-analytics-player-intelligence` (if available)

Community Cloud deploys the app under a `streamlit.app` URL. The exact URL is assigned when deployment is completed. After deployment, add that URL to the project case page on the North Analytics website.

## Limitations

- The source repository states that its compilation is for informational, non-commercial use, requires attribution for public projects and carries no warranty. Provider terms also apply. Read the [upstream disclaimer](https://github.com/oladeeayo/open-matchday/blob/master/DISCLAIMER.md) before reuse.
- This is a portfolio/educational demonstration, not a paid data product or a client deliverable. Any commercial, promotional or client-facing use of source-derived data requires rights review and permission where needed.
- Match statistics do not capture tactical role, opposition strength, team possession, chance quality or off-ball contribution.
- Per-90 rates can be unstable for players with limited minutes. The dashboard exposes the threshold and sensitivity table.
- Assists and position coding depend on the upstream provider's definitions and coverage.
- No causal claims, transfer predictions or future-performance forecasts are made.

## Data attribution

Data compiled by **open-matchday** from public sources. See the [open-matchday repository](https://github.com/oladeeayo/open-matchday) and its [data-rights disclaimer](https://github.com/oladeeayo/open-matchday/blob/master/DISCLAIMER.md). The dataset is not owned by North Analytics.

## Project status

**Working analysis prototype.** Reproducible ingestion, aggregation, per-90 metrics, threshold sensitivity and an interactive dashboard are implemented. The next research iteration should add stronger role taxonomy, compare within-role distributions, and investigate a separately licensed source for xG/xA or event data.

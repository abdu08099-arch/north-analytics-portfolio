"""Reproducible player-level analysis for the Danish Superliga 2026/27.

The source CSV is fetched from the upstream open-matchday repository at a pinned
commit. Raw source data is not copied into this repository.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

SOURCE_REPOSITORY = "https://github.com/oladeeayo/open-matchday"
SOURCE_COMMIT = "e673aa84045d421698eac0c563f709a24d7da12c"
DATA_URL = (
    "https://raw.githubusercontent.com/oladeeayo/open-matchday/"
    f"{SOURCE_COMMIT}/data/DEN_1_superliga/players_2627.csv"
)
SOURCE_UPDATED = "2026-12-23"
DEFAULT_MINUTES = 450

REQUIRED_COLUMNS = {
    "gw", "date", "team", "player_id", "name", "position", "minutes",
    "goals", "assists", "shots", "sot",
}
NUMERIC_COLUMNS = [
    "gw", "minutes", "goals", "assists", "shots", "sot",
    "fouls_committed", "fouls_suffered", "yellow", "red",
]


def position_group(position: object) -> str:
    """Map provider position codes to broad football roles."""
    code = str(position or "").strip().upper()
    if not code or code in {"NAN", "NONE", "UNKNOWN", "SUB"}:
        return "Unknown"
    if code in {"G", "GK"}:
        return "Goalkeeper"
    if code.startswith(("CD", "CB", "LB", "RB", "WB", "SW")):
        return "Defender"
    if code.startswith(("AM", "CM", "DM", "LM", "RM", "WM")) or code == "M":
        return "Midfielder"
    if code.startswith(("CF", "ST", "LF", "RF")) or code in {"F", "LW", "RW", "W"}:
        return "Forward"
    return "Unknown"


def validate_source(df: pd.DataFrame) -> dict:
    """Validate schema and return a compact quality report."""
    missing = sorted(REQUIRED_COLUMNS - set(df.columns))
    if missing:
        raise ValueError(f"Source file is missing required columns: {missing}")

    report = {
        "rows": int(len(df)),
        "unique_players": int(df["player_id"].nunique()),
        "teams": int(df["team"].nunique()),
        "date_min": str(df["date"].min()),
        "date_max": str(df["date"].max()),
        "gameweeks": int(df["gw"].nunique()),
        "duplicate_player_match_rows": int(
            df.duplicated(["gw", "date", "team", "player_id"]).sum()
        ),
        "missing_values": {
            col: int(df[col].isna().sum())
            for col in ["minutes", "goals", "assists", "shots", "sot", "position"]
        },
    }
    return report


def load_source_data(url: str = DATA_URL) -> pd.DataFrame:
    """Download a pinned CSV snapshot; do not silently use a moving 'latest' file."""
    df = pd.read_csv(url)
    validate_source(df)
    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df


def aggregate_players(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate match rows to player/team season totals and per-90 metrics.

    Position is assigned by the broad role with the most minutes. Rows labelled
    SUB or blank do not determine role. Missing source metrics remain missing.
    """
    validate_source(df)
    work = df.copy()
    for col in NUMERIC_COLUMNS:
        if col in work.columns:
            work[col] = pd.to_numeric(work[col], errors="coerce")

    work["role"] = work["position"].map(position_group)
    work["played_appearance"] = work["minutes"].fillna(0).gt(0).astype(int)

    grouped = work.groupby(["player_id", "name", "team"], dropna=False)
    totals = grouped.agg(
        appearances=("played_appearance", "sum"),
        starts=("starter", lambda s: pd.to_numeric(s, errors="coerce").fillna(0).sum())
        if "starter" in work.columns else ("played_appearance", "sum"),
        minutes=("minutes", "sum"),
        goals=("goals", lambda s: s.sum(min_count=1)),
        assists=("assists", lambda s: s.sum(min_count=1)),
        shots=("shots", lambda s: s.sum(min_count=1)),
        shots_on_target=("sot", lambda s: s.sum(min_count=1)),
    ).reset_index()

    role_minutes = (
        work.loc[work["role"].ne("Unknown")]
        .groupby(["player_id", "team", "role"], dropna=False)["minutes"]
        .sum(min_count=1)
        .reset_index()
    )
    if role_minutes.empty:
        totals["role"] = "Unknown"
    else:
        role_minutes = role_minutes.sort_values(
            ["player_id", "team", "minutes", "role"],
            ascending=[True, True, False, True],
        )
        primary_roles = role_minutes.drop_duplicates(["player_id", "team"])[
            ["player_id", "team", "role"]
        ]
        totals = totals.merge(primary_roles, on=["player_id", "team"], how="left")
        totals["role"] = totals["role"].fillna("Unknown")

    totals["goal_contributions"] = totals["goals"] + totals["assists"]
    totals["goal_contributions_per90"] = (
        totals["goal_contributions"] * 90 / totals["minutes"].where(totals["minutes"] > 0)
    )
    totals["goals_per90"] = (
        totals["goals"] * 90 / totals["minutes"].where(totals["minutes"] > 0)
    )
    totals["assists_per90"] = (
        totals["assists"] * 90 / totals["minutes"].where(totals["minutes"] > 0)
    )
    totals["shots_per90"] = (
        totals["shots"] * 90 / totals["minutes"].where(totals["minutes"] > 0)
    )
    totals["shots_on_target_per90"] = (
        totals["shots_on_target"] * 90 / totals["minutes"].where(totals["minutes"] > 0)
    )
    totals["shot_accuracy"] = (
        totals["shots_on_target"] / totals["shots"].where(totals["shots"] > 0)
    )
    totals["goal_conversion"] = (
        totals["goals"] / totals["shots"].where(totals["shots"] > 0)
    )
    return totals.sort_values(
        ["goal_contributions_per90", "minutes"], ascending=[False, False]
    ).reset_index(drop=True)


def eligible_players(
    players: pd.DataFrame,
    min_minutes: int = DEFAULT_MINUTES,
    roles: Iterable[str] | None = None,
) -> pd.DataFrame:
    """Return outfield players above a transparent playing-time threshold."""
    selected = players.loc[
        players["minutes"].ge(min_minutes)
        & players["role"].isin(["Forward", "Midfielder", "Defender"])
    ].copy()
    if roles is not None:
        selected = selected.loc[selected["role"].isin(list(roles))]
    return selected.sort_values(
        ["goal_contributions_per90", "minutes"], ascending=[False, False]
    ).reset_index(drop=True)


def sensitivity_summary(players: pd.DataFrame, thresholds=(300, 450, 600, 900)) -> pd.DataFrame:
    """Show how many players remain when the minutes threshold changes."""
    rows = []
    for threshold in thresholds:
        eligible = eligible_players(players, min_minutes=threshold)
        rows.append({
            "minimum_minutes": int(threshold),
            "eligible_players": int(len(eligible)),
            "forwards": int(eligible["role"].eq("Forward").sum()),
            "midfielders": int(eligible["role"].eq("Midfielder").sum()),
            "defenders": int(eligible["role"].eq("Defender").sum()),
        })
    return pd.DataFrame(rows)


def build_analysis(df: pd.DataFrame, min_minutes: int = DEFAULT_MINUTES) -> dict:
    """Create all analysis tables from a source dataframe."""
    quality = validate_source(df)
    players = aggregate_players(df)
    eligible = eligible_players(players, min_minutes=min_minutes)
    return {
        "quality": quality,
        "players": players,
        "eligible": eligible,
        "sensitivity": sensitivity_summary(players),
        "top_contributors": eligible.head(20),
    }


if __name__ == "__main__":
    data = load_source_data()
    result = build_analysis(data)
    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)
    result["players"].to_csv(output_dir / "player_metrics.csv", index=False)
    result["sensitivity"].to_csv(output_dir / "minutes_sensitivity.csv", index=False)
    print("Source quality:", result["quality"])
    print("\nTop 10 by goals + assists per 90:")
    print(result["top_contributors"].head(10).to_string(index=False))
    print("\nMinutes sensitivity:")
    print(result["sensitivity"].to_string(index=False))

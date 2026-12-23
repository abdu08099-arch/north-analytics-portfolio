import sys
from pathlib import Path

import pandas as pd

# Make the project root importable when pytest runs from the project directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.football_intelligence import (
    aggregate_players,
    eligible_players,
    position_group,
    sensitivity_summary,
)


def sample_data():
    return pd.DataFrame([
        {"gw": 1, "date": "2026-08-01", "team": "Team A", "player_id": 1,
         "name": "Forward One", "position": "CF-L", "minutes": 90, "goals": 1,
         "assists": 0, "shots": 4, "sot": 2, "starter": 1},
        {"gw": 2, "date": "2026-08-08", "team": "Team A", "player_id": 1,
         "name": "Forward One", "position": "SUB", "minutes": 30, "goals": 0,
         "assists": 1, "shots": 1, "sot": 1, "starter": 0},
        {"gw": 1, "date": "2026-08-01", "team": "Team B", "player_id": 2,
         "name": "Midfielder Two", "position": "CM-L", "minutes": 90, "goals": 0,
         "assists": 1, "shots": 2, "sot": 1, "starter": 1},
        {"gw": 1, "date": "2026-08-01", "team": "Team B", "player_id": 3,
         "name": "Keeper Three", "position": "G", "minutes": 90, "goals": 0,
         "assists": 0, "shots": 0, "sot": 0, "starter": 1},
    ])


def test_position_grouping():
    assert position_group("CF-L") == "Forward"
    assert position_group("CM-R") == "Midfielder"
    assert position_group("CD-L") == "Defender"
    assert position_group("G") == "Goalkeeper"
    assert position_group("SUB") == "Unknown"


def test_aggregation_and_per90():
    players = aggregate_players(sample_data())
    forward = players.loc[players["player_id"].eq(1)].iloc[0]
    assert forward["minutes"] == 120
    assert forward["goals"] == 1
    assert forward["assists"] == 1
    assert forward["role"] == "Forward"
    assert round(forward["goal_contributions_per90"], 2) == 1.50


def test_eligible_players_excludes_goalkeepers_and_low_minutes():
    players = aggregate_players(sample_data())
    eligible = eligible_players(players, min_minutes=90)
    assert set(eligible["player_id"]) == {1, 2}
    assert 3 not in set(eligible["player_id"])


def test_sensitivity_thresholds_are_monotonic():
    players = aggregate_players(sample_data())
    result = sensitivity_summary(players, thresholds=(30, 90, 120))
    counts = result["eligible_players"].tolist()
    assert counts == sorted(counts, reverse=True)

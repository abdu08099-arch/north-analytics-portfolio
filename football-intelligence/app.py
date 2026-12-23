"""Interactive North Analytics Superliga player-intelligence prototype."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from football_intelligence import (  # noqa: E402
    SOURCE_REPOSITORY,
    SOURCE_UPDATED,
    build_analysis,
    eligible_players,
    load_source_data,
)

st.set_page_config(page_title="Player Intelligence | North Analytics", page_icon="⚽", layout="wide")
st.title("Player Intelligence")
st.caption("North Analytics · Danish Superliga 2026/27 · Exploratory scouting analysis")

st.info(
    "This is an educational, non-commercial portfolio prototype. It uses publicly "
    "available match-level player statistics, not Opta tracking data or xG/xA. "
    "Statistics support video review; they do not determine player quality."
)

@st.cache_data(ttl=3600, show_spinner="Loading the pinned Superliga data snapshot…")
def get_data():
    raw = load_source_data()
    return build_analysis(raw)

try:
    analysis = get_data()
except Exception as exc:
    st.error(f"Could not load or validate the source dataset: {exc}")
    st.stop()

quality = analysis["quality"]
players = analysis["players"]

st.caption(
    f"Source snapshot: {SOURCE_UPDATED} · {quality['date_min'][:10]} to "
    f"{quality['date_max'][:10]} · {quality['rows']:,} player-match rows · "
    f"{quality['teams']} teams · {quality['gameweeks']} gameweeks"
)

with st.sidebar:
    st.header("Explore the data")
    min_minutes = st.slider("Minimum minutes", 90, 1200, 450, step=30)
    role_options = ["Forward", "Midfielder", "Defender"]
    selected_roles = st.multiselect("Player roles", role_options, default=role_options)
    selected_teams = st.multiselect("Teams", sorted(players["team"].dropna().unique()))

eligible = eligible_players(players, min_minutes=min_minutes, roles=selected_roles)
if selected_teams:
    eligible = eligible.loc[eligible["team"].isin(selected_teams)]

if eligible.empty:
    st.warning("No players match these filters. Lower the minutes threshold or widen the role/team selection.")
    st.stop()

top = eligible.sort_values("goal_contributions_per90", ascending=False)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Players in view", f"{len(eligible):,}")
c2.metric("Median minutes", f"{eligible['minutes'].median():,.0f}")
c3.metric("Median G+A / 90", f"{eligible['goal_contributions_per90'].median():.2f}")
c4.metric("Teams represented", f"{eligible['team'].nunique():,}")

st.subheader("Attacking contribution")
st.write(
    "Goals + assists per 90 minutes is a descriptive rate. Always interpret it "
    "alongside playing time, role, team context and the underlying counts."
)
bar = px.bar(
    top.head(15).sort_values("goal_contributions_per90"),
    x="goal_contributions_per90",
    y="name",
    color="role",
    orientation="h",
    hover_data=["team", "minutes", "goals", "assists"],
    labels={
        "goal_contributions_per90": "Goals + assists per 90",
        "name": "Player",
        "role": "Role",
    },
)
st.plotly_chart(bar, use_container_width=True)

st.subheader("Shot volume and attacking output")
scatter = px.scatter(
    eligible,
    x="shots_per90",
    y="goal_contributions_per90",
    color="role",
    size="minutes",
    hover_name="name",
    hover_data=["team", "minutes", "goals", "assists", "shots", "shots_on_target"],
    labels={
        "shots_per90": "Shots per 90",
        "goal_contributions_per90": "Goals + assists per 90",
        "role": "Role",
        "minutes": "Minutes",
    },
)
st.plotly_chart(scatter, use_container_width=True)

st.subheader("Player shortlist")
display_columns = [
    "name", "team", "role", "appearances", "minutes", "goals", "assists",
    "goal_contributions_per90", "shots_per90", "shots_on_target_per90", "shot_accuracy",
]
table = top[display_columns].rename(columns={
    "name": "Player", "team": "Team", "role": "Role", "appearances": "Apps",
    "minutes": "Minutes", "goals": "Goals", "assists": "Assists",
    "goal_contributions_per90": "G+A / 90", "shots_per90": "Shots / 90",
    "shots_on_target_per90": "On target / 90", "shot_accuracy": "Shot accuracy",
})
st.dataframe(
    table.style.format({
        "G+A / 90": "{:.2f}", "Shots / 90": "{:.2f}",
        "On target / 90": "{:.2f}", "Shot accuracy": "{:.1%}",
    }, na_rep="—"),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Sensitivity to the minutes threshold")
st.dataframe(analysis["sensitivity"], use_container_width=True, hide_index=True)

with st.expander("Data quality and methodology"):
    st.json(quality)
    st.markdown(
        """
        - Player records are aggregated by player ID and club.
        - Position is assigned using the broad role with the most recorded minutes;
          substitute/blank labels do not determine role.
        - Per-90 rates use total minutes, not appearances.
        - Shot accuracy is shots on target divided by recorded shots.
        - Empty source fields remain missing; they are not silently converted to zero.
        - Players below the selected minutes threshold are excluded from the shortlist.
        """
    )

st.caption(
    f"Data source: {SOURCE_REPOSITORY}. Snapshot pinned to commit "
    "e673aa84045d421698eac0c563f709a24d7da12c. The upstream dataset is provided "
    "for informational, non-commercial use; see its disclaimer before reuse."
)
st.caption("North Analytics · Independent educational portfolio project")

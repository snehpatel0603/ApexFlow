import os
from pathlib import Path

import altair as alt
import duckdb
import streamlit as st

DB_PATH = Path(os.environ.get("F1_DATA_DIR", "data")) / "f1.duckdb"
COLORS = ["#50e3cb", "#ff795b"]
st.set_page_config(page_title="ApexFlow · Race analysis", page_icon="🏁", layout="wide")


@st.cache_data(ttl=600)
def query(sql: str, params: tuple = ()):
    # Open and close per query so the dashboard doesn't lock the file between builds.
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(sql, list(params)).df()


def compare():
    races = query("""
        SELECT season, round, race_name, circuit_name, race_date
        FROM marts.dim_race
        SEMI JOIN marts.driver_lap_progress USING (season, round)
        ORDER BY season DESC, round DESC
    """)
    if races.empty:
        st.info("Load lap data to compare drivers.")
        return
    event, left, right = st.columns([1.5, 1, 1])
    race = event.selectbox(
        "Grand Prix",
        list(races.itertuples()),
        format_func=lambda r: f"{r.season} • {r.race_name}",
    )
    laps = query(
        """
        SELECT l.*, d.driver_code AS code,
               d.driver_given_name || ' ' || d.driver_family_name AS name
        FROM marts.driver_lap_progress l
        JOIN marts.dim_driver d USING (driver_id)
        WHERE season = ? AND round = ? AND elapsed_s IS NOT NULL
        ORDER BY lap, position
    """,
        (race.season, race.round),
    )
    names = laps.drop_duplicates("driver_id").set_index("driver_id")["name"].to_dict()
    if len(names) < 2:
        st.info("Two drivers with recorded times are needed for this comparison.")
        return
    drivers = list(names)
    first = left.selectbox(
        "Driver A",
        drivers,
        format_func=names.get,
        index=drivers.index("max_verstappen") if "max_verstappen" in names else 0,
    )
    others = [d for d in drivers if d != first]
    second = right.selectbox(
        "Driver B",
        others,
        format_func=names.get,
        index=others.index("hamilton") if "hamilton" in others else 0,
    )
    pair = laps[laps.driver_id.isin([first, second])]
    clock = pair.pivot(index="lap", columns="driver_id", values="elapsed_s").dropna()
    if clock.empty:
        st.info("No shared laps for this pair.")
        return
    end = int(clock.index.max())
    lap = st.slider("Compare through lap", 1, end, end) if end > 1 else 1
    pair = pair[pair.lap <= lap]
    a, b = [pair[pair.driver_id == driver] for driver in (first, second)]
    codes = [a.code.iloc[0], b.code.iloc[0]]
    gap = round(clock.at[lap, second] - clock.at[lap, first], 3)
    leader = codes[0 if gap > 0 else 1]
    with st.container(border=True):
        stats = st.columns(3)
        for series, col, color in zip([a, b], [stats[0], stats[2]], COLORS):
            last = series.iloc[-1]
            col.markdown(
                f"<b style='color:{color}'>{last.code} &nbsp; • &nbsp; P{last.position}</b>",
                unsafe_allow_html=True,
            )
            col.metric("Last lap", f"{last.lap_time_s:.3f} s", label_visibility="collapsed")
            col.caption(f"Best {series.lap_time_s.min():.3f} s  ·  Stops {series.stop_count.sum()}")
        stats[1].markdown(f"**Gap at lap {lap}**")
        stats[1].metric("Gap", f"{abs(gap):.3f} s", label_visibility="collapsed")
        stats[1].caption(f"{leader} ahead on elapsed time" if gap else "Level on elapsed time")

    st.subheader("Lap times")
    st.caption(f"{race.circuit_name}  ·  {race.race_date:%d %b %Y}  ·  Circles mark pit stops")
    base = alt.Chart(pair).encode(
        x=alt.X("lap:Q", title="Lap", axis=alt.Axis(tickMinStep=1), scale=alt.Scale(zero=False)),
        y=alt.Y("lap_time_s:Q", title="Seconds", scale=alt.Scale(zero=False)),
        color=alt.Color(
            "code:N",
            title=None,
            scale=alt.Scale(domain=codes, range=COLORS),
            legend=alt.Legend(orient="top"),
        ),
        tooltip=[
            alt.Tooltip("code:N", title="Driver"),
            alt.Tooltip("lap:Q", title="Lap"),
            alt.Tooltip("lap_time_s:Q", title="Seconds", format=".3f"),
            alt.Tooltip("position:Q", title="Position"),
            alt.Tooltip("stop_count:Q", title="Stops"),
        ],
    )
    lines = base.mark_line(strokeWidth=2.6, point=lap == 1)
    pits = base.transform_filter(alt.datum.stop_count > 0).mark_circle(
        size=110, opacity=1, stroke="#10161c", strokeWidth=2
    )
    st.altair_chart((lines + pits).properties(height=270), width="stretch")
    st.caption(f"Showing {lap} of {end} shared laps. The gap includes pit stops and slow laps.")
    with st.expander("Lap records and CSV export"):
        records = pair[["lap", "code", "position", "lap_time_s", "elapsed_s", "stop_count"]]
        st.dataframe(records, hide_index=True)
        st.download_button(
            "Download CSV",
            records.to_csv(index=False),
            f"{race.season}-R{race.round}-{codes[0]}-{codes[1]}.csv",
            "text/csv",
        )


def season_view():
    st.header("Points per team")
    points = query("""
        SELECT r.season::VARCHAR AS season, c.team_lineage AS team, SUM(r.points) AS points
        FROM (
            SELECT season, constructor_id, points FROM marts.fct_race_results
            UNION ALL
            SELECT season, constructor_id, points FROM marts.fct_sprint_results
        ) AS r
        JOIN marts.dim_constructor AS c ON r.constructor_id = c.constructor_id
        GROUP BY ALL
        ORDER BY season
    """)
    if points.season.nunique() == 1:
        st.bar_chart(points, x="team", y="points", sort="-points")
    else:
        st.line_chart(points, x="season", y="points", color="team")

    seasons = query("SELECT DISTINCT season FROM marts.dim_race ORDER BY season DESC")["season"]
    season = st.selectbox("Season", seasons)

    st.header("Average pit stop per team")
    pits = query(
        """
        SELECT c.constructor_name AS team, ROUND(AVG(p.duration_s), 2) AS avg_stop_s
        FROM marts.fct_pit_stops AS p
        JOIN marts.dim_constructor AS c ON p.constructor_id = c.constructor_id
        WHERE p.season = ? AND NOT p.is_long_stop
        GROUP BY ALL
        ORDER BY avg_stop_s
    """,
        (season,),
    )
    st.bar_chart(pits, x="team", y="avg_stop_s", horizontal=True)

    st.header("Lap times in one race")
    races = query(
        "SELECT round, race_name FROM marts.dim_race WHERE season = ? ORDER BY round", (season,)
    )
    race = st.selectbox(
        "Race", races.itertuples(), format_func=lambda r: f"{r.round}. {r.race_name}"
    )
    laps = query(
        """
        WITH laps AS (
            SELECT d.driver_code AS driver, l.lap, l.lap_time_s
            FROM marts.fct_lap_times AS l
            JOIN marts.dim_driver AS d ON l.driver_id = d.driver_id
            WHERE l.season = ? AND l.round = ?
        )
        -- Drop red-flag and safety-car laps, which would flatten the chart.
        SELECT * FROM laps WHERE lap_time_s < 1.2 * (SELECT MEDIAN(lap_time_s) FROM laps)
    """,
        (season, race.round),
    )
    if laps.empty:
        st.info("No lap times downloaded for this race yet.")
    else:
        st.line_chart(laps, x="lap", y="lap_time_s", color="driver")


st.html("""
<style>
.block-container {max-width:1120px; padding-top:3.5rem}
.apex {font:italic 900 2rem Arial,sans-serif;letter-spacing:-1.6px}
.apex span {color:#ff795b}
.apex small {font:600 .68rem monospace;letter-spacing:2px;
             color:#9faaba;display:inline-block;margin-left:1rem}
</style>
<div class="apex"><span>///</span> ApexFlow <small>RACE ANALYSIS</small></div>
""")
if not DB_PATH.is_file():
    st.info("No warehouse found. Run python scripts/demo.py for the bundled Bahrain race.")
    st.stop()
duel, season = st.tabs(["Head to head", "Season overview"])
with duel:
    compare()
with season:
    season_view()
st.caption("Data from Jolpica F1")

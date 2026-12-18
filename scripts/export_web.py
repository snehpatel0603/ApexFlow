"""Export the 2024 Bahrain replay and season standings from the demo warehouse."""

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def export():
    with duckdb.connect(str(ROOT / "tests/fixtures/data/f1.duckdb"), read_only=True) as db:
        drivers = {}
        for code, name, team, laps in db.execute("""
            SELECT driver_code, driver_given_name || ' ' || driver_family_name,
                   constructor_name,
                   list([position, lap_time_s, elapsed_s, stop_count] ORDER BY lap)
            FROM marts.driver_lap_progress
            JOIN marts.dim_driver USING(driver_id)
            JOIN marts.fct_race_results USING(season, round, driver_id)
            JOIN marts.dim_constructor USING(constructor_id)
            WHERE season=2024 AND round=1
            GROUP BY ALL ORDER BY min(position) FILTER (WHERE lap=1), driver_code
        """).fetchall():
            drivers[code] = {"name": name, "team": team, "laps": laps}
        standings = db.execute("""
            SELECT driver_given_name || ' ' || driver_family_name, sum(points)
            FROM (SELECT driver_id, points FROM marts.fct_race_results WHERE season=2024
                  UNION ALL
                  SELECT driver_id, points FROM marts.fct_sprint_results WHERE season=2024)
            JOIN marts.dim_driver USING(driver_id)
            GROUP BY ALL ORDER BY 2 DESC, 1
        """).fetchall()
    if len(drivers) != 20 or len(drivers["VER"]["laps"]) != 57 or standings[0][1] != 437:
        raise ValueError("Incomplete demo data. Run python scripts/demo.py --build-only first.")
    (ROOT / "web/race.json").write_text(
        json.dumps({"drivers": drivers, "standings": standings}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    export()

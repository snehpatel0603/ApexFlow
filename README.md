# ApexFlow

A local Formula 1 analytics platform for exploring race results, sprint results, pit stops and lap times.

This project starts from [LucDictus/f1-data-platform at afae808](https://github.com/LucDictus/f1-data-platform/tree/afae808ea5007a9f440b6c605d516052673be176). LucDictus wrote the original ingestion, dbt models, Dagster jobs and dashboard and provided the Jolpica sample data. The [MIT license](LICENSE) is included. See [Jolpica F1](https://github.com/jolpica/jolpica-f1) for the data source.

## Head to head

Choose two drivers and move the lap slider to see their positions, elapsed time gap, fastest laps and pit stops. The comparison ends at the last shared lap. Open **Lap records and CSV export** to check the underlying splits.

![Bahrain driver comparison](docs/images/comparison.png)

## Try the local demo

Use Python 3.12 from the project root. The demo includes 2024 season results and Bahrain lap and pit stop records. After installing dependencies you can run it offline without Docker or cloud accounts.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo.txt
python scripts/demo.py
```

On Windows activate with `.venv\Scripts\Activate.ps1` in PowerShell. Visit http://127.0.0.1:8501. To rebuild and test the demo warehouse without opening Streamlit, run `python scripts/demo.py --build-only`. This refreshes only the fixture database and Parquet files under `tests/fixtures/data`.

## Full platform architecture

```mermaid
flowchart LR
    api["Jolpica API<br/>500 requests/hour"] -->|"jolpica.py<br/>7.2 s per request"| raw["data/raw/<br/>JSON per season and round"]
    raw -->|"dbt staging<br/>flatten, cast, rename"| lake[("S3 bucket f1-lake<br/>Parquet on RustFS")]
    lake -->|"dbt marts<br/>star schema + tests"| marts[("DuckDB f1.duckdb<br/>dim_* and fct_*")]
    seed["team_lineage.csv<br/>dbt seed"] --> marts
    marts --> dash["Streamlit dashboard<br/>localhost:8501"]
    marts --> analyses["sql/analyses"]

    subgraph dagster ["Dagster, localhost:3000: weekly schedule, one partition per season, retries"]
        raw
        lake
        seed
        marts
    end
```

## Run the full platform

Follow the [setup guide](docs/setup.md) to run the Docker services, download data and build the warehouse. See [usage](docs/usage.md) for incremental refreshes, scheduling, tests and example queries.

## Static portfolio demo

[Open the Bahrain replay](https://sneh-patel.com/apexflow/). The committed snapshot works without a Python server. Run `python -m http.server 8502 --directory web` and open http://localhost:8502 to preview it.

To refresh the bundled dataset, install the demo dependencies above, run `python scripts/demo.py --build-only`, then `python scripts/export_web.py`. Copy the contents of `web/` into the portfolio's `apexflow/` directory. The replay compares numbered laps and ends at the last shared one. Driver points include sprints.

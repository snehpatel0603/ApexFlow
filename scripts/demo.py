"""Build a local warehouse from the bundled season and launch ApexFlow."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    data = ROOT / "tests" / "fixtures" / "data"
    (data / "lake").mkdir(exist_ok=True)
    env = dict(os.environ, F1_DATA_DIR=str(data), DBT_SEND_ANONYMOUS_USAGE_STATS="false")
    dbt = Path(sys.executable).with_name("dbt.exe" if os.name == "nt" else "dbt")
    if not dbt.exists():
        parser.error("Install the project in a virtual environment and use its Python interpreter.")
    subprocess.run(
        [
            str(dbt),
            "build",
            "--target",
            "ci",
            "--full-refresh",
            "--project-dir",
            "transform",
            "--profiles-dir",
            "transform",
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )
    if not args.build_only:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                "dashboard/app.py",
                "--server.address=127.0.0.1",
                f"--server.port={args.port}",
                "--browser.gatherUsageStats=false",
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )


if __name__ == "__main__":
    main()

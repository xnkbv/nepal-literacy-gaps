"""Run the whole pipeline in order: extract -> transform -> load -> map -> analysis.

Stops at the first stage that fails, so later stages never run on bad data,
then re-checks the Part 2b outputs from the saved files.
Run from the project folder:  python analysis\run_all.py
"""
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ANALYSIS = Path(__file__).resolve().parent
POWERBI = ANALYSIS.parent / "outputs" / "powerbi"
STAGES = ["01_extract.py", "02_transform.py", "03_load.py", "04_map.py", "06_analysis.py"]


def final_checks() -> None:
    """Independent checks on the saved Part 2b files."""
    std = pd.read_csv(POWERBI / "cluster_standardised.csv")
    assert std["standardised_rate"].between(0, 100).all(), "standardised rate outside 0-100"

    theil = pd.read_csv(POWERBI / "theil_decomposition.csv").pivot_table(
        index=["sex", "dimension"], columns="component", values="theil_t")
    assert np.allclose(theil["between"] + theil["within"], theil["total"], rtol=0, atol=1e-12), \
        "Theil components do not add up to the total"

    for name in ["gpi_by_group", "gpi_by_district"]:
        df = pd.read_csv(POWERBI / f"{name}.csv")
        assert np.allclose(df["gpi"], df["female_rate"] / df["male_rate"], rtol=0, atol=1e-12), \
            f"{name}: GPI does not match female rate / male rate"
    print("Final checks passed: standardised rates in 0-100, Theil parts add up, GPI matches rates.")


def main():
    start = time.time()
    for script in STAGES:
        print(f"\n===== {script} =====", flush=True)
        result = subprocess.run([sys.executable, str(ANALYSIS / script)],
                                capture_output=True, text=True, encoding="utf-8")
        if result.returncode != 0:
            print(result.stdout[-2000:])
            print(result.stderr)
            sys.exit(f"Stopped: {script} failed.")
        # 01_extract prints long reports; show only its last lines
        lines = result.stdout.strip().splitlines()
        print("\n".join(lines[-3:] if script == "01_extract.py" else lines))
    final_checks()
    print(f"\nPipeline finished in {time.time() - start:.0f} seconds.")


if __name__ == "__main__":
    main()
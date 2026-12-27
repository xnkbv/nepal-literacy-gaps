"""Run Part 2, step 1 in order: extract NSO tables, build the crosswalk, build the ladder and gap, write Power BI files and charts.

Needs the NSO PDF in data/raw/nso_education_inclusion/ and Part 1's processed tables.
The crosswalk step solves a small optimisation problem and takes about a minute.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
for script in ["01_extract_nso_tables.py", "02_crosswalk.py", "02b_inferred_group_evidence.py", "03_ladder_and_gap.py", "04_powerbi_and_charts.py",
               "05_extract_sis2018.py", "06_extract_sis2018_sampling_errors.py", "07_match_and_join_sis2018.py", "08_education_vs_living_standards.py"]:
    print(f"\n=== {script} ===")
    if subprocess.run([sys.executable, str(HERE / script)], cwd=HERE).returncode:
        sys.exit(f"Stopped: {script} failed")
print("\nPart 2 steps 1 and 2 (NSO tables, then 2018 survey) finished.")

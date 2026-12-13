"""Run the whole pipeline in order: extract -> transform -> load -> map.

Stops at the first stage that fails, so later stages never run on bad data.
Run from the project folder:  python analysis\run_all.py
"""
import subprocess
import sys
import time
from pathlib import Path

ANALYSIS = Path(__file__).resolve().parent
STAGES = ["01_extract.py", "02_transform.py", "03_load.py", "04_map.py"]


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
    print(f"\nPipeline finished in {time.time() - start:.0f} seconds.")


if __name__ == "__main__":
    main()
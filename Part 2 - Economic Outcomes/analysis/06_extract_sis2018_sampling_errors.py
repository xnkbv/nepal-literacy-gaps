"""Part 2, survey step 4 input: extract the published sampling-error table (Annex A, PDF pp.211-216, printed pp.177-182).

Published for 24 of the 88 groups and 7 variables only. "Weighted cases" are weighted counts (persons or
households after the survey's domain weights), NOT the number of people actually interviewed.
Nothing is filled in for the other 64 groups.
Output: data/processed/sis2018/sis2018_published_sampling_errors.csv
"""
import re
import pandas as pd
import pdfplumber
from common import RAW, PROCESSED

PDF = RAW / "sis2018" / "State_of_Social_Inclusion_in_Nepal_2018.pdf"
OUT = PROCESSED / "sis2018"
OFFSET = 34
VARS = ["Literacy status", "Educational attainment", "Ownership of house", "Access to improved (flush) toilet",
        "Access to health facility within 30 minutes", "Landholding status", "Access to source of non-agricultural income"]
BASE = {"Literacy status": "persons (weighted cases); age base as printed: who can both read and write",
        "Educational attainment": "persons aged 18+ (weighted cases)"}
NUM = r"-?\d[\d,]*\.?\d*"
rows, group, vi = [], None, 0
pdf = pdfplumber.open(PDF)
for pno in range(211, 217):
    for line in pdf.pages[pno - 1].extract_text().split("\n"):
        m = re.match(rf"^(Literacy|Educational|Ownership|Access|Landholding)\b.*?((?:\s{NUM}){{7}})\s*$", line)
        if m:
            nums = [float(x.replace(",", "")) for x in m.group(2).split()]
            rows.append({"group_name_annexA": group, "variable": VARS[vi % 7], "value_r": nums[0], "standard_error": nums[1],
                         "weighted_cases": nums[2], "design_effect": nums[3], "relative_error": nums[4],
                         "ci95_lower": nums[5], "ci95_upper": nums[6], "pdf_page": pno, "printed_page": pno - OFFSET,
                         "annex": "A (sampling errors)", "survey_year": 2018})
            vi += 1
            continue
        if re.match(r"^(Variables|Error|Cases|Effect|Lower|\(SE\)|ANNEX|above who|STATE OF|\d+ STATE|SAMPLING|h =|m =|y =|x =|f =|Sampling|Standard|the |However|had |groups|errors|cross|statistic|for |h$|hi|hi$)", line) or re.search(r"\d", line):
            continue
        if line.strip() and vi % 7 == 0:
            group = line.strip()
df = pd.DataFrame(rows)
df["flag_high_relative_error"] = df["relative_error"] >= 0.30
df.to_csv(OUT / "sis2018_published_sampling_errors.csv", index=False, encoding="utf-8-sig")
print(df.groupby("group_name_annexA", sort=False).size().to_string())
print(len(df), "rows;", df.group_name_annexA.nunique(), "groups")

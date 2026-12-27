"""Shared folders and settings for Part 2 (economic outcomes). Reads Part 1, never writes to it."""
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding="utf-8")

PART2 = Path(__file__).resolve().parent.parent
PART1 = PART2.parent / "Part 1 - Literacy"

RAW = PART2 / "data" / "raw"
PROCESSED = PART2 / "data" / "processed"
OUTPUTS = PART2 / "outputs"
POWERBI = OUTPUTS / "powerbi"
CHARTS = OUTPUTS / "charts"

# Part 1 inputs (read only)
P1_PROCESSED = PART1 / "data" / "processed"
P1_RAW = PART1 / "data" / "raw"

NSO_PDF = RAW / "nso_education_inclusion" / "Education_and_Inclusion_in_Nepal_2025.pdf"
NSO_SOURCE = "Source: NSO, Education and Inclusion in Nepal (Thematic Report-XVII, Census 2021, 2025)"

# NSO's 8 broad caste categories, in the order the report prints them.
# key = name used in this project, value = label printed in the report tables
NSO_CATEGORIES = {
    "Hill Castes": "Hill Castes",
    "Madhesh/Tarai Castes": "Madhesh/Tarai castes",
    "Mountain/Hill Janajatis": "Mountain/Hill Janajatis",
    "Tarai Janajatis": "Tarai Janajatis",
    "Hill Dalits": "Hill Dalits",
    "Madhesh/Tarai Dalits": "Madhesh/Tarai Dalits",
    "Religious/Linguistic groups": "Religious/linguistic groups",
    "Others, Foreigners & Not Stated": "Others, foreigners & not stated",
}

# Census Table 102 (in Part 1) uses singular names; map them to the names above
T102_TO_NSO = {
    "Hill Caste": "Hill Castes",
    "Madhesh/Tarai Caste": "Madhesh/Tarai Castes",
    "Mountain/Hill Janajati": "Mountain/Hill Janajatis",
    "Tarai Janajati": "Tarai Janajatis",
    "Hill Dalit": "Hill Dalits",
    "Madhesh/Tarai Dalit": "Madhesh/Tarai Dalits",
    "Religious/Linguistic groups": "Religious/Linguistic groups",
    "Others, Foreigners & Not Stated": "Others, Foreigners & Not Stated",
}

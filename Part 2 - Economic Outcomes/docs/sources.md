# Phase 2 source log

Status as of 2026-12-18. Raw files are saved unchanged under `phase2/data/raw/<source>/`.

| # | Source | Official location | Status |
|---|--------|-------------------|--------|
| 1 | NSO, *Education and Inclusion in Nepal* (Thematic Report-XVII, Census 2021, 2025): Table 5.2 (literacy by caste, sex, age; PDF p.92-93), Table A3.2 (attendance by caste; p.163), Table A4.2 (attainment by caste; p.191) | https://censusresults.nsonepal.gov.np/files/result-folder/Education%20and%20Inclusion%20in%20Nepal.pdf | **Downloaded** (6.1 MB) to `data/raw/nso_education_inclusion/` on 2026-12-27. Extracted by `analysis/01_extract_nso_tables.py`. |
| 2 | Gurung, Pradhan & Shakya, *State of Social Inclusion in Nepal: Caste, Ethnicity and Gender* (Nepal Social Inclusion Survey 2018; 88 groups) | https://www.lahurnip.org/uploads/resource/file/state-of-social-inclusion-in-nepal-caste-ethnicity-and-gender-caste-ethnicity-and-gender.pdf (mirror: lib.icimod.org/record/34998) | **Downloaded** (7.7 MB) to `data/raw/sis2018/`. Extracted by `analysis/05_extract_sis2018.py` to `06`/`07` (see [sis2018_notes.md](sis2018_notes.md)). |
| 3 | UNDP/NPC, *Nepal Human Development Report 2014: Beyond Geography* | https://www.undp.org/nepal/publications/nepal-human-development-report-2014 (mirror: planipolis.iiep.unesco.org) | **Not downloaded.** Hosts timed out. |
| 4 | Census 2021 district tables (occupation, assets) | https://censusresults.nsonepal.gov.np | **Not downloaded.** Same host as #1. Ecological caveat applies to any district-level join. |
| 5 | NLSS IV microdata | NSO microdata catalog (request required) | Blocked until the user obtains it. |

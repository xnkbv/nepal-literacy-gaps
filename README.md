# Who Gets to Grow? Education, Caste and Economic Inequality in Nepal

| Part | Question | Status |
| ---- | -------- | ------ |
| [Part 1 - Literacy](Part%201%20-%20Literacy/README.md) | Who is left behind in literacy, by place, caste/ethnicity and sex? (Census 2021) | Complete: Python pipeline and Power BI dashboard |
| [Part 2 - Economic Outcomes](Part%202%20-%20Economic%20Outcomes/README.md) | Are the gaps closing between adults and children, where do groups drop off the education ladder, and how does education line up with living standards? (Census 2021 report, Social Inclusion Survey 2018) | Analysis complete: Python pipeline, Power BI and Python charts |

## Part 2 in brief

- **Gaps between generations:** in percentage points, every category's literacy gap with Hill castes is smaller among children than adults. As a ratio of illiteracy rates, it is wider among children for Madhesh/Tarai castes, Madhesh/Tarai Dalits and religious/linguistic groups (both sexes), and for women among Hill Dalits and Tarai Janajatis.
- **Education and living standards:** across 88 groups, those with more adults at grade 8 or above tend to have higher consumption per person (Spearman 0.76, 95% interval 0.63 to 0.85).
- **Limits:** these are associations between groups, not causes, and not statements about individuals.

Full results: [education vs living standards](Part%202%20-%20Economic%20Outcomes/docs/sis2018_education_vs_living_standards.md) and [data checks](Part%202%20-%20Economic%20Outcomes/docs/nso_report_checks.md).

**Not covered yet:** HDI by caste (Nepal Human Development Report 2014), census district occupation and assets, and NLSS IV poverty data.

## Run

Each part has its own `data/`, `analysis/`, `outputs/` and `docs/`. `requirements.txt` and `.venv` are shared. Run each part from its own folder:

```powershell
cd "Part 1 - Literacy"
python analysis\run_all.py
```

Part 2 also needs its source PDFs, listed in [sources.md](Part%202%20-%20Economic%20Outcomes/docs/sources.md).

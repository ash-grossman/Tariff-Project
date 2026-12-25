>[!NOTE]
>Read the full report at [report/US_Tariffs_Manufacturing_Employment.pdf](report/US_Tariffs_Manufacturing_Employment.pdf)

# U.S. Tariff Policy & Manufacturing (2025–2026)

An empirical study evaluating the 2025 U.S. tariff expansion and the February 20, 2026 Supreme Court IEEPA invalidation (*Learning Resources, Inc. v. Trump*) across **19 three-digit NAICS manufacturing industries** through November 2026. Using the BEA 2023 Summary Import Matrix and 2024 Gross Output, the analysis separates final-good output protection from upstream imported-input cost shocks simultaneously across **BLS CES employment**, **Federal Reserve Industrial Production**, and **BLS Producer Prices**.

## Research Question
How did U.S. manufacturing sectors adjust to the 2025–2026 tariff shock across payrolls, real output, and factory-gate prices once final-good protection is separated from imported-input costs and pre-existing secular trends?

## Key Findings
- **Real Output Contraction Without a Payroll Collapse:** Industrial Production declined by **-4.5% per +10pp tariff** in Regime 1 (Webb wild cluster bootstrap *p* = 0.049, Fisher randomization *p* = 0.021; sharpest in IEEPA-exposed sectors at **-10.4%**, WCB *p* = 0.005), while aggregate CES payrolls remained flat near zero (output protection +0.060, *p* = 0.66; imported-input cost shock -2.084, *p* = 0.34).
- **Section 232 Metals Price Pass-Through:** Durable Section 232 tariffs lifted Primary Metals (NAICS 331) employment by **+3.19% (+11,600 jobs)** and IP by **+5.96%**, alongside a **+42.7% jump in domestic Primary Metals PPI**—implying **$2.2M–$5.6M/year** (base ~$3.65M/year at a 33% tariff attribution share) in gross downstream price transfers per upstream job gained.
- **Pre-Trend & Statistical Power Discipline:** Post-COVID employment-weighted WLS eliminates 10-year pre-trend placebo bias cleanly to ~0.00 (2022–2024 symmetric 12m/12m placebos: -0.029, -0.034, +0.010). Empirical wild-bootstrap power curves refute a -10% payroll collapse (>99.9% power) while documenting an 80% CR2 MDE of **5.61%** per +10pp shock (17%–39% power at 1%–2% effects).

## Data Sources

| Source | Coverage | Use |
|---|---|---|
| FRED / BLS CES | Jan 2015 – Nov 2026 (monthly, SA) | Seasonally adjusted employment across 19 pure 3-digit NAICS manufacturing subsectors (`CES31*`, `CES32*`). |
| FRED / Federal Reserve | Jan 2015 – Nov 2026 (monthly, SA) | Real Industrial Production indices by 3-digit NAICS (`IPG*S`), plus `MCOILBRENTEU` and `HOUST` macro controls. |
| FRED / BLS PPI | Jan 2015 – Nov 2026 (monthly) | Industry producer prices (`PCU*`), pre-shock calendar seasonality removed on 2022–Oct 2024. |
| USITC / The Budget Lab at Yale | 2024 – 2026 | Monthly customs duties by NAICS-3 (`customs_duties_by_naics.csv`), daily statutory ETRs by legal authority (`FA1_daily_etr_by_authority.csv`), and BEA 2024 Gross Output (`y_j_output.csv`). |
| BEA Input-Output Accounts | 2023 Summary Tables | Official BEA 2023 Summary Import Matrix (`ImportMatrices_Before_Redefinitions_SUM_1997-2023.xlsx`) for off-diagonal imported-input shock weights (VIF = 1.39). |

## Repo Structure

```text
Tariff-Project/
  README.md
  requirements.txt
  src/
    fetch_data.py             # FRED / BEA data refresh script
    tariff_econometrics.py    # BEA I-O shocks, CR2/WCB/RI inference, placebos, MDE power curves
    generate_charts.py        # 5 figures (300 DPI)
    build_report.py           # HTML report builder
  data/
    raw/
      fred/                   # Archived BLS CES, Fed IP, BLS PPI, Brent, and HOUST CSVs
      bea_io/                 # BEA 2023 Summary Import Matrix
      yale_budget_lab/        # USITC monthly duties, daily statutory ETRs, BEA 2024 gross output
    processed/                # Balanced panel, BEA I-O tariff shock table, event-study outputs
  charts/                     # Exhibit 1–5 PNGs
  output/
    econometrics_results.json # Full model and inference outputs
  report/
    US_Tariffs_Manufacturing_Employment.pdf
```

## Reproducibility

```bash
pip install -r requirements.txt
python src/tariff_econometrics.py
python src/generate_charts.py
python src/build_report.py
```

All archived federal datasets are included in `data/raw/`, so the full econometric pipeline (`seed = 42`) and charts run offline without API keys.

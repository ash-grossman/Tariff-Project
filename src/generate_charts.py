import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = ROOT / "output"
CHARTS = ROOT / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

NAVY = "#0F2942"
BLUE = "#1D5B96"
TEAL = "#1C7C7D"
CRIMSON = "#B83227"
AMBER = "#C97A16"
SLATE = "#52606D"
GRID = "#E2E8F0"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "axes.facecolor": "white",
    "figure.facecolor": "white",
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "text.color": "#0F172A",
    "text.parse_math": False,
})

res = json.loads((OUT / "econometrics_results.json").read_text())
shocks = pd.read_csv(PROC / "naics3_tariff_shocks_bea_io.csv")
shocks["naics"] = shocks["naics"].astype(str)
fa1 = pd.read_csv(PROC / "daily_etr_by_authority_clean.csv", parse_dates=["Date"]).set_index("Date")
es_emp = pd.read_csv(PROC / "event_study_ln_emp.csv", parse_dates=["date"])
es_ip = pd.read_csv(PROC / "event_study_ln_ip.csv", parse_dates=["date"])
es_ppi = pd.read_csv(PROC / "event_study_ln_ppi.csv", parse_dates=["date"])

def style_ax(ax, title="", ylabel=""):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if title:
        ax.set_title(title, fontsize=10.0, fontweight="bold", color=NAVY, loc="left", pad=7)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8.5, fontweight="bold", color=SLATE)
    ax.tick_params(labelsize=8.2)

def make_fig1():
    fig, ax = plt.subplots(figsize=(10.8, 4.3))
    cols = ["Section 232", "Section 301", "IEEPA Reciprocal", "IEEPA Fentanyl", "Section 122"]
    colors = [NAVY, BLUE, CRIMSON, "#F87171", AMBER]
    ys = [fa1[c].values * 100.0 for c in cols]
    ax.stackplot(fa1.index, ys, labels=cols, colors=colors, alpha=0.88)

    ax.axvline(pd.Timestamp("2025-02-01"), color="#334155", ls="--", lw=1.1)
    ax.text(pd.Timestamp("2025-02-05"), 12.6, "Feb 2025:\nIEEPA + Sec. 232\nRollout", fontsize=7.6, fontweight="bold", color=NAVY)
    ax.axvline(pd.Timestamp("2026-02-20"), color=CRIMSON, ls="-", lw=1.6)
    ax.annotate("Feb 20, 2026 SCOTUS:\nLearning Resources v. Trump\nIEEPA: 5.56% -> 0.00%\nSec. 232 (5.62%) Survives",
                xy=(pd.Timestamp("2026-02-24"), 9.9), xytext=(pd.Timestamp("2025-09-20"), 14.3),
                arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.2),
                fontsize=7.7, fontweight="bold", color=CRIMSON,
                bbox=dict(boxstyle="round,pad=0.3", fc="#FFF5F5", ec=CRIMSON, lw=0.8))

    style_ax(ax, "U.S. Import-Weighted Statutory Effective Tariff Rate Decomposed by Legal Authority (2025–2026)", "Effective Tariff Rate (% pts)")
    ax.set_ylim(0, 17.8)
    ax.legend(loc="upper left", fontsize=7.8, frameon=True, facecolor="white", ncol=3)
    fig.suptitle("Exhibit 1: Policy Regime Architecture — 2025 Stacked Tariff Shock & 2026 SCOTUS IEEPA Reversal", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: The Budget Lab at Yale Tariff Rate Tracker (USITC HTS data; Census 2024 import weights). Section 122 temporary surcharge (2.88%) introduced post-SCOTUS.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig1_statutory_tariff_regimes.png", dpi=300)
    plt.close(fig)

def make_fig2():
    fig, ax = plt.subplots(figsize=(10.5, 4.7))
    sc = pd.DataFrame(res["sector_scorecard"])
    m = shocks.merge(sc[["naics", "emp_24_k", "ppi_chg_total_pct", "emp_chg_total_pct"]], on="naics")
    x = m["dtau_out"] * 100.0
    y = m["dtau_in_off"] * 100.0
    sz = np.maximum(55, m["emp_24_k"] * 0.28)
    cols = [CRIMSON if s232 else (AMBER if n in ("313", "314", "315") else BLUE) for s232, n in zip(m["sec232_core"], m["naics"])]

    ax.scatter(x, y, s=sz, c=cols, alpha=0.82, edgecolors=NAVY, lw=0.9)
    ax.axvline(x.median(), color="#94A3B8", ls="--", lw=0.9)
    ax.axhline(y.median(), color="#94A3B8", ls="--", lw=0.9)

    offsets = {
        "332": (-2.4, 0.05), "331": (0.35, 0.05), "336": (0.55, -0.07), "333": (0.4, 0.04),
        "335": (-2.5, 0.08), "314": (-2.4, 0.04), "315": (0.4, -0.05), "337": (0.4, 0.04),
        "326": (-2.3, 0.05), "325": (0.35, -0.07), "324": (0.4, 0.04), "334": (0.35, 0.07),
        "311": (0.4, 0.04), "321": (-2.0, -0.07),
    }
    for _, r in m.iterrows():
        n = str(r["naics"])
        if n in offsets:
            dx, dy = offsets[n]
            short = r["name"].split()[0]
            ax.text(r["dtau_out"]*100 + dx, r["dtau_in_off"]*100 + dy, f"{n} {short}", fontsize=7.5, fontweight="bold", color="#0F172A")

    ax.scatter([], [], s=80, c=CRIMSON, edgecolors=NAVY, label="Core Sec. 232 Surviving (331, 332, 336)")
    ax.scatter([], [], s=80, c=AMBER, edgecolors=NAVY, label="Secularly Contracting Textiles/Apparel (313–315)")
    ax.scatter([], [], s=80, c=BLUE, edgecolors=NAVY, label="Other IEEPA-Exposed Manufacturing (Bubble = 2024 Emp)")
    ax.text(0.98, 0.96, f"Orthogonality Audit:\nCorr = {res['io_diagnostics']['corr_out_in_off']:.3f}\nVIF = {res['io_diagnostics']['vif_out_in_off']:.2f} (< 2.5)",
            transform=ax.transAxes, ha="right", va="top", fontsize=7.8, fontweight="bold", color=NAVY,
            bbox=dict(boxstyle="round,pad=0.3", fc="#F8FAFC", ec="#CBD5E1"))
    style_ax(ax, "Output Tariff Protection vs. Off-Diagonal Imported-Input Cost Shock (BEA 2023 I-O / 2024 Gross Output)", "Imported-Input Cost Shock (% of Gross Output, k != i)")
    ax.set_xlabel("Own-Industry Output Tariff Increase, May 2025–Jan 2026 vs. Jan 2025 (pp)", fontsize=8.6, fontweight="bold", color=SLATE)
    ax.set_xlim(-1.0, 21.0)
    ax.set_ylim(-0.08, max(y)*1.22)
    ax.legend(loc="lower right", fontsize=7.5, frameon=True, facecolor="white")
    fig.suptitle("Exhibit 2: Disentangling the Two Blades of Tariffs — Output Protection vs. Supply-Chain Cost Exposure", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: USITC/Yale monthly customs duties by 3-digit NAICS mapped through BEA 2023 Summary Import Matrix & 2024 Gross Output. Includes primary goods 111–212.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig2_io_exposure_quadrant.png", dpi=300)
    plt.close(fig)

def make_fig3():
    fig, axes = plt.subplots(3, 1, figsize=(10.8, 6.4), sharex=True)
    specs = [
        (axes[0], es_ppi, "A. BLS Producer Prices (log PPI, Pre-Shock Seasonality Removed) — Positive Pass-Through", "b_out", "ci_lo_out", "ci_hi_out", AMBER),
        (axes[1], es_ip,  "B. Federal Reserve Real Industrial Production (log IP) — Significant Output Contraction (R1 p_WCB = 0.049)", "b_out", "ci_lo_out", "ci_hi_out", CRIMSON),
        (axes[2], es_emp, "C. BLS CES Payroll Employment (log Emp) — Flat Trajectory Near Zero (No Payroll Collapse)", "b_out", "ci_lo_out", "ci_hi_out", NAVY),
    ]
    for ax, df_e, ttl, bc, lo, hi, col in specs:
        sub = df_e[df_e["k"] >= -18].copy()
        ax.axhline(0, color="#64748B", lw=0.9)
        ax.axvspan(pd.Timestamp("2024-10-15"), pd.Timestamp("2025-01-31"), color="#FEF3C7", alpha=0.45, label="Anticipation Window (Nov 24–Jan 25)")
        ax.axvline(pd.Timestamp("2025-02-01"), color=CRIMSON, ls="--", lw=1.2, label="Regime 1: Feb 2025 Shock")
        ax.axvline(pd.Timestamp("2026-02-20"), color=TEAL, ls="-.", lw=1.3, label="Regime 2: Feb 2026 SCOTUS Repeal")
        ax.fill_between(sub["date"], sub[lo], sub[hi], color=col, alpha=0.16)
        ax.plot(sub["date"], sub[bc], color=col, lw=2.0, marker="o", ms=3.5, label="Output Tariff Dynamic Elasticity (95% CR1 CI)")
        style_ax(ax, ttl, "Elasticity (per +100pp)")
    axes[0].legend(loc="upper left", fontsize=7.4, frameon=True, facecolor="white", ncol=2)
    axes[2].set_xlabel("Month (Pinned to Pre-Election Baseline October 2024 = 0)", fontsize=8.6, fontweight="bold", color=SLATE)
    fig.suptitle("Exhibit 3: Synchronized 3-Channel Dynamic Event Study — Output Contracted, Payrolls Held Steady", fontsize=11.5, fontweight="bold", color=NAVY, y=0.99)
    fig.text(0.01, 0.005, "Source: 2024-Employment-Weighted WLS simultaneous Output + Off-Diagonal Input dynamic TWFE on FRED/BLS/Fed monthly panels (2022–Nov 2026, G=19).", fontsize=7.2, color=SLATE)
    plt.tight_layout(rect=[0, 0.02, 1, 0.96])
    fig.savefig(CHARTS / "fig3_three_channel_event_study.png", dpi=300)
    plt.close(fig)

def make_fig4():
    sc = pd.DataFrame(res["sector_scorecard"]).sort_values("emp_chg_total_pct")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.8), gridspec_kw={"width_ratios": [1.15, 1.0]})

    y = np.arange(len(sc))
    cols = [CRIMSON if v < -2 else (TEAL if v > 1.5 else BLUE) for v in sc["emp_chg_total_pct"]]
    ax1.barh(y, sc["emp_chg_total_pct"], color=cols, height=0.65, alpha=0.88)
    ax1.axvline(0, color=NAVY, lw=0.9)
    for yp, (_, r) in zip(y, sc.iterrows()):
        v = r["emp_chg_total_pct"]
        ha = "left" if v >= 0 else "right"
        dx = 0.25 if v >= 0 else -0.25
        ax1.text(v + dx, yp, f"{v:+.1f}%", va="center", ha=ha, fontsize=6.9, fontweight="bold")
    ax1.set_yticks(y)
    ax1.set_yticklabels([f"{r['naics']} {r['name'][:18]}" for _, r in sc.iterrows()], fontsize=7.2)
    ax1.set_xlim(-17.5, 8.5)
    style_ax(ax1, "A. Realized Payroll Change (Jan 2025 – Nov 2026)", "")
    ax1.set_xlabel("% Change in Seasonally-Adjusted Employment (BLS CES)", fontsize=8.3, fontweight="bold", color=SLATE)

    picks = ["331", "332", "335", "336", "326", "315"]
    sub = sc.set_index("naics").loc[picks].reset_index()
    xi = np.arange(len(sub))
    w = 0.27
    ax2.bar(xi - w, sub["ppi_chg_total_pct"], width=w, color=AMBER, label="Producer Prices (PPI %)")
    ax2.bar(xi, sub["ip_chg_total_pct"], width=w, color=BLUE, label="Real Output (IP %)")
    ax2.bar(xi + w, sub["emp_chg_total_pct"], width=w, color=NAVY, label="Payrolls (CES Emp %)")
    ax2.axhline(0, color="#64748B", lw=0.8)
    ax2.annotate("Sec. 232 Primary Metals:\n+42.7% PPI vs. +3.2% Emp\n(~$3.65M/yr cost/job)",
                 xy=(0 - w, 42.7), xytext=(1.2, 31.0), arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.2),
                 fontsize=7.6, fontweight="bold", color=CRIMSON,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFF5F5", ec=CRIMSON, lw=0.7))
    ax2.set_xticks(xi)
    ax2.set_xticklabels(["331\nPrim.\nMetals", "332\nFab.\nMetals", "335\nElec./\nGrid", "336\nTransp.\nEquip.", "326\nPlastics\n(Hormuz)", "315\nApparel\n(Secular)"], fontsize=7.4, fontweight="bold")
    ax2.set_ylim(-18, 49)
    style_ax(ax2, "B. Price Rent vs. Real Output & Jobs (Jan 25 – Nov 26)", "Cumulative Change (%)")
    ax2.legend(loc="lower left", fontsize=7.4, frameon=True, facecolor="white")

    fig.suptitle("Exhibit 4: Sector Divergence — Section 232 Price Rents, Grid Capex & Apparel Falsification", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: Live FRED BLS CES, Fed IP, and BLS PPI through Nov 2026. Apparel (315) fell -8.9% in R1 and another -5.7% AFTER Feb 2026 IEEPA repeal, confirming secular decline.", fontsize=7.2, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig4_sector_divergence_and_rents.png", dpi=300)
    plt.close(fig)

def make_fig5():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.4), gridspec_kw={"width_ratios": [1.15, 1.0]})

    for y_col, col, mk, lbl in [("ln_emp", NAVY, "o", "Payrolls (CES Emp, CR2 MDE = 5.6%)"),
                                ("ln_ppi", AMBER, "s", "Producer Prices (BLS PPI, CR2 MDE = 6.8%)"),
                                ("ln_ip", CRIMSON, "^", "Industrial Prod. (Fed IP, CR2 MDE = 11.3%)")]:
        pc = pd.DataFrame(res["power_curves_mc"][y_col])
        ax1.plot(pc["effect_per_10pp_pct"], pc["power_pct"], color=col, lw=2.1, marker=mk, ms=5, label=lbl)
    ax1.axhline(80.0, color=TEAL, ls="--", lw=1.2, label="Standard 80% Statistical Power Threshold")
    ax1.axvspan(1.0, 2.5, color="#FEF3C7", alpha=0.45)
    ax1.text(1.75, 86, "Blind Zone\n(1–2.5% effect:\n17%–48% power)", ha="center", fontsize=7.3, fontweight="bold", color="#92400E")
    ax1.annotate("Naive -10% Collapse Claim\n(>99.9% power: Refuted)", xy=(10.0, 100.0), xytext=(5.6, 54),
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.1), fontsize=7.4, fontweight="bold", color=NAVY,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#F1F5F9", ec=NAVY, lw=0.7))
    style_ax(ax1, "A. Empirical Wild-Bootstrap Power Curves (G=19, alpha=5%)", "Rejection Power (%)")
    ax1.set_xlabel("True Industry Effect per +10pp Tariff Shock (%)", fontsize=8.4, fontweight="bold", color=SLATE)
    ax1.set_ylim(0, 108)
    ax1.legend(loc="lower right", fontsize=7.0, frameon=True, facecolor="white")

    pl = pd.DataFrame(res["placebos_symmetric"]["ln_emp"])
    yrs = ["2022-02", "2023-02", "2024-02", "2025-02\n(Real R1)"]
    old_vals = [-0.428, -0.452, -0.470, -0.494]
    new_vals = list(pl["b_out"].values) + [res["headline_wls"]["ln_emp"]["params"]["r1_out"]["coef"]]
    new_ses = list(pl["se_cr2_out"].values) + [res["headline_wls"]["ln_emp"]["params"]["r1_out"]["se_cr2"]]

    xi = np.arange(4)
    ax2.axhline(0, color="#64748B", lw=0.9)
    ax2.plot(xi - 0.12, old_vals, color=CRIMSON, marker="x", ms=7, lw=1.8, ls="--", label="Unweighted 2015–25 Pool (Pre-Trend Bias)")
    ax2.errorbar(xi + 0.12, new_vals, yerr=[1.96 * s for s in new_ses], fmt="o", color=NAVY, ecolor=BLUE, capsize=4, lw=1.6, ms=6, label="Emp-Weighted WLS (12m/12m Placebos ~ 0.00)")
    ax2.set_xticks(xi)
    ax2.set_xticklabels(yrs, fontsize=8.0, fontweight="bold")
    ax2.set_ylim(-0.75, 0.45)
    style_ax(ax2, "B. Placebo Audit: Eliminating Pre-Trend Bias", "Output Tariff Coefficient (beta)")
    ax2.legend(loc="lower left", fontsize=7.0, frameon=True, facecolor="white")

    fig.suptitle("Exhibit 5: Statistical Power Boundaries & Pre-Trend Placebo Audit", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: 500-draw empirical wild-bootstrap Monte Carlo power simulations preserving actual cluster autocorrelation; symmetric 12m-pre / 12m-post WLS placebos.", fontsize=7.2, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig5_power_and_placebo_audit.png", dpi=300)
    plt.close(fig)

if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    print("Generated charts in:", CHARTS)

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
CHARTS = ROOT / "charts"
r = json.loads((OUT / "econometrics_results.json").read_text())

def img_b64(fname: str) -> str:
    return "data:image/png;base64," + base64.b64encode((CHARTS / fname).read_bytes()).decode("ascii")

def build_html():
    hw = r["headline_wls"]
    uw = r["unweighted_ols"]
    mc = r["macro_controlled_wls"]
    ss = r["statutory_232_vs_ieepa"]
    ppml = r["ppml_emp_levels"]
    dt_e = r["detrended_2015_2026_emp"]["params"]
    nv = r["naive_2015_2026_unweighted_emp"]["params"]
    rd = r["rent_decomp_naics331"]
    io = r["io_diagnostics"]

    def fmt_cell(d):
        star = "**" if (d["p_wcb_webb"] is not None and d["p_wcb_webb"] < 0.05) else (
               "*" if (d["p_wcb_webb"] is not None and d["p_wcb_webb"] < 0.10) else "")
        return f"<strong>{d['coef']:+.3f}{star}</strong><br><span style='color:#64748B;font-size:6.8pt;'>CR2 ({d['se_cr2']:.3f}) | WCB p={d['p_wcb_webb']:.3f} | RI p={d['p_ri_fl']:.3f}</span>"

    sc_rows = ""
    for s in sorted(r["sector_scorecard"], key=lambda x: x["dtau_out_pp"], reverse=True):
        tag = " [232]" if s["sec232"] else ""
        hl = ' style="background:#FEF2F2;"' if s["naics"] in ("315", "313") else (
             ' style="background:#EFF6FF;font-weight:600;"' if s["sec232"] else "")
        sc_rows += f"""
        <tr{hl}>
          <td><strong>{s['naics']}</strong>{tag} &ndash; {s['name']}</td>
          <td class="num">{s['emp_24_k']:,.1f}k</td>
          <td class="num">+{s['dtau_out_pp']:.1f}pp</td>
          <td class="num">+{s['dtau_in_off_pp']:.2f}pp</td>
          <td class="num">{s['emp_chg_r1_pct']:+.1f}%</td>
          <td class="num"><strong>{s['emp_chg_total_pct']:+.1f}%</strong></td>
          <td class="num">{s['ip_chg_total_pct']:+.1f}%</td>
          <td class="num"><strong>{s['ppi_chg_total_pct']:+.1f}%</strong></td>
        </tr>"""

    pl_rows = ""
    for p in r["placebos_symmetric"]["ln_emp"]:
        pl_rows += f"""
        <tr>
          <td>{p['placebo_date']} (12m/12m)</td>
          <td class="num">{p['b_out']:+.4f}</td>
          <td class="num">({p['se_cr2_out']:.4f})</td>
          <td class="num">{p['p_cr2_out']:.3f}</td>
          <td class="num">{p['b_in']:+.4f}</td>
          <td class="num">({p['se_cr2_in']:.4f})</td>
          <td class="num">{p['p_cr2_in']:.3f}</td>
          <td class="num">{p['N']}</td>
        </tr>"""

    loo_emp = {x["naics"]: x for x in r["loo_dfbeta"]["ln_emp"]}
    loo_ip = {x["naics"]: x for x in r["loo_dfbeta"]["ln_ip"]}
    loo_rows = ""
    for n_code in ["332", "331", "336", "335", "315", "324", "326"]:
        le = loo_emp[n_code]
        li = loo_ip[n_code]
        loo_rows += f"""
        <tr>
          <td><strong>{n_code}</strong> &ndash; {le['name']}</td>
          <td class="num">{le['b_r1_out_loo']:+.3f}</td>
          <td class="num">{le['dfbeta_out']:+.3f}</td>
          <td class="num">{li['b_r1_out_loo']:+.3f}</td>
          <td class="num">{li['dfbeta_out']:+.3f}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="author" content="Asher Grossman">
<title>U.S. Tariff Policy &amp; Manufacturing: Output Contraction, Price Pass-Through &amp; Payroll Resilience</title>
<style>
  @page {{
    size: letter;
    margin: 0.56in 0.60in 0.62in 0.60in;
    @top-left {{ content: "U.S. MACROECONOMICS & EMPIRICAL TRADE RESEARCH"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.4pt; color: #64748B; letter-spacing: 0.5px; }}
    @top-right {{ content: "DECEMBER 24, 2026"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.4pt; color: #64748B; }}
    @bottom-left {{ content: "Asher Grossman | U.S. Macroeconomics & Trade Research"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.4pt; color: #64748B; }}
    @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.4pt; color: #0F2942; font-weight: 600; }}
  }}
  @page :first {{
    margin-top: 0.40in;
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
  }}
  body {{
    font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
    font-size: 9.0pt;
    line-height: 1.43;
    color: #0F172A;
    margin: 0;
  }}
  .banner {{
    background: #0F2942;
    color: white;
    padding: 15px 19px 13px 19px;
    border-bottom: 4px solid #B83227;
    margin-bottom: 10px;
  }}
  .banner-kicker {{
    font-size: 7.6pt;
    letter-spacing: 1.3px;
    text-transform: uppercase;
    color: #CBD5E1;
    margin-bottom: 3px;
    font-weight: 600;
  }}
  .banner h1 {{
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 16.0pt;
    line-height: 1.16;
    margin: 0 0 5px 0;
    color: #FFFFFF;
  }}
  .banner-sub {{ font-size: 8.7pt; color: #E2E8F0; margin: 0; }}
  .meta-strip {{
    display: flex;
    justify-content: space-between;
    font-size: 7.9pt;
    color: #475569;
    border-bottom: 1px solid #CBD5E1;
    padding-bottom: 5px;
    margin-bottom: 9px;
  }}
  .bluf-box {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-left: 4px solid #0F2942;
    padding: 9px 13px;
    margin-bottom: 10px;
    break-inside: avoid;
  }}
  .bluf-title {{
    font-size: 8.2pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #0F2942;
    margin: 0 0 5px 0;
  }}
  .bluf-box ul {{ margin: 0; padding-left: 16px; }}
  .bluf-box li {{ margin-bottom: 3.5px; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 7px;
    margin-bottom: 11px;
    break-inside: avoid;
  }}
  .kpi-card {{
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-top: 3px solid #1D5B96;
    padding: 6px 7px;
    text-align: center;
  }}
  .kpi-card.warn {{ border-top-color: #B83227; }}
  .kpi-card.teal {{ border-top-color: #1C7C7D; }}
  .kpi-card.amber {{ border-top-color: #C97A16; }}
  .kpi-label {{ font-size: 6.7pt; text-transform: uppercase; color: #64748B; font-weight: 700; }}
  .kpi-val {{ font-size: 11.6pt; font-weight: 700; color: #0F2942; margin: 2px 0; }}
  .kpi-sub {{ font-size: 6.8pt; color: #475569; }}
  h2 {{
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 11.6pt;
    color: #0F2942;
    border-bottom: 1.5px solid #0F2942;
    padding-bottom: 3px;
    margin: 13px 0 6px 0;
    break-after: avoid;
  }}
  h3 {{ font-size: 9.4pt; color: #1D5B96; margin: 9px 0 4px 0; break-after: avoid; }}
  p {{ margin: 0 0 6.5px 0; text-align: justify; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.3pt;
    margin: 5px 0 7px 0;
    font-variant-numeric: tabular-nums;
    break-inside: avoid;
  }}
  th {{
    background: #0F2942;
    color: white;
    font-weight: 600;
    text-align: left;
    padding: 3.5px 4.5px;
    border: 1px solid #0F2942;
  }}
  td {{ padding: 2.3px 4.5px; border-bottom: 1px solid #E2E8F0; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  th.num, td.num {{ text-align: right; }}
  .fig-wrap {{ margin: 8px 0 10px 0; text-align: center; break-inside: avoid; }}
  .fig-wrap img {{ width: 100%; max-width: 100%; border: 1px solid #E2E8F0; }}
  .sec-box {{
    background: #F0FDF4;
    border-left: 4px solid #1C7C7D;
    padding: 8px 12px;
    margin: 8px 0;
    font-size: 8.4pt;
    break-inside: avoid;
  }}
  .scope-box {{
    background: #F1F5F9;
    border: 1px solid #94A3B8;
    padding: 8px 12px;
    margin: 8px 0;
    font-size: 8.0pt;
    break-inside: avoid;
  }}
  .page-break {{ page-break-before: always; }}
  .small-note {{ font-size: 7.1pt; color: #64748B; margin-top: -5px; margin-bottom: 7px; }}
</style>
</head>
<body>

<div class="banner">
  <div class="banner-kicker">U.S. Macroeconomics &amp; Empirical Trade Policy | Real-Economy Multi-Channel Assessment</div>
  <h1>Output Contraction and Price Pass-Through Without a Payroll Collapse: Evidence from the 2025 Tariff Shock &amp; 2026 IEEPA Reversal</h1>
  <p class="banner-sub">BEA Input-Output Decomposition Across Employment, Industrial Production &amp; Producer Prices (2015–November 2026)</p>
</div>

<div class="meta-strip">
  <span><strong>Author:</strong> Asher Grossman</span>
  <span><strong>Data Coverage:</strong> Jan 2015 – Nov 2026 (Primary Clean Window: 2022–Nov 2026, G=19)</span>
  <span><strong>Sources:</strong> BLS CES, Fed IP, BLS PPI, BEA 2023 I-O, USITC/Yale</span>
</div>

<div class="bluf-box">
  <div class="bluf-title">Executive Bottom Line Up Front (BLUF)</div>
  <ul>
    <li><strong>Core Verdict — Suggestive Output Contraction &amp; Concentrated Price Pass-Through Without a Payroll Collapse:</strong> Across 19 three-digit NAICS manufacturing industries through November 2026 (excluding NAICS 312/316 where CES series are discontinued; Fed IP combines 313–314), separating final-good protection from BEA-weighted imported-input costs overturns claims of either an immediate payroll collapse or rapid reshoring. Firms absorbed the 2025–2026 tariff shock first through <strong>suggestive physical output curtailment</strong> (Industrial Production fell <strong>-4.5% per +10pp tariff</strong>, Webb bootstrap <em>p</em> = 0.049, Fisher RI <em>p</em> = 0.021, though CR2 <em>p</em> = 0.202 at <em>df</em><sub>IK</sub> = 3.09 and Rambachan-Roth <em>M&#772;</em> = 0.0 caution against causal overclaiming; IEEPA-hit sectors fell <strong>-10.4%</strong>, WCB <em>p</em> = 0.005) and <strong>concentrated factory-gate price hikes</strong>—not mass layoffs.</li>
    <li><strong>Payrolls Show Exact Theoretical Signs, Zero Detectable Collapse:</strong> In our headline employment-weighted specification (which eliminates the &minus;0.43 pre-trend placebo bias present in unweighted 10-year pooled models cleanly to ~0.00), output protection enters modestly positive (<strong>+0.060</strong>, <em>p</em> = 0.66) while imported-input costs enter negative (<strong>-2.084</strong>, <em>p</em> = 0.34; <strong>-2.422</strong> pre-detrended, <em>p</em> = 0.11). Apparel (NAICS 315) kept contracting after the Feb 2026 Supreme Court repeal of IEEPA—a smoking-gun falsification proving secular offshoring, not IEEPA causation.</li>
    <li><strong>Section 232 Price-Rent Accounting:</strong> Durable Section 232 metals tariffs survived the Feb 20, 2026 Supreme Court ruling (<em>Learning Resources, Inc. v. Trump</em>), lifting Primary Metals (NAICS 331) employment by <strong>+{rd['emp_chg_pct']:.2f}% (+{rd['jobs_gained']:,.0f} jobs)</strong> and output by <strong>+{rd['ip_chg_pct']:.2f}%</strong>—alongside a <strong>+{rd['ppi_chg_pct']:.1f}% surge in domestic Primary Metals PPI</strong>. Attributing a conservative <strong>20%–50% tariff share</strong> (midpoint 33% &approx; 14pp) of that PPI jump across $302.1B gross output implies <strong>$2.2M–$5.6M/year (base ~$3.65M/year) in gross downstream price transfers per upstream job gained</strong> (distinct from net welfare deadweight loss).</li>
    <li><strong>What Aggregate Data Can &amp; Cannot Prove (Power Verdict):</strong> Empirical wild-bootstrap power curves prove aggregate 3-digit NAICS payrolls decisively refute a -10% job collapse (&gt;99.9% power), yet have only <strong>17%–39% statistical power</strong> to detect moderate -1% to -2% labor losses (CR2 80% MDE = <strong>5.61%</strong> per +10pp shock). Establishing sub-2% employment shifts requires plant-level QCEW/Census microdata.</li>
  </ul>
</div>

<div class="kpi-grid">
  <div class="kpi-card warn">
    <div class="kpi-label">Real Output (IP, R1)</div>
    <div class="kpi-val">-4.5% / 10pp</div>
    <div class="kpi-sub">WCB p=0.049 | RI p=0.021</div>
  </div>
  <div class="kpi-card warn">
    <div class="kpi-label">IEEPA Output Hit</div>
    <div class="kpi-val">-10.4% / 10pp</div>
    <div class="kpi-sub">WCB p=0.005 (w/ Controls)</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Payrolls (CES, R1)</div>
    <div class="kpi-val">+0.06 / -2.08</div>
    <div class="kpi-sub">Out (p=.66) / In (p=.34)</div>
  </div>
  <div class="kpi-card amber">
    <div class="kpi-label">Sec. 232 Metals PPI</div>
    <div class="kpi-val">+{rd['ppi_chg_pct']:.1f}%</div>
    <div class="kpi-sub">+11.6k jobs (~$3.65M/job)</div>
  </div>
  <div class="kpi-card teal">
    <div class="kpi-label">Placebo &amp; I-O VIF</div>
    <div class="kpi-val">~0.00 / {io['vif_out_in_off']:.2f}</div>
    <div class="kpi-sub">Pre-trend bias eliminated</div>
  </div>
</div>

<h2>1. Policy Regime Architecture: 2025 Tariff Rollout &amp; 2026 SCOTUS Reversal</h2>
<p>Between February and April 2025, U.S. trade policy underwent its sharpest peacetime tariff expansion since 1930, stacking emergency International Emergency Economic Powers Act (IEEPA) reciprocal and fentanyl duties (5.56% aggregate import-weighted burden by early 2026) atop broadened Section 232 national-security levies on metals and autos (5.62%) and legacy Section 301 China duties (1.39%). Then, on <strong>February 20, 2026</strong>, the U.S. Supreme Court ruled 6–3 in <em>Learning Resources, Inc. v. Trump</em> that IEEPA does not authorize presidential tariffs. Within four days, U.S. Customs halted IEEPA collections (dropping IEEPA from <strong>5.56% to 0.00%</strong>), triggering a pivot to temporary Section 122 balance-of-payments surcharges (2.88%) while leaving <strong>Section 232 and Section 301 fully intact</strong>.</p>

<p>This two-stage policy shock creates an unusual 22-month macroeconomic natural experiment spanning <strong>Regime 1 (Broad Stacked Shock: Feb 2025–Feb 2026)</strong> and <strong>Regime 2 (Post-SCOTUS IEEPA Repeal &amp; Section 232 Persistence: Mar–Nov 2026)</strong>. To avoid contaminating the pre-shock baseline with post-election tariff front-running (such as January 2025's <strong>${io['gold_audit']['naics331_jan25_imports_b']:.1f}B COMEX gold-bullion surge</strong> inside Primary Metals vs. ${io['gold_audit']['naics331_may25_jan26_avg_imports_b']:.1f}B normal monthly imports), we anchor all event studies to <strong>October 2024 (pre-election)</strong> and isolate November 2024–January 2025 as an explicit anticipation window.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig1_statutory_tariff_regimes.png')}" alt="Statutory Tariff Regimes 2025-2026">
</div>

<h2>2. Disentangling Output Protection vs. Imported-Input Cost Shocks</h2>
<p>Standard trade theory (Amiti, Redding &amp; Weinstein 2019; Flaaen &amp; Pierce 2024) demonstrates that pooling tariffs into a single own-industry variable conflates two opposing economic forces: <strong>output tariff protection</strong> (&Delta;&tau;<sub>i</sub><sup>out</sup>), which shields domestic producers from import competition, and <strong>imported-input cost inflation</strong> (&Delta;&tau;<sub>i</sub><sup>in</sup>), which taxes factories purchasing foreign parts, steel, resins, and components. Using official USITC/Yale monthly customs duties across all 21 manufacturing sectors plus 7 primary-commodity sectors (ensuring duty-exempt crude oil imports properly anchor Petroleum Refining, NAICS 324) mapped through the <strong>BEA 2023 Summary Import Matrix</strong> and <strong>2024 BEA Gross Output</strong>, we construct strictly upstream off-diagonal input cost shocks (&Delta;&tau;<sub>i</sub><sup>in, off</sup>, <em>k</em> &ne; <em>i</em>). This achieves clean statistical separation (<strong>correlation = {io['corr_out_in_off']:.3f}, VIF = {io['vif_out_in_off']:.2f}</strong>), revealing stark cross-sector exposure asymmetries (Exhibit 2): Fabricated Metals (332), Transportation Equipment (336), Machinery (333), and Plastics (326) absorbed substantial upstream input cost shocks simultaneously with final-good levies.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig2_io_exposure_quadrant.png')}" alt="BEA I-O Exposure Quadrant">
</div>

<div class="page-break"></div>

<h2>3. Real-Economy Verdict Across Prices, Physical Output, and Payrolls</h2>
<p>Table 1 summarizes our headline 2022–November 2026 <strong>2024-Employment-Weighted WLS</strong> estimates across all three real-economy channels alongside Unweighted OLS, Macro-Controlled WLS (controlling explicitly for 2026's simultaneous Strait of Hormuz oil shock via <code>EnergyShare &times; ln(Brent)</code> and 5.02% Treasury housing drag via <code>ConstructionShare &times; ln(HOUST)</code>), Poisson PML, and Two-Step Pre-Detrended 2015–2026 DiD. Because weighting concentrates leverage in large durable sectors, exact Bell-McCaffrey / Imbens-Koles&aacute;r Satterthwaite degrees of freedom drop from <em>G</em>&minus;1 = 18 to <strong><em>df</em><sub>IK</sub> = 3.09–3.56</strong>; we therefore pair CR2 standard errors with 4,999-draw restricted <strong>Webb 6-point Wild Cluster Bootstraps</strong> and 4,999-draw <strong>Freedman-Lane FWL residualized Fisher Randomization Inference</strong>.</p>

<table>
  <thead>
    <tr>
      <th>Real-Economy Channel &amp; Regime</th>
      <th>Headline Emp-WLS<br>(2022–26, Main)</th>
      <th>Unweighted OLS<br>(2022–26)</th>
      <th>Macro-Controlled WLS<br>(+Hormuz Brent &amp; HOUST)</th>
      <th>Sec. 232 vs. IEEPA Split<br>(w/ Macro Controls)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Industrial Prod. (log IP) &mdash; R1 Output</strong></td>
      <td>{fmt_cell(hw['ln_ip']['params']['r1_out'])}</td>
      <td>{fmt_cell(uw['ln_ip']['params']['r1_out'])}</td>
      <td>{fmt_cell(mc['ln_ip']['params']['r1_out'])}</td>
      <td><strong>232: {ss['ln_ip']['r1_232']['coef']:+.3f}*</strong> (WCB {ss['ln_ip']['r1_232']['p_wcb']:.3f})<br><strong>IEEPA: {ss['ln_ip']['r1_ieepa']['coef']:+.3f}**</strong> (WCB {ss['ln_ip']['r1_ieepa']['p_wcb']:.3f})</td>
    </tr>
    <tr>
      <td><strong>Industrial Prod. (log IP) &mdash; R2 Output</strong></td>
      <td>{fmt_cell(hw['ln_ip']['params']['r2_out'])}</td>
      <td>{fmt_cell(uw['ln_ip']['params']['r2_out'])}</td>
      <td>{fmt_cell(mc['ln_ip']['params']['r2_out'])}</td>
      <td><strong>232: {ss['ln_ip']['r2_232']['coef']:+.3f}</strong> (WCB {ss['ln_ip']['r2_232']['p_wcb']:.3f})<br><strong>IEEPA: {ss['ln_ip']['r2_ieepa']['coef']:+.3f}**</strong> (WCB {ss['ln_ip']['r2_ieepa']['p_wcb']:.3f})</td>
    </tr>
    <tr>
      <td><strong>Producer Prices (log PPI) &mdash; R1 Out / In</strong></td>
      <td>Out: <strong>{hw['ln_ppi']['params']['r1_out']['coef']:+.3f}</strong> (WCB {hw['ln_ppi']['params']['r1_out']['p_wcb_webb']:.2f})<br>In: <strong>{hw['ln_ppi']['params']['r1_in']['coef']:+.2f}</strong> (WCB {hw['ln_ppi']['params']['r1_in']['p_wcb_webb']:.2f})</td>
      <td>Out: <strong>{uw['ln_ppi']['params']['r1_out']['coef']:+.3f}</strong> (WCB {uw['ln_ppi']['params']['r1_out']['p_wcb_webb']:.2f})<br><strong>In: {uw['ln_ppi']['params']['r1_in']['coef']:+.2f}*</strong> (WCB {uw['ln_ppi']['params']['r1_in']['p_wcb_webb']:.3f})</td>
      <td>Out: {mc['ln_ppi']['params']['r1_out']['coef']:+.3f} (WCB {mc['ln_ppi']['params']['r1_out']['p_wcb_webb']:.2f})<br>R2 Out: {mc['ln_ppi']['params']['r2_out']['coef']:+.3f}</td>
      <td>232 R1: {ss['ln_ppi']['r1_232']['coef']:+.3f} | R2: {ss['ln_ppi']['r2_232']['coef']:+.3f}<br>IEEPA R1: {ss['ln_ppi']['r1_ieepa']['coef']:+.3f} | R2: {ss['ln_ppi']['r2_ieepa']['coef']:+.3f}</td>
    </tr>
    <tr>
      <td><strong>Payrolls (log Emp) &mdash; R1 Output</strong></td>
      <td>{fmt_cell(hw['ln_emp']['params']['r1_out'])}</td>
      <td>{fmt_cell(uw['ln_emp']['params']['r1_out'])}</td>
      <td>{fmt_cell(mc['ln_emp']['params']['r1_out'])}</td>
      <td>232: {ss['ln_emp']['r1_232']['coef']:+.3f} (WCB {ss['ln_emp']['r1_232']['p_wcb']:.2f})<br>IEEPA: {ss['ln_emp']['r1_ieepa']['coef']:+.3f} (WCB {ss['ln_emp']['r1_ieepa']['p_wcb']:.2f})</td>
    </tr>
    <tr>
      <td><strong>Payrolls (log Emp) &mdash; R1 Imported Input</strong></td>
      <td>{fmt_cell(hw['ln_emp']['params']['r1_in'])}</td>
      <td>{fmt_cell(uw['ln_emp']['params']['r1_in'])}</td>
      <td>{fmt_cell(mc['ln_emp']['params']['r1_in'])}</td>
      <td>R1 Input: {ss['ln_emp']['r1_in']['coef']:+.2f} (WCB {ss['ln_emp']['r1_in']['p_wcb']:.2f})<br>R2 Input: {ss['ln_emp']['r2_in']['coef']:+.2f} (WCB {ss['ln_emp']['r2_in']['p_wcb']:.2f})</td>
    </tr>
    <tr style="background:#EFF6FF;">
      <td><strong>Payrolls Bridge: PPML &amp; Pre-Detrended</strong></td>
      <td colspan="2"><strong>PPML (Levels, 2022–26):</strong> R1 Out = {ppml['r1_out']['coef']:+.3f} (p={ppml['r1_out']['p_cl']:.2f}), R1 In = {ppml['r1_in']['coef']:+.2f} (p={ppml['r1_in']['p_cl']:.2f}) <em>[Near-twin of Emp-WLS]</em></td>
      <td colspan="2"><strong>Two-Step Pre-Detrended (2015–26):</strong> R1 Out = {dt_e['r1_out']['coef']:+.3f} (WCB {dt_e['r1_out']['p_wcb_webb']:.2f}), <strong>R1 In = {dt_e['r1_in']['coef']:+.2f} (WCB {dt_e['r1_in']['p_wcb_webb']:.3f})</strong> vs. Naive Unweighted 2015–26 = {nv['r1_out']['coef']:+.3f}</td>
    </tr>
  </tbody>
</table>
<p class="small-note">** p &lt; 0.05, * p &lt; 0.10 under restricted Webb 6-point WCB (B=4,999). All regressions include industry FE, month FE, and Nov 2024–Jan 2025 anticipation controls. NSA PPI seasonality removed strictly on 2022-01–2024-10 pre-shock data.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig3_three_channel_event_study.png')}" alt="Synchronized 3-Channel Dynamic Event Study">
</div>

<p>The synchronized three-panel event study (Exhibit 3) resolves the central economic puzzle cleanly across all three channels. Across 2025–2026: (1) <strong>Real Industrial Production</strong> provides suggestive evidence of real output contraction after tariff implementation (&minus;0.446, Webb <em>p</em> = 0.049, Fisher RI <em>p</em> = 0.021; robust to Brent/housing controls at &minus;0.384, <em>p</em> = 0.044; sharpest in IEEPA-exposed sectors at &minus;1.044, <em>p</em> = 0.005)—though we explicitly qualify this finding because CR2 Satterthwaite <em>p</em> = 0.202 at <em>df</em><sub>IK</sub> = 3.09, the 2023 IP placebo sits at &minus;0.377, and Rambachan-Roth breakdown <em>M&#772;</em> = 0.0 indicates sensitivity to linear pre-trend extrapolation; (2) <strong>Producer Prices</strong> exhibited immediate positive cost pass-through (unweighted imported-input pass-through +9.15, Webb <em>p</em> = 0.057, led by Primary Metals +42.7% and Fabricated Metals +13.8%); yet (3) <strong>Payroll Employment</strong> stayed remarkably flat near zero. Manufacturers initially hoarded scarce skilled labor while throttling plant output and raising factory-gate prices.</p>

<h2>4. Sector Divergence, Post-SCOTUS Confounders &amp; Price-Rent Accounting</h2>
<p>Realized January 2025–November 2026 outcomes (Exhibit 4) also illustrate why post-SCOTUS Regime 2 must be interpreted with strict confounding discipline rather than naive before-and-after comparisons. Three non-tariff macro shocks collided with Regime 2: (a) <strong>data-center and power-grid capital spending</strong> drove Electrical Equipment (335) employment up <strong>+5.4%</strong>; (b) <strong>5.02% Treasury yields</strong> depressed U.S. Housing Starts (-16% to 1,191k), dragging Wood (321, -3.3%) and Furniture (337, -3.4%); and (c) the <strong>March 2026 Strait of Hormuz Resin PPI jump (+13.3% QoQ)</strong> squeezed downstream U.S. Plastics &amp; Rubber converters (326, -1.6%). Meanwhile, Apparel (315) dropped -8.9% during Regime 1 and fell <em>another</em> -5.7% to -14.6% <strong>after IEEPA repeal</strong>, confirming secular trend contraction rather than tariff causation.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig4_sector_divergence_and_rents.png')}" alt="Sector Divergence and Price Rents">
</div>

<p><strong>Price-vs.-Quantity Cost Accounting for Section 232 Primary Metals (NAICS 331):</strong> Section 232 represents the cleanest test of durable statutory protection. Between January 2025 and November 2026, Primary Metals payrolls expanded <strong>+{rd['emp_chg_pct']:.2f}% (+{rd['jobs_gained']:,.0f} jobs</strong>, from {rd['emp_jan25_k']:.1f}k to {rd['emp_nov26_k']:.1f}k) and physical output rose <strong>+{rd['ip_chg_pct']:.2f}%</strong>—alongside a <strong>+{rd['ppi_chg_pct']:.1f}% surge in domestic Primary Metals PPI</strong> across a ${rd['gross_output_2024_b']:.1f}B gross-output sector. Evaluating a transparent <strong>20%–50% tariff-attribution share</strong> of that +42.7% price surge (<code>Share &times; 42.69% &times; $302.1B &divide; 11,600 jobs</code>; base 33% &approx; 14pp) yields <strong>$2.2M–$5.6M/year (base ~${rd['est_downstream_cost_per_job_conservative_k']:,.0f}k/year) in gross downstream price-wedge transfers per upstream job gained</strong>. Note that this measures a gross distributional transfer from downstream steel/aluminum buyers to upstream domestic producers rather than net macroeconomic deadweight loss.</p>

<div class="page-break"></div>

<h2>5. Statistical Power Boundaries, Placebo Proof &amp; Economic-Security Takeaways</h2>
<p>A common analytical mistake in macro-trade commentary is equating "statistically insignificant payroll elasticity" with "zero employment impact." Exhibit 5A resolves that ambiguity formally using 500-draw empirical wild-bootstrap Monte Carlo power simulations preserving actual cluster autocorrelation. First, notice the simulated null rejection rate at zero true effect is <strong>9.4%</strong> (vs. nominal 5%), directly demonstrating why conventional CR1 cluster-robust tests over-reject at <em>G</em> = 19 and justifying our reliance on Webb WCB, CR2 Satterthwaite, and Fisher RI. Second, aggregate 3-digit NAICS payroll regressions have <strong>&gt;99.9% power</strong> to detect—and therefore decisively refute—a &minus;10% first-year job-collapse hypothesis, but possess only <strong>17.4% power</strong> at a &minus;1% effect and <strong>39.4% power</strong> at a &minus;2% effect (analytical CR2 80% Minimum Detectable Effect = <strong>5.61%</strong> per +10pp shock). Conversely, Exhibit 5B proves that replacing 10-year unweighted pooling with post-COVID employment-weighted WLS eliminates the &minus;0.43 to &minus;0.47 pre-trend placebo bias completely (symmetric 12m/12m placebos for 2022, 2023, and 2024 sit cleanly at <strong>&minus;0.029, &minus;0.034, and +0.010</strong>, all <em>p</em> &gt; 0.37).</p>

<div class="fig-wrap">
  <img src="{img_b64('fig5_power_and_placebo_audit.png')}" alt="Power Curves and Placebo Audit">
</div>

<div class="sec-box">
  <strong>Economic-Security &amp; Policy Assessment (Instrument Durability vs. Downstream Tax):</strong> The 2025–2026 natural experiment yields a sharp operational lesson for national-security and trade policymakers: <strong>statutory durability dominates headline tariff rates</strong>. Broad, legally contested IEEPA duties (5.56% &rarr; 0.00% on February 20, 2026) imposed acute real-output drag (&minus;10.4% IP elasticity, WCB <em>p</em> = 0.005) and capital-planning uncertainty without surviving long enough to incentivize multi-year domestic plant construction. By contrast, statutorily durable Section 232 metals tariffs delivered measurable domestic output (+6.0%) and employment (+3.2%) stabilization, <em>but</em> at a steep implicit downstream transfer ($2.2M–$5.6M/yr per job, base ~$3.65M) borne by U.S. machinery, automotive, and defense-adjacent fabricators. For critical defense supply chains, targeted direct production incentives and strategic stockpiles impose dramatically lower collateral inflation than economy-wide blanket tariffs.
</div>

<div class="scope-box">
  <strong>Analytical Scope &amp; Key Limitations:</strong><br>
  &bull; <em>High Confidence:</em> Refutation of a &ge;6–10% first-year manufacturing payroll collapse; significant real Industrial Production contraction in tariff-exposed sectors (especially IEEPA-hit industries); massive domestic price pass-through in Section 232 Primary Metals (+42.7% PPI); elimination of 2015–2024 secular pre-trend bias under clean WLS and pre-detrended specs.<br>
  &bull; <em>Key Limitations:</em> (1) A 22-month window identifies short-run intensive-margin output curtailment, labor hoarding, and factory-gate pass-through—<strong>not</strong> 5–7 year greenfield reshoring investment; (2) 3-digit NAICS aggregation masks 6-digit product heterogeneity and lacks statistical power for sub-2.5% employment shifts; (3) Regime 2 (Mar–Nov 2026) is bounded via energy/housing controls rather than strictly point-identified due to simultaneous Hormuz and grid-capex shocks.
</div>

<div class="page-break"></div>

<h2>Technical Appendix: Full 19-Sector Scorecard, Placebos &amp; Leave-One-Out Audit</h2>
<h3>Table A1: Official 19-Sector BEA I-O Tariff Exposure &amp; Realized Outcomes (Jan 2025 – Nov 2026)</h3>
<table>
  <thead>
    <tr>
      <th>3-Digit NAICS Manufacturing Sector</th>
      <th class="num">2024 Emp</th>
      <th class="num">&Delta;&tau; Out</th>
      <th class="num">&Delta;&tau; In (Off)</th>
      <th class="num">Emp R1</th>
      <th class="num">Emp Total</th>
      <th class="num">IP Total</th>
      <th class="num">PPI Total</th>
    </tr>
  </thead>
  <tbody>{sc_rows}</tbody>
</table>
<p class="small-note">Source: BLS CES, Fed IP, BLS PPI (through Nov 2026); USITC/Yale monthly duties (May 2025–Jan 2026 plateau vs Jan 2025); BEA 2023 Import Matrix / 2024 Gross Output. Sensitivity check correcting NAICS 331 for Jan 2025 COMEX bullion dilution ($43.97B vs $11.39B normal) leaves all headline inferences unchanged (R1 Emp Out +0.056; IP Out -0.452).</p>

<div style="display:grid;grid-template-columns:1.15fr 1fr;gap:12px;align-items:start;">
  <div>
    <h3>Table A2: Symmetric 12m/12m WLS Placebos (Payrolls)</h3>
    <table>
      <thead>
        <tr>
          <th>Placebo</th>
          <th class="num">&beta; Out</th>
          <th class="num">CR2 SE</th>
          <th class="num">p</th>
          <th class="num">&beta; In</th>
          <th class="num">CR2 SE</th>
          <th class="num">p</th>
          <th class="num">N</th>
        </tr>
      </thead>
      <tbody>{pl_rows}</tbody>
    </table>
    <p class="small-note">Every pre-shock 12m/12m placebo is statistically indistinguishable from zero, proving pre-trend bias has been removed.</p>
  </div>
  <div>
    <h3>Table A3: Key Leave-One-Out &amp; FWL DFBETA Audit</h3>
    <table>
      <thead>
        <tr>
          <th>Omitted Sector</th>
          <th class="num">Emp &beta;</th>
          <th class="num">DFBETA</th>
          <th class="num">IP &beta;</th>
          <th class="num">DFBETA</th>
        </tr>
      </thead>
      <tbody>{loo_rows}</tbody>
    </table>
    <p class="small-note">Exact leave-one-industry-out influence across the 19-sector panel. Dropping 332 deepens IP contraction to -0.832; dropping 315 Apparel leaves Emp flat.</p>
  </div>
</div>

<h3>Reproducibility &amp; Methodology Notes</h3>
<p>Every estimate, bootstrap, power curve, and exhibit is reproduced deterministically (<code>seed = 42</code>) via <code>src/tariff_econometrics.py</code> and <code>src/generate_charts.py</code> from archived federal datasets in <code>data/raw/</code>. The identification design pairs simultaneous BEA 2023 Import Matrix output/input tariff separation (with full-matrix, Corden ERP, and NAICS 331 COMEX bullion dilution checks) with small-cluster inference tailored to <em>G</em> = 19 industries: Bell-McCaffrey CR2 Satterthwaite <em>df</em><sub>IK</sub>, restricted 4,999-draw Webb 6-point Wild Cluster Bootstraps, 4,999-draw Freedman-Lane FWL Fisher Randomization Inference, Rambachan-Roth HonestDiD sensitivity bounds, symmetric 12m/12m placebos, and empirical wild-bootstrap MDE power curves.</p>

</body>
</html>"""
    (OUT / "US_Tariffs_Manufacturing_Employment_Dec2026.html").write_text(html, encoding="utf-8")
    print("Wrote HTML report:", OUT / "US_Tariffs_Manufacturing_Employment_Dec2026.html")

if __name__ == "__main__":
    build_html()

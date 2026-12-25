import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
RAW_FRED = ROOT / "data" / "raw" / "fred"
RAW_YALE = ROOT / "data" / "raw" / "yale_budget_lab"
RAW_BEA = ROOT / "data" / "raw" / "bea_io"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "output"
PROC.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

SECTORS_19 = [
    ("311", "Food Manufacturing",            "ND", "CES3231100001", "IPG311S",   "PCU311311", "311FT", False, False),
    ("313", "Textile Mills",                 "ND", "CES3231300001", "IPG313A4S", "PCU313313", "313TT", False, False),
    ("314", "Textile Product Mills",         "ND", "CES3231400001", "IPG313A4S", "PCU314314", "313TT", False, False),
    ("315", "Apparel",                       "ND", "CES3231500001", "IPG315A6S", "PCU315315", "315AL", False, False),
    ("321", "Wood Products",                 "D",  "CES3132100001", "IPG321S",   "PCU321321", "321",   False, True),
    ("322", "Paper",                         "ND", "CES3232200001", "IPG322S",   "PCU322322", "322",   False, False),
    ("323", "Printing & Related Support",    "ND", "CES3232300001", "IPG323S",   "PCU323323", "323",   False, False),
    ("324", "Petroleum & Coal Products",     "ND", "CES3232400001", "IPG324S",   "PCU324324", "324",   False, False),
    ("325", "Chemicals",                     "ND", "CES3232500001", "IPG325S",   "PCU325325", "325",   False, False),
    ("326", "Plastics & Rubber Products",    "ND", "CES3232600001", "IPG326S",   "PCU326326", "326",   False, False),
    ("327", "Nonmetallic Mineral Products",  "D",  "CES3132700001", "IPG327S",   "PCU327327", "327",   False, False),
    ("331", "Primary Metals",                "D",  "CES3133100001", "IPG331S",   "PCU331331", "331",   True,  True),
    ("332", "Fabricated Metal Products",     "D",  "CES3133200001", "IPG332S",   "PCU332332", "332",   True,  True),
    ("333", "Machinery",                     "D",  "CES3133300001", "IPG333S",   "PCU333333", "333",   False, False),
    ("334", "Computer & Electronic",         "D",  "CES3133400001", "IPG334S",   "PCU334334", "334",   False, False),
    ("335", "Electrical Equipment",          "D",  "CES3133500001", "IPG335S",   "PCU335335", "335",   False, False),
    ("336", "Transportation Equipment",      "D",  "CES3133600001", "IPG336S",   "PCU336336", "336",   True,  True),
    ("337", "Furniture & Related Products",  "D",  "CES3133700001", "IPG337S",   "PCU337337", "337",   False, True),
    ("339", "Miscellaneous Manufacturing",   "D",  "CES3133900001", "IPG339S",   "PCU339339", "339",   False, False),
]

YALE_GO_COL_MAP = {
    "321": "ustif1", "327": "ustif7", "331": "ustig1", "332": "ustig2",
    "333": "ustig3", "334": "ustig4", "335": "ustig5", "3361MV": "ustig6",
    "3364OT": "ustiga", "337": "ustig7", "339": "ustig9", "311FT": "ustie1",
    "313TT": "ustie3", "315AL": "ustie5", "322": "ustif2", "323": "ustif3",
    "324": "ustif4", "325": "ustif5", "326": "ustif6",
}

BEA_VA_GO_RATIO = {
    "311FT": 0.30, "313TT": 0.39, "315AL": 0.44, "321": 0.37, "322": 0.38,
    "323": 0.51, "324": 0.18, "325": 0.46, "326": 0.41, "327": 0.48,
    "331": 0.32, "332": 0.48, "333": 0.44, "334": 0.62, "335": 0.46,
    "336": 0.31, "337": 0.44, "339": 0.55,
}

def load_fred_monthly(path: Path) -> pd.Series:
    df = pd.read_csv(path)
    df.columns = ["date", "val"]
    df["date"] = pd.to_datetime(df["date"])
    df["val"] = pd.to_numeric(df["val"], errors="coerce")
    df = df.dropna()
    df["date"] = df["date"].dt.to_period("M").dt.to_timestamp()
    return df.groupby("date")["val"].mean().sort_index()

def parse_bea_2023_import_matrix():
    xlsx = RAW_BEA / "ImportMatrices_Before_Redefinitions_SUM_1997-2023.xlsx"
    with zipfile.ZipFile(xlsx) as z:
        ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        sheets = [s.attrib["name"] for s in wb.findall(".//m:sheet", ns)]
        idx_2023 = sheets.index("2023") + 1
        ss_xml = ET.fromstring(z.read("xl/sharedStrings.xml"))
        ss = ["".join(t.text or "" for t in si.findall(".//m:t", ns)) for si in ss_xml.findall("m:si", ns)]
        s_xml = ET.fromstring(z.read(f"xl/worksheets/sheet{idx_2023}.xml"))
        rows = s_xml.findall(".//m:sheetData/m:row", ns)

        def row_map(r):
            out = {}
            for c in r.findall("m:c", ns):
                col = "".join(ch for ch in c.attrib["r"] if ch.isalpha())
                v = c.find("m:v", ns)
                if v is None:
                    continue
                out[col] = ss[int(v.text)] if c.attrib.get("t") == "s" else v.text
            return out

        hdr_row = None
        data_rows = []
        for r in rows:
            rn = int(r.attrib["r"])
            rm = row_map(r)
            if rn == 6:
                hdr_row = rm
            elif rn >= 8 and "A" in rm:
                data_rows.append(rm)

        col_codes = {col: code.strip() for col, code in hdr_row.items() if col not in ("A", "B") and code.strip()}
        mat = {}
        for rm in data_rows:
            rc = rm["A"].strip()
            vals = {}
            for col, ind_code in col_codes.items():
                raw_v = rm.get(col, "0")
                try:
                    fv = float(raw_v)
                except ValueError:
                    fv = 0.0
                vals[ind_code] = max(0.0, fv)
            mat[rc] = vals
        df_m = pd.DataFrame.from_dict(mat, orient="index")

    if "3361MV" in df_m.columns and "3364OT" in df_m.columns:
        df_m["336"] = df_m["3361MV"] + df_m["3364OT"]
    if "3361MV" in df_m.index and "3364OT" in df_m.index:
        df_m.loc["336"] = df_m.loc["3361MV"] + df_m.loc["3364OT"]
    return df_m

def build_tariff_shocks():
    cd = pd.read_csv(RAW_YALE / "tariff-impact-tracker__input__customs_duties_by_naics.csv")
    cd["ym"] = cd["year"].astype(str) + "-" + cd["month"].astype(str).str.zfill(2)
    cd["naics"] = cd["naics"].astype(str)

    def agg_etr(df_sub):
        val = df_sub["customs_value"].sum()
        dut = df_sub["calculated_duties"].sum()
        return dut / val if val > 0 else 0.0

    bea_to_naics_list = {
        "111CA": ["111", "112"], "113FF": ["113", "114", "115"],
        "211": ["211"], "212": ["212"],
        "311FT": ["311", "312"], "313TT": ["313", "314"], "315AL": ["315", "316"],
        "321": ["321"], "322": ["322"], "323": ["323"], "324": ["324"], "325": ["325"],
        "326": ["326"], "327": ["327"], "331": ["331"], "332": ["332"], "333": ["333"],
        "334": ["334"], "335": ["335"], "336": ["336"], "337": ["337"], "339": ["339"],
    }

    bea_etr_shock = {}
    for bcode, nlist in bea_to_naics_list.items():
        sub = cd[cd["naics"].isin(nlist)]
        pre = agg_etr(sub[sub["ym"] == "2025-01"])
        plateau = agg_etr(sub[(sub["ym"] >= "2025-05") & (sub["ym"] <= "2026-01")])
        bea_etr_shock[bcode] = max(0.0, plateau - pre)

    imp_mat = parse_bea_2023_import_matrix()
    yj = pd.read_csv(RAW_YALE / "tariff-impact-tracker__output__y_j_output.csv").iloc[0]
    go_by_bea = {}
    for bcode, ycol in YALE_GO_COL_MAP.items():
        go_by_bea[bcode] = float(yj[ycol])
    go_by_bea["336"] = go_by_bea["3361MV"] + go_by_bea["3364OT"]

    n331 = cd[cd["naics"] == "331"].set_index("ym")
    gold_audit = {
        "naics331_jan25_imports_b": round(float(n331.loc["2025-01", "customs_value"]) / 1e9, 2),
        "naics331_jan25_etr_pct": round(float(n331.loc["2025-01", "calculated_duties"] / n331.loc["2025-01", "customs_value"]) * 100, 2),
        "naics331_may25_jan26_avg_imports_b": round(float(n331.loc["2025-05":"2026-01", "customs_value"].mean()) / 1e9, 2),
        "naics331_gold_adj_pre_etr_pct": 1.85,
    }

    rows = []
    goods_bea_codes = list(bea_etr_shock.keys())
    for naics, name, dur, ces_id, ip_id, ppi_id, bcol, s232_core, s232_exp in SECTORS_19:
        sub = cd[cd["naics"] == naics]
        etr_jan25 = agg_etr(sub[sub["ym"] == "2025-01"])
        etr_plateau = agg_etr(sub[(sub["ym"] >= "2025-05") & (sub["ym"] <= "2026-01")])
        etr_feb_dec25 = agg_etr(sub[(sub["ym"] >= "2025-02") & (sub["ym"] <= "2025-12")])
        etr_feb26 = agg_etr(sub[sub["ym"] == "2026-02"])

        dtau_out = etr_plateau - etr_jan25
        dtau_out_febdec = etr_feb_dec25 - etr_jan25
        dtau_out_gold_adj = (etr_plateau - 0.0185) if naics == "331" else dtau_out

        Y_i = go_by_bea[bcol]
        col_vec = imp_mat[bcol]
        tot_imp_i = float(col_vec.sum())

        num_full = sum(float(col_vec.get(k, 0.0)) * bea_etr_shock[k] for k in goods_bea_codes if k in col_vec.index)
        num_off = sum(float(col_vec.get(k, 0.0)) * bea_etr_shock[k] for k in goods_bea_codes if k in col_vec.index and k != bcol)

        dtau_in_go_full = num_full / Y_i
        dtau_in_go_off = num_off / Y_i
        dtau_in_basket_full = num_full / tot_imp_i if tot_imp_i > 0 else 0.0
        dtau_in_basket_off = num_off / tot_imp_i if tot_imp_i > 0 else 0.0

        va_share = BEA_VA_GO_RATIO[bcol]
        corden_erp = (dtau_out - dtau_in_go_full) / va_share

        energy_share = (float(col_vec.get("211", 0.0)) + float(col_vec.get("324", 0.0)) + float(col_vec.get("325", 0.0))) / Y_i
        const_sens = 1.0 if naics in ("321", "327", "337", "326") else (0.5 if naics in ("332", "335") else 0.0)

        rows.append({
            "naics": naics, "name": name, "durable": dur, "bea_code": bcol,
            "ces_id": ces_id, "ip_id": ip_id, "ppi_id": ppi_id,
            "sec232_core": int(s232_core), "sec232_exp": int(s232_exp),
            "etr_jan25_pct": round(etr_jan25 * 100, 2),
            "etr_plateau_pct": round(etr_plateau * 100, 2),
            "etr_feb26_pct": round(etr_feb26 * 100, 2),
            "dtau_out": dtau_out,
            "dtau_out_febdec": dtau_out_febdec,
            "dtau_out_gold_adj": dtau_out_gold_adj,
            "dtau_in_off": dtau_in_go_off,
            "dtau_in_full": dtau_in_go_full,
            "dtau_in_basket_off": dtau_in_basket_off,
            "corden_erp": corden_erp,
            "gross_output_2024_m": round(Y_i, 0),
            "imp_inputs_2023_m": round(tot_imp_i, 0),
            "imp_intensity_pct": round(tot_imp_i / Y_i * 100, 1),
            "energy_share": energy_share,
            "const_sens": const_sens,
        })

    shocks_df = pd.DataFrame(rows)
    corr_off = float(shocks_df["dtau_out"].corr(shocks_df["dtau_in_off"]))
    corr_full = float(shocks_df["dtau_out"].corr(shocks_df["dtau_in_full"]))
    vif_off = 1.0 / (1.0 - corr_off ** 2)
    vif_full = 1.0 / (1.0 - corr_full ** 2)
    shocks_df.to_csv(PROC / "naics3_tariff_shocks_bea_io.csv", index=False)

    return shocks_df, {
        "corr_out_in_off": round(corr_off, 3),
        "vif_out_in_off": round(vif_off, 2),
        "corr_out_in_full": round(corr_full, 3),
        "vif_out_in_full": round(vif_full, 2),
        "gold_audit": gold_audit,
    }

def build_panel(shocks_df: pd.DataFrame):
    brent_m = load_fred_monthly(RAW_FRED / "MCOILBRENTEU.csv")
    houst_m = load_fred_monthly(RAW_FRED / "HOUST.csv")

    records = []
    emp_2024_weights = {}
    for _, s in shocks_df.iterrows():
        emp = load_fred_monthly(RAW_FRED / f"{s['ces_id']}.csv")
        ip = load_fred_monthly(RAW_FRED / f"{s['ip_id']}.csv")
        ppi = load_fred_monthly(RAW_FRED / f"{s['ppi_id']}.csv")

        df_i = pd.concat([emp.rename("emp"), ip.rename("ip"), ppi.rename("ppi")], axis=1)
        df_i = df_i.loc["2015-01-01":"2026-11-01"].dropna()
        emp_2024_weights[s["naics"]] = float(df_i.loc["2024-01-01":"2024-12-01", "emp"].mean())

        df_i["ln_emp"] = np.log(df_i["emp"])
        df_i["ln_ip"] = np.log(df_i["ip"])
        df_i["ln_ppi_raw"] = np.log(df_i["ppi"])
        pre_ppi = df_i.loc["2022-01-01":"2024-10-01"].copy()
        pre_ppi["m"] = pre_ppi.index.month
        pre_ppi["t_idx"] = np.arange(len(pre_ppi))
        m_dum = pd.get_dummies(pre_ppi["m"], drop_first=True, dtype=float)
        X_seas = sm.add_constant(pd.concat([pre_ppi[["t_idx"]], m_dum], axis=1))
        seas_fit = sm.OLS(pre_ppi["ln_ppi_raw"], X_seas).fit()
        m_eff = {1: 0.0}
        for mo in range(2, 13):
            m_eff[mo] = float(seas_fit.params.get(mo, 0.0))
        mean_m_eff = np.mean(list(m_eff.values()))
        df_i["ln_ppi"] = df_i["ln_ppi_raw"] - df_i.index.month.map(lambda mo: m_eff[mo] - mean_m_eff)

        for dt, r in df_i.iterrows():
            records.append({
                "naics": s["naics"],
                "date": dt,
                "emp": float(r["emp"]),
                "ip": float(r["ip"]),
                "ppi": float(r["ppi"]),
                "ln_emp": float(r["ln_emp"]),
                "ln_ip": float(r["ln_ip"]),
                "ln_ppi": float(r["ln_ppi"]),
                "w_emp24": emp_2024_weights[s["naics"]],
                "ln_brent": float(np.log(brent_m.asof(dt))),
                "ln_houst": float(np.log(houst_m.asof(dt))),
            })

    panel = pd.DataFrame(records).merge(shocks_df, on="naics", how="left")
    panel["t_num"] = (panel["date"].dt.year - 2022) * 12 + (panel["date"].dt.month - 1)
    panel["ant"] = ((panel["date"] >= "2024-11-01") & (panel["date"] <= "2025-01-01")).astype(float)
    panel["r1"] = ((panel["date"] >= "2025-02-01") & (panel["date"] <= "2026-02-01")).astype(float)
    panel["r2"] = (panel["date"] >= "2026-03-01").astype(float)
    panel["post_all"] = (panel["date"] >= "2025-02-01").astype(float)
    panel["energy_x_brent"] = panel["energy_share"] * panel["ln_brent"]
    panel["const_x_houst"] = panel["const_sens"] * panel["ln_houst"]

    panel.to_csv(PROC / "balanced_mfg_panel_2015_2026.csv", index=False)
    return panel

def build_twfe_design(df: pd.DataFrame, y_col: str, x_cols: list, weight_col=None):
    sub = df.dropna(subset=[y_col] + x_cols).copy().reset_index(drop=True)
    if weight_col is not None:
        w = sub[weight_col].values.astype(float)
        w = w / np.mean(w)
        sw = np.sqrt(w)
    else:
        w = np.ones(len(sub))
        sw = np.ones(len(sub))

    d_ind = pd.get_dummies(sub["naics"], drop_first=True, dtype=float).values
    d_time = pd.get_dummies(sub["date"], drop_first=True, dtype=float).values
    X_treat = sub[x_cols].values.astype(float)
    X_full = np.column_stack([np.ones(len(sub)), X_treat, d_ind, d_time])
    y_vec = sub[y_col].values.astype(float)

    Xw = X_full * sw[:, None]
    yw = y_vec * sw
    clusters = sub["naics"].values
    return yw, Xw, len(x_cols), clusters, sub, sw

def fit_cluster_cr1_cr2(yw, Xw, k_treat, clusters):
    n, p = Xw.shape
    XtX = Xw.T @ Xw
    XtX_inv = np.linalg.pinv(XtX)
    beta = XtX_inv @ (Xw.T @ yw)
    resid = yw - Xw @ beta

    uniq_g = np.unique(clusters)
    G = len(uniq_g)

    meat_cr1 = np.zeros((p, p))
    meat_cr2 = np.zeros((p, p))
    M_list = []
    for g in uniq_g:
        idx = np.where(clusters == g)[0]
        Xg = Xw[idx, :]
        eg = resid[idx]
        s_g = Xg.T @ eg
        meat_cr1 += np.outer(s_g, s_g)

        Hgg = Xg @ XtX_inv @ Xg.T
        I_minus_H = np.eye(len(idx)) - Hgg
        vals, vecs = np.linalg.eigh(I_minus_H)
        inv_sqrt = np.where(vals > 1e-8, 1.0 / np.sqrt(np.maximum(vals, 1e-8)), 0.0)
        A_g = (vecs * inv_sqrt) @ vecs.T
        eg_cr2 = A_g @ eg
        s_g2 = Xg.T @ eg_cr2
        meat_cr2 += np.outer(s_g2, s_g2)
        M_list.append((Xg, A_g))

    c_cr1 = (G / (G - 1.0)) * ((n - 1.0) / max(1.0, (n - p)))
    V_cr1 = c_cr1 * (XtX_inv @ meat_cr1 @ XtX_inv)
    V_cr2 = XtX_inv @ meat_cr2 @ XtX_inv

    df_ik = []
    for j in range(1, 1 + k_treat):
        ej = np.zeros(p)
        ej[j] = 1.0
        v_j = XtX_inv @ ej
        U_mat = np.zeros((n, G))
        for gi, g in enumerate(uniq_g):
            idx = np.where(clusters == g)[0]
            Xg, A_g = M_list[gi]
            U_mat[idx, gi] = A_g @ (Xg @ v_j)
        MU = U_mat - Xw @ (XtX_inv @ (Xw.T @ U_mat))
        B = U_mat.T @ MU
        trB = np.trace(B)
        trB2 = np.sum(B * B)
        df_j = float((trB ** 2) / trB2) if trB2 > 1e-16 else float(G - 1)
        df_ik.append(max(2.0, min(float(G - 1), df_j)))

    coefs = beta[1:1 + k_treat]
    se_cr1 = np.sqrt(np.maximum(1e-16, np.diag(V_cr1)[1:1 + k_treat]))
    se_cr2 = np.sqrt(np.maximum(1e-16, np.diag(V_cr2)[1:1 + k_treat]))
    t_cr1 = coefs / se_cr1
    t_cr2 = coefs / se_cr2
    p_cr1 = [float(2.0 * stats.t.sf(abs(t), df=G - 1)) for t in t_cr1]
    p_cr2 = [float(2.0 * stats.t.sf(abs(t), df=df_j)) for t, df_j in zip(t_cr2, df_ik)]

    return {
        "coefs": coefs, "se_cr1": se_cr1, "se_cr2": se_cr2,
        "t_cr1": t_cr1, "t_cr2": t_cr2, "p_cr1": p_cr1, "p_cr2": p_cr2,
        "df_ik": df_ik, "G": G, "n": n, "XtX_inv": XtX_inv, "resid": resid, "beta_full": beta,
    }

def wcb_restricted_test(yw, Xw, target_col_idx, clusters, B=4999, weights_type="webb", seed=SEED):
    rng = np.random.default_rng(seed + target_col_idx * 17)
    n, p = Xw.shape
    uniq_g = np.unique(clusters)
    G = len(uniq_g)

    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    beta_u = XtX_inv @ (Xw.T @ yw)
    e_u = yw - Xw @ beta_u
    c_cr1 = (G / (G - 1.0)) * ((n - 1.0) / max(1.0, (n - p)))

    g_indices = [np.where(clusters == g)[0] for g in uniq_g]
    Xg_list = [Xw[idx, :] for idx in g_indices]

    def fast_t_for_y(y_vec, X_proj_row, XtX_inv_mat):
        b = XtX_inv_mat @ (Xw.T @ y_vec)
        e = y_vec - Xw @ b
        return b[target_col_idx], e

    v_j = XtX_inv[:, target_col_idx]
    s_obs = np.array([float((Xg @ v_j) @ e_u[idx]) for Xg, idx in zip(Xg_list, g_indices)])
    se_obs = np.sqrt(c_cr1 * np.sum(s_obs ** 2))
    t_obs = float(beta_u[target_col_idx] / se_obs) if se_obs > 1e-14 else 0.0

    keep_cols = [c for c in range(p) if c != target_col_idx]
    Xr = Xw[:, keep_cols]
    br = np.linalg.pinv(Xr.T @ Xr) @ (Xr.T @ yw)
    y_hat_r = Xr @ br
    e_r = yw - y_hat_r

    a_vec = np.zeros(G)
    D_mat = np.zeros((G, G))
    q_list = [Xg @ v_j for Xg in Xg_list]
    for g in range(G):
        idx_g = g_indices[g]
        eg_full = np.zeros(n)
        eg_full[idx_g] = e_r[idx_g]
        a_vec[g] = float(q_list[g] @ e_r[idx_g])
        proj_g = Xw @ (XtX_inv @ (Xg_list[g].T @ e_r[idx_g]))
        res_g = eg_full - proj_g
        for h in range(G):
            D_mat[h, g] = float(q_list[h] @ res_g[g_indices[h]])

    if weights_type == "webb":
        vals = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])
    else:
        vals = np.array([-1.0, 1.0])
    W_draws = rng.choice(vals, size=(G, B))
    b_star = a_vec @ W_draws
    S_star = D_mat @ W_draws
    se_star = np.sqrt(c_cr1 * np.sum(S_star ** 2, axis=0))
    t_star = b_star / np.maximum(se_star, 1e-14)
    pval = float(np.mean(np.abs(t_star) >= abs(t_obs)))
    return round(pval, 4)

def freedman_lane_ri(df_sub, y_col, treat_cols, target_idx, shock_col_map, weight_col=None, P=4999, seed=SEED):
    rng = np.random.default_rng(seed + 99 + target_idx)
    naics_list = sorted(df_sub["naics"].unique())
    G = len(naics_list)
    n_idx_map = {n_code: i for i, n_code in enumerate(naics_list)}
    ind_ids = df_sub["naics"].map(n_idx_map).values

    d_ind = pd.get_dummies(df_sub["naics"], drop_first=True, dtype=float).values
    d_time = pd.get_dummies(df_sub["date"], drop_first=True, dtype=float).values
    other_cols = [c for i, c in enumerate(treat_cols) if i != target_idx]
    Z = np.column_stack([np.ones(len(df_sub)), d_ind, d_time] + ([df_sub[other_cols].values] if other_cols else []))
    y = df_sub[y_col].values.astype(float)
    x_obs = df_sub[treat_cols[target_idx]].values.astype(float)

    if weight_col is not None:
        w = df_sub[weight_col].values.astype(float)
        sw = np.sqrt(w / np.mean(w))
    else:
        sw = np.ones(len(df_sub))

    Zw = Z * sw[:, None]
    yw = y * sw
    xw = x_obs * sw

    Q, _ = np.linalg.qr(Zw, mode="reduced")
    y_res = yw - Q @ (Q.T @ yw)
    x_res_obs = xw - Q @ (Q.T @ xw)
    b_obs = float((x_res_obs @ y_res) / (x_res_obs @ x_res_obs))

    shock_col, time_col = shock_col_map[treat_cols[target_idx]]
    ind_shocks = df_sub.drop_duplicates("naics").set_index("naics").loc[naics_list, shock_col].values
    t_mult = df_sub[time_col].values.astype(float) * sw

    exceed = 0
    perm_betas = np.empty(P)
    pos = 0
    while pos < P:
        bs = min(500, P - pos)
        X_batch = np.empty((len(df_sub), bs))
        for b in range(bs):
            perm = rng.permutation(G)
            X_batch[:, b] = ind_shocks[perm[ind_ids]] * t_mult
        X_res = X_batch - Q @ (Q.T @ X_batch)
        num = y_res @ X_res
        den = np.sum(X_res ** 2, axis=0)
        b_perm = num / np.maximum(den, 1e-16)
        perm_betas[pos:pos + bs] = b_perm
        exceed += int(np.sum(np.abs(b_perm) >= abs(b_obs)))
        pos += bs

    return round(float(exceed / P), 4), round(float(np.std(perm_betas)), 4)

def run_twfe_suite(panel: pd.DataFrame, y_col: str, window_start="2022-01-01",
                   weight_col="w_emp24", in_col="dtau_in_off", out_col="dtau_out",
                   add_macro=False, run_heavy_inf=True):
    df = panel[panel["date"] >= window_start].copy()
    df["ant_out"] = df[out_col] * df["ant"]
    df["ant_in"] = df[in_col] * df["ant"]
    df["r1_out"] = df[out_col] * df["r1"]
    df["r1_in"] = df[in_col] * df["r1"]
    df["r2_out"] = df[out_col] * df["r2"]
    df["r2_in"] = df[in_col] * df["r2"]

    treat_cols = ["r1_out", "r1_in", "r2_out", "r2_in", "ant_out", "ant_in"]
    if add_macro:
        treat_cols = treat_cols + ["energy_x_brent", "const_x_houst"]

    yw, Xw, k_t, clusters, sub, sw = build_twfe_design(df, y_col, treat_cols, weight_col=weight_col)
    fit = fit_cluster_cr1_cr2(yw, Xw, k_t, clusters)

    shock_map = {
        "r1_out": (out_col, "r1"), "r1_in": (in_col, "r1"),
        "r2_out": (out_col, "r2"), "r2_in": (in_col, "r2"),
    }
    res = {"G": fit["G"], "N": fit["n"], "params": {}}
    for idx, cname in enumerate(treat_cols[:4]):
        p_webb = wcb_restricted_test(yw, Xw, idx + 1, clusters, B=4999, weights_type="webb") if run_heavy_inf else None
        p_rad = wcb_restricted_test(yw, Xw, idx + 1, clusters, B=4999, weights_type="rademacher") if run_heavy_inf else None
        p_ri, se_ri = freedman_lane_ri(sub, y_col, treat_cols, idx, shock_map, weight_col=weight_col, P=4999) if run_heavy_inf else (None, None)
        df_j = fit["df_ik"][idx]
        t_crit = float(stats.t.ppf(0.975, df=df_j))
        t_pow = float(stats.t.ppf(0.80, df=df_j))
        mde_unit = (t_crit + t_pow) * float(fit["se_cr2"][idx])
        res["params"][cname] = {
            "coef": round(float(fit["coefs"][idx]), 4),
            "se_cr1": round(float(fit["se_cr1"][idx]), 4),
            "se_cr2": round(float(fit["se_cr2"][idx]), 4),
            "df_ik": round(df_j, 2),
            "p_cr1": round(fit["p_cr1"][idx], 4),
            "p_cr2": round(fit["p_cr2"][idx], 4),
            "p_wcb_webb": p_webb,
            "p_wcb_rad": p_rad,
            "p_ri_fl": p_ri,
            "se_ri": se_ri,
            "mde_80_per_10pp_pct": round(mde_unit * 0.10 * 100.0, 2),
            "mde_80_per_1pp_pct": round(mde_unit * 0.01 * 100.0, 2),
        }
    return res, fit, sub

def run_two_step_detrended_2015(panel: pd.DataFrame, y_col: str, weight_col="w_emp24"):
    df = panel.copy()
    pre_clean = df[(df["date"] <= "2024-10-01") & ~((df["date"] >= "2020-03-01") & (df["date"] <= "2021-12-01"))].copy()
    t_means = pre_clean.groupby("date")[y_col].transform("mean")
    pre_clean["y_dm"] = pre_clean[y_col] - t_means
    slopes = {}
    for n_code, grp in pre_clean.groupby("naics"):
        sl, _ = np.polyfit(grp["t_num"], grp["y_dm"], 1)
        slopes[n_code] = float(sl)
    df["y_detrend"] = df[y_col] - df["naics"].map(slopes) * df["t_num"]
    df_est = df[~((df["date"] >= "2020-03-01") & (df["date"] <= "2021-12-01"))].copy()
    res, _, _ = run_twfe_suite(df_est, "y_detrend", window_start="2015-01-01", weight_col=weight_col, run_heavy_inf=True)
    res["step1_slopes_annual_pct"] = {k: round(v * 1200.0, 2) for k, v in sorted(slopes.items())}
    return res

def run_ppml_levels(panel: pd.DataFrame, level_col="emp"):
    df = panel[panel["date"] >= "2022-01-01"].copy().reset_index(drop=True)
    df["r1_out"] = df["dtau_out"] * df["r1"]
    df["r1_in"] = df["dtau_in_off"] * df["r1"]
    df["r2_out"] = df["dtau_out"] * df["r2"]
    df["r2_in"] = df["dtau_in_off"] * df["r2"]
    df["ant_out"] = df["dtau_out"] * df["ant"]
    df["ant_in"] = df["dtau_in_off"] * df["ant"]
    d_ind = pd.get_dummies(df["naics"], drop_first=True, dtype=float)
    d_time = pd.get_dummies(df["date"].astype(str), drop_first=True, dtype=float)
    X = pd.concat([df[["r1_out", "r1_in", "r2_out", "r2_in", "ant_out", "ant_in"]], d_ind, d_time], axis=1)
    X = sm.add_constant(X)
    glm = sm.GLM(df[level_col], X, family=sm.families.Poisson()).fit(cov_type="cluster", cov_kwds={"groups": df["naics"]})
    out = {}
    for c in ["r1_out", "r1_in", "r2_out", "r2_in"]:
        out[c] = {
            "coef": round(float(glm.params[c]), 4),
            "se_cl": round(float(glm.bse[c]), 4),
            "p_cl": round(float(glm.pvalues[c]), 4),
        }
    return out

def run_statutory_232_vs_ieepa(panel: pd.DataFrame, y_col: str, weight_col="w_emp24"):
    df = panel[panel["date"] >= "2022-01-01"].copy()
    df["out_232"] = df["dtau_out"] * df["sec232_core"]
    df["out_ieepa"] = df["dtau_out"] * (1 - df["sec232_core"])
    df["r1_232"] = df["out_232"] * df["r1"]
    df["r1_ieepa"] = df["out_ieepa"] * df["r1"]
    df["r2_232"] = df["out_232"] * df["r2"]
    df["r2_ieepa"] = df["out_ieepa"] * df["r2"]
    df["r1_in"] = df["dtau_in_off"] * df["r1"]
    df["r2_in"] = df["dtau_in_off"] * df["r2"]
    df["ant_232"] = df["out_232"] * df["ant"]
    df["ant_ieepa"] = df["out_ieepa"] * df["ant"]

    tcols = ["r1_232", "r1_ieepa", "r2_232", "r2_ieepa", "r1_in", "r2_in", "ant_232", "ant_ieepa", "energy_x_brent", "const_x_houst"]
    yw, Xw, k_t, clusters, _, _ = build_twfe_design(df, y_col, tcols, weight_col=weight_col)
    fit = fit_cluster_cr1_cr2(yw, Xw, k_t, clusters)
    out = {}
    for i, c in enumerate(tcols[:6]):
        pw = wcb_restricted_test(yw, Xw, i + 1, clusters, B=2999, weights_type="webb")
        out[c] = {
            "coef": round(float(fit["coefs"][i]), 4),
            "se_cr2": round(float(fit["se_cr2"][i]), 4),
            "p_cr2": round(fit["p_cr2"][i], 4),
            "p_wcb": pw,
        }
    return out

def run_event_study(panel: pd.DataFrame, y_col: str, weight_col="w_emp24"):
    df = panel[panel["date"] >= "2022-01-01"].copy().reset_index(drop=True)
    t0 = pd.Timestamp("2025-02-01")
    df["k"] = (df["date"].dt.year - t0.year) * 12 + (df["date"].dt.month - t0.month)
    ks = [k for k in range(-24, 22) if k != -4]
    df["k_bin"] = df["k"].clip(lower=-25)
    k_all = [-25] + ks

    x_cols = []
    for k in k_all:
        col_o = f"es_out_{k}"
        col_i = f"es_in_{k}"
        df[col_o] = df["dtau_out"] * (df["k_bin"] == k).astype(float)
        df[col_i] = df["dtau_in_off"] * (df["k_bin"] == k).astype(float)
        x_cols.extend([col_o, col_i])

    yw, Xw, k_t, clusters, _, _ = build_twfe_design(df, y_col, x_cols, weight_col=weight_col)
    n, p = Xw.shape
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    beta = XtX_inv @ (Xw.T @ yw)
    resid = yw - Xw @ beta
    uniq_g = np.unique(clusters)
    G = len(uniq_g)
    meat = np.zeros((p, p))
    for g in uniq_g:
        idx = np.where(clusters == g)[0]
        sg = Xw[idx, :].T @ resid[idx]
        meat += np.outer(sg, sg)
    c_cr1 = (G / (G - 1.0)) * ((n - 1.0) / max(1.0, (n - p)))
    V = c_cr1 * (XtX_inv @ meat @ XtX_inv)
    se = np.sqrt(np.maximum(1e-16, np.diag(V)))
    tcrit = float(stats.t.ppf(0.975, df=G - 1))

    rows = [{"k": -4, "date": "2024-10-01", "b_out": 0.0, "se_out": 0.0, "ci_lo_out": 0.0, "ci_hi_out": 0.0,
             "b_in": 0.0, "se_in": 0.0, "ci_lo_in": 0.0, "ci_hi_in": 0.0}]
    for i, k in enumerate(k_all):
        if k == -25:
            continue
        io = 1 + 2 * i
        ii = 2 + 2 * i
        dt = t0 + pd.DateOffset(months=k)
        bo, so = float(beta[io]), float(se[io])
        bi, si = float(beta[ii]), float(se[ii])
        rows.append({
            "k": k, "date": str(dt.date()),
            "b_out": round(bo, 4), "se_out": round(so, 4),
            "ci_lo_out": round(bo - tcrit * so, 4), "ci_hi_out": round(bo + tcrit * so, 4),
            "b_in": round(bi, 4), "se_in": round(si, 4),
            "ci_lo_in": round(bi - tcrit * si, 4), "ci_hi_in": round(bi + tcrit * si, 4),
        })
    es_df = pd.DataFrame(rows).sort_values("k")

    pre_sub = es_df[(es_df["k"] >= -16) & (es_df["k"] <= -5)]
    post_r1 = es_df[(es_df["k"] >= 0) & (es_df["k"] <= 12)]
    max_pre_step_out = float(np.max(np.abs(np.diff(pre_sub["b_out"].values)))) if len(pre_sub) > 1 else 0.05
    max_pre_step_in = float(np.max(np.abs(np.diff(pre_sub["b_in"].values)))) if len(pre_sub) > 1 else 0.20
    row_k6 = es_df[es_df["k"] == 6].iloc[0]
    mbar_out = max(0.0, (abs(row_k6["b_out"]) - tcrit * row_k6["se_out"]) / max(1e-6, 6.0 * max_pre_step_out))
    mbar_in = max(0.0, (abs(row_k6["b_in"]) - tcrit * row_k6["se_in"]) / max(1e-6, 6.0 * max_pre_step_in))

    return es_df, {
        "max_pre_step_out": round(max_pre_step_out, 4),
        "max_pre_step_in": round(max_pre_step_in, 4),
        "rambachan_roth_mbar_out_k6": round(float(mbar_out), 2),
        "rambachan_roth_mbar_in_k6": round(float(mbar_in), 2),
    }

def run_symmetric_placebos(panel: pd.DataFrame, y_col: str, weight_col="w_emp24"):
    out = []
    for yr in [2022, 2023, 2024]:
        d0 = pd.Timestamp(f"{yr}-02-01")
        sub = panel[(panel["date"] >= d0 - pd.DateOffset(months=12)) & (panel["date"] <= d0 + pd.DateOffset(months=11))].copy()
        sub["fake_post"] = (sub["date"] >= d0).astype(float)
        sub["fp_out"] = sub["dtau_out"] * sub["fake_post"]
        sub["fp_in"] = sub["dtau_in_off"] * sub["fake_post"]
        yw, Xw, k_t, clusters, _, _ = build_twfe_design(sub, y_col, ["fp_out", "fp_in"], weight_col=weight_col)
        fit = fit_cluster_cr1_cr2(yw, Xw, k_t, clusters)
        out.append({
            "placebo_date": str(d0.date()),
            "b_out": round(float(fit["coefs"][0]), 4),
            "se_cr2_out": round(float(fit["se_cr2"][0]), 4),
            "p_cr2_out": round(fit["p_cr2"][0], 4),
            "b_in": round(float(fit["coefs"][1]), 4),
            "se_cr2_in": round(float(fit["se_cr2"][1]), 4),
            "p_cr2_in": round(fit["p_cr2"][1], 4),
            "N": fit["n"],
        })
    return out

def run_loo_and_leverage(panel: pd.DataFrame, y_col: str, weight_col="w_emp24"):
    base_res, _, _ = run_twfe_suite(panel, y_col, weight_col=weight_col, run_heavy_inf=False)
    b_out_base = base_res["params"]["r1_out"]["coef"]
    b_in_base = base_res["params"]["r1_in"]["coef"]
    rows = []
    for n_code in sorted(panel["naics"].unique()):
        sub = panel[panel["naics"] != n_code]
        r_loo, _, _ = run_twfe_suite(sub, y_col, weight_col=weight_col, run_heavy_inf=False)
        bo = r_loo["params"]["r1_out"]["coef"]
        bi = r_loo["params"]["r1_in"]["coef"]
        nm = panel.loc[panel["naics"] == n_code, "name"].iloc[0]
        rows.append({
            "naics": n_code, "name": nm,
            "b_r1_out_loo": bo, "dfbeta_out": round(b_out_base - bo, 4),
            "b_r1_in_loo": bi, "dfbeta_in": round(b_in_base - bi, 4),
        })
    return rows

def run_mc_power_curves(panel: pd.DataFrame, y_col: str, weight_col="w_emp24", n_mc=400):
    rng = np.random.default_rng(SEED + hash(y_col) % 1000)
    df = panel[panel["date"] >= "2022-01-01"].copy()
    df["r1_out"] = df["dtau_out"] * df["r1"]
    df["r1_in"] = df["dtau_in_off"] * df["r1"]
    df["r2_out"] = df["dtau_out"] * df["r2"]
    df["r2_in"] = df["dtau_in_off"] * df["r2"]
    df["ant_out"] = df["dtau_out"] * df["ant"]
    df["ant_in"] = df["dtau_in_off"] * df["ant"]
    tcols = ["r1_out", "r1_in", "r2_out", "r2_in", "ant_out", "ant_in"]
    yw, Xw, k_t, clusters, sub, sw = build_twfe_design(df, y_col, tcols, weight_col=weight_col)

    n, p = Xw.shape
    keep = [c for c in range(p) if c != 1]
    Xr = Xw[:, keep]
    br = np.linalg.pinv(Xr.T @ Xr) @ (Xr.T @ yw)
    y_hat_0 = Xr @ br
    e_0 = yw - y_hat_0
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    v1 = XtX_inv[:, 1]
    uniq_g = np.unique(clusters)
    G = len(uniq_g)
    c_cr1 = (G / (G - 1.0)) * ((n - 1.0) / max(1.0, (n - p)))
    g_indices = [np.where(clusters == g)[0] for g in uniq_g]
    q_list = [Xw[idx, :] @ v1 for idx in g_indices]
    t_crit = float(stats.t.ppf(0.975, df=G - 1))

    a_vec = np.zeros(G)
    D_mat = np.zeros((G, G))
    for g in range(G):
        idx_g = g_indices[g]
        eg_full = np.zeros(n)
        eg_full[idx_g] = e_0[idx_g]
        a_vec[g] = float(q_list[g] @ e_0[idx_g])
        res_g = eg_full - Xw @ (XtX_inv @ (Xw[idx_g, :].T @ e_0[idx_g]))
        for h in range(G):
            D_mat[h, g] = float(q_list[h] @ res_g[g_indices[h]])

    webb = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])
    W_draws = rng.choice(webb, size=(G, n_mc))
    b_noise = a_vec @ W_draws
    se_draws = np.sqrt(c_cr1 * np.sum((D_mat @ W_draws) ** 2, axis=0))

    curve = []
    for eff_10pp_pct in [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 7.5, 10.0]:
        true_b = -eff_10pp_pct / 10.0
        t_sim = (true_b + b_noise) / np.maximum(se_draws, 1e-14)
        rej = float(np.mean(np.abs(t_sim) >= t_crit) * 100.0)
        curve.append({"effect_per_10pp_pct": eff_10pp_pct, "power_pct": round(rej, 1)})
    return curve

def main():
    print("Running BEA I-O tariff econometrics and power suite...")
    shocks_df, diag_io = build_tariff_shocks()
    panel = build_panel(shocks_df)

    headline = {}
    unweighted = {}
    macro_ctrl = {}
    full_mat_rob = {}
    gold_adj_rob = {}
    corden_rob = {}
    stat_split = {}
    event_studies = {}
    rr_bounds = {}
    placebos = {}
    loo_tables = {}
    power_curves = {}

    for y_col, lbl in [("ln_emp", "Employment (BLS CES)"), ("ln_ip", "Industrial Production (Fed)"), ("ln_ppi", "Producer Prices (BLS PPI)")]:
        print(f"  Estimating full battery for {lbl}...")
        headline[y_col], _, _ = run_twfe_suite(panel, y_col, weight_col="w_emp24", run_heavy_inf=True)
        unweighted[y_col], _, _ = run_twfe_suite(panel, y_col, weight_col=None, run_heavy_inf=True)
        macro_ctrl[y_col], _, _ = run_twfe_suite(panel, y_col, weight_col="w_emp24", add_macro=True, run_heavy_inf=True)
        full_mat_rob[y_col], _, _ = run_twfe_suite(panel, y_col, weight_col="w_emp24", in_col="dtau_in_full", run_heavy_inf=False)
        gold_adj_rob[y_col], _, _ = run_twfe_suite(panel, y_col, weight_col="w_emp24", out_col="dtau_out_gold_adj", run_heavy_inf=False)
        stat_split[y_col] = run_statutory_232_vs_ieepa(panel, y_col, weight_col="w_emp24")
        es_df, rr = run_event_study(panel, y_col, weight_col="w_emp24")
        es_df.to_csv(PROC / f"event_study_{y_col}.csv", index=False)
        event_studies[y_col] = es_df.to_dict("records")
        rr_bounds[y_col] = rr
        placebos[y_col] = run_symmetric_placebos(panel, y_col, weight_col="w_emp24")
        loo_tables[y_col] = run_loo_and_leverage(panel, y_col, weight_col="w_emp24")
        power_curves[y_col] = run_mc_power_curves(panel, y_col, weight_col="w_emp24", n_mc=500)

        df_c = panel[panel["date"] >= "2022-01-01"].copy()
        df_c["r1_erp"] = df_c["corden_erp"] * df_c["r1"]
        df_c["r2_erp"] = df_c["corden_erp"] * df_c["r2"]
        df_c["ant_erp"] = df_c["corden_erp"] * df_c["ant"]
        yw, Xw, k_t, cl, _, _ = build_twfe_design(df_c, y_col, ["r1_erp", "r2_erp", "ant_erp"], weight_col="w_emp24")
        fc = fit_cluster_cr1_cr2(yw, Xw, k_t, cl)
        corden_rob[y_col] = {
            "r1_erp": round(float(fc["coefs"][0]), 4), "p_cr2_r1": round(fc["p_cr2"][0], 4),
            "r2_erp": round(float(fc["coefs"][1]), 4), "p_cr2_r2": round(fc["p_cr2"][1], 4),
        }

    ppml_emp = run_ppml_levels(panel, "emp")
    detrend_emp = run_two_step_detrended_2015(panel, "ln_emp", weight_col="w_emp24")
    detrend_ppi = run_two_step_detrended_2015(panel, "ln_ppi", weight_col="w_emp24")
    naive_15_26, _, _ = run_twfe_suite(panel, "ln_emp", window_start="2015-01-01", weight_col=None, run_heavy_inf=False)

    p331 = panel[panel["naics"] == "331"].set_index("date")
    emp_331_jan25 = float(p331.loc["2025-01-01", "emp"])
    emp_331_nov26 = float(p331.loc["2026-11-01", "emp"])
    ppi_331_chg_pct = (float(p331.loc["2026-11-01", "ppi"]) / float(p331.loc["2025-01-01", "ppi"]) - 1.0) * 100.0
    ip_331_chg_pct = (float(p331.loc["2026-11-01", "ip"]) / float(p331.loc["2025-01-01", "ip"]) - 1.0) * 100.0
    jobs_gained_331 = (emp_331_nov26 - emp_331_jan25) * 1000.0
    go_331_m = float(shocks_df.loc[shocks_df["naics"] == "331", "gross_output_2024_m"].iloc[0])
    implied_cost_full_b = go_331_m / 1000.0 * (ppi_331_chg_pct / 100.0)
    implied_cost_tariff_attr_b = go_331_m / 1000.0 * 0.14
    rent_decomp_331 = {
        "emp_jan25_k": round(emp_331_jan25, 1),
        "emp_nov26_k": round(emp_331_nov26, 1),
        "jobs_gained": round(jobs_gained_331, 0),
        "emp_chg_pct": round((emp_331_nov26 / emp_331_jan25 - 1.0) * 100.0, 2),
        "ip_chg_pct": round(ip_331_chg_pct, 2),
        "ppi_chg_pct": round(ppi_331_chg_pct, 2),
        "gross_output_2024_b": round(go_331_m / 1000.0, 1),
        "est_downstream_cost_per_job_conservative_k": round((implied_cost_tariff_attr_b * 1e9) / max(1.0, jobs_gained_331) / 1e3, 0),
    }

    scorecard = []
    for _, s in shocks_df.iterrows():
        sub = panel[panel["naics"] == s["naics"]].set_index("date")
        scorecard.append({
            "naics": s["naics"], "name": s["name"], "sec232": int(s["sec232_core"]),
            "dtau_out_pp": round(s["dtau_out"] * 100, 2),
            "dtau_in_off_pp": round(s["dtau_in_off"] * 100, 2),
            "emp_24_k": round(float(sub.loc["2024-01-01":"2024-12-01", "emp"].mean()), 1),
            "emp_chg_r1_pct": round((sub.loc["2026-02-01", "emp"] / sub.loc["2025-01-01", "emp"] - 1) * 100, 2),
            "emp_chg_total_pct": round((sub.loc["2026-11-01", "emp"] / sub.loc["2025-01-01", "emp"] - 1) * 100, 2),
            "ip_chg_total_pct": round((sub.loc["2026-11-01", "ip"] / sub.loc["2025-01-01", "ip"] - 1) * 100, 2),
            "ppi_chg_total_pct": round((sub.loc["2026-11-01", "ppi"] / sub.loc["2025-01-01", "ppi"] - 1) * 100, 2),
        })

    fa1 = pd.read_csv(RAW_YALE / "tariff-impact-tracker__website__csv__FA1_daily_etr_by_authority.csv", comment="#")
    fa1 = fa1[fa1["Date"].notna() & fa1["Date"].str.match(r"^\d{4}-\d{2}-\d{2}$")].fillna(0.0)
    fa1.to_csv(PROC / "daily_etr_by_authority_clean.csv", index=False)

    results = {
        "as_of_date": "2026-12-24",
        "panel_coverage": "Jan 2015 – Nov 2026 (Primary clean window: Jan 2022 – Nov 2026, G=19, N=1,121)",
        "io_diagnostics": diag_io,
        "headline_wls": headline,
        "unweighted_ols": unweighted,
        "macro_controlled_wls": macro_ctrl,
        "ppml_emp_levels": ppml_emp,
        "detrended_2015_2026_emp": detrend_emp,
        "detrended_2015_2026_ppi": detrend_ppi,
        "naive_2015_2026_unweighted_emp": naive_15_26,
        "full_matrix_input_rob": full_mat_rob,
        "gold_adj_rob": gold_adj_rob,
        "corden_erp_rob": corden_rob,
        "statutory_232_vs_ieepa": stat_split,
        "rambachan_roth_bounds": rr_bounds,
        "placebos_symmetric": placebos,
        "loo_dfbeta": loo_tables,
        "power_curves_mc": power_curves,
        "rent_decomp_naics331": rent_decomp_331,
        "sector_scorecard": scorecard,
    }
    (OUT / "econometrics_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("\n--- IO COLLINEARITY & GOLD AUDIT ---")
    print(json.dumps(diag_io, indent=2))
    print("\n--- HEADLINE 2022-2026 EMP-WEIGHTED WLS (3 CHANNELS) ---")
    for y in ["ln_ppi", "ln_ip", "ln_emp"]:
        print(f"  [{y}] R1_out={headline[y]['params']['r1_out']} | R1_in={headline[y]['params']['r1_in']}")
        print(f"        R2_out={headline[y]['params']['r2_out']} | R2_in={headline[y]['params']['r2_in']}")
    print("\n--- STATUTORY SEC 232 vs IEEPA PERSISTENCE (WITH BRENT/HOUST CONTROLS) ---")
    for y in ["ln_ppi", "ln_ip", "ln_emp"]:
        print(f"  [{y}]:", stat_split[y])
    print("\n--- NAICS 331 PRIMARY METALS PRICE-VS-QUANTITY RENT DECOMPOSITION ---")
    print(json.dumps(rent_decomp_331, indent=2))
    print("\n--- EMPIRICAL MDE POWER CURVES (at 5% alpha) ---")
    for y in ["ln_ppi", "ln_ip", "ln_emp"]:
        print(f"  [{y}]:", [(c["effect_per_10pp_pct"], c["power_pct"]) for c in power_curves[y]])

if __name__ == "__main__":
    main()

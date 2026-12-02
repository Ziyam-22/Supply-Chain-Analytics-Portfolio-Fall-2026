"""scenario_m4.py -- Step 8 and Section 4: baseline vs improved sourcing decision under five scenarios, plus break-even (reversal) analysis.
Annualised on the last twelve months (Dec 2025 - Nov 2026) of the synthetic dataset. ALL parameters in PARAMS are ASSUMED (low/base/high) unless noted.
Usage: python scenario_m4.py <data_dir> <bom_dir> <out_dir>
"""
import sys, math, copy
import numpy as np, pandas as pd
from scipy.stats import norm

D, B, O = sys.argv[1], sys.argv[2], sys.argv[3]
rd = lambda n: pd.read_csv(f"{D}/{n}.csv")
dt = pd.to_datetime
AS_OF = pd.Timestamp("2026-11-30")
f = rd("p2p_po_line_fact"); gl = rd("grn_lines"); cn = rd("credit_debit_notes"); il = rd("invoice_lines"); ncr = rd("ncr_cases"); cons = rd("material_consumption_monthly"); bom = pd.read_csv(f"{B}/bom_lines.csv").set_index("component_id")
scm = pd.read_csv(f"{B}/supplier_category_map.csv")
ok = f[(f.line_status != "CANCELLED") & (dt(f.po_issue_date) > AS_OF - pd.DateOffset(years=1))].copy()
first = gl.groupby("po_line_id").grn_date.min().rename("first_grn"); ok = ok.merge(first, on="po_line_id", how="left")
ok["lead_days"] = (dt(ok.first_grn) - dt(ok.po_issue_date)).dt.days
LTM_MONTHS = [f"{y}-{m:02d}" for y, m in [(2025, 12)] + [(2026, k) for k in range(1, 12)]]
packs_ltm = cons[cons.month.isin(LTM_MONTHS)].drop_duplicates("month").finished_packs_produced.sum()

PARAMS = dict(
    margin_per_pack=22.09,         # PKR: ex-factory 55 (REAL anchor E8 x assumption) minus BOM material cost 32.91 (DERIVED); contribution before conversion cost -> ASSUMED
    op_days=330, cv_daily=0.35,    # M2 coefficient of variation (carried over, DERIVED from M2)
    hold_rate=0.25, order_cost=2500.0,                   # M2 values
    z_policy={"CRITICAL": 3.09, "HIGH": 2.576, "MEDIUM": 1.96, "LOW": 1.645},   # cycle service levels 99.9/99.5/97.5/95%
    ncr_admin_cost=25000.0, rej_unrecovered=0.10, rej_expedite=0.08,
    # improved decision levers
    dual_share=0.20, dual_premium=0.05, dual_qual_cost=1.5e6, ramp_days=21, ramp_alt_share=0.5, sigmaL_cut=0.20,
    compliance_gain=0.60, invoice_recovery=0.70, hedge_ratio=0.50, hedge_cost=0.012, local_shift=0.25, local_premium=0.03,
    quality_cut=0.35, quality_prog_cost=6.0e6, extra_cover_days=10, price_lock_share=0.60, price_lock_fraction_of_year=0.5, price_lock_premium=0.01,
    # outage assumptions (probability per year, duration days) for critical suppliers
    outages={"SUP-005": (0.08, 45), "SUP-001": (0.04, 21), "SUP-003": (0.10, 30), "SUP-002": (0.06, 14)},
)
BOMMAT = ["RM-002", "RM-003", "RM-004", "RM-005", "RM-006", "RM-007", "PK-001", "PK-002", "PK-003", "PK-004"]


def base_inputs():
    rows = {}
    for m in BOMMAT:
        g = ok[(ok.material_id == m) | (ok.material_id == {"RM-002": "RM-002A", "RM-003": "RM-003A", "RM-005": "RM-005A", "RM-007": "RM-007A"}.get(m, "__"))]
        gm = g[g.material_id == m]
        qty = g.ordered_qty.sum(); spend = g.ordered_value_net_PKR.sum()
        upk = float(bom.loc[m, "gross_usage"]) * (float(bom.loc[m, "conversion_factor"]) if m != "PK-001" else 1.0)
        d_day = packs_ltm * upk / PARAMS["op_days"]
        pool = scm[scm.material_id == m]
        rows[m] = dict(material=m, name=bom.loc[m, "component_name"], qty=qty, spend=spend, price=spend / qty, upk=upk, d_day=d_day, lead=gm.lead_days.mean(), lead_sd=gm.lead_days.std(), crit=bom.loc[m, "criticality"],
                       sole=int(len(pool) == 1), n_sup=len(pool), top_supplier=pool.sort_values("volume_share", ascending=False).supplier_id.iloc[0], top_share=float(pool.volume_share.max()),
                       usd_share=float(g[g.currency == "USD"].ordered_value_net_PKR.sum() / spend) if spend else 0.0, lines=len(g))
    return rows


BASE = base_inputs()
tot_spend = ok.ordered_value_net_PKR.sum()
usd_spend = ok[ok.currency == "USD"].ordered_value_net_PKR.sum()
mav_prem = ok.maverick_premium_PKR.sum()
miss_disc = ok.leakage_missed_discount_PKR.sum(); overbill = (il.merge(ok[["po_line_id"]], on="po_line_id").pipe(lambda x: (x[x.duplicate_flag == 0].eval("(unit_price_ccy - po_unit_price_ccy).clip(lower=0) * billed_qty * fx_rate")).sum()))
rec = cn[(cn.note_type == "CREDIT") & cn.reason_code.isin(["PRICE_CORRECTION", "DISCOUNT_RECOVERY"]) & cn.po_line_id.isin(ok.po_line_id)].total_PKR.sum()
unrec_leak = max(0.0, miss_disc + overbill - rec)
rej_val = (ok.rejected_qty * ok.unit_price_PKR).sum(); n_ncr = int(ok.n_ncr.sum())
direct_spend = ok[ok.category_group.isin(["Direct materials", "Packaging"])].ordered_value_net_PKR.sum()
SPEND_M = {m: BASE[m]["spend"] for m in BASE}


def lfun(z): return norm.pdf(z) - z * (1 - norm.cdf(z))


def policy(m, P, lead_mult=1.0, sigma_mult=1.0, dual=False, extra_cover=0.0):
    """returns dict of inventory metrics for material m. Safety stock is set at the BASELINE lead-time statistics and held fixed unless recomputed (improved)."""
    b = BASE[m]; d = b["d_day"]; cv = P["cv_daily"]
    z = P["z_policy"][b["crit"]]
    L0, sL0 = b["lead"], b["lead_sd"]
    sig_dlt0 = math.sqrt(L0 * (cv * d) ** 2 + (d * sL0) ** 2)
    ss = z * sig_dlt0 + extra_cover * d
    sL_scn = sL0 * sigma_mult * ((1 - P["sigmaL_cut"]) if dual else 1.0)
    L = L0 * lead_mult
    sig_dlt = math.sqrt(L * (cv * d) ** 2 + (d * sL_scn) ** 2)
    zz = ss / sig_dlt
    annual_units = d * P["op_days"]
    eoq = math.sqrt(2 * annual_units * P["order_cost"] / (P["hold_rate"] * b["price"]))
    cycles = annual_units / eoq
    short_units = cycles * sig_dlt * lfun(zz)
    lost_days = short_units / d
    cover_days = ss / d + 0.5 * eoq / d
    avg_inv_val = (ss + 0.5 * eoq) * b["price"]
    return dict(ss=ss, lost_days=lost_days, cover_days=cover_days, avg_inv_val=avg_inv_val, eoq=eoq, cycles=cycles)


def outage_lost_days(m, T, P, dual, extra_cover=0.0, cover_days=None):
    """production days lost when the main supplier of m fails for T days (share f of supply). dual => alternate supplier qualified."""
    b = BASE[m]
    f_share = 1.0 if b["sole"] else b["top_share"]
    cover = cover_days
    start = max(0.0, cover)
    if T <= start: return 0.0
    if not dual:
        return (T - start) * f_share
    # alternate: dual_share immediately, ramps to ramp_alt_share after ramp_days
    uncovered = T - start
    r = P["ramp_days"]
    short1 = f_share * (1 - P["dual_share"]) if b["sole"] else f_share * (1 - min(1, P["dual_share"] * 2))
    short2 = f_share * (1 - P["ramp_alt_share"]) if b["sole"] else 0.0
    return min(uncovered, r) * short1 + max(0.0, uncovered - r) * short2


def evaluate(P, scenario, improved, realised_failure=None):
    """annual total procurement cost (PKR) and service metrics for one scenario and decision."""
    sc = scenario
    fx_up = 0.15 if sc == "S2_FX+15" else 0.0
    mat_up = 0.12 if sc == "S3_Material+12" else 0.0
    def_mult = 2.0 if sc == "S4_Defects x2" else 1.0
    lead_mult = 1.25 if sc == "S5_LeadTime+25" else 1.0
    spend = tot_spend
    notes = {}
    # ---- price effects
    spend_usd = usd_spend
    fx_cost = spend_usd * fx_up
    hedge_cost = 0.0; local_extra = 0.0
    if improved:
        fx_cost = fx_cost * (1 - P["hedge_ratio"])
        hedge_cost = spend_usd * P["hedge_ratio"] * P["hedge_cost"]
        # shift part of imported pulp to local alternates at a premium
        pulp_usd = ok[(ok.currency == "USD") & ok.material_id.isin(["RM-003", "RM-003A"])].ordered_value_net_PKR.sum()
        moved = pulp_usd * P["local_shift"]
        fx_cost -= moved * fx_up * (1 - P["hedge_ratio"]); local_extra = moved * P["local_premium"]
    mat_cost = direct_spend * mat_up
    lock_prem = 0.0
    if improved and mat_up > 0:
        locked = direct_spend * P["price_lock_share"]
        mat_cost = direct_spend * mat_up - locked * mat_up * P["price_lock_fraction_of_year"]
        lock_prem = locked * P["price_lock_premium"]
    # ---- leakage
    maverick = mav_prem * (1 - (P["compliance_gain"] if improved else 0.0)) * (1 + mat_up)
    unrec = unrec_leak * (1 - (P["invoice_recovery"] if improved else 0.0))
    # ---- quality
    dm = def_mult * ((1 - P["quality_cut"]) if improved else 1.0)
    quality = rej_val * dm * (P["rej_unrecovered"] + P["rej_expedite"]) + n_ncr * dm * P["ncr_admin_cost"]
    # ---- inventory, shortages and outages
    hold = 0.0; lost_days_short = 0.0; per_mat = {}
    for m in BASE:
        b = BASE[m]
        dual = improved and (m in ("RM-006", "RM-007") or b["sole"])
        extra = P["extra_cover_days"] if improved and (b["sole"] and b["crit"] in ("CRITICAL", "HIGH")) else 0.0
        pol = policy(m, P, lead_mult=lead_mult, sigma_mult=(1.0), dual=dual, extra_cover=extra)
        if improved and lead_mult > 1:                                    # improved decision re-sets safety stock to the new lead-time statistics
            z = P["z_policy"][b["crit"]]; cv = P["cv_daily"]; d = b["d_day"]
            sig = math.sqrt(b["lead"] * lead_mult * (cv * d) ** 2 + (d * b["lead_sd"] * lead_mult * ((1 - P["sigmaL_cut"]) if dual else 1)) ** 2)
            pol["ss"] = z * sig + extra * d; pol["lost_days"] = 0.0
            pol["avg_inv_val"] = (pol["ss"] + 0.5 * pol["eoq"]) * b["price"]; pol["cover_days"] = pol["ss"] / d + 0.5 * pol["eoq"] / d
        hold += pol["avg_inv_val"] * P["hold_rate"]
        lost_days_short += pol["lost_days"]
        per_mat[m] = pol
    # outages: realised scenario failure or expected value of baseline outage assumptions
    outage_days = 0.0; fail_note = ""
    for sup, (p, T) in P["outages"].items():
        mats = [m for m in BASE if BASE[m]["top_supplier"] == sup or (sup == "SUP-005" and m in ("RM-006",)) or (sup == "SUP-001" and m == "PK-001")]
        mats = [m for m in set(mats) if BASE[m]["top_supplier"] == sup]
        for m in mats:
            dual = improved and (BASE[m]["sole"] or m in ("RM-006", "RM-007"))
            extra = P["extra_cover_days"] if improved and (BASE[m]["sole"] and BASE[m]["crit"] in ("CRITICAL", "HIGH")) else 0.0
            cover = per_mat[m]["cover_days"]
            prob = 1.0 if (sc == "S1_SupplierFailure" and sup == "SUP-005") else (0.0 if sc == "S1_SupplierFailure" else p)
            if sc == "S1_SupplierFailure" and sup != "SUP-005": prob = p
            outage_days += prob * outage_lost_days(m, T, P, dual, extra, cover)
    lost_days = lost_days_short + outage_days
    packs_day = packs_ltm / P["op_days"]
    lost_cost = lost_days * packs_day * P["margin_per_pack"]
    # ---- programme costs (improved)
    prog = 0.0
    if improved:
        prog = P["dual_qual_cost"] / 3 + P["quality_prog_cost"] + spend * 0.0
        prem = sum(BASE[m]["spend"] * P["dual_share"] * P["dual_premium"] for m in BASE if BASE[m]["sole"] and m != "PK-001") + 0.0
        prog += prem
    total = spend + fx_cost + mat_cost + maverick + unrec + quality + hold + lost_cost + prog + hedge_cost + local_extra + lock_prem
    comp = dict(spend_ex_tax=spend, fx_cost=fx_cost, material_cost_increase=mat_cost, maverick_premium=maverick, unrecovered_invoice_leakage=unrec, quality_cost=quality, holding_cost=hold,
                lost_production_cost=lost_cost, programme_and_hedge_cost=prog + hedge_cost + local_extra + lock_prem)
    return dict(total=total, lost_days=lost_days, availability_pct=100 * (1 - lost_days / P["op_days"]), **comp)


SCEN = ["S0_Base", "S1_SupplierFailure", "S2_FX+15", "S3_Material+12", "S4_Defects x2", "S5_LeadTime+25"]
rows = []
for s in SCEN:
    b = evaluate(PARAMS, s, False); i = evaluate(PARAMS, s, True)
    for name, r in (("Baseline (current practice)", b), ("Improved decision package", i)):
        rows.append(dict(scenario=s, decision=name, **{k: round(v / 1e6, 3) if k not in ("lost_days", "availability_pct") else round(v, 3) for k, v in r.items() if k != "total"},
                         total_procurement_cost_PKR_M=round(r["total"] / 1e6, 3)))
res = pd.DataFrame(rows)
b0 = res[res.decision.str.startswith("Baseline")].set_index("scenario").total_procurement_cost_PKR_M
res["saving_vs_baseline_PKR_M"] = res.apply(lambda r: round(b0[r.scenario] - r.total_procurement_cost_PKR_M, 3), axis=1)
res.to_csv(f"{O}/scenario_results.csv", index=False)
pd.set_option("display.width", 250, "display.max_columns", 30)
print(res[["scenario", "decision", "spend_ex_tax", "fx_cost", "quality_cost", "holding_cost", "lost_production_cost", "programme_and_hedge_cost", "total_procurement_cost_PKR_M", "lost_days", "availability_pct", "saving_vs_baseline_PKR_M"]].to_string())

# ---- decision metric for break-even: expected annual net benefit in the base world (S0, with probability-weighted outages)
def benefit(P): return (evaluate(P, "S0_Base", False)["total"] - evaluate(P, "S0_Base", True)["total"]) / 1e6


def with_(**kw):
    P = copy.deepcopy(PARAMS)
    for k, v in kw.items():
        if k == "outage_scale":
            P["outages"] = {s: (min(1.0, p * v), T) for s, (p, T) in PARAMS["outages"].items()}
        elif k == "outage_days_scale":
            P["outages"] = {s: (p, T * v) for s, (p, T) in PARAMS["outages"].items()}
        else: P[k] = v
    return P


base_b = benefit(PARAMS)
TESTS = [("Outage probability (x of base 4-10%/yr)", "outage_scale", 0.0, 0.5, 1.0, 2.0, 3.0), ("Outage duration (x of base 14-45 days)", "outage_days_scale", 0.25, 0.5, 1.0, 2.0, 3.0),
         ("Lost contribution per pack (PKR)", "margin_per_pack", 5.0, 11.0, 22.09, 33.0, 44.0), ("Maverick spend captured by compliance (share of premium)", "compliance_gain", 0.0, 0.3, 0.6, 0.8, 1.0),
         ("Second-source price premium (%)", "dual_premium", 0.0, 0.05, 0.05, 0.15, 0.30), ("Quality programme cost (PKR/yr)", "quality_prog_cost", 0.0, 3e6, 6e6, 12e6, 24e6),
         ("Invoice-leakage recovery rate", "invoice_recovery", 0.0, 0.35, 0.70, 0.9, 1.0), ("Quality defect reduction achieved", "quality_cut", 0.0, 0.15, 0.35, 0.5, 0.7),
         ("Safety-stock top-up days (critical sole-source)", "extra_cover_days", 0.0, 5, 10, 20, 40), ("Holding cost rate", "hold_rate", 0.10, 0.18, 0.25, 0.35, 0.5)]
srows = []
for name, key, *vals in TESTS:
    out = [benefit(with_(**{key: v})) for v in vals]
    # break-even by bisection over the tested range if sign changes
    lo, hi = vals[0], vals[-1]; flo, fhi = out[0], out[-1]; be = np.nan
    if flo * fhi < 0:
        a, b_ = lo, hi
        for _ in range(60):
            mid = (a + b_) / 2; fm = benefit(with_(**{key: mid}))
            if fm * flo > 0: a = mid
            else: b_ = mid
        be = (a + b_) / 2
    srows.append(dict(assumption=name, parameter=key, low_value=vals[0], base_value=PARAMS.get(key, 1.0) if key not in ("outage_scale", "outage_days_scale") else 1.0, high_value=vals[-1], benefit_at_low_PKR_M=round(out[0], 2),
                      benefit_at_base_PKR_M=round(base_b, 2), benefit_at_high_PKR_M=round(out[-1], 2), swing_PKR_M=round(max(out) - min(out), 2), break_even_value=None if np.isnan(be) else round(be, 4),
                      reverses_recommendation="YES within tested range" if flo * fhi < 0 or min(out) < 0 else "no"))
sens = pd.DataFrame(srows).sort_values("swing_PKR_M", ascending=False)
sens.to_csv(f"{O}/sensitivity_reversal.csv", index=False)
print("\nBase annual net benefit of improved decision (PKR M):", round(base_b, 2)); print(sens[["assumption", "benefit_at_low_PKR_M", "benefit_at_high_PKR_M", "swing_PKR_M", "break_even_value", "reverses_recommendation"]].to_string())
# inputs table for documentation
pd.DataFrame(BASE).T.round(3).to_csv(f"{O}/scenario_inputs_by_material.csv", index=False)
pd.DataFrame([dict(parameter=k, value=str(v)) for k, v in PARAMS.items()]).to_csv(f"{O}/scenario_parameters.csv", index=False)
print("LTM spend net PKR M", round(tot_spend / 1e6, 1), "USD spend", round(usd_spend / 1e6, 1), "maverick", round(mav_prem / 1e6, 1), "unrecovered leakage", round(unrec_leak / 1e6, 1), "rejected value", round(rej_val / 1e6, 2), "NCR", n_ncr)

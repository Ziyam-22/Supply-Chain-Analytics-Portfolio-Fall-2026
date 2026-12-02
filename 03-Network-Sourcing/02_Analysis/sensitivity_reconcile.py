"""Reconciliation of as-is model freight to 2026 shipments, and top-five assumption sensitivity.  Usage: python sensitivity_reconcile.py <data_dir> <out_dir>"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import sys, pandas as pd
from network_model import Data, Inp, as_is, optimise
dd, od = sys.argv[1], sys.argv[2]
D = Data(dd)
# ---- reconciliation (Jan-Nov 2026 actuals; Dec is projected/open)
s = D.ship.copy(); s["m"] = s.dispatch_date.str[:7]
act = s[(s.m >= "2026-01") & (s.m <= "2026-11")]
base = as_is(Inp(D))
rows = []
for tier, key in (("PLANT_DC", "freight_plant_dc"), ("DC_ZONE", "freight_dc_zone")):
    a = act[act.tier == tier]
    mod = sum(v * (base_c) for v, base_c in [(0, 0)])
    qty_a = a.quantity_shipped_shippers.sum(); fr_a = a.freight_PKR.sum()
    inp = Inp(D)
    if tier == "PLANT_DC":
        fr_m = sum(v * inp.c1[(p, j, m)] for (p, j, m), v in base["x"].items() if m <= 10); q_m = sum(v for (p, j, m), v in base["x"].items() if m <= 10)
    else:
        fr_m = sum(v * inp.c2[(j, z, m)] for (j, z, m), v in base["f"].items() if m <= 10); q_m = sum(v for (j, z, m), v in base["f"].items() if m <= 10)
    rows.append(dict(tier=tier, period="Jan-Nov 2026", shipments_qty=qty_a, model_qty=round(q_m), qty_gap_pct=round(100 * (q_m / qty_a - 1), 2),
                     shipments_freight_PKR=fr_a, model_freight_PKR=round(fr_m), freight_gap_pct=round(100 * (fr_m / fr_a - 1), 2),
                     shipments_PKR_per_shipper=round(fr_a / qty_a, 2), model_PKR_per_shipper=round(fr_m / q_m, 2)))
pd.DataFrame(rows).to_csv(f"{od}/reconciliation.csv", index=False)
print(pd.DataFrame(rows).T)
# ---- sensitivity
def run(**kw):
    i = Inp(D, **kw); a = as_is(i); m = optimise(i, "MILP-multi"); sg = optimise(i, "MILP-single")
    return a, m, sg
a0, m0, s0 = run()
base_set = set(m0["open"])
tests = [("A1 Road freight rate", "rate_factor", 0.8, 1.2), ("A2 DC fixed (lease/labour) cost", "dc_fixed_factor", 0.7, 1.3),
         ("A3 Road circuity factor", "circuity", 1.15, 1.45), ("A4 Truck daily range (service window)", "km_per_day", 250.0, 450.0),
         ("A5 DC handling cost", "handling_factor", 0.7, 1.3)]
out = [dict(assumption="BASE", setting="-", asis_cost=a0["operating_cost"], milp_multi_cost=m0["operating_cost"], saving_PKR=a0["operating_cost"] - m0["operating_cost"],
            saving_pct=100 * (1 - m0["operating_cost"] / a0["operating_cost"]), n_open=len(m0["open"]), open_set=";".join(m0["open"]), unmet=m0["unmet_shippers"],
            single_source_saving_PKR=a0["operating_cost"] - s0["operating_cost"], reverses_recommendation="-")]
for name, k, lo, hi in tests:
    for v in (lo, hi):
        a, m, sg = run(**{k: v})
        sav = a["operating_cost"] - m["operating_cost"]
        rev = (sav <= 0) or (set(m["open"]) != base_set)
        out.append(dict(assumption=name, setting=f"{k}={v}", asis_cost=a["operating_cost"], milp_multi_cost=m["operating_cost"], saving_PKR=sav,
                        saving_pct=100 * sav / a["operating_cost"], n_open=len(m["open"]), open_set=";".join(m["open"]), unmet=m["unmet_shippers"],
                        single_source_saving_PKR=a["operating_cost"] - sg["operating_cost"],
                        reverses_recommendation=("YES: saving<=0" if sav <= 0 else "CHANGES DC SET" if set(m["open"]) != base_set else "no")))
r = pd.DataFrame(out).round(3); r.to_csv(f"{od}/sensitivity_top5.csv", index=False)
print(r[["assumption", "setting", "saving_PKR", "saving_pct", "n_open", "reverses_recommendation"]].to_string())

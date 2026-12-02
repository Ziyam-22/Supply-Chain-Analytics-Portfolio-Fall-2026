"""
network_model.py -- Milestone 3, Steps 3-5 and 7: as-is baseline, transportation LP, location-allocation MILP
=========================================================================================================
Solver: SciPy HiGHS (scipy.optimize.linprog for the LP, scipy.optimize.milp for the MILPs).  PuLP / OR-Tools were NOT
available in the build environment, so no PuLP results are claimed.

Planning basis: calendar year 2026, 12 monthly periods, unit = shippers (27 packs). Annual open/close decisions for DCs,
monthly flows plant -> DC -> zone.  All inputs come from ../01_Data/*.csv (synthetic) -- illustrative model, not company data.

Usage (as a module): from network_model import *   |  as a script: python network_model.py <data_dir> <out_dir>
"""
import math
import sys
import numpy as np
import pandas as pd
from scipy.optimize import linprog, milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix

SHIPPER_T = (27 * 0.218 + 0.10) / 1000.0        # tonnes per shipper (ASSUMED A05)
BASE_TKM = 10_000 / 1_200                       # PKR per tonne-km, large truck, diesel base (DERIVED E6)
PASS_THRU = 0.73                                # fuel pass-through (DERIVED E6)
SHIPPERS_PER_PALLET = 60
TRUCKS = {"S": (4, 2.2, 3000), "M": (10, 1.5, 5000), "L": (24, 1.0, 12000), "XL": (32, 0.9, 15000)}   # pallets, mult, min charge
BIGM_UNMET = 5000.0                             # solver penalty per unserved shipper (forces service when feasible)
LOST_MARGIN = 55.0 * 27                          # PKR per unserved shipper = lost ex-factory revenue (production cost of unserved volume is already excluded from operating cost)
AMORT_YEARS = 5


class Data:
    def __init__(self, d):
        rd = lambda n: pd.read_csv(f"{d}/{n}.csv")
        self.nodes, self.dem, self.sup = rd("nodes"), rd("demand_monthly"), rd("supply")
        self.lanes, self.dcc, self.ip, self.fuel = rd("lanes_and_distances"), rd("dc_costs"), rd("inventory_params"), rd("fuel_index_monthly")
        self.con, self.ship = rd("constraints"), rd("shipments")
        self.P = ["P01", "P02"]
        self.J = list(self.dcc.dc_id)
        self.Z = sorted(self.nodes[self.nodes.node_type == "ZONE"].node_id)
        self.M = [f"2026-{m:02d}" for m in range(1, 13)]
        self.xy = {r.node_id: (r.lat, r.lon) for r in self.nodes.itertuples()}
        self.maxdays = {r.scope: int(r.value) for r in self.con[self.con.constraint_type == "SERVICE_TIME"].itertuples()}
        self.asis_dc = {r.dest_id: r.origin_id for r in self.lanes[(self.lanes.tier == "DC_ZONE") & (self.lanes.baseline_lane_flag == 1)].itertuples()}
        dm = self.dem[self.dem.month.isin(self.M)].pivot(index="zone_id", columns="month", values="unconstrained_demand_shippers")
        self.D0 = dm.loc[self.Z, self.M].values.astype(float)                       # [z, m]
        s26 = self.sup[self.sup.month.isin(self.M)]
        self.cap0 = {p: s26[s26.plant_id == p].set_index("month").loc[self.M, "dispatch_capacity_shippers"].values.astype(float) for p in self.P}
        self.minc0 = {p: s26[s26.plant_id == p].set_index("month").loc[self.M, "min_commitment_shippers"].values.astype(float) for p in self.P}
        self.varc = {p: float(s26[s26.plant_id == p].variable_cost_PKR_per_shipper.iloc[0]) for p in self.P}
        c = self.dcc.set_index("dc_id")
        self.exist = [j for j in self.J if c.loc[j, "status"] == "EXISTING"]
        self.cand = [j for j in self.J if c.loc[j, "status"] != "EXISTING"]
        self.dccap = c.throughput_capacity_shippers_per_month.astype(float).to_dict()
        self.fixed_y = (c.fixed_monthly_cost_PKR * 12).astype(float).to_dict()
        self.capex_y = (c.setup_capex_PKR / AMORT_YEARS).astype(float).to_dict()
        self.exit_y = (c.exit_cost_PKR / AMORT_YEARS).astype(float).to_dict()
        self.handl = c.handling_cost_PKR_per_shipper.astype(float).to_dict()
        ip = self.ip.set_index("dc_id")
        cover = (ip.safety_stock_shippers + 0.5 * ip.order_qty_shippers) / ip.avg_daily_demand_shippers
        self.hold = (cover * 32.91 * 27 * 0.25 / 365).to_dict()                       # PKR per annual shipper through DC (M2 link)
        self.restricted = {(r.origin_id, r.dest_id) for r in self.lanes[(self.lanes.tier == "PLANT_DC") & (self.lanes.feasible_lane == 0)].itertuples()}
        self.fmult0 = self.fuel.set_index("month").loc[self.M, "fuel_index"].values.astype(float)


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def trip_ps(km, mult_m, tier, rate_factor):
    """Expected freight per shipper on a lane for the as-is truck mix (matches generator logic)."""
    if tier == 1:
        mix, lf = [("L", .35), ("XL", .65)], 0.889
    else:
        lf = 0.80
        mix = ([("S", .85), ("M", .15)] if km <= 100 else [("S", .75), ("M", .25)] if km <= 300 else [("S", .2), ("M", .4), ("L", .4)])
    tc = tq = 0.0
    for t, p in mix:
        pal, mu, mn = TRUCKS[t]
        q = pal * SHIPPERS_PER_PALLET * lf
        tc += p * max(mn, BASE_TKM * rate_factor * SHIPPER_T * mu * km * q * mult_m)
        tq += p * q
    return tc / tq


class Inp:
    """Scenario/parameter-specific numeric inputs."""
    def __init__(self, D, **kw):
        self.D = D
        self.circuity = kw.get("circuity", 1.30)
        self.km_day = kw.get("km_per_day", 350.0)
        self.rate_factor = kw.get("rate_factor", 1.0)
        self.fuel_scale = kw.get("fuel_scale", 1.0)
        self.demand_scale = kw.get("demand_scale", 1.0)
        self.dcfix = kw.get("dc_fixed_factor", 1.0)
        self.handl_f = kw.get("handling_factor", 1.0)
        self.p01_off = kw.get("p01_off_months", [])             # month indices with P01 offline
        self.unavail = list(kw.get("unavailable_dcs", []))
        self.disc = kw.get("discount_lanes", {})                # (p,j) -> factor (tier 1)
        self.p02_cap_f = kw.get("p02_cap_factor", 1.0)
        self.name = kw.get("name", "S0")
        d = D
        self.Dm = d.D0 * self.demand_scale
        self.km1 = {(p, j): max(hav(d.xy[p], d.xy[j]) * self.circuity, 20.0) for p in d.P for j in d.J}
        self.km2 = {(j, z): max(hav(d.xy[j], d.xy[z]) * self.circuity, 20.0) for j in d.J for z in d.Z}
        self.td2 = {k: max(1, math.ceil(v / self.km_day)) for k, v in self.km2.items()}
        self.feas2 = {(j, z): self.td2[(j, z)] <= d.maxdays[z] for j in d.J for z in d.Z}
        self.feas1 = {(p, j): (p, j) not in d.restricted for p in d.P for j in d.J}
        self.mult = 1 + PASS_THRU * (d.fmult0 * self.fuel_scale - 1)               # [m]
        self.cap = {p: d.cap0[p].copy() for p in d.P}
        self.cap["P02"] = self.cap["P02"] * self.p02_cap_f
        for m in self.p01_off:
            self.cap["P01"][m] = 0.0
        self.minc = {p: d.minc0[p].copy() for p in d.P}
        for m in self.p01_off:
            self.minc["P01"][m] = 0.0
        self.c1 = {(p, j, m): trip_ps(self.km1[(p, j)], self.mult[m], 1, self.rate_factor) * self.disc.get((p, j), 1.0)
                   for p in d.P for j in d.J for m in range(12)}
        self.c2 = {(j, z, m): trip_ps(self.km2[(j, z)], self.mult[m], 2, self.rate_factor) for j in d.J for z in d.Z for m in range(12)}
        self.fix = {j: d.fixed_y[j] * self.dcfix for j in d.J}
        self.hd = {j: d.handl[j] * self.handl_f for j in d.J}


# ------------------------------------------------------------------------------------ cost accounting
def account(inp, x, f, u, open_dcs):
    """x[(p,j,m)], f[(j,z,m)], u[(z,m)] -> cost components and KPIs (annual, PKR / shippers / tonne-km)."""
    d = inp.D
    prod = sum(v * d.varc[p] for (p, j, m), v in x.items())
    fr1 = sum(v * inp.c1[(p, j, m)] for (p, j, m), v in x.items())
    fr2 = sum(v * inp.c2[(j, z, m)] for (j, z, m), v in f.items())
    hand = sum(v * inp.hd[j] for (j, z, m), v in f.items())
    hold = sum(v * d.hold[j] for (j, z, m), v in f.items())
    sunk = sum(inp.fix[j] for j in inp.unavail)                                       # unavailable DC still carries its lease
    fixed = sum(inp.fix[j] + d.capex_y[j] for j in open_dcs) + sunk
    exitc = sum(d.exit_y[j] for j in d.exist if j not in open_dcs and j not in inp.unavail)
    top = 0.0                                                                           # take-or-pay on P01 minimum commitment
    for m in range(12):
        sent = sum(v for (p, j, mm), v in x.items() if p == "P01" and mm == m)
        top += max(0.0, inp.minc["P01"][m] - sent) * d.varc["P01"]
    prod += top
    deliv = sum(f.values())
    unmet = sum(u.values())
    tkm = sum(v * inp.km1[(p, j)] * SHIPPER_T for (p, j, m), v in x.items()) + sum(v * inp.km2[(j, z)] * SHIPPER_T for (j, z, m), v in f.items())
    wtd_td = sum(v * inp.td2[(j, z)] for (j, z, m), v in f.items()) / max(deliv, 1)
    in_win = sum(v for (j, z, m), v in f.items() if inp.feas2[(j, z)]) / max(deliv, 1)
    dist_cost = fr1 + fr2 + hand + hold + fixed + exitc
    return dict(production=prod, freight_plant_dc=fr1, freight_dc_zone=fr2, handling=hand, holding=hold, dc_fixed_and_capex=fixed,
                dc_exit_amortised=exitc, operating_cost=prod + dist_cost, distribution_cost=dist_cost,
                delivered_shippers=deliv, unmet_shippers=unmet, lost_contribution=unmet * LOST_MARGIN,
                economic_cost=prod + dist_cost + unmet * LOST_MARGIN,
                cost_per_shipper_delivered=(prod + dist_cost) / max(deliv, 1), dist_cost_per_shipper=dist_cost / max(deliv, 1),
                tonne_km=tkm, wtd_transit_days=wtd_td, service_in_window_share=in_win, open_dcs=len(open_dcs))


# ------------------------------------------------------------------------------------ as-is baseline
def as_is(inp):
    """Explicit dispatch rules:
    R1 each zone is served by its Milestone-2 catchment DC (fixed mapping; single sourcing);
    R2 every DC is replenished from Sheikhupura (P01) only; the backup plant is never used;
    R3 if the serving DC is unavailable, the zone is re-routed to the nearest OPEN existing DC (service window ignored, breach recorded);
    R4 volume above a DC's monthly throughput capacity, or above P01's dispatch capacity, is NOT served (pro-rata curtailment, recorded as unmet)."""
    d = inp.D
    open_dcs = [j for j in d.exist if j not in inp.unavail]
    x, f, u = {}, {}, {}
    for m in range(12):
        assign = {}
        for zi, z in enumerate(d.Z):
            a = d.asis_dc[z]
            if a in inp.unavail:
                a = min(open_dcs, key=lambda j: inp.km2[(j, z)])
            assign[z] = a
        load = {j: sum(inp.Dm[zi, m] for zi, z in enumerate(d.Z) if assign[z] == j) for j in d.J}
        served = {}
        for zi, z in enumerate(d.Z):
            j = assign[z]
            sc = min(1.0, d.dccap[j] / load[j]) if load[j] > 0 else 1.0
            served[(j, z)] = inp.Dm[zi, m] * sc
        tot = sum(served.values())
        scp = min(1.0, inp.cap["P01"][m] / tot) if tot > 0 else 1.0
        for (j, z), v in served.items():
            f[(j, z, m)] = v * scp
        for zi, z in enumerate(d.Z):
            u[(z, m)] = inp.Dm[zi, m] - f[(assign[z], z, m)]
        for j in d.J:
            q = sum(v for (jj, zz, mm), v in f.items() if mm == m and jj == j)
            if q > 0:
                x[("P01", j, m)] = q
    res = account(inp, x, f, u, open_dcs)
    return dict(model="AS-IS", x=x, f=f, u=u, open=open_dcs, status="rule-based", **res)


# ------------------------------------------------------------------------------------ LP / MILP
def optimise(inp, mode):
    """mode: 'LP' (footprint fixed = available existing DCs), 'MILP-multi', 'MILP-single'."""
    d = inp.D
    avail = [j for j in d.J if j not in inp.unavail]
    xs = [(p, j, m) for p in d.P for j in avail for m in range(12) if inp.feas1[(p, j)]]
    fs = [(j, z, m) for j in avail for z in d.Z for m in range(12) if inp.feas2[(j, z)]]
    us = [(z, m) for z in d.Z for m in range(12)]
    ys = list(avail)
    ss = [(j, z) for j in avail for z in d.Z if inp.feas2[(j, z)]] if mode == "MILP-single" else []
    idx, n = {}, 0
    ws = [m for m in range(12) if inp.minc["P01"][m] > 0 and inp.minc["P01"][m] <= inp.cap["P01"][m]]
    for grp, keys in (("x", xs), ("f", fs), ("u", us), ("y", ys), ("s", ss), ("w", ws)):
        for k in keys:
            idx[(grp, k)] = n
            n += 1
    c = np.zeros(n)
    lo, hi, integ = np.zeros(n), np.full(n, np.inf), np.zeros(n)
    for k in xs:
        c[idx[("x", k)]] = d.varc[k[0]] + inp.c1[k]
    for k in fs:
        c[idx[("f", k)]] = inp.c2[k] + inp.hd[k[0]] + d.hold[k[0]]
    for k in us:
        c[idx[("u", k)]] = BIGM_UNMET
    for m in ws:
        c[idx[("w", m)]] = d.varc["P01"]
    const = 0.0
    for j in ys:
        i = idx[("y", j)]
        hi[i] = 1
        if mode == "LP":
            lo[i] = hi[i] = 1.0 if j in d.exist else 0.0                              # LP keeps the existing footprint
            const += (inp.fix[j] + d.capex_y[j]) * lo[i]
        else:
            integ[i] = 1
            if j in d.exist:
                c[i] = inp.fix[j] - d.exit_y[j]
                const += d.exit_y[j]
            else:
                c[i] = inp.fix[j] + d.capex_y[j]
    for k in ss:
        hi[idx[("s", k)]] = 1
        integ[idx[("s", k)]] = 1
    rows, cols, vals, rlo, rhi, lab = [], [], [], [], [], []
    r = 0

    def add(entries, l, h, label):
        nonlocal r
        for cc, v in entries:
            rows.append(r); cols.append(cc); vals.append(v)
        rlo.append(l); rhi.append(h); lab.append(label); r += 1

    for j in avail:
        for m in range(12):
            e = [(idx[("x", (p, j, m))], 1.0) for p in d.P if (("x", (p, j, m)) in idx)]
            e += [(idx[("f", (j, z, m))], -1.0) for z in d.Z if (("f", (j, z, m)) in idx)]
            add(e, 0.0, 0.0, f"balance|{j}|{m}")
    for zi, z in enumerate(d.Z):
        for m in range(12):
            e = [(idx[("f", (j, z, m))], 1.0) for j in avail if (("f", (j, z, m)) in idx)] + [(idx[("u", (z, m))], 1.0)]
            add(e, inp.Dm[zi, m], inp.Dm[zi, m], f"demand|{z}|{m}")
    for p in d.P:
        for m in range(12):
            e = [(idx[("x", (p, j, m))], 1.0) for j in avail if (("x", (p, j, m)) in idx)]
            add(e, -np.inf, inp.cap[p][m], f"plantcap|{p}|{m}")
            if p == "P01" and m in ws:
                add(e + [(idx[("w", m)], 1.0)], inp.minc[p][m], np.inf, f"mincommit|{p}|{m}")
    for j in avail:
        for m in range(12):
            e = [(idx[("f", (j, z, m))], 1.0) for z in d.Z if (("f", (j, z, m)) in idx)] + [(idx[("y", j)], -d.dccap[j])]
            add(e, -np.inf, 0.0, f"dccap|{j}|{m}")
    if mode == "MILP-single":
        for (j, z) in ss:
            for m in range(12):
                add([(idx[("f", (j, z, m))], 1.0), (idx[("s", (j, z))], -inp.Dm[d.Z.index(z), m])], -np.inf, 0.0, f"link|{j}|{z}|{m}")
            add([(idx[("s", (j, z))], 1.0), (idx[("y", j)], -1.0)], -np.inf, 0.0, f"open|{j}|{z}")
        for z in d.Z:
            add([(idx[("s", (j, z))], 1.0) for j in avail if (j, z) in ss], 1.0, 1.0, f"single|{z}")
    A = coo_matrix((vals, (rows, cols)), shape=(r, n)).tocsr()
    rlo, rhi = np.array(rlo), np.array(rhi)
    if mode == "LP":
        eq = rlo == rhi
        ub_rows = (~eq) & np.isfinite(rhi)
        lb_rows = (~eq) & np.isfinite(rlo)
        from scipy.sparse import vstack
        A_ub = vstack([A[ub_rows], -A[lb_rows]]) if (ub_rows.any() or lb_rows.any()) else None
        b_ub = np.concatenate([rhi[ub_rows], -rlo[lb_rows]]) if A_ub is not None else None
        res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A[eq], b_eq=rlo[eq], bounds=list(zip(lo, hi)), method="highs")
        ok, status, obj = res.status == 0, res.message, (res.fun + const if res.status == 0 else None)
        sol = res.x if ok else None
        duals = {}
        if ok:
            ub_labels = [lab[i] for i in np.where(ub_rows)[0]]
            for lb_, mg in zip(ub_labels, res.ineqlin.marginals[:ub_rows.sum()]):
                if lb_.startswith(("plantcap", "dccap")) and abs(mg) > 1e-9:
                    duals[lb_] = float(mg)
    else:
        res = milp(c, constraints=LinearConstraint(A, rlo, rhi), integrality=integ, bounds=Bounds(lo, hi),
                   options={"time_limit": 120, "mip_rel_gap": 1e-6})
        ok, status, obj = res.status == 0, res.message, (res.fun + const if res.status == 0 else None)
        sol = res.x if ok else None
        duals = {}
    if not ok:
        return dict(model=mode, status=f"FAILED: {status}", ok=False)
    x = {k: sol[idx[("x", k)]] for k in xs if sol[idx[("x", k)]] > 1e-6}
    f = {k: sol[idx[("f", k)]] for k in fs if sol[idx[("f", k)]] > 1e-6}
    u = {k: sol[idx[("u", k)]] for k in us if sol[idx[("u", k)]] > 1e-6}
    if mode == "LP":
        open_dcs = [j for j in d.exist if j in avail]
    else:
        open_dcs = [j for j in ys if sol[idx[("y", j)]] > 0.5]
    res_ = account(inp, x, f, u, open_dcs)
    return dict(model=mode, x=x, f=f, u=u, open=open_dcs, status="optimal" if ok else status, ok=True, solver_objective=obj,
                duals=duals, n_vars=n, n_cons=r, n_binaries=int(integ.sum()), **res_)


def solve_all(D, name, fixpoint_discount=False, **kw):
    """Run AS-IS, LP, MILP-multi, MILP-single for one scenario. With a volume discount the discount lanes are found by fixpoint."""
    inp = Inp(D, name=name, **kw)
    out = {}
    runs = [("AS-IS", lambda i: as_is(i)), ("LP", lambda i: optimise(i, "LP")),
            ("MILP-multi", lambda i: optimise(i, "MILP-multi")), ("MILP-single", lambda i: optimise(i, "MILP-single"))]
    for mname, fn in runs:
        i = inp
        if fixpoint_discount:
            disc = {}
            for _ in range(4):
                i = Inp(D, name=name, discount_lanes=disc, **{k: v for k, v in kw.items() if k != "discount_lanes"})
                r = fn(i)
                if not r.get("ok", True):
                    break
                vol = {}
                for (p, j, m), v in r["x"].items():
                    vol.setdefault((p, j), [0.0] * 12)[m] += v
                new = {k: 0.95 for k, arr in vol.items() if min(arr) >= 20000}              # commitment: every month >= 20,000 shippers
                if new == disc:
                    break
                disc = new
            r["discount_lanes"] = sorted(f"{a}->{b}" for a, b in disc)
        else:
            r = fn(i)
        r["inp"] = i
        out[mname] = r
    return out


SCENARIOS = {
    "S0": ("Base", {}),
    "S1": ("Fuel +15%", dict(fuel_scale=1.15)),
    "S2": ("Demand +20%", dict(demand_scale=1.20)),
    "S3": ("Plant outage (P01 offline Jun-Jul)", dict(p01_off_months=[5, 6])),
    "S4": ("DC Karachi unavailable", dict(unavailable_dcs=["DC-KHI"])),
    "S5": ("Volume freight discount (5% on lanes >=20,000/month)", dict(_discount=True)),
}

if __name__ == "__main__":
    import json
    data_dir, out_dir = sys.argv[1], sys.argv[2]
    D = Data(data_dir)
    rows, lane_rows, flow_rows, dc_rows, dual_rows = [], [], [], [], []
    for sid, (sname, kw) in SCENARIOS.items():
        kw = dict(kw)
        fp = kw.pop("_discount", False)
        res = solve_all(D, sid, fixpoint_discount=fp, **kw)
        for mname, r in res.items():
            if not r.get("ok", True):
                rows.append(dict(scenario_id=sid, scenario=sname, model=mname, solver_status=r["status"]))
                continue
            inp = r["inp"]
            rows.append(dict(scenario_id=sid, scenario=sname, model=mname, solver_status=r["status"],
                             **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                                if k in ("production", "freight_plant_dc", "freight_dc_zone", "handling", "holding", "dc_fixed_and_capex",
                                         "dc_exit_amortised", "operating_cost", "distribution_cost", "delivered_shippers", "unmet_shippers",
                                         "lost_contribution", "economic_cost", "cost_per_shipper_delivered", "dist_cost_per_shipper",
                                         "tonne_km", "wtd_transit_days", "service_in_window_share", "open_dcs")},
                             open_dc_list=";".join(r["open"]), discount_lanes=";".join(r.get("discount_lanes", [])),
                             n_vars=r.get("n_vars"), n_constraints=r.get("n_cons"), n_binaries=r.get("n_binaries")))
            # annual lane allocation
            ann1, ann2 = {}, {}
            for (p, j, m), v in r["x"].items():
                ann1[(p, j)] = ann1.get((p, j), 0) + v
            for (j, z, m), v in r["f"].items():
                ann2[(j, z)] = ann2.get((j, z), 0) + v
            for (p, j), v in ann1.items():
                lane_rows.append(dict(scenario_id=sid, model=mname, tier="PLANT_DC", origin_id=p, dest_id=j, shippers=round(v, 1),
                                      road_km=round(inp.km1[(p, j)], 1), tonne_km=round(v * SHIPPER_T * inp.km1[(p, j)], 1),
                                      freight_PKR=round(sum(val * inp.c1[(pp, jj, mm)] for (pp, jj, mm), val in r["x"].items() if (pp, jj) == (p, j)), 0)))
            for (j, z), v in ann2.items():
                lane_rows.append(dict(scenario_id=sid, model=mname, tier="DC_ZONE", origin_id=j, dest_id=z, shippers=round(v, 1),
                                      road_km=round(inp.km2[(j, z)], 1), tonne_km=round(v * SHIPPER_T * inp.km2[(j, z)], 1),
                                      freight_PKR=round(sum(val * inp.c2[(jj, zz, mm)] for (jj, zz, mm), val in r["f"].items() if (jj, zz) == (j, z)), 0)))
            for (p, j, m), v in r["x"].items():
                flow_rows.append(dict(scenario_id=sid, model=mname, month=D.M[m], tier="PLANT_DC", origin_id=p, dest_id=j, shippers=round(v, 1)))
            for (j, z, m), v in r["f"].items():
                flow_rows.append(dict(scenario_id=sid, model=mname, month=D.M[m], tier="DC_ZONE", origin_id=j, dest_id=z, shippers=round(v, 1)))
            for (z, m), v in r["u"].items():
                flow_rows.append(dict(scenario_id=sid, model=mname, month=D.M[m], tier="UNMET", origin_id="-", dest_id=z, shippers=round(v, 1)))
            for j in D.J:
                thr = [sum(v for (jj, zz, mm), v in r["f"].items() if jj == j and mm == m) for m in range(12)]
                dc_rows.append(dict(scenario_id=sid, model=mname, dc_id=j, open=int(j in r["open"]), unavailable=int(j in inp.unavail),
                                    annual_throughput_shippers=round(sum(thr)), peak_month_shippers=round(max(thr)),
                                    peak_utilisation=round(max(thr) / D.dccap[j], 3) if j in r["open"] else None,
                                    avg_utilisation=round(sum(thr) / (12 * D.dccap[j]), 3) if j in r["open"] else None))
            for p in D.P:
                disp = [sum(v for (pp, jj, mm), v in r["x"].items() if pp == p and mm == m) for m in range(12)]
                dc_rows.append(dict(scenario_id=sid, model=mname, dc_id=p, open=1, unavailable=int(p == "P01" and bool(inp.p01_off)),
                                    annual_throughput_shippers=round(sum(disp)), peak_month_shippers=round(max(disp)),
                                    peak_utilisation=round(max(disp) / D.cap0[p].max(), 3), avg_utilisation=round(sum(disp) / D.cap0[p].sum(), 3)))
            for k, v in r.get("duals", {}).items():
                dual_rows.append(dict(scenario_id=sid, model=mname, constraint=k, shadow_price_PKR_per_shipper=round(v, 3)))
        print(sid, sname, "done", flush=True)
    pd.DataFrame(rows).to_csv(f"{out_dir}/scenario_results.csv", index=False)
    pd.DataFrame(lane_rows).to_csv(f"{out_dir}/lane_allocation.csv", index=False)
    pd.DataFrame(flow_rows).to_csv(f"{out_dir}/plan_flows_monthly.csv", index=False)
    pd.DataFrame(dc_rows).to_csv(f"{out_dir}/node_utilisation.csv", index=False)
    pd.DataFrame(dual_rows).to_csv(f"{out_dir}/lp_shadow_prices.csv", index=False)
    print("written to", out_dir)

"""
validate_data.py -- validation suite for the Milestone 3 synthetic dataset
Usage:  python validate_data.py <data_dir> <output_csv>
Every test prints PASS / WARN / FAIL with the measured detail. Nothing is asserted that is not computed here.
"""
import sys
import numpy as np
import pandas as pd

D, OUT = sys.argv[1], sys.argv[2]
rd = lambda n: pd.read_csv(f"{D}/{n}.csv")
nodes, dem, sup, lanes, fr, dcc = rd("nodes"), rd("demand_monthly"), rd("supply"), rd("lanes_and_distances"), rd("freight_rates"), rd("dc_costs")
sh, ip, con, scn, fuel, dci, fact = (rd("shipments"), rd("inventory_params"), rd("constraints"), rd("scenarios"),
                                      rd("fuel_index_monthly"), rd("dc_inventory_monthly"), rd("fact_lane_month"))
m2g = pd.read_csv(f"{D}/m2_dc_carryover.csv")
res = []


def t(name, ok, detail, warn=False):
    res.append(dict(check=name, status=("PASS" if ok else ("WARN" if warn else "FAIL")), detail=detail))


# V01 scope ------------------------------------------------------------------------------------------
n_zone = (nodes.node_type == "ZONE").sum(); n_cand = ((nodes.node_type == "DC") & (nodes.status == "CANDIDATE")).sum()
t("V01a shipments >= 15,000", len(sh) >= 15000, f"{len(sh):,} rows (25,000 optional target: {'met' if len(sh) >= 25000 else 'not met'})")
t("V01b >= 24 months of zone demand", dem.month.nunique() >= 24, f"{dem.month.nunique()} months x {dem.zone_id.nunique()} zones = {len(dem)} rows")
t("V01c 8-15 zones and 3-6 candidate DCs", 8 <= n_zone <= 15 and 3 <= n_cand <= 6, f"{n_zone} zones, {n_cand} candidate DCs")

# V02 primary keys -----------------------------------------------------------------------------------
pk = {"nodes": (nodes, ["node_id"]), "lanes": (lanes, ["lane_id"]), "freight_rates": (fr, ["rate_id"]),
      "shipments": (sh, ["shipment_id"]), "demand_monthly": (dem, ["month", "zone_id"]), "supply": (sup, ["plant_id", "month"]),
      "dc_costs": (dcc, ["dc_id"]), "inventory_params": (ip, ["dc_id"]), "fact_lane_month": (fact, ["lane_id", "month"]),
      "dc_inventory_monthly": (dci, ["dc_id", "month"]), "scenarios": (scn, ["scenario_id"]), "constraints": (con, ["constraint_id"])}
bad = {k: int(df.duplicated(c).sum()) for k, (df, c) in pk.items() if df.duplicated(c).any()}
t("V02 primary keys unique (12 tables)", not bad, "no duplicates" if not bad else f"duplicates: {bad}")

# V03 foreign keys -----------------------------------------------------------------------------------
fks = [("lanes.origin_id", lanes.origin_id, nodes.node_id), ("lanes.dest_id", lanes.dest_id, nodes.node_id),
       ("freight_rates.lane_id", fr.lane_id, lanes.lane_id), ("shipments.lane_id", sh.lane_id, lanes.lane_id),
       ("shipments.rate_id", sh.rate_id, fr.rate_id), ("shipments.origin_id", sh.origin_id, nodes.node_id),
       ("shipments.dest_id", sh.dest_id, nodes.node_id), ("demand.zone_id", dem.zone_id, nodes.node_id),
       ("supply.plant_id", sup.plant_id, nodes.node_id), ("dc_costs.dc_id", dcc.dc_id, nodes.node_id),
       ("inventory_params.dc_id", ip.dc_id, nodes.node_id), ("dc_inventory.dc_id", dci.dc_id, nodes.node_id),
       ("fact.lane_id", fact.lane_id, lanes.lane_id), ("demand.month", dem.month, fuel.month)]
miss = {n: int((~a.isin(b)).sum()) for n, a, b in fks if (~a.isin(b)).any()}
t("V03 foreign keys resolve (14 relations)", not miss, "all resolve" if not miss else f"orphans: {miss}")

# V04 dates ------------------------------------------------------------------------------------------
for c in ("dispatch_date", "promised_date", "delivered_date"):
    sh[c] = pd.to_datetime(sh[c])
dl = sh[sh.delivery_status == "DELIVERED"]
t("V04a dispatch <= promised and dispatch <= delivered", bool((sh.promised_date >= sh.dispatch_date).all() and (dl.delivered_date >= dl.dispatch_date).all()),
  f"{len(dl):,} delivered rows checked")
t("V04b dispatch dates inside 2024-01-01..2026-12-31", bool(sh.dispatch_date.between("2024-01-01", "2026-12-31").all()), f"{sh.dispatch_date.min().date()} .. {sh.dispatch_date.max().date()}")
t("V04c no delivered_date later than 2026-11-30 for DELIVERED", bool((dl.delivered_date <= "2026-11-30").all()), "open cases preserved as IN_TRANSIT / PLANNED")

# V05 quantities / units -----------------------------------------------------------------------------
cap = fr.drop_duplicates(["lane_id", "truck_type"]).set_index(["lane_id", "truck_type"]).truck_capacity_shippers
capq = pd.Series(list(zip(sh.lane_id, sh.truck_type))).map(cap)
t("V05a quantity > 0 and <= truck capacity", bool(((sh.quantity_shipped_shippers > 0) & (sh.quantity_shipped_shippers.values <= capq.values)).all()),
  f"max load {sh.quantity_shipped_shippers.max()} shippers")
t("V05b received + damage + short = shipped (delivered rows)", bool((dl.quantity_received_shippers + dl.damage_shippers + dl.short_shipped_shippers == dl.quantity_shipped_shippers).all()), "identity holds")
t("V05c weight identity tonnes = shippers x 0.005986", bool(np.allclose(sh.weight_tonnes, sh.quantity_shipped_shippers * 0.005986, atol=0.0006)), "UOM conversion consistent")

# V06 freight ----------------------------------------------------------------------------------------
rate = fr.drop_duplicates("rate_id").set_index("rate_id")
mult = fuel.set_index("month").freight_multiplier
mon = sh.dispatch_date.dt.to_period("M").astype(str)
calc = np.maximum(sh.rate_id.map(rate.min_charge_PKR), sh.rate_id.map(rate.pkr_per_shipper_km) * sh.distance_km * sh.quantity_shipped_shippers * mon.map(mult))
t("V06a freight recomputes from rate table (+-1 PKR)", bool((np.abs(calc - sh.freight_PKR) <= 1.01).all()), f"max abs diff {np.abs(calc - sh.freight_PKR).max():.2f} PKR")
t("V06b freight >= minimum charge", bool((sh.freight_PKR >= sh.rate_id.map(rate.min_charge_PKR) - 1).all()), f"total freight PKR {sh.freight_PKR.sum():,.0f}")

# V07 seasonality ------------------------------------------------------------------------------------
sm = dem.groupby(["zone_id", "year"]).seasonal_index.mean()
t("V07 seasonal index mean = 1.0 per zone-year", bool((sm - 1).abs().max() < 1e-5), f"max |mean-1| = {(sm - 1).abs().max():.2e} over {len(sm)} zone-years")

# V08/V09 demand reconciliation ----------------------------------------------------------------------
annual25 = 199_069_166_000 * 0.04 * 0.35 / 55 / 27
d25 = dem[dem.year == 2025].unconstrained_demand_shippers.sum()
t("V08a 2025 demand reconciles to derived volume anchor (<=0.1%)", abs(d25 / annual25 - 1) < 0.001, f"demand {d25:,} vs anchor {annual25:,.0f} shippers ({(d25 / annual25 - 1) * 100:+.3f}%)")
zdc = {"Z01": "DC-KHI", "Z03": "DC-KHI", "Z02": "DC-HYD", "Z04": "DC-QTA", "Z05": "DC-MUL", "Z06": "DC-MUL", "Z07": "DC-FSD",
       "Z08": "DC-LHR", "Z09": "DC-LHR", "Z10": "DC-ISB", "Z12": "DC-ISB", "Z11": "DC-PES"}
sh_dc = dem.assign(dc=dem.zone_id.map(zdc)).groupby("dc").unconstrained_demand_shippers.sum()
sh_dc = sh_dc / sh_dc.sum()
cmp_ = (sh_dc - m2g.set_index("m2_dc").m2_share_of_mango_demand).abs().max()
t("V08b zone demand re-aggregates to M2 DC shares (<=0.5 pp)", cmp_ < 0.005, f"max deviation {cmp_ * 100:.3f} pp")
t("V09 fulfilled <= unconstrained; lost = difference", bool(((dem.fulfilled_demand_shippers <= dem.unconstrained_demand_shippers) &
                                                          (dem.lost_sales_shippers == dem.unconstrained_demand_shippers - dem.fulfilled_demand_shippers)).all()),
  f"network fill rate {dem.fulfilled_demand_shippers.sum() / dem.unconstrained_demand_shippers.sum():.4f}")

# V10 shipments reconcile to demand (no double counting) -------------------------------------------------
t2 = sh[sh.tier == "DC_ZONE"].assign(month=lambda x: x.dispatch_date.dt.to_period("M").astype(str)).groupby(["dest_id", "month"]).quantity_shipped_shippers.sum()
dd = dem.set_index(["zone_id", "month"]).fulfilled_demand_shippers
diff = (dd - t2.reindex(dd.index)).abs()
t("V10 sum(tier-2 shipments) = fulfilled demand, every zone-month", bool((diff == 0).all()), f"max diff {int(diff.max())} shippers across {len(dd)} zone-months")

# V11 DC inventory ---------------------------------------------------------------------------------------
ident = (dci.closing_stock_shippers - (dci.opening_stock_shippers + dci.receipts_shippers - dci.issues_shippers)).abs().max()
t("V11a DC stock identity closing = opening + receipts - issues", ident <= 1, f"max abs diff {ident}")
t("V11b no negative stock", bool((dci.closing_stock_shippers >= 0).all()), f"min closing stock {dci.closing_stock_shippers.min():,}")
iss = sh[sh.tier == "DC_ZONE"].assign(month=lambda x: x.dispatch_date.dt.to_period("M").astype(str)).groupby(["origin_id", "month"]).quantity_shipped_shippers.sum()
di = dci.set_index(["dc_id", "month"]).issues_shippers
t("V11c DC issues = sum(tier-2 shipped) (exact)", bool((di - iss.reindex(di.index)).abs().max() == 0), "no inflation on join")
rc = sh[(sh.tier == "PLANT_DC") & (sh.delivery_status == "DELIVERED")].assign(month=lambda x: x.dispatch_date.dt.to_period("M").astype(str)).groupby(["dest_id", "month"]).quantity_received_shippers.sum()
dr = dci.set_index(["dc_id", "month"]).receipts_shippers
closed = [i for i in dr.index if i[1] <= "2026-10"]
dd2 = (dr.loc[closed] - rc.reindex(closed).fillna(0)).abs().max()
t("V11d DC receipts = sum(tier-1 received) for fully closed months (<=2026-10)", dd2 == 0, f"max diff {dd2}; Nov/Dec 2026 keep open in-transit/planned loads by design")

# V12 missingness / open cases ---------------------------------------------------------------------------
openm = sh.delivery_status != "DELIVERED"
okmiss = bool(sh.loc[openm, "delivered_date"].isna().all() and sh.loc[~openm, "delivered_date"].notna().all() and
              sh.loc[openm, "otif_flag"].isna().all() and sh.loc[~openm, "otif_flag"].notna().all())
core = ["shipment_id", "lane_id", "origin_id", "dest_id", "dispatch_date", "promised_date", "quantity_shipped_shippers", "freight_PKR", "provenance_tag"]
t("V12 nulls only where status is open (IN_TRANSIT/PLANNED); core columns complete", okmiss and not sh[core].isna().any().any(),
  f"{int(openm.sum())} open shipments preserved ({sh.delivery_status.value_counts().to_dict()})")

# V13 service realism ------------------------------------------------------------------------------------
otd2 = dl[dl.tier == "DC_ZONE"].on_time_flag.mean()
t("V13a DC->zone on-time delivery near REAL 90.7% (E4), +-2 pp", abs(otd2 - 0.907) <= 0.02, f"{otd2:.3%} (tier-1 plant->DC {dl[dl.tier == 'PLANT_DC'].on_time_flag.mean():.1%}; M2 range 48-98%)")
t("V13b damage incidence 1-3% of shipments", 0.01 <= (dl.damage_shippers > 0).mean() <= 0.03, f"{(dl.damage_shippers > 0).mean():.2%}")

# V14 geography anchors ------------------------------------------------------------------------------------
L = lanes.set_index("lane_id").road_km
anch = {"L-P01-DC-KHI": (1150, 1450), "L-P01-DC-LHR": (30, 100), "L-P01-DC-ISB": (250, 400), "L-DC-KHI-Z08": (1050, 1450)}
ok = all(a <= L[k] <= b for k, (a, b) in anch.items())
t("V14 road-km anchors (haversine x 1.30) in plausible ranges", ok, "; ".join(f"{k}={L[k]:.0f}" for k in anch))

# V15 capacity feasibility ---------------------------------------------------------------------------------
tot_m = dem.groupby("month").unconstrained_demand_shippers.sum()
t("V15a P01 monthly capacity >= peak monthly demand (base)", sup[sup.plant_id == "P01"].production_capacity_shippers.min() >= tot_m.max(),
  f"cap {sup[sup.plant_id == 'P01'].production_capacity_shippers.min():,} vs peak demand {tot_m.max():,}; +20% demand = {int(tot_m.max() * 1.2):,}")
exist_cap = dcc[dcc.status == "EXISTING"].throughput_capacity_shippers_per_month.sum()
t("V15b existing-DC throughput >= peak monthly demand", exist_cap >= tot_m.max(), f"{exist_cap:,} vs {tot_m.max():,}")
dcm = dci.merge(dcc[["dc_id", "throughput_capacity_shippers_per_month"]], on="dc_id")
br = int((dcm.issues_shippers > dcm.throughput_capacity_shippers_per_month).sum())
t("V15c baseline DC-month issues within DC throughput capacity", br == 0, f"{br} breaches")
t("V15d min commitment <= avg monthly demand", sup.query("plant_id=='P01'").min_commitment_shippers.max() <= tot_m.mean(), f"{sup.query('plant_id==\"P01\"').min_commitment_shippers.max():,} vs mean {tot_m.mean():,.0f}")

# V16 fact table -------------------------------------------------------------------------------------------
t("V16 fact_lane_month totals equal shipments (no double counting)", bool(fact.shippers_shipped.sum() == sh.quantity_shipped_shippers.sum() and fact.freight_PKR.sum() == sh.freight_PKR.sum() and fact.shipments.sum() == len(sh)),
  f"{len(fact)} lane-months; freight PKR {fact.freight_PKR.sum():,}")

# V17 flags & provenance ----------------------------------------------------------------------------------
ram = set(dem[dem.is_ramadan_month == 1].month.unique())
t("V17a Ramadan months match configured dates", ram == {"2024-03", "2024-04", "2025-03", "2026-02", "2026-03"}, str(sorted(ram)))
ptag = {n: bool(df.provenance_tag.notna().all()) for n, df in [("nodes", nodes), ("demand", dem), ("lanes", lanes), ("freight", fr), ("shipments", sh), ("supply", sup), ("dc_costs", dcc), ("inventory", ip), ("constraints", con), ("scenarios", scn)]}
t("V17b every row of 10 core tables carries a provenance_tag", all(ptag.values()), "all tagged" if all(ptag.values()) else str(ptag))

# V18 inventory params -------------------------------------------------------------------------------------
t("V18 inventory_params: safety stock > 0, ROP >= demand during LT, M2 link columns filled for existing DCs",
  bool((ip.safety_stock_shippers > 0).all() and (ip.reorder_point_shippers >= ip.demand_during_LT_shippers).all() and ip[ip.dc_id.isin(m2g.m2_dc)].m2_avg_lead_time_days.notna().all()),
  f"SS range {ip.safety_stock_shippers.min():,}-{ip.safety_stock_shippers.max():,} shippers")

# V19 lane service feasibility -----------------------------------------------------------------------------
fz = lanes[(lanes.tier == "DC_ZONE") & (lanes.feasible_lane == 1)].groupby("dest_id").size()
base_ok = lanes[(lanes.tier == "DC_ZONE") & (lanes.baseline_lane_flag == 1)].feasible_lane.all()
t("V19 every zone has >=1 feasible DC lane and every baseline lane is service-feasible", bool(len(fz) == 12 and base_ok), f"feasible DC options per zone: min {fz.min()}, max {fz.max()}")

out = pd.DataFrame(res)
out.to_csv(OUT, index=False)
print(out.to_string(index=False, max_colwidth=110))
print("\nSUMMARY:", out.status.value_counts().to_dict())

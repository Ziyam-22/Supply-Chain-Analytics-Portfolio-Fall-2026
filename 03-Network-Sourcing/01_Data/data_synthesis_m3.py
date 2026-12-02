"""
data_synthesis_m3.py  --  Portfolio Milestone 3: Distribution Network Optimisation
===================================================================================
Nestle Pakistan Ltd (PSX: NESTLE) | Product: Fruita Vitals Mango 200 ml (FV-MG-200, BOM v1.0)
IBA Karachi | Supply Chain Analytics MGT-353

DISCLAIMER: Illustrative model built from public information and synthetic data.
Not company internal data. Every transaction row is SYNTHETIC (numpy default_rng(42)).

Run order (from this folder):
    python prepare_m2_carryover.py "<path to Milestone 2 folder>" .     # once; output is committed
    python data_synthesis_m3.py                                          # writes all CSVs here

Units of measure
    pack     = one 200 ml Tetra Pak (called "carton" in Milestone 2 BOM)
    shipper  = 27 packs  (M2 BOM, CONFIRMED)   <- shipment / flow / demand UOM in this model
    pallet   = 60 shippers (M2 product_master)
    tonne    = shippers x 0.005986 (27 packs x 218 g + 0.1 kg tray; ASSUMED, see assumptions_register)

Provenance tags: REAL | DERIVED | ASSUMED | SYNTHETIC (see 00_Evidence/).
"""
import math
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 42
rng = np.random.default_rng(SEED)

# --------------------------------------------------------------------------------------
# 0. GLOBAL PARAMETERS  (each one is traced in 00_Evidence/assumptions_register.csv)
# --------------------------------------------------------------------------------------
P = dict(
    net_sales_2025_PKR=199_069_166_000,        # REAL  E3  Annual Report 2025 / Mettis
    fv_share_of_sales=0.04,                    # ASSUMED A01 (2%-6%)
    mango200_share_of_fv=0.35,                 # ASSUMED A02 (25%-45%)
    ex_factory_price_pack_PKR=55.0,            # ASSUMED A03 (48-62); retail ~PKR 71-80 REAL E8
    growth_pa=0.03,                            # ASSUMED A04 (0-6%)
    packs_per_shipper=27,                      # REAL/CONFIRMED  M2 BOM
    shippers_per_pallet=60,                    # M2 product_master.csv
    kg_per_pack=0.218, tray_kg=0.10,           # ASSUMED A05
    circuity=1.30,                             # ASSUMED A06 (1.25-1.40)
    km_per_day=350.0,                          # ASSUMED A07 trucking km per day
    ramadan_uplift=0.25,                       # ASSUMED A08
    base_tkm_rate_PKR=10_000 / 1_200,          # DERIVED E6: PKR 10,000/t Karachi-Lahore (~1,200 km), diesel base
    diesel_base_PKR=335.86,                    # DERIVED E6: Rs520.35 - Rs184.49
    fuel_pass_through=0.73,                    # DERIVED E6: +40% freight on +55% diesel
    unit_cost_pack_PKR=32.91,                  # M2 BOM v1.0
    conversion_cost_pack_PKR=6.0,              # ASSUMED A12 (4-9)
    holding_rate=0.25,                         # M2 carry-over
    order_cost_PKR=2500.0,                     # M2 carry-over
    z=1.645,                                   # M2 carry-over (95 %)
    plant_cap_packs_per_hr=24_000,             # REAL E2 (whole Fruita Vitals plant)
    plant_hours_per_year=20 * 300,             # ASSUMED A09
    mango_alloc_of_plant=0.55,                 # ASSUMED A10 (45%-65%)
    backup_cap_ratio=0.40,                     # ASSUMED A11  Kabirwala (speculative)
    backup_cost_uplift=0.08,                   # ASSUMED A12b
    min_commit_ratio=0.60,                     # ASSUMED A13  P01 min dispatch / avg monthly demand
    handling_PKR_per_shipper=18.0,             # ASSUMED A14 (12-30)
    p_damage_shipment=0.02,                    # M2 LOG-003 lesson: fixed daily probability, not scaled
    p_late_tier2=0.085,                        # tuned to REAL E4 on-time delivery 90.7 %
)
SHIPPER_T = (P["packs_per_shipper"] * P["kg_per_pack"] + P["tray_kg"]) / 1000.0   # tonnes per shipper
UNIT_COST_SHIPPER = P["unit_cost_pack_PKR"] * P["packs_per_shipper"]
HOLD_YR_SHIPPER = UNIT_COST_SHIPPER * P["holding_rate"]
PROD_COST_SHIPPER = (P["unit_cost_pack_PKR"] + P["conversion_cost_pack_PKR"]) * P["packs_per_shipper"]
ANNUAL_PACKS_2025 = (P["net_sales_2025_PKR"] * P["fv_share_of_sales"] * P["mango200_share_of_fv"]
                     / P["ex_factory_price_pack_PKR"])
ANNUAL_SHIPPERS_2025 = ANNUAL_PACKS_2025 / P["packs_per_shipper"]
MONTHS = pd.period_range("2024-01", "2026-12", freq="M")
LAST_ACTUAL_DAY = pd.Timestamp("2026-11-30")      # Dec 2026 = projected / planned

m2dc = pd.read_csv(f"{HERE}/m2_dc_carryover.csv").set_index("m2_dc")
m2season = pd.read_csv(f"{HERE}/m2_season_pattern.csv").set_index("month")["m2_base_seasonal_factor"]
m2g = pd.read_csv(f"{HERE}/m2_global.csv").set_index("parameter")["value"]

# --------------------------------------------------------------------------------------
# 1. NODES
# --------------------------------------------------------------------------------------
plants = [
    ("P01", "Sheikhupura Factory (Fruita Vitals plant)", 31.7131, 73.9783, "EXISTING", "Punjab", "E1;E2", "REAL"),
    ("P02", "Kabirwala Factory (backup - speculative)", 30.4076, 71.8686, "BACKUP_SPECULATIVE", "Punjab", "E1", "ASSUMED"),
]
dcs = [  # id, name, lat, lon, status, province, rent PKR/sqft/month, handling, evidence
    ("DC-KHI", "Karachi DC", 24.8607, 67.0011, "EXISTING", "Sindh", 60, 20, "E5"),
    ("DC-HYD", "Hyderabad DC", 25.3960, 68.3578, "EXISTING", "Sindh", 38, 17, "E5"),
    ("DC-QTA", "Quetta DC", 30.1798, 66.9750, "EXISTING", "Balochistan", 32, 19, "E5"),
    ("DC-LHR", "Lahore DC", 31.5204, 74.3587, "EXISTING", "Punjab", 70, 20, "E7"),
    ("DC-FSD", "Faisalabad DC", 31.4504, 73.1350, "EXISTING", "Punjab", 35, 16, "E5;E7"),
    ("DC-MUL", "Multan DC", 30.1575, 71.5249, "EXISTING", "Punjab", 40, 16, "E5"),
    ("DC-ISB", "Islamabad DC", 33.6844, 73.0479, "EXISTING", "ICT", 70, 19, "E5"),
    ("DC-PES", "Peshawar DC", 34.0151, 71.5249, "EXISTING", "KP", 45, 17, "E5"),
    ("DC-GRW", "Gujranwala DC (candidate)", 32.1877, 74.1945, "CANDIDATE", "Punjab", 40, 16, "E5 (sales office only)"),
    ("DC-SKR", "Sukkur DC (candidate)", 27.7052, 68.8574, "CANDIDATE", "Sindh", 30, 15, "none"),
    ("DC-BWP", "Bahawalpur DC (candidate)", 29.3956, 71.6836, "CANDIDATE", "Punjab", 28, 15, "none"),
    ("DC-SGD", "Sargodha DC (candidate)", 32.0836, 72.6711, "CANDIDATE", "Punjab", 30, 15, "none"),
]
# zone: id, name, lat, lon, province, M2 baseline DC, share of that DC's M2 demand, metro?, seasonal amplitude
zones = [
    ("Z01", "Karachi", 24.90, 67.08, "Sindh", "DC-KHI", 0.93, 1, 0.90),
    ("Z02", "Hyderabad & lower Sindh", 25.39, 68.37, "Sindh", "DC-HYD", 1.00, 0, 1.00),
    ("Z03", "Sukkur-Larkana (upper Sindh)", 27.65, 68.55, "Sindh", "DC-KHI", 0.07, 0, 1.10),
    ("Z04", "Quetta & Balochistan", 30.18, 67.00, "Balochistan", "DC-QTA", 1.00, 0, 1.05),
    ("Z05", "Multan", 30.20, 71.45, "Punjab", "DC-MUL", 0.61, 0, 1.10),
    ("Z06", "Bahawalpur-Rahim Yar Khan", 28.95, 71.00, "Punjab", "DC-MUL", 0.39, 0, 1.10),
    ("Z07", "Faisalabad", 31.42, 73.08, "Punjab", "DC-FSD", 1.00, 1, 1.00),
    ("Z08", "Lahore", 31.55, 74.34, "Punjab", "DC-LHR", 0.77, 1, 1.00),
    ("Z09", "Gujranwala-Sialkot", 32.30, 74.30, "Punjab", "DC-LHR", 0.23, 0, 1.00),
    ("Z10", "Rawalpindi-Islamabad", 33.65, 73.05, "ICT/Punjab", "DC-ISB", 0.76, 1, 0.90),
    ("Z11", "Peshawar-Mardan", 34.05, 71.70, "KP", "DC-PES", 1.00, 0, 0.85),
    ("Z12", "Hazara-AJK", 34.20, 73.20, "KP/AJK", "DC-ISB", 0.24, 0, 0.80),
]
ZONE_IDS = [z[0] for z in zones]
ZONE_DC = {z[0]: z[5] for z in zones}
ZONE_SPLIT = {z[0]: z[6] for z in zones}
ZONE_AMP = {z[0]: z[8] for z in zones}
ZONE_MAXDAYS = {z[0]: (1 if z[7] else 2) for z in zones}
ZONE_SHARE = {z[0]: m2dc.loc[z[5], "m2_share_of_mango_demand"] * z[6] for z in zones}
tot_share = sum(ZONE_SHARE.values())
ZONE_SHARE = {k: v / tot_share for k, v in ZONE_SHARE.items()}     # normalise (M2 shares sum to 1.0003)

coords = {p[0]: (p[2], p[3]) for p in plants}
coords.update({d[0]: (d[2], d[3]) for d in dcs})
coords.update({z[0]: (z[2], z[3]) for z in zones})


def road_km(a, b):
    la1, lo1 = map(math.radians, coords[a])
    la2, lo2 = map(math.radians, coords[b])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h)) * P["circuity"], 2 * 6371.0 * math.asin(math.sqrt(h))


# --------------------------------------------------------------------------------------
# 2. DEMAND  (zone x month, UOM = shippers)
# --------------------------------------------------------------------------------------
RAMADAN = {2024: ("2024-03-12", 30), 2025: ("2025-03-02", 29), 2026: ("2026-02-19", 29)}   # 2026 per E9; others ASSUMED (verify)
ram_days = {}
eid_month = set()
for y, (s, n) in RAMADAN.items():
    start = pd.Timestamp(s)
    for k in range(n):
        d = start + pd.Timedelta(days=k)
        ram_days[(d.year, d.month)] = ram_days.get((d.year, d.month), 0) + 1
    e = start + pd.Timedelta(days=n)
    eid_month.add((e.year, e.month))

seasonal = {}                         # (zone, period) -> index ; mean per zone-year = 1.0
for y in (2024, 2025, 2026):
    raw = np.array([m2season[m] * (1 + P["ramadan_uplift"] * ram_days.get((y, m), 0) / pd.Period(f"{y}-{m:02d}").days_in_month)
                    for m in range(1, 13)])
    raw = raw / raw.mean()
    for z in ZONE_IDS:
        zi = 1 + ZONE_AMP[z] * (raw - 1)
        zi = zi / zi.mean()
        for m in range(1, 13):
            seasonal[(z, pd.Period(f"{y}-{m:02d}"))] = zi[m - 1]

rows = []
for z in ZONE_IDS:
    for y in (2024, 2025, 2026):
        noise = rng.lognormal(0.0, 0.05, 12)
        base = np.array([seasonal[(z, pd.Period(f"{y}-{m:02d}"))] for m in range(1, 13)]) * noise
        target = ANNUAL_SHIPPERS_2025 * (1 + P["growth_pa"]) ** (y - 2025) * ZONE_SHARE[z]
        vals = base / base.sum() * target
        for m in range(1, 13):
            per = pd.Period(f"{y}-{m:02d}")
            unc = int(round(vals[m - 1]))
            projected = int(per == pd.Period("2026-12"))
            rf = ram_days.get((y, m), 0) / per.days_in_month
            p_loss = 0.10 + 0.30 * rf + (0.08 if z in ("Z03", "Z04") else 0.0)
            loss = rng.uniform(0.005, 0.06) if (rng.random() < p_loss and not projected) else 0.0
            ful = int(round(unc * (1 - loss)))
            rows.append(dict(month=str(per), year=y, month_num=m, product_id="FV-MG-200", zone_id=z,
                             unconstrained_demand_shippers=unc, fulfilled_demand_shippers=ful,
                             lost_sales_shippers=unc - ful,
                             unconstrained_demand_packs=unc * P["packs_per_shipper"],
                             seasonal_index=round(seasonal[(z, per)], 6),
                             ramadan_days=ram_days.get((y, m), 0),
                             is_ramadan_month=int(ram_days.get((y, m), 0) > 0),
                             is_eid_fitr_month=int((y, m) in eid_month),
                             is_mango_season=int(m in (5, 6, 7, 8)),
                             is_fuel_shock_month=int(per == pd.Period("2026-04")),
                             is_projected=projected,
                             provenance_tag="SYNTHETIC (seed 42); volume anchor DERIVED from REAL net sales"))
demand = pd.DataFrame(rows)

# --------------------------------------------------------------------------------------
# 3. LANES, FREIGHT RATES
# --------------------------------------------------------------------------------------
DC_IDS = [d[0] for d in dcs]
EXIST = [d[0] for d in dcs if d[4] == "EXISTING"]
lane_rows = []
for p in plants:
    for d in dcs:
        km, sl = road_km(p[0], d[0])
        km = max(km, 20.0)
        td = max(1, math.ceil(km / P["km_per_day"]))
        if p[0] == "P01" and d[0] in m2dc.index:
            mean, sd, prom = m2dc.loc[d[0], ["m2_avg_lt_days", "m2_std_lt_days", "m2_promised_lt_days"]]
            ltsrc = "DERIVED from M2 lead-time statistics"
        else:
            mean = 1 + km / 380.0
            sd = 0.25 * mean
            prom = math.ceil(mean)
            ltsrc = "ASSUMED: LT = 1 + km/380; sd = 25% of mean"
        restricted = int(p[0] == "P02" and d[0] in ("DC-PES", "DC-ISB"))
        lane_rows.append(dict(lane_id=f"L-{p[0]}-{d[0]}", origin_id=p[0], dest_id=d[0], tier="PLANT_DC", mode="ROAD",
                              straight_km=round(sl, 1), road_km=round(km, 1), circuity_factor=P["circuity"],
                              transit_days=td, lt_mean_days=round(float(mean), 3), lt_sd_days=round(float(sd), 3),
                              promised_lt_days=float(prom), feasible_lane=int(not restricted),
                              service_restriction=("ASSUMED sourcing restriction: backup plant may not serve northern DCs"
                                                   if restricted else "none"),
                              baseline_lane_flag=int(p[0] == "P01" and d[0] in EXIST),
                              provenance_tag=f"DERIVED (haversine x circuity; {ltsrc})"))
for d in dcs:
    for z in zones:
        km, sl = road_km(d[0], z[0])
        km = max(km, 20.0)
        td = max(1, math.ceil(km / P["km_per_day"]))
        ok = td <= ZONE_MAXDAYS[z[0]]
        lane_rows.append(dict(lane_id=f"L-{d[0]}-{z[0]}", origin_id=d[0], dest_id=z[0], tier="DC_ZONE", mode="ROAD",
                              straight_km=round(sl, 1), road_km=round(km, 1), circuity_factor=P["circuity"],
                              transit_days=td, lt_mean_days=float(td), lt_sd_days=0.4, promised_lt_days=float(td),
                              feasible_lane=int(ok),
                              service_restriction=("none" if ok else f"transit {td} d > zone max {ZONE_MAXDAYS[z[0]]} d"),
                              baseline_lane_flag=int(ZONE_DC[z[0]] == d[0]),
                              provenance_tag="DERIVED (haversine x circuity; service window ASSUMED)"))
lanes = pd.DataFrame(lane_rows)
LANE = lanes.set_index("lane_id")

TRUCKS = {  # pallets, rate multiplier vs large-truck tonne-km rate, min charge PKR
    "S": dict(pallets=4, mult=2.2, minchg=3000),
    "M": dict(pallets=10, mult=1.5, minchg=5000),
    "L": dict(pallets=24, mult=1.0, minchg=12000),
    "XL": dict(pallets=32, mult=0.9, minchg=15000),
}
for t in TRUCKS.values():
    t["cap_shippers"] = t["pallets"] * P["shippers_per_pallet"]
fr_rows = []
for lid, r in LANE.iterrows():
    types = ["L", "XL"] if r.tier == "PLANT_DC" else (["S", "M", "L"] if r.road_km > 100 else ["S", "M"])
    for t in types:
        tr = TRUCKS[t]
        rate_ship_km = P["base_tkm_rate_PKR"] * SHIPPER_T * tr["mult"]
        fr_rows.append(dict(rate_id=f"R-{lid[2:]}-{t}", lane_id=lid, truck_type=t, currency="PKR",
                            pkr_per_shipper_fixed=0.0, pkr_per_shipper_km=round(rate_ship_km, 5),
                            pkr_per_tonne_km=round(P["base_tkm_rate_PKR"] * tr["mult"], 3),
                            fuel_index_base=1.0, fuel_pass_through=P["fuel_pass_through"],
                            truck_capacity_pallets=tr["pallets"], truck_capacity_shippers=tr["cap_shippers"],
                            truck_capacity_tonnes=round(tr["cap_shippers"] * SHIPPER_T, 2),
                            min_charge_PKR=tr["minchg"], volume_discount_pct=0.0,
                            discount_threshold_shippers_per_month=20000,
                            provenance_tag="DERIVED from REAL E6 (PKR/t Karachi-Lahore); truck multipliers ASSUMED"))
freight_rates = pd.DataFrame(fr_rows)
RATE = freight_rates.set_index(["lane_id", "truck_type"])

diesel = {  # PKR/litre monthly average; 2026 shaped by REAL anchors E6; 2024-25 ASSUMED
    2024: [285, 282, 278, 275, 272, 270, 268, 265, 262, 262, 265, 268],
    2025: [262, 260, 258, 260, 262, 265, 268, 270, 272, 275, 278, 280],
    2026: [295, 305, 336, 420, 375, 330, 354, 322, 335, 340, 340, 340]}
fuel_rows = []
for per in MONTHS:
    dsl = diesel[per.year][per.month - 1]
    idx = dsl / P["diesel_base_PKR"]
    fuel_rows.append(dict(month=str(per), diesel_PKR_per_litre=dsl, fuel_index=round(idx, 4),
                          freight_multiplier=round(1 + P["fuel_pass_through"] * (idx - 1), 4),
                          provenance_tag="ASSUMED (2024-25); 2026 anchors REAL E6; Dec-2026 projected"))
fuel = pd.DataFrame(fuel_rows)
FUELMULT = fuel.set_index("month")["freight_multiplier"].to_dict()
FUELIDX = fuel.set_index("month")["fuel_index"].to_dict()

# --------------------------------------------------------------------------------------
# 4. SHIPMENTS  (tier 2 first: DC -> zone, volume = fulfilled demand ; then tier 1: plant -> DC)
# --------------------------------------------------------------------------------------
ship = []
sid = [0]


def month_days(per):
    return [d for d in pd.date_range(per.start_time, per.end_time.normalize())]


def pick_type(tier, km):
    if tier == "PLANT_DC":
        return "L" if rng.random() < 0.35 else "XL"
    if km <= 100:
        return "S" if rng.random() < 0.85 else "M"
    if km <= 300:
        return "S" if rng.random() < 0.75 else "M"
    r = rng.random()
    return "S" if r < 0.2 else ("M" if r < 0.6 else "L")


def make_shipments(total, tier, origin, dest, per, order_prefix, mean_lf):
    """Split `total` shippers into truck loads. Returns rows (list of dict)."""
    lid = f"L-{origin}-{dest}"
    ln = LANE.loc[lid]
    days = [d for d in month_days(per) if d.weekday() != 6]
    out, rem, k_order, in_order, target_in_order, order_date = [], int(total), 0, 0, 0, None
    while rem > 0:
        if in_order >= target_in_order:
            k_order += 1
            in_order, target_in_order = 0, int(rng.integers(1, 5))
            order_date = days[int(rng.integers(0, len(days)))]
        t = pick_type(tier, ln.road_km)
        cap = TRUCKS[t]["cap_shippers"]
        lf = min(1.0, max(0.5, rng.beta(8, 2) if tier == "DC_ZONE" else rng.beta(12, 1.5)))
        q = min(rem, max(1, int(round(cap * lf))))
        rem -= q
        in_order += 1
        sid[0] += 1
        disp = order_date + pd.Timedelta(days=int(rng.integers(0, 2)))
        if disp > per.end_time.normalize():
            disp = per.end_time.normalize()
        if disp.weekday() == 6:
            disp -= pd.Timedelta(days=1)
        prom = int(ln.promised_lt_days)
        disruption = int(rng.random() < m2g["disruption_rate"])
        if tier == "DC_ZONE":
            late = rng.random() < (P["p_late_tier2"] + 0.00008 * ln.road_km)
            actual = prom + (int(rng.choice([1, 2], p=[0.75, 0.25])) if late else 0)
            if (not late) and prom >= 2 and rng.random() < 0.15:
                actual = prom - 1
            partial = 0
        else:
            actual = max(1, int(round(rng.normal(ln.lt_mean_days, ln.lt_sd_days))))
            partial = int(rng.random() < m2g["partial_delivery_rate"])
        if disruption:
            actual += int(rng.integers(2, 5))
        received = q
        short = 0
        if partial:
            received = int(round(q * rng.uniform(0.70, 0.95)))
            short = q - received
        dmg = 0
        if rng.random() < P["p_damage_shipment"]:
            dmg = max(1, int(round(received * rng.uniform(0.002, 0.01))))
            received -= dmg
        km = float(ln.road_km)
        ratec = RATE.loc[(lid, t)]
        mkey = str(disp.to_period("M"))
        freight = max(ratec.min_charge_PKR, ratec.pkr_per_shipper_km * km * q * FUELMULT[mkey])
        deliv = disp + pd.Timedelta(days=actual)
        if disp > LAST_ACTUAL_DAY:
            status, deliv_out = "PLANNED", None
        elif deliv > LAST_ACTUAL_DAY:
            status, deliv_out = "IN_TRANSIT", None
        else:
            status, deliv_out = "DELIVERED", deliv
        row = dict(shipment_id=f"SH-{sid[0]:06d}",
                   order_id=f"{order_prefix}-{dest}-{per.strftime('%Y%m')}-{k_order:03d}", tier=tier, lane_id=lid,
                   origin_id=origin, dest_id=dest, truck_type=t, rate_id=ratec.rate_id,
                   dispatch_date=disp.date(), promised_date=(disp + pd.Timedelta(days=prom)).date(),
                   delivered_date=(deliv_out.date() if deliv_out is not None else None), delivery_status=status,
                   quantity_shipped_shippers=q,
                   quantity_received_shippers=(received if status == "DELIVERED" else None),
                   pallets=math.ceil(q / P["shippers_per_pallet"]), weight_tonnes=round(q * SHIPPER_T, 3),
                   distance_km=km, freight_PKR=int(round(freight)), fuel_index=FUELIDX[mkey],
                   damage_shippers=(dmg if status == "DELIVERED" else None),
                   short_shipped_shippers=(short if status == "DELIVERED" else None),
                   disruption_flag=disruption, delay_days=(actual - prom if status == "DELIVERED" else None),
                   provenance_tag="SYNTHETIC (seed 42)")
        if status == "DELIVERED":
            row["on_time_flag"] = int(actual <= prom)
            row["in_full_flag"] = int(dmg == 0 and short == 0)
            row["otif_flag"] = row["on_time_flag"] * row["in_full_flag"]
        else:
            row["on_time_flag"] = row["in_full_flag"] = row["otif_flag"] = None
        out.append(row)
        # internal bookkeeping for DC inventory (kept even for open cases)
        row["_received_for_stock"] = received
    return out


# tier 2
t2_by_dcm = {}
for _, r in demand.iterrows():
    per = pd.Period(r.month)
    dc = ZONE_DC[r.zone_id]
    rows_ = make_shipments(r.fulfilled_demand_shippers, "DC_ZONE", dc, r.zone_id, per, "ORD", None)
    ship.extend(rows_)
    t2_by_dcm[(dc, per)] = t2_by_dcm.get((dc, per), 0) + r.fulfilled_demand_shippers

# --------------------------------------------------------------------------------------
# 5. INVENTORY PARAMETERS (linked to M2 formulas) + DC cost table
# --------------------------------------------------------------------------------------
dem2026 = demand[demand.year == 2026].groupby("zone_id").fulfilled_demand_shippers.sum()
all_zone_nearest = {}
for d in DC_IDS:
    all_zone_nearest[d] = []
for z in ZONE_IDS:
    best = min(DC_IDS, key=lambda d: road_km(d, z)[0])
    all_zone_nearest[best].append(z)
inv_rows, dccost_rows = [], []
CV_MEAN = float(m2dc.m2_cv_demand.mean())
peak_out = {}
for d in dcs:
    did = d[0]
    base_z = [z for z in ZONE_IDS if ZONE_DC[z] == did]
    if d[4] == "EXISTING":
        catch, basis = base_z, "M2 baseline dispatch mapping"
    else:
        catch, basis = all_zone_nearest[did], "nearest-DC rule (speculative candidate)"
        if not catch:   # candidate never the nearest DC to any zone -> use its closest zone as a notional catchment
            catch = [min(ZONE_IDS, key=lambda zz: road_km(did, zz)[0])]
            basis = "closest-zone fallback (speculative candidate; no zone is nearest to it)"
    ann = float(sum(dem2026[z] for z in catch))
    dbar = ann / 365.0
    cv = float(m2dc.loc[did, "m2_cv_demand"]) if did in m2dc.index else CV_MEAN
    sdd = cv * dbar
    lane = LANE.loc[f"L-P01-{did}"]
    L, sL = float(lane.lt_mean_days), float(lane.lt_sd_days)
    sig_dlt = math.sqrt(L * sdd ** 2 + dbar ** 2 * sL ** 2)
    ss = P["z"] * sig_dlt
    ddlt = dbar * L
    rop = ddlt + ss
    D = ann
    eoq = math.sqrt(2 * D * P["order_cost_PKR"] / HOLD_YR_SHIPPER) if D > 0 else 0.0
    lot = P["shippers_per_pallet"]
    eoq_adj = max(lot * 9, math.ceil(eoq / lot) * lot)      # MOQ = 540 packs = 20 shippers in M2; truck-lot floor 9 pallets
    inv_rows.append(dict(
        dc_id=did, product_id="FV-MG-200", catchment_zones=";".join(catch) if catch else "none", catchment_basis=basis,
        annual_demand_shippers_2026=round(ann), avg_daily_demand_shippers=round(dbar, 2),
        cv_demand=round(cv, 4), std_daily_demand_shippers=round(sdd, 2),
        avg_lead_time_days=round(L, 3), std_lead_time_days=round(sL, 3), service_level=0.95, z_value=P["z"],
        sigma_DLT_shippers=round(sig_dlt, 2), safety_stock_shippers=round(ss), demand_during_LT_shippers=round(ddlt),
        reorder_point_shippers=math.ceil(rop), eoq_shippers=round(eoq), order_qty_shippers=eoq_adj,
        order_cost_PKR=P["order_cost_PKR"], annual_holding_rate=P["holding_rate"],
        holding_cost_PKR_per_shipper_year=round(HOLD_YR_SHIPPER, 2),
        m2_avg_lead_time_days=(float(m2dc.loc[did, "m2_avg_lt_days"]) if did in m2dc.index else None),
        m2_cv_demand=(float(m2dc.loc[did, "m2_cv_demand"]) if did in m2dc.index else None),
        m2_current_rop_packs=(int(m2dc.loc[did, "m2_current_rop_packs"]) if did in m2dc.index else None),
        m2_link=("M2 CV, lead-time mean/sd, Z, holding rate, ordering cost carried forward; SS/ROP/EOQ recomputed at M3 scale"
                 if did in m2dc.index else "M2 mean CV and Z/holding/ordering parameters; lead time from M3 lane formula"),
        provenance_tag="DERIVED from M2 parameters (variable-lead-time formula)"))
inventory_params = pd.DataFrame(inv_rows)
INV = inventory_params.set_index("dc_id")

# DC-month outflow for capacity sizing (baseline)
dc_month_out = {}
for (dc, per), q in t2_by_dcm.items():
    dc_month_out.setdefault(dc, {})[per] = q
for d in dcs:
    did = d[0]
    if d[4] == "EXISTING":
        peak = max(dc_month_out[did].values())
        thr = int(math.ceil(peak * 1.30 / 100.0) * 100)
    else:
        thr = 25_000
    stor = int(math.ceil(0.45 * thr / 60.0) * 60)
    area = stor / P["shippers_per_pallet"] * 20.0           # 20 sq ft gross per pallet position (ASSUMED A15)
    rent = area * d[6]
    fixed = rent * 1.45                                     # +45% labour/utilities/security overhead (ASSUMED A16)
    capex = 0 if d[4] == "EXISTING" else 12_000_000
    dccost_rows.append(dict(
        dc_id=did, status=d[4], fixed_monthly_cost_PKR=int(round(fixed, -3)),
        rent_PKR_per_sqft_month=d[6], storage_area_sqft=int(area), handling_cost_PKR_per_shipper=d[7],
        throughput_capacity_shippers_per_month=thr, storage_capacity_shippers=stor,
        opening_decision_baseline=int(d[4] == "EXISTING"),
        holding_cost_PKR_per_shipper_month=round(HOLD_YR_SHIPPER / 12, 3),
        setup_capex_PKR=capex, capex_life_years=5, exit_cost_PKR=int(round(2 * fixed, -3)),
        evidence_ref=d[8],
        provenance_tag="DERIVED: rent REAL-anchored (E7), area/overhead/capacity ASSUMED"))
dc_costs = pd.DataFrame(dccost_rows)

# --------------------------------------------------------------------------------------
# 6. TIER 1 + DC INVENTORY (monthly, baseline: all supply from P01 to the 8 existing DCs)
# --------------------------------------------------------------------------------------
inv_month = []
for did in EXIST:
    ip = INV.loc[did]
    target = float(ip.safety_stock_shippers + 0.5 * ip.order_qty_shippers)
    opening = target
    for per in MONTHS:
        issues = int(t2_by_dcm.get((did, per), 0))
        need = max(0.0, issues + target - opening)
        rows_ = make_shipments(int(round(need / 0.985)), "PLANT_DC", "P01", did, per, "PO", None)
        for r_ in rows_:
            r_["order_id"] = r_["order_id"].replace(f"PO-{did}", f"PO-{did}")
        ship.extend(rows_)
        receipts = sum(r_["_received_for_stock"] for r_ in rows_)
        closing = opening + receipts - issues
        inv_month.append(dict(dc_id=did, month=str(per), opening_stock_shippers=int(round(opening)),
                              receipts_shippers=int(receipts), issues_shippers=issues,
                              closing_stock_shippers=int(round(closing)),
                              avg_stock_shippers=round((opening + closing) / 2, 1),
                              holding_cost_PKR=int(round((opening + closing) / 2 * HOLD_YR_SHIPPER / 12)),
                              handling_cost_PKR=int(issues * dc_costs.set_index("dc_id").loc[did, "handling_cost_PKR_per_shipper"]),
                              is_projected=int(per == pd.Period("2026-12")),
                              provenance_tag="SYNTHETIC (seed 42); receipts booked in dispatch month"))
        opening = int(round(closing))
dc_inventory = pd.DataFrame(inv_month)

shipments = pd.DataFrame(ship).drop(columns=["_received_for_stock"])
shipments = shipments.sort_values(["dispatch_date", "shipment_id"]).reset_index(drop=True)

# --------------------------------------------------------------------------------------
# 7. SUPPLY, NODES, CONSTRAINTS, SCENARIOS, FACT TABLE, UOM
# --------------------------------------------------------------------------------------
p01_cap_packs = P["plant_cap_packs_per_hr"] * P["plant_hours_per_year"] * P["mango_alloc_of_plant"] / 12
p01_cap = int(round(p01_cap_packs / P["packs_per_shipper"], -2))
p02_cap = int(round(p01_cap * P["backup_cap_ratio"], -2))
avg_month_2025 = ANNUAL_SHIPPERS_2025 / 12
sup_rows = []
for per in MONTHS:
    sup_rows.append(dict(plant_id="P01", month=str(per), production_capacity_shippers=p01_cap,
                         dispatch_capacity_shippers=int(p01_cap * 0.95),
                         variable_cost_PKR_per_shipper=round(PROD_COST_SHIPPER, 2),
                         min_commitment_shippers=int(round(avg_month_2025 * P["min_commit_ratio"], -2)),
                         provenance_tag="capacity ASSUMED from REAL E2 plant speed; cost = M2 BOM + ASSUMED conversion"))
    sup_rows.append(dict(plant_id="P02", month=str(per), production_capacity_shippers=p02_cap,
                         dispatch_capacity_shippers=int(p02_cap * 0.95),
                         variable_cost_PKR_per_shipper=round(PROD_COST_SHIPPER * (1 + P["backup_cost_uplift"]), 2),
                         min_commitment_shippers=0,
                         provenance_tag="ASSUMED (speculative backup plant)"))
supply = pd.DataFrame(sup_rows)

node_rows = []
for p in plants:
    node_rows.append(dict(node_id=p[0], node_name=p[1], node_type="PLANT", status=p[4], province=p[5], lat=p[2], lon=p[3],
                          coordinate_basis="city/plant location (approximate)", throughput_capacity_shippers_per_month=(p01_cap if p[0] == "P01" else p02_cap),
                          storage_capacity_shippers=None, speculative_flag=int(p[4] != "EXISTING"), evidence_ref=p[6], provenance_tag=p[7]))
for d in dcs:
    c = dc_costs.set_index("dc_id").loc[d[0]]
    node_rows.append(dict(node_id=d[0], node_name=d[1], node_type="DC", status=d[4], province=d[5], lat=d[2], lon=d[3],
                          coordinate_basis="city centre (approximate)",
                          throughput_capacity_shippers_per_month=c.throughput_capacity_shippers_per_month,
                          storage_capacity_shippers=c.storage_capacity_shippers, speculative_flag=1, evidence_ref=d[8],
                          provenance_tag="ASSUMED (DC existence not public; city/sales office real)"))
for z in zones:
    node_rows.append(dict(node_id=z[0], node_name=z[1], node_type="ZONE", status="DEMAND", province=z[4], lat=z[2], lon=z[3],
                          coordinate_basis="zone centroid (approximate)", throughput_capacity_shippers_per_month=None,
                          storage_capacity_shippers=None, speculative_flag=0, evidence_ref="", provenance_tag="ASSUMED zone definition"))
nodes = pd.DataFrame(node_rows)

con = []


def add(cid, ctype, scope, rhs, unit, sense, note, tag="ASSUMED"):
    con.append(dict(constraint_id=cid, constraint_type=ctype, scope=scope, value=rhs, unit=unit, sense=sense, note=note, provenance_tag=tag))


for z in ZONE_IDS:
    add(f"C-SVC-{z}", "SERVICE_TIME", z, ZONE_MAXDAYS[z], "days", "<=", "max DC->zone transit days (km/350 per day)")
add("C-PLANT-P01", "PLANT_CAPACITY", "P01", p01_cap, "shippers/month", "<=", "Mango allocation of REAL 24,000 packs/h plant", "ASSUMED (REAL anchor E2)")
add("C-PLANT-P02", "PLANT_CAPACITY", "P02", p02_cap, "shippers/month", "<=", "speculative backup plant")
add("C-MIN-P01", "CONTRACT_MIN", "P01", int(round(avg_month_2025 * P["min_commit_ratio"], -2)), "shippers/month", ">=", "minimum Mango dispatch from main plant")
for _, r in dc_costs.iterrows():
    add(f"C-DCCAP-{r.dc_id}", "DC_CAPACITY", r.dc_id, int(r.throughput_capacity_shippers_per_month), "shippers/month", "<=", "DC throughput if open")
    add(f"C-DCSTO-{r.dc_id}", "DC_STORAGE", r.dc_id, int(r.storage_capacity_shippers), "shippers", "<=", "DC storage if open")
add("C-FLEET-P01", "FLEET_CAPACITY", "P01", 30, "trips/day", "<=", "plant outbound dispatch docks / fleet")
add("C-FLEET-DC", "FLEET_CAPACITY", "ALL_DC", 25, "trips/day", "<=", "outbound trips per DC per day (6-day week)")
add("C-SRC-P02-1", "SOURCING_RESTRICTION", "P02->DC-PES", 0, "flow", "=", "backup plant may not serve DC-PES")
add("C-SRC-P02-2", "SOURCING_RESTRICTION", "P02->DC-ISB", 0, "flow", "=", "backup plant may not serve DC-ISB")
add("C-SINGLE", "SOURCING_RULE", "each zone", 1, "DC", "=", "baseline & MILP-single-source variant: one serving DC per zone")
constraints = pd.DataFrame(con)

scn = pd.DataFrame([
    ("S0", "Base", "-", "-", 1.0, "Baseline parameters"),
    ("S1", "Fuel +15%", "fuel_index", "all months", 1.15, "diesel price index x1.15; freight multiplier via pass-through 0.73"),
    ("S2", "Demand +20%", "demand", "all zones", 1.20, "unconstrained zone demand x1.20 (peak-month capacity binds)"),
    ("S3", "Plant outage", "P01 capacity", "Sheikhupura Jun-Jul 2026", 0.0, "P01 offline 1 Jun-31 Jul 2026 (61 days, peak season), no pre-build inventory; P02 backup available"),
    ("S4", "One DC unavailable", "DC availability", "DC-KHI", 0.0, "Karachi DC closed (largest DC); flows must be re-routed"),
    ("S5", "Volume freight discount", "freight rate", "lanes >= threshold", 0.95, "5% discount on lanes above 20,000 shippers/month commitment"),
], columns=["scenario_id", "scenario_name", "parameter", "scope", "multiplier_or_value", "description"])
scn["provenance_tag"] = "ASSUMED scenario design (brief Section 4)"

uom = pd.DataFrame([
    ("pack", "shipper", 1 / 27, "M2 BOM v1.0 CONFIRMED"),
    ("shipper", "pack", 27, "M2 BOM v1.0 CONFIRMED"),
    ("pallet", "shipper", 60, "M2 product_master.csv"),
    ("shipper", "tonne", SHIPPER_T, "ASSUMED 218 g/pack + 0.1 kg tray"),
    ("shipper", "kg", SHIPPER_T * 1000, "ASSUMED"),
    ("pallet", "tonne", 60 * SHIPPER_T, "DERIVED"),
], columns=["from_uom", "to_uom", "factor", "source"])

# fact table: lane x month (dashboard grain)
s = shipments.copy()
s["month"] = pd.to_datetime(s.dispatch_date).dt.to_period("M").astype(str)
s["delivered_n"] = (s.delivery_status == "DELIVERED").astype(int)
s["tonne_km"] = s.weight_tonnes * s.distance_km
for c in ("on_time_flag", "in_full_flag", "otif_flag", "damage_shippers", "quantity_received_shippers"):
    s[c] = pd.to_numeric(s[c]).fillna(0)
fact = (s.groupby(["lane_id", "origin_id", "dest_id", "tier", "month"], as_index=False)
        .agg(shipments=("shipment_id", "count"), delivered_shipments=("delivered_n", "sum"),
             shippers_shipped=("quantity_shipped_shippers", "sum"), shippers_received=("quantity_received_shippers", "sum"),
             tonnes=("weight_tonnes", "sum"), tonne_km=("tonne_km", "sum"), freight_PKR=("freight_PKR", "sum"),
             on_time_shipments=("on_time_flag", "sum"), otif_shipments=("otif_flag", "sum"),
             damage_shippers=("damage_shippers", "sum")))
fact["provenance_tag"] = "DERIVED from shipments (grain lane x dispatch month)"

# --------------------------------------------------------------------------------------
# 8. WRITE
# --------------------------------------------------------------------------------------
tables = dict(nodes=nodes, demand_monthly=demand, supply=supply, lanes_and_distances=lanes, freight_rates=freight_rates,
              dc_costs=dc_costs, shipments=shipments, inventory_params=inventory_params, constraints=constraints,
              scenarios=scn, fuel_index_monthly=fuel, dc_inventory_monthly=dc_inventory, unit_conversions=uom,
              fact_lane_month=fact)
for name, df in tables.items():
    df.to_csv(f"{HERE}/{name}.csv", index=False)
print({k: len(v) for k, v in tables.items()})
print("annual shippers 2025:", round(ANNUAL_SHIPPERS_2025), " packs:", round(ANNUAL_PACKS_2025),
      " tonnes:", round(ANNUAL_SHIPPERS_2025 * SHIPPER_T))

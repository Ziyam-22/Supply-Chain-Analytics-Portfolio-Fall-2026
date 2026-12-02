"""
prepare_m2_carryover.py  --  Milestone 3 / Step 6 linkage to Assignment 1 (M2)
=============================================================================
Reads the Milestone 2 outputs for the SAME product (FV-MG-200, BOM v1.0) and writes
two small input tables that the M3 generator uses, so the M3 data generator does not
need the M2 folder at run time.

    m2_dc_carryover.csv    : per M2 DC -> demand share, CV, lead time mean/sd, promised LT,
                             on-time %, (all FV-MG-200)           [provenance: DERIVED from M2]
    m2_season_pattern.csv  : per calendar month -> median NON-Ramadan seasonal factor (FV-MG-200)
    m2_global.csv          : partial-delivery rate, disruption rate, holding rate, ordering cost,
                             unit cost, lot size, MOQ, z-value used in M2

Usage:  python prepare_m2_carryover.py "<path to Project Milestone 2>"  <output_dir>
"""
import sys
import pandas as pd

m2, out = sys.argv[1], sys.argv[2]
SKU = "FV-MG-200"

d = pd.read_csv(f"{m2}/01_Data/demand_daily.csv")
d = d[d.sku_id == SKU]
lt = pd.read_csv(f"{m2}/02_Analysis/step2_lt_stats.csv")
lt = lt[lt.sku_id == SKU].set_index("location_id")
orders = pd.read_csv(f"{m2}/01_Data/replenishment_orders.csv")
orders = orders[orders.sku_id == SKU]
pol = pd.read_csv(f"{m2}/01_Data/costs_and_policy.csv")
pol = pol[pol.sku_id == SKU].set_index("location_id")

rows = []
tot = d.gross_demand_cartons.sum()
for dc, g in d.groupby("location_id"):
    rows.append(dict(
        m2_dc=dc,
        m2_share_of_mango_demand=round(g.gross_demand_cartons.sum() / tot, 4),
        m2_avg_daily_packs=round(g.gross_demand_cartons.mean(), 2),
        m2_cv_demand=round(g.gross_demand_cartons.std() / g.gross_demand_cartons.mean(), 4),
        m2_avg_lt_days=round(lt.loc[dc, "avg_lt_days"], 3),
        m2_std_lt_days=round(lt.loc[dc, "std_lt_days"], 3),
        m2_promised_lt_days=lt.loc[dc, "promised_lt_days"],
        m2_on_time_pct=round(lt.loc[dc, "on_time_pct"], 2),
        m2_current_rop_packs=int(pol.loc[dc, "current_ROP_cartons"]),
        provenance_tag="DERIVED from Milestone 2 outputs (FV-MG-200)"))
pd.DataFrame(rows).to_csv(f"{out}/m2_dc_carryover.csv", index=False)

season = (d[d.is_ramadan == 0].groupby("month").seasonal_factor.median().round(3)
          .rename("m2_base_seasonal_factor").reset_index())
season["provenance_tag"] = "DERIVED from Milestone 2 demand_daily (non-Ramadan median)"
season.to_csv(f"{out}/m2_season_pattern.csv", index=False)

glob = pd.DataFrame([
    ("partial_delivery_rate", round(orders.partial_delivery_flag.mean(), 4), "M2 replenishment_orders (FV-MG-200)"),
    ("disruption_rate", round(orders.disruption_flag.mean(), 4), "M2 replenishment_orders (FV-MG-200)"),
    ("unit_cost_PKR_per_pack", 32.91, "M2 BOM v1.0 direct material cost roll-up"),
    ("annual_holding_rate", 0.25, "M2 ASSUMED"),
    ("ordering_cost_PKR", 2500, "M2 ASSUMED"),
    ("service_level", 0.95, "M2 default"),
    ("z_value", 1.645, "M2 default"),
    ("packs_per_shipper", 27, "M2 BOM v1.0 (CONFIRMED)"),
    ("shippers_per_pallet", 60, "M2 product_master.csv"),
    ("moq_packs", 540, "M2 ASSUMED (20 shippers)"),
], columns=["parameter", "value", "source"])
glob.to_csv(f"{out}/m2_global.csv", index=False)
print("written:", out)

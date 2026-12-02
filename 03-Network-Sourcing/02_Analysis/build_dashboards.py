"""Builds ../03_Dashboards/M3_Dashboards.html (single self-contained file, 3 tabs) from the model outputs and synthetic shipments."""
import json, sys, pandas as pd
dd = "../01_Data"
S = pd.read_csv("scenario_results.csv"); N = pd.read_csv("node_utilisation.csv"); F = pd.read_csv("plan_flows_monthly.csv")
L = pd.read_csv("lane_allocation.csv"); SE = pd.read_csv("sensitivity_top5.csv"); sh = pd.read_csv(f"{dd}/shipments.csv")
sh = sh[(sh.delivery_status == "DELIVERED")].copy(); sh["month"] = sh.dispatch_date.str[:7]
g = sh.groupby(["month", "tier"]).agg(n=("shipment_id", "count"), ot=("on_time_flag", "sum"), inf=("in_full_flag", "sum"), otif=("otif_flag", "sum"),
                                       qty=("quantity_shipped_shippers", "sum"), fr=("freight_PKR", "sum"), tkm=("weight_tonnes", "sum")).reset_index()
gz = sh[sh.tier == "DC_ZONE"].groupby(["dest_id"]).agg(n=("shipment_id", "count"), otif=("otif_flag", "sum"), ot=("on_time_flag", "sum")).reset_index()
data = dict(
    scen=S[["scenario_id", "scenario", "model", "operating_cost", "economic_cost", "distribution_cost", "unmet_shippers", "open_dcs", "open_dc_list", "wtd_transit_days", "cost_per_shipper_delivered"]].fillna(0).round(2).to_dict("records"),
    util=N.fillna(0).round(3).to_dict("records"),
    flows=F[F.tier == "DC_ZONE"].groupby(["scenario_id", "model", "month", "origin_id"]).shippers.sum().reset_index().round(0).to_dict("records"),
    lanes=L[L.tier == "DC_ZONE"].round(0).to_dict("records"),
    kpi=g.round(2).to_dict("records"), zone=gz.to_dict("records"), sens=SE.fillna("").round(3).to_dict("records"))
html = open("dashboard_template.html").read().replace("/*DATA*/null", json.dumps(data))
import os; os.makedirs("../03_Dashboards", exist_ok=True)
open("../03_Dashboards/M3_Dashboards.html", "w").write(html); print(len(html) // 1024, "KB")

"""
build_documentation.py -- writes evidence_pack.csv, assumptions_register.csv, data_dictionary.csv
Usage: python build_documentation.py <project_root>
The data dictionary build FAILS if any column of any CSV in 01_Data has no description (completeness check).
"""
import sys
import pandas as pd

R = sys.argv[1]
ACC = "2026-11-30"

# ------------------------------------------------------------------------------------------------ evidence pack
ev = [
 ("E1", "Nestlé Pakistan plants", "Sheikhupura and Kabirwala are multi-product factories; Islamabad and Karachi are water factories; annual report 2025 also lists a Port Qasim factory.", "REAL",
  "https://www.devex.com/organizations/nestle-pakistan-150188 ; https://dps.psx.com.pk/download/document/272860.pdf (Directors' Report p.4)", "nodes P01/P02", "Which plant makes Fruita Vitals Mango other than Sheikhupura is NOT public."),
 ("E2", "Fruita Vitals plant", "USD 22 m Fruita Vitals plant inaugurated at Sheikhupura in Oct 2019; capacity 24,000 units per hour.", "REAL",
  "https://pk.vlex.com/vid/nestle-inaugurates-new-plant-820076933 ; https://en.dailypakistan.com.pk/?p=118896", "supply capacity (P01)", "'Units' not defined in source; treated as packs. Plant-wide, all flavours/sizes."),
 ("E3", "Net sales", "Net sales PKR 199,069,166 thousand (2025) vs 193,205,756 thousand (2024), +3.03%.", "REAL",
  "https://mettisglobal.news/Nestle-Pakistan-PAT-jumps-16-total-dividend-hits-Rs557-per-share-58560 ; https://www.dawn.com/news/1976863", "volume anchor (DERIVED)", "Company-level; Fruita Vitals share not disclosed."),
 ("E4", "Service levels", "Annual report 2025 Supply Chain section (p.36): customer order fulfilment 99.5%, on-time delivery 90.7%, vehicle capacity utilisation 95.7%. OTIF not reported.", "REAL",
  "https://dps.psx.com.pk/download/document/272860.pdf (p.36)", "service calibration (V13a)", "Company-wide, not product- or lane-specific."),
 ("E5", "Sales offices", "Company directory (p.25) lists regional sales offices in Quetta, Hyderabad, Gujranwala, Faisalabad, Multan, Islamabad, Peshawar and Karachi; no warehouse/DC counts are reported.", "REAL",
  "https://dps.psx.com.pk/download/document/272860.pdf (p.25)", "DC city selection", "Sales offices are not distribution centres; DC existence is ASSUMED."),
 ("E6", "Freight rates and diesel", "Karachi-Lahore freight Rs14,000/t after April 2026 hike (was ~Rs10,000/t, earlier Rs9,000); diesel Rs520.35/L after a Rs184.49 rise; later anchors Rs385.54 (11 Apr), Rs354.35 (Jul), -Rs32.63 cut (Aug).", "REAL",
  "https://en.dailypakistan.com.pk/04-Apr-2026/karachi-lahore-freight-jumps-to-rs14000-per-ton-after-big-increase-in-diesel-price ; https://nukta.com/fuel-price-ripples-throughtrade-freightrates ; https://dailytimes.com.pk/1475935/freight-transport-fares-drop-40-after-fuel-price-cut-in-pakistan/ ; https://en.dailypakistan.com.pk/18-Jul-2026/transporters-raise-freight-charges-by-15-after-big-increase-in-diesel-price ; https://tribune.com.pk/story/2625209/fares-reduced-after-diesel-price-cut", "freight_rates, fuel_index", "News reports of association announcements, not tariff schedules; 2024-25 diesel series is ASSUMED."),
 ("E7", "Warehouse rents", "Asking rents ~Rs30-38/sq ft/month (Faisalabad M3 Industrial City) and ~Rs50-75/sq ft (Lahore Kot Lakhpat / Quaid-e-Azam Industrial Estate).", "REAL",
  "https://zameen.com/Property/faisalabad_m3_industrial_city_ideal_warehouse_for_rent_200_000_sqft_for_large_storage_at_faisalabad_city-52208258-17454-4.html ; https://www.zameen.com/Property/lahore_quaid-e-azam_industrial_estate_35000_square_feet_warehouse_for_rent-49816746-8374-4.html", "dc_costs.rent", "Listing asks, not signed rents; other cities scaled ASSUMED."),
 ("E8", "Retail price", "Fruita Vitals 200 ml packs list at about Rs71-80 on e-grocery sites.", "REAL",
  "https://www.foodpanda.pk/groceries/product/600UXB/nestle-fruita-vitals-chaunsa-mango-nectar-200ml", "ex-factory price assumption", "Online retail price; trade margin and tax split ASSUMED."),
 ("E9", "Ramadan dates", "Ramadan 2026 expected to start 19 Feb 2026 (PMD forecast); Ramadan 2027 expected 8-9 Feb 2027.", "REAL",
  "https://dailytimes.com.pk/?p=1446285 ; https://arynews.tv/ramadan-2027-start-and-end-dates-revealed-in-pakistan", "demand seasonality", "2024 (12 Mar) and 2025 (2 Mar) start dates are used from general knowledge and tagged ASSUMED - verify before submission."),
 ("E10", "Product definition", "FV-MG-200 BOM v1.0: 27 packs per shipper, 60 shippers per pallet, direct material PKR 32.91/pack, demand shares by DC, lead-time statistics.", "DERIVED",
  "Milestone 2 submission (00_BOM, 02_Analysis)", "UOM, holding cost, inventory_params, DC shares", "M2 'carton' = one 200 ml pack; M2 volumes are ~46x smaller than M3 scale (see README)."),
]
pd.DataFrame(ev, columns=["evidence_id", "topic", "fact", "tag", "source_url_or_document", "used_in", "caveat"]).assign(accessed=ACC).to_csv(f"{R}/00_Evidence/evidence_pack.csv", index=False)

# ------------------------------------------------------------------------------------------------ assumptions
A = [
 ("A01", "Volume", "Fruita Vitals share of Nestlé Pakistan net sales", "Not disclosed; used to scale volume to a defensible magnitude", "2%", "4%", "6%", "Linear in all volumes; drives shipment count and absolute PKR"),
 ("A02", "Volume", "Mango 200 ml share of Fruita Vitals sales", "Mango is the most popular flavour (M2 A01); size mix unknown", "25%", "35%", "45%", "Linear in volume"),
 ("A03", "Volume", "Ex-factory price per 200 ml pack (PKR)", "Retail ~Rs71-80 (E8) less trade margin and tax", "48", "55", "62", "Inverse effect on pack volume"),
 ("A04", "Demand", "Annual volume growth", "Mild nominal growth; company sales +3% (E3)", "0%", "3%", "6%", "Shifts yearly totals"),
 ("A05", "Units", "Gross pack weight (g) + tray per shipper (kg)", "200 ml x ~1.03 g/ml + sleeve/straw; tray 0.1 kg", "200 g", "218 g + 0.1 kg", "235 g", "All tonne and tonne-km metrics"),
 ("A06", "Network", "Road circuity factor (road km / straight km)", "Typical 1.2-1.4 for Pakistan road network", "1.25", "1.30", "1.40", "Freight cost and lead time scale with distance"),
 ("A07", "Network", "Truck km per day (service-window arithmetic)", "~8 h driving incl. loading", "300", "350", "450", "Which DC->zone lanes are service-feasible"),
 ("A08", "Demand", "Ramadan uplift on monthly index", "M2 used +40%; juice demand peaks around iftar", "15%", "25%", "40%", "Peak-month capacity and stockouts"),
 ("A09", "Supply", "Plant operating hours per year (20 h x 300 d)", "Practical dual-shift operation", "4,800", "6,000", "7,200", "Plant capacity and outage scenario headroom"),
 ("A10", "Supply", "Share of plant capacity available to Mango 200 ml", "Plant also makes other flavours/sizes", "45%", "55%", "65%", "Whether peak month fits without backup plant"),
 ("A11", "Supply", "Backup plant (Kabirwala) capacity as % of P01 - SPECULATIVE", "No public evidence it makes Fruita Vitals", "20%", "40%", "60%", "Plant-outage scenario outcome"),
 ("A12", "Cost", "Conversion cost per pack on top of BOM direct materials (PKR)", "BOM v1.0 has direct materials only (PKR 32.91)", "4", "6", "9", "Production cost level; not location-dependent so small effect on network choice"),
 ("A13", "Supply", "Minimum monthly commitment at P01 as % of avg monthly demand", "Take-or-pay style contract to protect plant utilisation", "40%", "60%", "75%", "Limits shifting volume to Kabirwala"),
 ("A14", "Cost", "DC handling cost per shipper (PKR)", "Warehouse labour and equipment", "12", "18", "30", "Throughput-proportional; favours fewer handlings"),
 ("A15", "Cost", "Gross warehouse area per pallet position (sq ft)", "Rack + aisle + docks", "15", "20", "30", "DC fixed cost"),
 ("A16", "Cost", "DC overhead on rent (labour, utilities, security)", "Typical 3PL cost structure", "30%", "45%", "60%", "DC fixed cost"),
 ("A17", "Cost", "Set-up capex per candidate DC (PKR)", "Racking, IT, fit-out", "8 m", "12 m", "20 m", "Payback of opening a candidate DC"),
 ("A18", "Cost", "Truck cost multipliers vs large-truck tonne-km (S 2.2, M 1.5, L 1.0, XL 0.9)", "Small vehicles cost more per tonne-km", "-20%", "base", "+20%", "Tier-2 delivery cost"),
 ("A19", "Cost", "Fuel pass-through to freight = 0.73", "DERIVED from E6: +40% freight on +55% diesel", "0.50", "0.73", "0.90", "Fuel +15% scenario size"),
 ("A20", "Cost", "Base freight rate PKR 8.33 per tonne-km (large truck, diesel Rs335.86)", "DERIVED from E6: Rs10,000/t over ~1,200 km", "7.5", "8.33", "11.7", "All freight; April-2026 level is the high case"),
 ("A21", "Service", "DC->zone late-delivery probability (tuned to REAL 90.7% OTD)", "E4 company-wide on-time delivery", "5%", "9.3%", "15%", "On-time KPI"),
 ("A22", "Service", "Damage probability per shipment 2%", "M2 LOG-003 lesson: fixed probability not scaled by volume", "1%", "2%", "3%", "OTIF"),
 ("A23", "Network", "DC existence for the 8 existing DCs", "Carried from M2; cities match company sales offices (E5)", "n/a", "as M2", "n/a", "Baseline footprint"),
 ("A24", "Network", "Candidate DC cities (Gujranwala, Sukkur, Bahawalpur, Sargodha) - SPECULATIVE", "Gaps in coverage of M2 network", "n/a", "as listed", "n/a", "MILP opening decisions"),
 ("A25", "Demand", "Ramadan 2024/2025 start dates (12 Mar 2024, 2 Mar 2025)", "General knowledge; 2026 per E9", "+-1 d", "as listed", "+-1 d", "Seasonal index timing only"),
 ("A26", "Cost", "Diesel series 2024-2025 (PKR/L) - 2026 shaped by REAL anchors", "No public series gathered", "-10%", "as series", "+10%", "Fuel index trend"),
 ("A27", "Time", "Dec 2026 treated as projected/planned (flag is_projected); 557 shipments left open", "Today is 30 Nov 2026", "n/a", "as flagged", "n/a", "Open-case reporting"),
]
pd.DataFrame(A, columns=["assumption_id", "category", "description", "rationale", "low", "base", "high", "impact_if_wrong"]).assign(provenance_tag="ASSUMED (or DERIVED where stated)").to_csv(f"{R}/00_Evidence/assumptions_register.csv", index=False)

# ------------------------------------------------------------------------------------------------ data dictionary
G = {  # generic column -> (unit, description)
 "provenance_tag": ("text", "REAL / DERIVED / ASSUMED / SYNTHETIC tag with method"),
 "product_id": ("key", "FV-MG-200 (Fruita Vitals Mango 200 ml, BOM v1.0)"),
 "month": ("YYYY-MM", "Calendar month"), "year": ("year", "Calendar year"), "month_num": ("1-12", "Calendar month number"),
 "dc_id": ("key", "FK to nodes.node_id (DC)"), "plant_id": ("key", "FK to nodes.node_id (plant)"), "zone_id": ("key", "FK to nodes.node_id (demand zone)"),
 "lane_id": ("key", "FK to lanes_and_distances.lane_id"), "origin_id": ("key", "FK to nodes.node_id"), "dest_id": ("key", "FK to nodes.node_id"),
 "tier": ("enum", "PLANT_DC (replenishment) or DC_ZONE (delivery to demand zone)"), "is_projected": ("0/1", "1 = Dec 2026 (not yet actual)"),
 "status": ("enum", "EXISTING / CANDIDATE / BACKUP_SPECULATIVE / DEMAND"), "evidence_ref": ("text", "Evidence IDs in 00_Evidence/evidence_pack.csv"),
}
S = {  # table.column -> (unit, description)
 "nodes.node_id": ("key", "Plant P01-P02, DC-xxx, or zone Z01-Z12"), "nodes.node_name": ("text", "Name"), "nodes.node_type": ("enum", "PLANT / DC / ZONE"),
 "nodes.province": ("text", "Province"), "nodes.lat": ("deg", "Latitude (approximate city/plant location)"), "nodes.lon": ("deg", "Longitude"),
 "nodes.coordinate_basis": ("text", "How the coordinate was chosen"), "nodes.throughput_capacity_shippers_per_month": ("shippers/month", "Plant production or DC handling capacity"),
 "nodes.storage_capacity_shippers": ("shippers", "DC storage capacity"), "nodes.speculative_flag": ("0/1", "1 = location or role is speculative / not public"),
 "demand_monthly.unconstrained_demand_shippers": ("shippers", "True demand; annual sum reconciles to the derived volume anchor"),
 "demand_monthly.fulfilled_demand_shippers": ("shippers", "Demand actually served (= sum of DC->zone shipments dispatched that month)"),
 "demand_monthly.lost_sales_shippers": ("shippers", "Unconstrained - fulfilled"), "demand_monthly.unconstrained_demand_packs": ("packs", "Shippers x 27"),
 "demand_monthly.seasonal_index": ("ratio", "Monthly index; mean = 1.0 per zone-year"), "demand_monthly.ramadan_days": ("days", "Ramadan days falling in the month"),
 "demand_monthly.is_ramadan_month": ("0/1", "Any Ramadan day in month"), "demand_monthly.is_eid_fitr_month": ("0/1", "Month containing Eid-ul-Fitr"),
 "demand_monthly.is_mango_season": ("0/1", "May-Aug"), "demand_monthly.is_fuel_shock_month": ("0/1", "April 2026 diesel/freight shock (E6)"),
 "supply.production_capacity_shippers": ("shippers/month", "Mango allocation of plant capacity"), "supply.dispatch_capacity_shippers": ("shippers/month", "95% of production capacity (dock limit)"),
 "supply.variable_cost_PKR_per_shipper": ("PKR/shipper", "(BOM direct material + conversion) x 27; backup plant +8%"), "supply.min_commitment_shippers": ("shippers/month", "Minimum dispatch commitment"),
 "lanes_and_distances.mode": ("enum", "ROAD (rail not evidenced; excluded)"), "lanes_and_distances.straight_km": ("km", "Haversine distance"),
 "lanes_and_distances.road_km": ("km", "Straight km x circuity (min 20 km)"), "lanes_and_distances.circuity_factor": ("ratio", "1.30 ASSUMED"),
 "lanes_and_distances.transit_days": ("days", "ceil(road_km / 350)"), "lanes_and_distances.lt_mean_days": ("days", "Mean lead time (M2-derived for P01->existing DCs)"),
 "lanes_and_distances.lt_sd_days": ("days", "Lead-time standard deviation"), "lanes_and_distances.promised_lt_days": ("days", "Promised lead time"),
 "lanes_and_distances.feasible_lane": ("0/1", "1 = service window and sourcing rules satisfied"), "lanes_and_distances.service_restriction": ("text", "Reason a lane is infeasible"),
 "lanes_and_distances.baseline_lane_flag": ("0/1", "1 = lane used by the as-is dispatch rule"),
 "freight_rates.rate_id": ("key", "lane + truck type"), "freight_rates.truck_type": ("enum", "S / M / L / XL"), "freight_rates.currency": ("text", "PKR"),
 "freight_rates.pkr_per_shipper_fixed": ("PKR/shipper", "Fixed per-unit charge (0 in baseline)"), "freight_rates.pkr_per_shipper_km": ("PKR/shipper-km", "Variable rate at fuel index 1.0"),
 "freight_rates.pkr_per_tonne_km": ("PKR/t-km", "Same rate expressed per tonne-km"), "freight_rates.fuel_index_base": ("ratio", "1.0 = diesel Rs335.86/L"),
 "freight_rates.fuel_pass_through": ("ratio", "Share of diesel change passed to freight (0.73)"), "freight_rates.truck_capacity_pallets": ("pallets", "Cube-limited truck capacity"),
 "freight_rates.truck_capacity_shippers": ("shippers", "Pallets x 60"), "freight_rates.truck_capacity_tonnes": ("tonnes", "Shippers x 0.005986"),
 "freight_rates.min_charge_PKR": ("PKR", "Minimum charge per trip"), "freight_rates.volume_discount_pct": ("fraction", "0 in baseline; 5% used in scenario S5"),
 "freight_rates.discount_threshold_shippers_per_month": ("shippers", "Lane volume above which discount applies"),
 "fuel_index_monthly.diesel_PKR_per_litre": ("PKR/L", "Monthly average diesel price"), "fuel_index_monthly.fuel_index": ("ratio", "Diesel / 335.86"),
 "fuel_index_monthly.freight_multiplier": ("ratio", "1 + 0.73 x (fuel_index - 1)"),
 "dc_costs.fixed_monthly_cost_PKR": ("PKR/month", "Rent x area x 1.45 overhead"), "dc_costs.rent_PKR_per_sqft_month": ("PKR/sq ft", "Anchored on E7"),
 "dc_costs.storage_area_sqft": ("sq ft", "Pallet positions x 20"), "dc_costs.handling_cost_PKR_per_shipper": ("PKR/shipper", "Handling"),
 "dc_costs.throughput_capacity_shippers_per_month": ("shippers/month", "Existing: 1.30 x peak baseline issues; candidates: 25,000"),
 "dc_costs.storage_capacity_shippers": ("shippers", "45% of monthly throughput"), "dc_costs.opening_decision_baseline": ("0/1", "1 = open in as-is network"),
 "dc_costs.holding_cost_PKR_per_shipper_month": ("PKR/shipper-month", "25% x PKR 32.91 x 27 / 12"), "dc_costs.setup_capex_PKR": ("PKR", "One-off cost to open a candidate"),
 "dc_costs.capex_life_years": ("years", "Amortisation period"), "dc_costs.exit_cost_PKR": ("PKR", "One-off cost to close an existing DC (2 months fixed cost)"),
 "shipments.shipment_id": ("key", "One truck movement"), "shipments.order_id": ("key", "ORD (DC->zone) or PO (plant->DC); one order can have 1-4 trucks - do NOT sum order-level fields"),
 "shipments.truck_type": ("enum", "S/M/L/XL"), "shipments.rate_id": ("key", "FK to freight_rates"), "shipments.dispatch_date": ("date", "Dispatch"),
 "shipments.promised_date": ("date", "Dispatch + promised lead time"), "shipments.delivered_date": ("date", "Null while IN_TRANSIT / PLANNED (open cases by design)"),
 "shipments.delivery_status": ("enum", "DELIVERED / IN_TRANSIT (after 30 Nov 2026) / PLANNED (dispatch from 1 Dec 2026)"),
 "shipments.quantity_shipped_shippers": ("shippers", "Loaded quantity (the additive quantity measure)"), "shipments.quantity_received_shippers": ("shippers", "Shipped - damage - short-shipped"),
 "shipments.pallets": ("pallets", "ceil(shippers/60)"), "shipments.weight_tonnes": ("tonnes", "Shippers x 0.005986"), "shipments.distance_km": ("km", "Lane road km"),
 "shipments.freight_PKR": ("PKR", "max(min charge, rate x km x shippers x fuel multiplier)"), "shipments.fuel_index": ("ratio", "Fuel index of dispatch month"),
 "shipments.damage_shippers": ("shippers", "Damaged on arrival"), "shipments.short_shipped_shippers": ("shippers", "Partial delivery shortfall (plant->DC)"),
 "shipments.disruption_flag": ("0/1", "Disruption event (+2-4 days)"), "shipments.delay_days": ("days", "Actual - promised lead time"),
 "shipments.on_time_flag": ("0/1", "Delivered <= promised date"), "shipments.in_full_flag": ("0/1", "No damage and no shortage"), "shipments.otif_flag": ("0/1", "on_time x in_full"),
 "inventory_params.catchment_zones": ("text", "Zones whose demand this DC serves for parameter purposes"), "inventory_params.catchment_basis": ("text", "Rule used for catchment"),
 "inventory_params.annual_demand_shippers_2026": ("shippers", "Catchment demand 2026"), "inventory_params.avg_daily_demand_shippers": ("shippers/day", "Annual / 365"),
 "inventory_params.cv_demand": ("ratio", "M2 CV carried forward"), "inventory_params.std_daily_demand_shippers": ("shippers/day", "CV x mean"),
 "inventory_params.avg_lead_time_days": ("days", "From P01 lane"), "inventory_params.std_lead_time_days": ("days", "From P01 lane"), "inventory_params.service_level": ("fraction", "0.95 (M2)"),
 "inventory_params.z_value": ("z", "1.645 (M2)"), "inventory_params.sigma_DLT_shippers": ("shippers", "sqrt(L x sd_d^2 + d^2 x sd_L^2)"),
 "inventory_params.safety_stock_shippers": ("shippers", "z x sigma_DLT"), "inventory_params.demand_during_LT_shippers": ("shippers", "d x L"),
 "inventory_params.reorder_point_shippers": ("shippers", "d x L + SS"), "inventory_params.eoq_shippers": ("shippers", "sqrt(2DS/H), S = PKR 2,500, H = 25% x PKR 888.57/shipper"),
 "inventory_params.order_qty_shippers": ("shippers", "EOQ rounded up to 60-shipper pallets, floor 9 pallets"), "inventory_params.order_cost_PKR": ("PKR", "M2 value"),
 "inventory_params.annual_holding_rate": ("fraction", "M2 value 0.25"), "inventory_params.holding_cost_PKR_per_shipper_year": ("PKR/shipper-yr", "0.25 x 32.91 x 27"),
 "inventory_params.m2_avg_lead_time_days": ("days", "M2 reference (existing DCs)"), "inventory_params.m2_cv_demand": ("ratio", "M2 reference"),
 "inventory_params.m2_current_rop_packs": ("packs", "M2 baseline ROP at M2 scale (for reference only)"), "inventory_params.m2_link": ("text", "What was carried from M2"),
 "constraints.constraint_id": ("key", "Constraint ID"), "constraints.constraint_type": ("enum", "SERVICE_TIME / PLANT_CAPACITY / CONTRACT_MIN / DC_CAPACITY / DC_STORAGE / FLEET_CAPACITY / SOURCING_*"),
 "constraints.scope": ("text", "Node or lane the constraint applies to"), "constraints.value": ("number", "Right-hand side"), "constraints.unit": ("text", "Unit of value"),
 "constraints.sense": ("text", "<=, >= or ="), "constraints.note": ("text", "Description"),
 "scenarios.scenario_id": ("key", "S0-S5"), "scenarios.scenario_name": ("text", "Name"), "scenarios.parameter": ("text", "Parameter changed"), "scenarios.scope": ("text", "Where it applies"),
 "scenarios.multiplier_or_value": ("number", "Multiplier or value applied"), "scenarios.description": ("text", "Definition"),
 "dc_inventory_monthly.opening_stock_shippers": ("shippers", "Opening stock"), "dc_inventory_monthly.receipts_shippers": ("shippers", "Tier-1 received quantity, booked in dispatch month"),
 "dc_inventory_monthly.issues_shippers": ("shippers", "Tier-2 shipped quantity"), "dc_inventory_monthly.closing_stock_shippers": ("shippers", "Opening + receipts - issues"),
 "dc_inventory_monthly.avg_stock_shippers": ("shippers", "(Opening + closing)/2"), "dc_inventory_monthly.holding_cost_PKR": ("PKR", "avg stock x holding / 12"),
 "dc_inventory_monthly.handling_cost_PKR": ("PKR", "issues x handling cost"),
 "unit_conversions.from_uom": ("text", "Source unit"), "unit_conversions.to_uom": ("text", "Target unit"), "unit_conversions.factor": ("number", "Multiply from-quantity by factor"), "unit_conversions.source": ("text", "Provenance"),
 "fact_lane_month.shipments": ("count", "Trucks dispatched in month"), "fact_lane_month.delivered_shipments": ("count", "Of which DELIVERED"),
 "fact_lane_month.shippers_shipped": ("shippers", "Sum shipped"), "fact_lane_month.shippers_received": ("shippers", "Sum received (delivered only)"), "fact_lane_month.tonnes": ("tonnes", "Sum weight"),
 "fact_lane_month.tonne_km": ("t-km", "Sum weight x km"), "fact_lane_month.freight_PKR": ("PKR", "Sum freight"), "fact_lane_month.on_time_shipments": ("count", "Delivered on time"),
 "fact_lane_month.otif_shipments": ("count", "Delivered on time and in full"), "fact_lane_month.damage_shippers": ("shippers", "Sum damaged"),
 "m2_dc_carryover.m2_dc": ("key", "M2 DC id"), "m2_dc_carryover.m2_share_of_mango_demand": ("fraction", "M2 share of FV-MG-200 demand"), "m2_dc_carryover.m2_avg_daily_packs": ("packs/day", "M2 mean daily demand"),
 "m2_dc_carryover.m2_cv_demand": ("ratio", "M2 CV"), "m2_dc_carryover.m2_avg_lt_days": ("days", "M2 mean lead time"), "m2_dc_carryover.m2_std_lt_days": ("days", "M2 lead-time sd"),
 "m2_dc_carryover.m2_promised_lt_days": ("days", "M2 promised LT"), "m2_dc_carryover.m2_on_time_pct": ("%", "M2 on-time %"), "m2_dc_carryover.m2_current_rop_packs": ("packs", "M2 current ROP"),
 "m2_season_pattern.m2_base_seasonal_factor": ("ratio", "M2 non-Ramadan median seasonal factor"), "m2_global.parameter": ("text", "Parameter"), "m2_global.value": ("number", "Value"), "m2_global.source": ("text", "Source"),
}
rows, missing = [], []
import glob, os
for f in sorted(glob.glob(f"{R}/01_Data/*.csv")):
    t = os.path.basename(f)[:-4]
    for c in pd.read_csv(f, nrows=5).columns:
        d = S.get(f"{t}.{c}") or G.get(c)
        if d is None:
            missing.append(f"{t}.{c}")
            continue
        rows.append((t, c, d[0], d[1]))
if missing:
    sys.exit(f"MISSING DICTIONARY ENTRIES: {missing}")
pd.DataFrame(rows, columns=["table", "column", "unit_or_type", "description"]).to_csv(f"{R}/data_dictionary.csv", index=False)
print("dictionary rows:", len(rows))

"""Builds M3_Network_Model.xlsx: live-formula hand instance (Solver-ready), results, sensitivity, reconciliation, Power Query + Solver steps."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
B = Font(bold=True); H = PatternFill("solid", fgColor="DDEBF7"); IN = Font(color="0000FF")
LABEL = "Illustrative model built from public information and synthetic data. Not company internal data."
wb = Workbook()
def sheet(name, first=False):
    ws = wb.active if first else wb.create_sheet(); ws.title = name; ws["A1"] = LABEL; ws["A1"].font = Font(italic=True, color="C00000"); return ws
def hdr(ws, r, vals):
    for i, v in enumerate(vals, 1):
        c = ws.cell(r, i, v); c.font = B; c.fill = H
def df_to(ws, df, r0):
    hdr(ws, r0, list(df.columns))
    for i, row in enumerate(df.itertuples(index=False), r0 + 1):
        for j, v in enumerate(row, 1): ws.cell(i, j, None if pd.isna(v) else v)
    for j in range(1, len(df.columns) + 1): ws.column_dimensions[get_column_letter(j)].width = 22
# ---- README
ws = sheet("README", True)
for i, t in enumerate(["M3 Distribution Network Optimisation - Nestle Pakistan, Fruita Vitals Mango 200 ml (FV-MG-200)", "Sheets: Hand_Instance (live formulas + Solver), Results, Scenarios, Sensitivity, Reconciliation, Solver_Steps, PowerQuery_Steps.",
    "Blue = input; black = formula. Results/Scenarios/Sensitivity are pasted values from network_model.py (SciPy HiGHS), not Excel formulas.",
    "Unit = shipper (27 packs). All data SYNTHETIC or DERIVED from public anchors - see 00_Evidence."], 3): ws.cell(i, 1, t)
ws["A3"].font = B
# ---- Hand instance with formulas
ws = sheet("Hand_Instance")
ws["A3"] = "Small instance: 2 plants, 2 DCs, 2 zones, one month. P1 capacity (600) binds."; ws["A3"].font = B
hdr(ws, 5, ["Plant", "Prod cost", "Capacity"]); 
for r, (p, c, k) in enumerate([("P1", 1000, 600), ("P2", 1080, 900)], 6):
    ws.cell(r, 1, p); ws.cell(r, 2, c).font = IN; ws.cell(r, 3, k).font = IN
hdr(ws, 9, ["DC", "Handling"]); 
for r, (d, c) in enumerate([("D1", 5), ("D2", 6)], 10): ws.cell(r, 1, d); ws.cell(r, 2, c).font = IN
hdr(ws, 13, ["Zone", "Demand"]); 
for r, (z, c) in enumerate([("Z1", 500), ("Z2", 700)], 14): ws.cell(r, 1, z); ws.cell(r, 2, c).font = IN
hdr(ws, 18, ["Plant->DC freight", "D1", "D2"]); 
for r, (p, a, b) in enumerate([("P1", 20, 35), ("P2", 40, 15)], 19): ws.cell(r, 1, p); ws.cell(r, 2, a).font = IN; ws.cell(r, 3, b).font = IN
hdr(ws, 23, ["DC->Zone freight", "Z1", "Z2"]); 
for r, (d, a, b) in enumerate([("D1", 10, 30), ("D2", 28, 12)], 24): ws.cell(r, 1, d); ws.cell(r, 2, a).font = IN; ws.cell(r, 3, b).font = IN
hdr(ws, 28, ["Route", "Plant", "DC", "Zone", "Unit cost (formula)", "Shippers (DECISION - Solver changes)"])
routes = [(p, d, z) for p in ("P1", "P2") for d in ("D1", "D2") for z in ("Z1", "Z2")]
opt = {("P1", "D1", "Z1"): 500, ("P1", "D2", "Z2"): 100, ("P2", "D2", "Z2"): 600}
for r, (p, d, z) in enumerate(routes, 29):
    ws.cell(r, 1, f"{p}-{d}-{z}"); ws.cell(r, 2, p); ws.cell(r, 3, d); ws.cell(r, 4, z)
    pr = 6 if p == "P1" else 7; dr = 10 if d == "D1" else 11; fr = 19 if p == "P1" else 20; dz = 24 if d == "D1" else 25
    ws.cell(r, 5, f"=B{pr}+{'B' if d=='D1' else 'C'}{fr}+{'B' if z=='Z1' else 'C'}{dz}+B{dr}")
    ws.cell(r, 6, opt.get((p, d, z), 0)).font = IN
ws["A38"] = "Total cost"; ws["B38"] = "=SUMPRODUCT(E29:E36,F29:F36)"; ws["A38"].font = B
ws["A39"] = "P1 used"; ws["B39"] = '=SUMIF(B29:B36,"P1",F29:F36)'; ws["C39"] = "<="; ws["D39"] = "=C6"
ws["A40"] = "P2 used"; ws["B40"] = '=SUMIF(B29:B36,"P2",F29:F36)'; ws["C40"] = "<="; ws["D40"] = "=C7"
ws["A41"] = "Z1 served"; ws["B41"] = '=SUMIF(D29:D36,"Z1",F29:F36)'; ws["C41"] = "="; ws["D41"] = "=B14"
ws["A42"] = "Z2 served"; ws["B42"] = '=SUMIF(D29:D36,"Z2",F29:F36)'; ws["C42"] = "="; ws["D42"] = "=B15"
ws["A43"] = "All constraints met?"; ws["B43"] = '=IF(AND(B39<=D39,B40<=D40,B41=D41,B42=D42),"YES","NO")'
ws["A45"] = "Hand check: P1 advantage over P2 is 94/shipper in Z1 and 60 in Z2, so P1's scarce 600 goes to Z1 (500) then Z2 (100). Expected total 1,290,600 (matches Python brute force and HiGHS)."
ws["A46"] = "Expected total"; ws["B46"] = 1290600; ws["A47"] = "Difference"; ws["B47"] = "=B38-B46"
ws.column_dimensions["A"].width = 24; ws.column_dimensions["E"].width = 20; ws.column_dimensions["F"].width = 36
# ---- values sheets
R = pd.read_csv("scenario_results.csv")
ws = sheet("Results"); df_to(ws, R[R.scenario_id == "S0"][["model", "solver_status", "production", "freight_plant_dc", "freight_dc_zone", "handling", "holding", "dc_fixed_and_capex", "dc_exit_amortised", "operating_cost", "distribution_cost", "unmet_shippers", "open_dcs", "open_dc_list"]].round(0), 3)
ws = sheet("Scenarios"); df_to(ws, R[["scenario_id", "scenario", "model", "operating_cost", "economic_cost", "distribution_cost", "unmet_shippers", "open_dcs", "open_dc_list", "discount_lanes"]].round(0), 3)
ws = sheet("Sensitivity"); df_to(ws, pd.read_csv("sensitivity_top5.csv"), 3)
ws = sheet("Reconciliation"); df_to(ws, pd.read_csv("reconciliation.csv"), 3)
# ---- instructions
ws = sheet("Solver_Steps")
for i, t in enumerate(["Excel Solver on Hand_Instance (user to run in Excel; not executed by the author):",
 "1. Data > Solver (enable Add-in if missing).", "2. Set Objective: $B$38, To: Min.", "3. By Changing Variable Cells: $F$29:$F$36.",
 "4. Constraints: $B$39<=$D$39 ; $B$40<=$D$40 ; $B$41=$D$41 ; $B$42=$D$42 ; $F$29:$F$36>=0.",
 "5. Method: Simplex LP; tick 'Make Unconstrained Variables Non-Negative'. Solve.",
 "6. Expected: B38 = 1,290,600; P1-D1-Z1=500, P1-D2-Z2=100, P2-D2-Z2=600. Sensitivity report: P1 capacity shadow price = -60.",
 "7. Test: set F29:F36 to 0 first, then solve, to prove Solver finds the optimum itself."], 3): ws.cell(i, 1, t)
ws = sheet("PowerQuery_Steps")
for i, t in enumerate(["Power Query (Data > Get Data > From Text/CSV) - perform in Excel:",
 "1. Load 01_Data/shipments.csv, lanes_and_distances.csv, nodes.csv, demand_monthly.csv as connections.",
 "2. shipments: set types (dates as Date, quantities Whole Number, freight_PKR Decimal); filter delivery_status<>'CANCELLED' if present; add column month = Date.ToText([dispatch_date],\"yyyy-MM\").",
 "3. Merge shipments with lanes on lane_id (Left Outer) to bring baseline_lane_flag and tier distance.",
 "4. Group By tier, month: Sum(quantity_shipped_shippers), Sum(freight_PKR); add custom column PKR_per_shipper = freight/qty.",
 "5. Exclude 2026-12 (projected/open) when reconciling to the model. Compare to Reconciliation sheet (expect within ~2%).",
 "6. Close & Load to a PivotTable: rows month, columns tier, values PKR_per_shipper. Do not sum quantities across tiers (double count)."], 3): ws.cell(i, 1, t)
wb.save("M3_Network_Model.xlsx")

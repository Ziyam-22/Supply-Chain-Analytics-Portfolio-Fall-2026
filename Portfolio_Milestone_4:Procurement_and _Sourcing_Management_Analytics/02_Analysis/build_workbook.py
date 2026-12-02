"""build_workbook.py -- M4_Procurement_Model.xlsx: live-formula reproduction of the DETERMINISTIC cost components of the scenario engine, reconciled to scenario_m4.py.
Inventory/outage lost-production and holding cost come from Python (pasted values, blue, labelled) because they need the stochastic-inventory model.
Usage: python build_workbook.py <data_dir> <analysis_dir> <out.xlsx>"""
import sys, ast
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L

D, A, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
f = pd.read_csv(f"{D}/p2p_po_line_fact.csv"); f = f[f.line_status != "CANCELLED"]
ltm = f[pd.to_datetime(f.po_issue_date) > pd.Timestamp("2025-11-30")]
sc = pd.read_csv(f"{A}/scenario_results.csv"); par = {r.parameter: ast.literal_eval(r.value) if r.value[:1] in "{[(" else float(r.value) for r in pd.read_csv(f"{A}/scenario_parameters.csv").itertuples()}
mat = pd.read_csv(f"{A}/scenario_inputs_by_material.csv")
drv = dict(usd=ltm[ltm.currency == "USD"].ordered_value_net_PKR.sum(), pulp=ltm[(ltm.currency == "USD") & ltm.material_id.isin(["RM-003", "RM-003A"])].ordered_value_net_PKR.sum(),
           direct=ltm[ltm.category_group.isin(["Direct materials", "Packaging"])].ordered_value_net_PKR.sum(), mav=ltm.maverick_premium_PKR.sum(), rej=(ltm.rejected_qty * ltm.unit_price_PKR).sum(), ncr=float(ltm.n_ncr.sum()),
           unrec=sc[(sc.scenario == "S0_Base") & sc.decision.str.startswith("Base")].unrecovered_invoice_leakage.iloc[0] * 1e6,
           sole=mat[(mat.sole == 1) & (mat.material != "PK-001")].eval("qty*price").sum() if "sole" in mat else 0.0)
base_spend = sc[sc.scenario == "S0_Base"].spend_ex_tax.iloc[0] * 1e6

F = "Arial"; BL = Font(name=F, color="0000FF"); BK = Font(name=F); BD = Font(name=F, bold=True); GR = Font(name=F, color="008000"); HD = PatternFill("solid", fgColor="DDEBF7"); YL = PatternFill("solid", fgColor="FFFF00")
wb = Workbook(); ws = wb.active; ws.title = "README"
txt = ["M4 Procurement Model - Fruita Vitals Mango 200 ml (FV-MG-200)", "Illustrative model built from public information and synthetic data. Not company internal data.", "",
       "SHEETS: Assumptions (blue = input, yellow = lever you may change) | Scenarios (live formulas; reconciled to the Python engine) | Supplier_Scorecard | KPI_Summary | Sensitivity | Power_Query_Steps",
       "WHAT IS LIVE: FX, material-cost, leakage, quality and programme/hedge components are formulas on Assumptions. Holding cost and lost-production cost (stock-out + outage model) are PASTED VALUES from scenario_m4.py (blue) because the stochastic inventory model is not rebuilt in Excel.",
       "RECONCILIATION: Scenarios!R:S compares the workbook total with scenario_results.csv (difference must be < 0.01 PKR M).",
       "UNITS: PKR million unless stated. Period: last twelve months Dec 2025 - Nov 2026 (as-of 30 Nov 2026).", "PROVENANCE: every driver is SYNTHETIC/DERIVED; every lever is ASSUMED (see 00_Evidence/assumptions_register.csv)."]
for i, t in enumerate(txt, 1): ws.cell(i, 1, t).font = BD if i == 1 else BK
ws.column_dimensions["A"].width = 160

wa = wb.create_sheet("Assumptions"); wa["A1"] = "Drivers (DERIVED from synthetic data, last 12 months, PKR)"; wa["A1"].font = BD
dl = [("Spend ex tax (PKR)", base_spend, "spend"), ("USD-priced spend (PKR)", drv["usd"], "usd"), ("Imported pulp USD spend (PKR)", drv["pulp"], "pulp"), ("Direct + packaging spend (PKR)", drv["direct"], "direct"),
      ("Maverick premium paid (PKR)", drv["mav"], "mav"), ("Unrecovered invoice leakage, base (PKR)", drv["unrec"], "unrec"), ("Rejected value (PKR)", drv["rej"], "rej"), ("NCR count", drv["ncr"], "ncr"), ("Sole-source non-packaging spend (PKR)", drv["sole"], "sole")]
levers = [("Hedge ratio of USD payables", par["hedge_ratio"], "hedge", "0%"), ("Hedge cost (% of hedged amount)", par["hedge_cost"], "hcost", "0.0%"), ("Share of imported pulp moved local", par["local_shift"], "shift", "0%"), ("Local price premium", par["local_premium"], "lprem", "0.0%"),
          ("Share of direct spend price-locked", par["price_lock_share"], "lock", "0%"), ("Lock covers fraction of year", par["price_lock_fraction_of_year"], "lockf", "0%"), ("Lock premium", par["price_lock_premium"], "lockp", "0.0%"),
          ("Compliance gain (share of maverick premium removed)", par["compliance_gain"], "gain", "0%"), ("Invoice/discount recovery rate", par["invoice_recovery"], "rec", "0%"), ("Unrecovered share of rejected value", par["rej_unrecovered"], "ru", "0%"),
          ("Expedite share of rejected value", par["rej_expedite"], "re", "0%"), ("NCR admin cost (PKR)", par["ncr_admin_cost"], "adm", "#,##0"), ("Quality defect reduction", par["quality_cut"], "cut", "0%"), ("Quality programme cost (PKR/yr)", par["quality_prog_cost"], "qprog", "#,##0"),
          ("Second-source qualification cost (PKR, spread 3 yrs)", par["dual_qual_cost"], "qual", "#,##0"), ("Second-source share of volume", par["dual_share"], "dshare", "0%"), ("Second-source price premium", par["dual_premium"], "dprem", "0.0%")]
N = {}
for r, (lab, v, k) in enumerate(dl, 3):
    wa.cell(r, 1, lab).font = BK; c = wa.cell(r, 2, float(v)); c.font = BL; c.number_format = "#,##0"; N[k] = f"Assumptions!$B${r}"
r0 = 3 + len(dl) + 1; wa.cell(r0, 1, "Levers (ASSUMED; change the yellow cells)").font = BD
for r, (lab, v, k, nf) in enumerate(levers, r0 + 1):
    wa.cell(r, 1, lab).font = BK; c = wa.cell(r, 2, float(v)); c.font = BL; c.fill = YL; c.number_format = nf; N[k] = f"Assumptions!$B${r}"
wa.column_dimensions["A"].width = 58; wa.column_dimensions["B"].width = 18

w = wb.create_sheet("Scenarios")
H = ["scenario", "decision", "improved (1/0)", "FX shock", "material shock", "defect multiple", "FX cost", "hedge + local-shift cost", "material cost increase", "price-lock premium", "maverick premium", "unrecovered invoice leakage", "quality cost",
     "holding cost (Python)", "lost production (Python)", "second-source + quality programme", "TOTAL (PKR M)", "Python total (PKR M)", "difference"]
for j, h in enumerate(H, 1):
    c = w.cell(1, j, h); c.font = BD; c.fill = HD; c.alignment = Alignment(wrap_text=True)
SH = {"S2_FX+15": (0.15, 0, 1), "S3_Material+12": (0, 0.12, 1), "S4_Defects x2": (0, 0, 2)}
for i, row in enumerate(sc.itertuples(), 2):
    imp = 0 if row.decision.startswith("Base") else 1; fx, mt, dm = SH.get(row.scenario, (0, 0, 1))
    w.cell(i, 1, row.scenario).font = BK; w.cell(i, 2, row.decision).font = BK
    for j, v in ((3, imp), (4, fx), (5, mt), (6, dm)): c = w.cell(i, j, v); c.font = BL
    C = lambda j: f"{L(j)}{i}"
    w.cell(i, 7, f"=({N['usd']}*{C(4)}*(1-{N['hedge']}*{C(3)})-{C(3)}*{N['pulp']}*{N['shift']}*{C(4)}*(1-{N['hedge']}))/1000000")
    w.cell(i, 8, f"={C(3)}*({N['usd']}*{N['hedge']}*{N['hcost']}+{N['pulp']}*{N['shift']}*{N['lprem']})/1000000")
    w.cell(i, 9, f"=({N['direct']}*{C(5)}-{C(3)}*{N['direct']}*{N['lock']}*{C(5)}*{N['lockf']})/1000000")
    w.cell(i, 10, f"=IF(AND({C(3)}=1,{C(5)}>0),{N['direct']}*{N['lock']}*{N['lockp']},0)/1000000")
    w.cell(i, 11, f"={N['mav']}*(1-{N['gain']}*{C(3)})*(1+{C(5)})/1000000")
    w.cell(i, 12, f"={N['unrec']}*(1-{N['rec']}*{C(3)})/1000000")
    w.cell(i, 13, f"=({N['rej']}*({N['ru']}+{N['re']})+{N['ncr']}*{N['adm']})*{C(6)}*(1-{N['cut']}*{C(3)})/1000000")
    for j, col in ((14, "holding_cost"), (15, "lost_production_cost")): c = w.cell(i, j, float(getattr(row, col))); c.font = BL
    w.cell(i, 16, f"={C(3)}*({N['qual']}/3+{N['qprog']}+{N['sole']}*{N['dshare']}*{N['dprem']})/1000000")
    w.cell(i, 17, f"={N['spend']}/1000000+SUM({C(7)}:{C(16)})").font = BD
    c = w.cell(i, 18, float(row.total_procurement_cost_PKR_M)); c.font = BL
    w.cell(i, 19, f"=ROUND({C(17)}-{C(18)},3)")
    for j in range(7, 20): w.cell(i, j).number_format = "#,##0.00"; (w.cell(i, j).font == BK)
n = len(sc) + 1
w.cell(n + 2, 1, "Maximum absolute difference vs Python (must be < 0.01)").font = BD; w.cell(n + 2, 19, f"=MAX(MAX(S2:S{n}),-MIN(S2:S{n}))").number_format = "0.000"
w.cell(n + 3, 1, "Reconciliation status").font = BD; w.cell(n + 3, 19, f'=IF(S{n+2}<0.01,"PASS","CHECK")')
w.cell(n + 5, 1, "Saving of improved package vs baseline (PKR M)").font = BD
for k, s in enumerate(sc.scenario.unique()):
    r = n + 6 + k; w.cell(r, 1, s).font = BK; a = 2 + 2 * k; w.cell(r, 17, f"=Q{a}-Q{a+1}").number_format = "#,##0.00"
for j in range(1, 20): w.column_dimensions[L(j)].width = 16
w.column_dimensions["B"].width = 28; w.row_dimensions[1].height = 45; w.freeze_panes = "C2"

for name, fn in (("Supplier_Scorecard", "supplier_scorecard.csv"), ("KPI_Summary", "kpi_summary.csv"), ("Sensitivity", "sensitivity_reversal.csv")):
    d = pd.read_csv(f"{A}/{fn}"); s = wb.create_sheet(name)
    for j, c in enumerate(d.columns, 1): x = s.cell(1, j, c); x.font = BD; x.fill = HD; s.column_dimensions[L(j)].width = 22
    for i, r in enumerate(d.itertuples(index=False), 2):
        for j, v in enumerate(r, 1): s.cell(i, j, None if pd.isna(v) else v).font = BK
    s.freeze_panes = "A2"
ss = wb["Supplier_Scorecard"]; nc = ss.max_column + 1; ss.cell(1, nc, "risk flag (formula)").font = BD
rc = [c.value for c in ss[1]].index("supply_risk_score") + 1; oc = [c.value for c in ss[1]].index("otif_pct") + 1
for i in range(2, ss.max_row + 1): ss.cell(i, nc, f'=IF(AND({L(rc)}{i}>=35,{L(oc)}{i}<85),"ACT",IF({L(rc)}{i}>=35,"WATCH","OK"))')

pq = wb.create_sheet("Power_Query_Steps")
steps = ["POWER QUERY (Excel: Data > Get Data > From File > From Text/CSV). Run by YOU in Excel; not executed here.",
 "1. Load p2p_po_line_fact.csv, supplier_master.csv, grn_lines.csv, invoice_lines.csv (01_Data). Use 'Transform Data'.",
 "2. p2p_po_line_fact: Home > Use First Row as Headers; set po_issue_date, promised_date, first_grn_date to Date; numeric columns to Decimal Number.",
 "3. Filter line_status <> CANCELLED (query name: fact_active). Add Column: month = Date.ToText([po_issue_date], \"yyyy-MM\").",
 "4. Merge fact_active with supplier_master on supplier_id (Left Outer); expand supplier_name, category, sole_source_flag.",
 "5. Group By month, supplier_id: Sum committed_PKR, Sum maverick_premium_PKR, Sum leakage_missed_discount_PKR, Count Rows, Sum otif_flag, Count non-null otif_flag.",
 "6. Close & Load To > Only Create Connection + Data Model. In Power Pivot create relationships: fact_active[supplier_id] -> supplier_master[supplier_id]; fact_active[po_line_id] -> grn_lines[po_line_id] (one-to-many).",
 "7. Measures: Committed = SUM(fact[committed_PKR]); OTIF % = DIVIDE(SUM(fact[otif_flag]), COUNT(fact[otif_flag])); Leakage = SUM(maverick)+SUM(missed discount).",
 "8. DOUBLE-COUNT WARNING: never relate grn_lines AND invoice_lines both to the PO-line fact and sum fact values; use the pre-aggregated fact columns.",
 "9. Check: Committed (all months) should equal KPI_Summary committed_total_PKR_M x 1e6; OTIF % should equal 77.2 %."]
for i, t in enumerate(steps, 1): pq.cell(i, 1, t).font = BK
pq.column_dimensions["A"].width = 170
wb.save(OUT); print("saved", OUT)

"""add_pq.py -- adds the Power Query steps 1-9 (reproduced) to M4_Procurement_Model.xlsx. Usage: python add_pq.py <data_dir> <in.xlsx> <out.xlsx>"""
import sys, pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
D, IN, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
f = pd.read_csv(f"{D}/p2p_po_line_fact.csv"); sm = pd.read_csv(f"{D}/supplier_master.csv"); gl = pd.read_csv(f"{D}/grn_lines.csv")
fa = f[f.line_status != "CANCELLED"].copy()                                   # step 3
fa["month"] = fa.po_issue_date.str[:7]                                        # step 3
m = fa.merge(sm[["supplier_id", "supplier_name", "category", "sole_source_flag"]], on="supplier_id", how="left")   # step 4
assert len(m) == len(fa) and m.supplier_name.notna().all()
g = m.groupby(["month", "supplier_id", "supplier_name", "category", "sole_source_flag"]).agg(committed=("committed_PKR", "sum"), maverick=("maverick_premium_PKR", "sum"), missed=("leakage_missed_discount_PKR", "sum"),
        rows=("po_line_id", "count"), otif_sum=("otif_flag", "sum"), otif_n=("otif_flag", "count")).reset_index()   # step 5
F = "Arial"; B = Font(name=F, bold=True); N = Font(name=F); BL = Font(name=F, color="0000FF"); HD = PatternFill("solid", fgColor="DDEBF7")
wb = load_workbook(IN)
code = r'''// Paste each block via Data > Get Data > Launch Power Query Editor > New Source > Blank Query > Advanced Editor. NOT executed by the author (no Excel here).
// ---- Query 1: DataFolder (Parameter, Text) e.g. "C:\Users\you\Project_Milestone_4\01_Data\"

// ---- Queries 2-4: supplier_master, grn_lines, invoice_lines (Only Create Connection). Pattern:
let
  Source  = Csv.Document(File.Contents(DataFolder & "supplier_master.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
  Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
  Typed   = Table.TransformColumnTypes(Headers, {{"sole_source_flag", Int64.Type}})
in
  Typed
// grn_lines: same pattern, type received_qty and accepted_qty as type number, grn_date as type date.  invoice_lines: same pattern, type billed_qty as type number.

// ---- Query 5: fact_active  (Only Create Connection + Data Model)
let
  Source  = Csv.Document(File.Contents(DataFolder & "p2p_po_line_fact.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
  Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
  Typed   = Table.TransformColumnTypes(Headers, {{"po_issue_date", type date}, {"promised_date", type date}, {"first_grn_date", type date},
              {"committed_PKR", type number}, {"maverick_premium_PKR", type number}, {"leakage_missed_discount_PKR", type number}, {"otif_flag", type number}}),
  Active  = Table.SelectRows(Typed, each [line_status] <> "CANCELLED"),
  AddMonth = Table.AddColumn(Active, "month", each Date.ToText([po_issue_date], "yyyy-MM"), type text),
  Merged  = Table.NestedJoin(AddMonth, {"supplier_id"}, supplier_master, {"supplier_id"}, "sup", JoinKind.LeftOuter),
  Expanded = Table.ExpandTableColumn(Merged, "sup", {"supplier_name", "category", "sole_source_flag"}, {"supplier_name", "supplier_category", "sole_source_flag"})
in
  Expanded

// ---- Query 6: MonthSupplier (Group By; Close & Load To > Table or PivotTable)
let
  Source  = fact_active,
  Grouped = Table.Group(Source, {"month", "supplier_id", "supplier_name"}, {
      {"committed", each List.Sum([committed_PKR]), type number}, {"maverick", each List.Sum([maverick_premium_PKR]), type number},
      {"missed_discount", each List.Sum([leakage_missed_discount_PKR]), type number}, {"rows", each Table.RowCount(_), Int64.Type},
      {"otif_sum", each List.Sum([otif_flag]), type number}, {"otif_n", each List.NonNullCount([otif_flag]), Int64.Type}})
in
  Grouped

// ---- Steps 6-7 in Power Pivot (Data > Manage Data Model)
// Relationships (Diagram view): fact_active[supplier_id] -> supplier_master[supplier_id] (many-to-one);  fact_active[po_line_id] -> grn_lines[po_line_id] (one-to-many).
// Measures (Calculation Area):
//   Committed := SUM(fact_active[committed_PKR])
//   OTIF % := DIVIDE(SUM(fact_active[otif_flag]), COUNT(fact_active[otif_flag]))
//   Leakage := SUM(fact_active[maverick_premium_PKR]) + SUM(fact_active[leakage_missed_discount_PKR])
// Step 8: never relate grn_lines AND invoice_lines to the fact and then sum fact columns - use the pre-aggregated fact columns above (a naive PO-line x GRN join returns 26,366 rows vs 25,000 PO lines).'''
w = wb.create_sheet("PQ_M_Code")
for i, line in enumerate(code.split("\n"), 1): w.cell(i, 1, line).font = Font(name="Consolas", size=10)
w.column_dimensions["A"].width = 170
r = wb.create_sheet("PQ_Result")
r["A1"] = "Step 5 output (Group By month, supplier_id), computed by an equivalent pandas run of steps 2-5. Excel Power Query was not run by the author."; r["A1"].font = B
H = ["month", "supplier_id", "supplier_name", "category", "sole_source_flag", "committed_PKR", "maverick_PKR", "missed_discount_PKR", "rows (PO lines)", "otif_sum", "otif_n (non-null)"]
for j, h in enumerate(H, 1): c = r.cell(3, j, h); c.font = B; c.fill = HD; c.alignment = Alignment(wrap_text=True)
for i, row in enumerate(g.itertuples(index=False), 4):
    for j, v in enumerate(row, 1):
        c = r.cell(i, j, (int(v) if j in (5, 9, 10, 11) else round(float(v), 2) if j in (6, 7, 8) else v)); c.font = BL if j >= 5 else N
        if j in (6, 7, 8): c.number_format = "#,##0"
last = 3 + len(g)
for j, wd in enumerate([10, 11, 40, 28, 12, 16, 14, 16, 12, 10, 12], 1): r.column_dimensions[L(j)].width = wd
r.freeze_panes = "A4"
q = wb.create_sheet("PQ_Measures_Check")
q["A1"] = "Steps 7 and 9 - measures as live formulas on PQ_Result and check against KPI_Summary."; q["A1"].font = B
kp = [c.value for c in wb["KPI_Summary"]["A"]]; ci = kp.index("committed_total_PKR_M") + 1; oi = kp.index("otif_pct") + 1
rows = [("Committed (PKR)", f"=SUM(PQ_Result!F4:F{last})", "#,##0"), ("OTIF % (DIVIDE(SUM otif, COUNT otif))", f"=SUM(PQ_Result!J4:J{last})/SUM(PQ_Result!K4:K{last})*100", "0.000"),
        ("Leakage (maverick + missed discount, PKR)", f"=SUM(PQ_Result!G4:G{last})+SUM(PQ_Result!H4:H{last})", "#,##0"), ("PO lines counted", f"=SUM(PQ_Result!I4:I{last})", "#,##0")]
for i, (lab, fm, nf) in enumerate(rows, 3): q.cell(i, 1, lab).font = N; c = q.cell(i, 2, fm); c.number_format = nf; c.font = N
q["A8"] = "Check 1: Committed vs KPI_Summary committed_total_PKR_M x 1e6 (KPI_Summary stores PKR M to 3 decimals, so tolerance PKR 1,000)"; q["B8"] = f"=B3-KPI_Summary!B{ci}*1000000"; q["C8"] = '=IF(ABS(B8)<1000,"PASS","CHECK")'
q["A9"] = "Check 2: OTIF % vs KPI_Summary otif_pct (expect 77.2)"; q["B9"] = f"=B4-KPI_Summary!B{oi}"; q["C9"] = '=IF(ABS(B9)<0.001,"PASS","CHECK")'
q["A10"] = "Check 3: active (non-cancelled) PO lines in fact_active"; q["B10"] = "=B6"; q["B10"].number_format = "#,##0"
q["A12"] = "Steps 1, 6 and 8 (loading, relationships, double-count rule) are manual in Excel; see PQ_M_Code. The relationship set-up cannot be reproduced in a worksheet."; 
for c in ("A8", "A9", "A10", "A12"): q[c].font = N
for c in ("B8", "B9", "C8", "C9"): q[c].font = B
q["B8"].number_format = "#,##0.00"; q["B9"].number_format = "0.0000"; q.column_dimensions["A"].width = 70; q.column_dimensions["B"].width = 20; q.column_dimensions["C"].width = 10
ps = wb["Power_Query_Steps"]; ps["C1"] = "STATUS"; ps["C1"].font = B
ps["C3"] = "Steps 2-5, 7, 9 reproduced: M code in PQ_M_Code (untested in Excel); output in PQ_Result; measures and checks in PQ_Measures_Check. Steps 1, 6, 8 are manual."; ps["C3"].font = N; ps.column_dimensions["C"].width = 120
wb.save(OUT); print("saved", len(g), "rows")

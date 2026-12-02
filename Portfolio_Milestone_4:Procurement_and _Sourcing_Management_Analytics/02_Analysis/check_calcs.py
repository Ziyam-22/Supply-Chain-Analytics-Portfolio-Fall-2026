"""check_calcs.py -- three independently re-computed KPIs.
Independent = standard library only (csv, datetime), reads the RAW tables (po_lines, grn_lines, invoice_headers, credit_debit_notes, payment_allocations),
never the p2p_po_line_fact table or analysis_m4.py code. Compares with kpi_summary.csv.  Usage: python check_calcs.py <data_dir> <kpi_summary.csv> <out_csv>"""
import csv, sys
from datetime import date
from collections import defaultdict

D, KPI, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
rd = lambda n: list(csv.DictReader(open(f"{D}/{n}.csv", encoding="utf-8")))
d = lambda s: date.fromisoformat(s[:10])
AS_OF = date(2026, 11, 30)
kpi = {r["kpi"]: float(r["value"]) for r in csv.DictReader(open(KPI))}

# 1) OTIF % : non-cancelled PO lines with >=1 receipt; on time = LAST receipt <= promised date; in full = received >= 98% of ordered
pl = {r["po_line_id"]: r for r in rd("po_lines") if r["line_status"] != "CANCELLED"}
rec = defaultdict(float); last = {}
for g in rd("grn_lines"):
    i = g["po_line_id"]; rec[i] += float(g["received_qty"]); last[i] = max(last.get(i, g["grn_date"]), g["grn_date"])
n = hit = 0
for i, r in pl.items():
    if i in last:
        n += 1; hit += (d(last[i]) <= d(r["promised_date"])) and rec[i] >= 0.98 * float(r["ordered_qty"])
otif = 100 * hit / n

# 2) PPV (PKR M) = sum (PO unit price PKR - standard price PKR) x ordered qty on non-cancelled lines; negative = favourable
ppv = sum((float(r["unit_price_PKR"]) - float(r["standard_price_PKR"])) * float(r["ordered_qty"]) for r in pl.values()) / 1e6

# 3) AP balance (PKR M) at 30 Nov 2026 = sum over non-duplicate invoices of max(0, invoice total - net credit notes - payments allocated at invoice FX)
inv = {r["invoice_id"]: float(r["total_invoice_PKR"]) for r in rd("invoice_headers") if r["duplicate_flag"] == "0"}
crn = defaultdict(float)
for c in rd("credit_debit_notes"): crn[c["invoice_id"]] += float(c["total_PKR"]) if c["note_type"] == "CREDIT" else -float(c["total_PKR"])
paid = defaultdict(float)
for a in rd("payment_allocations"): paid[a["invoice_id"]] += float(a["allocated_amount_PKR_at_invoice_fx"])
ap = sum(max(0.0, t - crn[i] - paid[i]) for i, t in inv.items()) / 1e6

rows = [("1 OTIF % (all 36 months)", kpi["otif_pct"], otif, 0.05), ("2 PPV PKR M (negative = favourable)", kpi["ppv_PKR_M"], ppv, 0.05), ("3 AP balance PKR M at 30 Nov 2026", kpi["ap_balance_PKR_M"], ap, 0.05)]
with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["check", "analysis_pipeline_value", "independent_value", "abs_difference", "tolerance", "result", "independent_method"])
    meth = ["stdlib csv on po_lines + grn_lines; last receipt <= promised AND summed received >= 98% of ordered; denominator = non-cancelled lines with a receipt",
            "stdlib csv on po_lines only; sum((unit_price_PKR - standard_price_PKR) x ordered_qty) over non-cancelled lines",
            "stdlib csv on invoice_headers, credit_debit_notes, payment_allocations; per invoice max(0, total - credits + debits - allocated)"]
    for (name, a, b, tol), m in zip(rows, meth):
        w.writerow([name, round(a, 3), round(b, 3), round(abs(a - b), 4), tol, "PASS" if abs(a - b) <= tol else "FAIL", m]); print(name, round(a, 3), round(b, 3), "PASS" if abs(a - b) <= tol else "FAIL")

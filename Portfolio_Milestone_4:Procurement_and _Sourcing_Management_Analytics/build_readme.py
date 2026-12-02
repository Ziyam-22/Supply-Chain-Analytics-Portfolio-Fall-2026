"""build_readme.py -- writes README.md (grain table generated from the CSVs). Usage: python build_readme.py <project_root>"""
import sys, glob, os, pandas as pd
R = sys.argv[1]; rows = []
for f in sorted(glob.glob(f"{R}/01_Data/*.csv")):
    d = pd.read_csv(f); t = os.path.basename(f)[:-4]; rows.append((t, len(d), d.shape[1], f"one row per `{d.columns[0]}`"))
grain = "| table | rows | fields | grain |\n|---|---|---|---|\n" + "\n".join(f"| {a} | {b:,} | {c} | {g} |" for a, b, c, g in rows)
tot = sum(r[2] for r in rows)
T = r"""# Milestone 4 - Procurement and Sourcing Analytics: Fruita Vitals Mango 200 ml (FV-MG-200)
Muhammad Ziyam, roll no. 28359 | IBA Karachi | MGT-353 Supply Chain Analytics | Instructor: Faisal Jalal | Company: Nestlé Pakistan (PSX: NESTLE)
**GitHub repository:** {{GITHUB_URL}}

> Illustrative model built from public information and synthetic data. Not company internal data.

## Folder map
| Folder | Content |
|---|---|
| `00_BOM/` | Approved BOM v1.1, change log, process flow, machine/MRO map, validation (10/10), 1,000-unit explosion, `BOM_README.md` |
| `00_Evidence/` | Evidence pack (REAL / DERIVED), assumptions register (low/base/high), `build_documentation.py` |
| `01_Data/` | 32 synthetic tables (25,000 PO lines, __TOT__ fields) + `data_synthesis_m4.py` |
| `02_Analysis/` | `validate_m4.py` (46 checks), `analysis_m4.py`, `scenario_m4.py`, `check_calcs.py`, `build_workbook.py`, `add_pq.py`, `M4_Procurement_Model.xlsx`, KPI catalogue, result CSVs |
| `03_Dashboards/` | `M4_Dashboards.html` (Procurement Manager, COO, CEO), `build_dashboards.py`, wireframes |
| `04_Report/` | 1-2 page management recommendation |
| root | `LIMITATIONS.md`, `ai_use_log.csv`, `data_dictionary.csv`, `requirements.txt`, `package_submission.sh`, `SUBMISSION_CHECKLIST.md` |

## Reproduce (about 3 minutes)
```
cd 00_BOM && python3 -I build_bom_v11.py && cd ..
cd 01_Data && python3 -I data_synthesis_m4.py ../00_BOM <PATH_TO_M3_01_Data> . && cd ..     # needs M3 demand_monthly.csv; seed 42, byte-reproducible
cd 02_Analysis && python3 -I validate_m4.py ../01_Data ../00_BOM validation_report.csv && python3 -I analysis_m4.py ../01_Data . \
  && python3 -I scenario_m4.py ../01_Data ../00_BOM . && python3 -I check_calcs.py ../01_Data kpi_summary.csv independent_checks.csv \
  && python3 -I build_workbook.py ../01_Data . M4_Procurement_Model.xlsx
cd ../03_Dashboards && python3 -I build_dashboards.py ../01_Data ../02_Analysis M4_Dashboards.html
```
The data generator reads `demand_monthly.csv` from my Milestone 3 package (volume anchor). A copy is included as `01_Data/m3_demand_monthly.csv` if present in the ZIP.

## ERD (core entities)
```mermaid
erDiagram
  supplier_master ||--o{ contracts_price_agreements : has
  materials_machines ||--o{ contracts_price_agreements : covers
  pr_headers ||--|{ pr_lines : contains
  pr_headers ||--o{ pr_approvals : approved_by
  pr_lines ||--o| po_lines : becomes
  rfq_events ||--|{ supplier_bids : receives
  rfq_events ||--o{ bid_evaluations : scored
  rfq_events ||--o{ sourcing_awards : awards
  sourcing_awards }o--o| contracts_price_agreements : creates
  po_headers ||--|{ po_lines : contains
  po_headers ||--o{ po_approval_history : approved_by
  supplier_master ||--o{ po_headers : receives
  po_lines ||--o{ shipments_asn : shipped_by
  po_lines ||--o{ grn_lines : received_in
  grn_headers ||--|{ grn_lines : contains
  grn_lines ||--o{ quality_inspections : inspected
  quality_inspections ||--o{ ncr_cases : raises
  po_lines ||--o{ invoice_lines : billed_in
  invoice_headers ||--|{ invoice_lines : contains
  invoice_lines ||--o{ three_way_match_exceptions : flags
  invoice_headers ||--o{ credit_debit_notes : adjusted_by
  payment_headers ||--|{ payment_allocations : settles
  invoice_headers ||--o{ payment_allocations : paid_by
  po_lines ||--|| p2p_po_line_fact : summarised_in
  product_bom }o--|| materials_machines : uses
```
## Table grain (__N__ tables)
__GRAIN__

**Double-count rule:** `p2p_po_line_fact` aggregates every child table (GRN, ASN, NCR, invoice, credit note, payment) to PO-line level *before* joining. A naive PO-line x GRN x invoice join multiplies rows and inflates spend; validation check check V32 tests this.

## Provenance tags
REAL (public, with URL in `00_Evidence/evidence_pack.csv`), DERIVED (computed), ASSUMED (my judgement, in `assumptions_register.csv`), SYNTHETIC (generated record). Nothing in `01_Data` is company internal data.

## Phase checks (what to verify)
BOM: 10/10 PASS and PKR 32.91/pack | Data: 46/46 PASS, byte-reproducible | Analysis: 3 independent recalculations PASS | Workbook: 158 formulas, 0 errors, reconciles to Python | Dashboards: rendered and inspected, no console errors. **Not executed:** Excel Power Query / relationships (steps in the workbook), the GitHub push.
"""
T = T.replace("__TOT__", str(tot)).replace("__N__", str(len(rows))).replace("__GRAIN__", grain)

open(f"{R}/README.md", "w").write(T); print("README written", len(rows), "tables", tot, "fields")

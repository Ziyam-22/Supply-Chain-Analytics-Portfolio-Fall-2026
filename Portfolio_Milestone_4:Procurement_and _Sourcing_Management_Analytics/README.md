# Milestone 4 - Procurement and Sourcing Analytics: Fruita Vitals Mango 200 ml (FV-MG-200)
Muhammad Ziyam, roll no. 28359 | IBA Karachi | MGT-353 Supply Chain Analytics | Instructor: Faisal Jalal | Company: Nestlé Pakistan (PSX: NESTLE)
**GitHub repository:** {{GITHUB_URL}}

> Illustrative model built from public information and synthetic data. Not company internal data.

## Folder map
| Folder | Content |
|---|---|
| `00_BOM/` | Approved BOM v1.1, change log, process flow, machine/MRO map, validation (10/10), 1,000-unit explosion, `BOM_README.md` |
| `00_Evidence/` | Evidence pack (REAL / DERIVED), assumptions register (low/base/high), `build_documentation.py` |
| `01_Data/` | 32 synthetic tables (25,000 PO lines, 570 fields) + `data_synthesis_m4.py` |
| `02_Analysis/` | `validate_m4.py` (47 checks), `analysis_m4.py`, `scenario_m4.py`, `check_calcs.py`, `build_workbook.py`, `add_pq.py`, `M4_Procurement_Model.xlsx`, KPI catalogue, result CSVs |
| `03_Dashboards/` | `M4_Dashboards.html` (Procurement Manager, COO, CEO), `build_dashboards.py`, wireframes |
| `04_Report/` | 1-2 page management recommendation |
| root | `LIMITATIONS.md`, `ai_use_log.csv`, `data_dictionary.csv`, `requirements.txt`, `package_submission.sh`, `SUBMISSION_CHECKLIST.md` |

## Reproduce (about 3 minutes)
```
cd 00_BOM && python3 -I build_bom_v11.py && cd ..
cd 01_Data && python3 -I data_synthesis_m4.py ../00_BOM <PATH_TO_M3_01_Data> . && cd ..     # needs M3 demand_monthly.csv; seed 42, byte-reproducible
cd 02_Analysis && python3 -I validate_m4.py ../01_Data ../00_BOM validation_report.csv && python3 -I analysis_m4.py ../01_Data . \
  && python3 -I scenario_m4.py ../01_Data ../00_BOM . && python3 -I check_calcs.py ../01_Data kpi_summary.csv independent_checks.csv \
  && python3 -I build_workbook.py ../01_Data . M4_Procurement_Model.xlsx && python3 -I add_pq.py ../01_Data M4_Procurement_Model.xlsx M4_Procurement_Model.xlsx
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
## Table grain (32 tables)
| table | rows | fields | grain |
|---|---|---|---|
| bid_evaluations | 23,894 | 12 | one row per `evaluation_id` |
| company_sites_departments | 12 | 10 | one row per `site_dept_id` |
| contracts_price_agreements | 131 | 22 | one row per `contract_id` |
| credit_debit_notes | 1,951 | 15 | one row per `note_id` |
| equipment_material_links | 52 | 7 | one row per `link_id` |
| fx_price_index_monthly | 39 | 6 | one row per `month` |
| grn_headers | 13,500 | 10 | one row per `grn_id` |
| grn_lines | 26,366 | 19 | one row per `grn_line_id` |
| invoice_headers | 13,491 | 20 | one row per `invoice_id` |
| invoice_lines | 26,265 | 20 | one row per `invoice_line_id` |
| material_consumption_monthly | 360 | 10 | one row per `month` |
| materials_machines | 91 | 32 | one row per `material_id` |
| ncr_cases | 1,321 | 21 | one row per `ncr_id` |
| p2p_po_line_fact | 25,000 | 80 | one row per `po_line_id` |
| payment_allocations | 13,885 | 12 | one row per `allocation_id` |
| payment_headers | 9,819 | 11 | one row per `payment_id` |
| po_approval_history | 15,438 | 11 | one row per `po_approval_id` |
| po_headers | 12,860 | 17 | one row per `po_id` |
| po_lines | 25,000 | 28 | one row per `po_line_id` |
| pr_approvals | 15,582 | 11 | one row per `pr_approval_id` |
| pr_headers | 9,753 | 15 | one row per `pr_id` |
| pr_lines | 25,875 | 15 | one row per `pr_line_id` |
| product_bom | 11 | 31 | one row per `bom_id` |
| quality_inspections | 21,892 | 16 | one row per `inspection_id` |
| rfq_events | 6,897 | 16 | one row per `rfq_id` |
| shipments_asn | 26,492 | 18 | one row per `asn_id` |
| sourcing_awards | 6,930 | 15 | one row per `award_id` |
| supplier_bids | 23,894 | 12 | one row per `bid_id` |
| supplier_communications | 6,856 | 11 | one row per `comm_id` |
| supplier_disruption_events | 5 | 7 | one row per `event_id` |
| supplier_master | 30 | 23 | one row per `supplier_id` |
| three_way_match_exceptions | 2,912 | 17 | one row per `exception_id` |

**Double-count rule:** `p2p_po_line_fact` aggregates every child table (GRN, ASN, NCR, invoice, credit note, payment) to PO-line level *before* joining. A naive PO-line x GRN x invoice join multiplies rows and inflates spend; validation check check V32 tests this.

## Provenance tags
REAL (public, with URL in `00_Evidence/evidence_pack.csv`), DERIVED (computed), ASSUMED (my judgement, in `assumptions_register.csv`), SYNTHETIC (generated record). Nothing in `01_Data` is company internal data.

## Phase checks (what to verify)
BOM: 10/10 PASS and PKR 32.91/pack | Data: 47/47 PASS, byte-reproducible | Analysis: 3 independent recalculations PASS | Workbook: 158 formulas, 0 errors, reconciles to Python | Dashboards: rendered and inspected, no console errors. **Not executed:** Excel Power Query / relationships (steps in the workbook), the GitHub push.

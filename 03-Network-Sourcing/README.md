# Nestlé Pakistan — Fruita Vitals Distribution Network Optimisation
### IBA Karachi | Supply Chain Analytics MGT-353 | Portfolio Milestone 3

> **IMPORTANT DISCLAIMER — Illustrative model built from public information and synthetic data. Not company internal data.**
> Every transaction row is SYNTHETIC (generated with Python, `numpy.random.default_rng(42)`).
> Public facts are tagged REAL with a source (`00_Evidence/evidence_pack.csv`); everything else is DERIVED, ASSUMED or SYNTHETIC.

| Item | Detail |
|---|---|
| Company | Nestlé Pakistan Ltd (PSX: NESTLE) |
| Product | Fruita Vitals Mango 200 ml — **FV-MG-200**, same approved BOM v1.0 as Milestone 2 |
| Shipment UOM | **shipper** = 27 packs (1 pack = 200 ml Tetra Pak; called "carton" in M2) · 1 pallet = 60 shippers · 1 shipper ≈ 5.99 kg |
| Network | 2 plants (Sheikhupura REAL, Kabirwala speculative backup) · 8 existing DCs (from M2) · 4 candidate DCs · 12 demand zones |
| Horizon | 36 months, Jan 2024 – Dec 2026 (Dec 2026 flagged *projected*) |
| Shipments | 27,465 truck-level rows (23,644 DC→zone + 3,821 plant→DC) |
| Seed | 42 |
| Status | **Complete (data, validation, models, scenarios, dashboards, recommendation).**|
| Student | Muhammad Ziyam — 28359 |
| GitHub | https://github.com/Ziyam-22/Supply-Chain-Analytics-Portfolio-Fall-2026/tree/main/03-Network-Sourcing |

---

## Folder structure

```
00_Evidence/   evidence_pack.csv · assumptions_register.csv
01_Data/       data_synthesis_m3.py (generator) · prepare_m2_carryover.py · 14 model tables + 3 M2 carry-over tables
02_Analysis/   validate_data.py · validation_report.csv · build_documentation.py        (optimisation scripts: next phase)
03_Dashboards/ (next phase)
data_dictionary.csv · ai_use_log.csv · requirements.txt · README.md
```

## Reproduce the dataset
```bash
pip install -r requirements.txt
cd 01_Data
python prepare_m2_carryover.py "<path to Milestone 2 folder>" .   # optional: output is already committed
python data_synthesis_m3.py                                       # ~10 s; rewrites all CSVs
python ../02_Analysis/validate_data.py . ../02_Analysis/validation_report.csv
python ../02_Analysis/build_documentation.py ..                   # evidence pack, assumptions, data dictionary
```
Reproducibility was tested: two clean runs in separate folders produced byte-identical files (SHA-256) for all 10 key tables, identical to the committed output.

## How volume is anchored (reconciles to a transparent estimate)
`net sales 2025 PKR 199,069 M (REAL) × Fruita Vitals share 4% (ASSUMED) × Mango-200 ml share 35% (ASSUMED) ÷ ex-factory PKR 55/pack (ASSUMED)`
= **50.67 M packs = 1.877 M shippers ≈ 11,234 tonnes in 2025**; 2024 and 2026 differ by ±3% growth. Zone demand is split using Milestone 2's DC demand shares (re-aggregation deviates by 0.003 pp).
> **Scale note:** M2's synthetic data is about 46× smaller (≈1.1 M packs/year across 3 flavours). It could not produce ≥15,000 truck shipments, so M3 re-anchors volume on public net sales. M2's *parameters* (service level, CV, lead-time mean/sd, holding rate, ordering cost, lot rules) are carried forward; safety stock, ROP and EOQ are recomputed at M3 scale with M2's variable-lead-time formula (`inventory_params.csv`).

## Entity-relationship diagram
```mermaid
erDiagram
  nodes ||--o{ lanes_and_distances : "origin_id / dest_id"
  lanes_and_distances ||--o{ freight_rates : lane_id
  lanes_and_distances ||--o{ shipments : lane_id
  freight_rates ||--o{ shipments : rate_id
  nodes ||--o{ demand_monthly : "zone_id"
  nodes ||--o{ supply : "plant_id"
  nodes ||--|| dc_costs : "dc_id"
  nodes ||--|| inventory_params : "dc_id"
  nodes ||--o{ dc_inventory_monthly : "dc_id"
  fuel_index_monthly ||--o{ demand_monthly : month
  shipments }o--|| fact_lane_month : "aggregates to (lane_id, month)"
  demand_monthly ||--o{ shipments : "fulfilled = sum of DC->zone shipments (zone, month)"
  scenarios ||--o{ constraints : "applied to"
```

## Grain of every table (see `data_dictionary.csv` for all 204 columns)
| Table | Grain | Rows |
|---|---|---|
| nodes | one node (plant / DC / zone) | 26 |
| demand_monthly | zone × month | 432 |
| supply | plant × month | 72 |
| lanes_and_distances | origin × destination (road) | 168 |
| freight_rates | lane × truck type | 468 |
| dc_costs | DC | 12 |
| shipments | one truck movement (tier 1 or 2) | 27,465 |
| inventory_params | DC (linked to M2) | 12 |
| constraints | one constraint | 44 |
| scenarios | scenario | 6 |
| fuel_index_monthly | month | 36 |
| dc_inventory_monthly | DC × month (8 existing DCs) | 288 |
| fact_lane_month | **dashboard fact table**: lane × dispatch month | 720 |
| unit_conversions | UOM pair | 6 |

**Double-counting rules.** Quantities are additive at shipment grain only. `order_id` groups 1–4 trucks: never sum order-level attributes. Tier-1 (plant→DC) and tier-2 (DC→zone) tonnes are *the same product moving twice*: never add them for "volume sold" — use `demand_monthly.fulfilled_demand_shippers`. Use `fact_lane_month` for dashboards (totals verified equal to shipments).

## Validation (02_Analysis/validation_report.csv): 35 checks, 35 PASS
Primary keys, 14 foreign keys, date order, quantity/UOM identities, freight recomputation, seasonal index mean = 1.0 for all 36 zone-years, 2025 demand vs volume anchor (−0.000%), shipments = fulfilled demand in all 432 zone-months, DC stock identity and no negative stock, missingness only on open cases, capacity feasibility, fact table equals shipments, every row provenance-tagged.
Honest reading: identity and reconciliation checks pass *by construction*; the independent evidence is (a) tier-2 on-time delivery 90.6% vs REAL company 90.7% (annual report), (b) 1.95% damage rate, (c) road-km anchors, (d) the byte-identical re-run.
**Deliberately open cases (not errors):** 537 shipments PLANNED (dispatch ≥ 1 Dec 2026) and 20 IN_TRANSIT; their delivery date and OTIF flags are null. Dec-2026 demand is flagged `is_projected`.

## Limitations
1. All transactions, costs below REAL anchors, capacities, DC existence and most lead times are synthetic or assumed; the Fruita Vitals sales share (4%) is not public — volume could be ±50% (assumptions A01–A03).
2. Kabirwala as a Fruita Vitals backup plant, and the four candidate DCs, are speculative.
3. Road distances are haversine × 1.30 circuity, not mapped routes. Rail is excluded (no evidence).
4. The 2024–2025 diesel series and Ramadan 2024/2025 dates are ASSUMED (verify); 2026 shaped by REAL news anchors.
5. Freight is priced per shipper-km from a news-reported per-tonne rate; real contracts, tolls, detention and backhaul effects are not modelled.
6. Plant→DC lead-time statistics for existing DCs are carried from M2's synthetic data.
7. DC receipts are booked in the dispatch month (simplification); capacity checks use monthly, not daily, flows.

## What real company data would validate the decision
Actual shipment-level dispatch/delivery records by lane (not published), carrier contracts and tariffs, DC lease/handling costs, Mango 200 ml monthly sales by zone, plant line capacity and changeover constraints, and service-level (OTIF) targets.


## Analysis and how to reproduce (Phases 4-5)
Solver: **SciPy HiGHS only** (`linprog`, `milp`); PuLP/OR-Tools were unavailable, so no PuLP results are claimed.
```
python 01_Data/data_synthesis_m3.py          # tables (seed 42)
python 02_Analysis/validate_data.py 01_Data 02_Analysis
cd 02_Analysis && python network_model.py ../01_Data .      # as-is, LP, MILP x S0-S5
python sensitivity_reconcile.py ../01_Data .                # reconciliation + top-5 sensitivity
python hand_instance.py                                     # hand-verified instance
python build_workbook.py && python build_dashboards.py      # Excel workbook, HTML dashboards
```
Key outputs: `scenario_results.csv`, `lane_allocation.csv`, `sensitivity_top5.csv`, `reconciliation.csv`, `M3_Network_Model.xlsx`, `03_Dashboards/M3_Dashboards.html`, `04_Report/management_recommendation.md`, `kpi_catalogue.csv`.
Model assumptions added in Phase 4: P01 minimum commitment is a take-or-pay shortfall charge at variable cost; economic cost = operating cost + unserved shippers x PKR 1,485 (ex-factory revenue); DC open/close is annual with 5-year amortised capex and exit cost; 5% freight discount on plant-DC lanes with at least 20,000 shippers every month.
Power Query and Excel Solver steps are in the workbook (sheets `PowerQuery_Steps`, `Solver_Steps`); they were written, not executed, by the author of this package.

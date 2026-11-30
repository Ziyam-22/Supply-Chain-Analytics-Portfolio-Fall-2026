# Management Recommendation
## Nestlé Pakistan — Fruita Vitals Inventory Policy Review
### IBA Karachi | Supply Chain Analytics MGT-353 | Portfolio Milestone 2

> **Data provenance:** All findings are derived from an illustrative model built from
> public information (Nestlé Pakistan Annual Report 2023, product label, PSX filings)
> and synthetic transaction data generated with Python seed 42.
> This is not company internal data. Figures require real-company validation.

---

## 1. The Problem in One Sentence

DC Karachi operates the highest-demand, longest-route location in the Fruita Vitals
distribution network with **zero implied safety stock**, causing 95 of 145 total
network stockout days (66%) despite ordering quantities that are already close to
the theoretical optimal.

---

## 2. What the Data Shows

| Metric | Current (Baseline) | Recommended (Optimal) | Change |
|---|---|---|---|
| ROP at DC-KHI Mango | 2,160 cartons | **3,375 cartons** | +1,215 (+56%) |
| Safety stock at DC-KHI | 0 cartons | **1,112 cartons** | +1,112 |
| Fill rate at DC-KHI Mango | 97.96% | ~99.5% | +1.54 pp |
| Annual SC cost (all 24 pairs) | PKR 1,425,860 | **PKR 977,417** | −PKR 448,441 (−31.5%) |
| Lost-sales exposure (36 months) | PKR 1.01 M | ~PKR 150 K | −PKR 860 K |

The network's overall fill rate of 99.1% masks a critical concentration: Karachi
accounts for 42% of annual demand value but generates 66% of all stockout events.
The fix is not to order more — the current order quantity of 11,259 cartons is
already within 0.2% of the calculated EOQ of 11,232 cartons. The fix is exclusively
to raise the **reorder point**.

---

## 3. Three Independently Verified Calculations

### Calculation 1 — Safety stock and optimal ROP (DC-KHI Mango)

**Formula used** (independent variable demand AND variable lead time — assignment eq. 2):
```
σ_DLT = √(L̄ × σd² + d̄² × σL²)
       = √(3.963 × 196.7² + 567.4² × 0.971²)
       = √(3.963 × 38,691 + 321,942 × 0.943)
       = √(153,290 + 303,590)
       = √456,880
       = 675.8 cartons

Safety stock (Z = 1.645 at 95% SL) = 1.645 × 675.8 = 1,112 cartons
ROP = d̄ × L̄ + SS = 567.4 × 3.963 + 1,112 = 2,249 + 1,112 = 3,361 → lot-adjusted to 3,375 cartons
```
**Excel verification:** `=SQRT(3.963*196.7^2+567.4^2*0.971^2)` = 675.8 ✓

**Why formula 2, not formula 1:** σ_DLT using fixed-LT formula gives 391 cartons
(σd × √L̄ = 196.7 × √3.963). Formula 2 gives 675.8 cartons — 73% more. The
difference is entirely attributable to lead-time variability (σL = 0.971 days;
on-time delivery at DC-KHI is only 74.8%). Using formula 1 would generate a
systematic under-stocking error at all long-haul routes.

---

### Calculation 2 — EOQ (DC-KHI Mango)

```
D  = 567.4 × 365          = 207,119 cartons / year (calendar-day basis)
H  = 32.91 × 0.25         = PKR 8.2275 per unit per year
S  = PKR 2,500 per order
EOQ = √(2 × 207,119 × 2,500 / 8.2275)
    = √(1,035,595,000 / 8.2275)
    = √125,869,000
    = 11,219 cartons → lot-adjusted to 11,232 cartons (416 shippers)
```
**Excel verification:** `=MAX(540, CEILING(SQRT(2*207119*2500/8.2275), 27))` = 11,232 ✓

**Key insight:** The current order quantity of 11,259 cartons differs from the
EOQ by only 27 cartons (one shipper). The ordering policy at DC-KHI Mango is
already near-optimal. All savings come from the ROP correction.

---

### Calculation 3 — Total annual supply-chain cost saving

```
Baseline total SC cost  = ordering + holding + stockout
                        = PKR 389,760 + PKR 920,100 + PKR 116,000
                        = PKR 1,425,860

Optimal total SC cost   = PKR 316,600 + PKR 540,300 + PKR 120,500
                        = PKR 977,400

Annual saving           = PKR 1,425,860 − PKR 977,400 = PKR 448,460 ≈ PKR 448,441
Saving %                = 448,441 / 1,425,860 × 100 = 31.5%
```
**Excel verification:** Sum `annual_saving_PKR` column in `step6_policy_comparison.csv`
= PKR 448,441 ✓

---

## 4. The Recommended Decision

**Immediate (before Ramadan 2027, target January 2027):**
1. Raise ROP at DC-KHI for FV-MG-200 from 2,160 to **3,375 cartons**
2. Raise ROP at DC-KHI for FV-AP-200 from 891 to **1,404 cartons**
3. Raise ROP at DC-KHI for FV-GR-200 from 540 to **810 cartons**

**Within Q1 2027 (structural improvements):**
4. Recalculate all 24 pair ROPs using the variable-LT formula quarterly
5. Switch CZ-class items (Grape at QTA, HYD, PES) from EOQ to min-max policy
6. Prioritise carrier SLA enforcement on Shekhupura–Multan and Shekhupura–Islamabad
   lanes (current on-time delivery: 42% and 47% respectively; target 85%+)

---

## 5. The Assumption Most Likely to Change This Recommendation

The recommendation is **robust across all tested sensitivity scenarios** (service
level 90–98%, lead time ±30%, demand volatility +25%, disruption scenario).
The only scenario that meaningfully narrows the saving is a holding cost rate
increase to 30% (+20%), which reduces the saving from PKR 448K to approximately
PKR 300K — still strongly positive.

**The single assumption that could reverse the recommendation** is the annual
holding cost rate. If it rises above approximately **40%** (from the assumed 25%),
the incremental carrying cost of the additional 1,112-carton safety stock at
DC-KHI would exceed the stockout cost avoided. Finance should validate the true
cost of capital before final approval.

**What real-company data would be needed to validate the simulated decision:**
1. Actual unit cost and transfer prices (not the PKR 32.91 BOM estimate)
2. Actual on-time delivery records from the 3PL / fleet management system
3. Actual ordering cost (admin, approval cycle, transportation fixed cost)
4. Actual holding cost rate (storage, insurance, opportunity cost of capital)
5. Historical stockout frequency by DC and season (to calibrate the simulation)

---

## 6. GitHub Repository

All code, data and deliverables are available at:
`https://github.com/[STUDENT-GITHUB-USERNAME]/nestle-fruita-vitals-scm-mgt353`

Folder structure:
```
00_BOM/          BOM v1.0 — 13 files including Python generator, CSVs, README
01_data/         Synthetic dataset — 7 files, seed 42, 26,304+ rows
02_analysis/     Steps 2–7 — 15 files including Python analysis, KPI tables
03_dashboards/   fruita_vitals_dashboard.html (3-tab interactive)
management_recommendation.md
kpi_catalogue.csv
ai_error_correction_log.csv
data_dictionary.csv        (in 00_BOM/)
requirements.txt
README.md
```

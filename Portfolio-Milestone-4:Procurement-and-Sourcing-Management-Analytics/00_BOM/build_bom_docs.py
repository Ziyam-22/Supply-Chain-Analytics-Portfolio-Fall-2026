"""build_bom_docs.py -- writes BOM_README.md (approval record, process flow, machine/MRO map, validation, 1,000-unit explosion) from the CSVs in this folder."""
import pandas as pd
r = lambda n: pd.read_csv(n)
val, exp, rt, eq, lk, chg, mm = r("validation_report.csv"), r("requirements_explosion_1000_units.csv"), r("routing_process.csv"), r("equipment_master.csv"), r("equipment_material_links.csv"), r("bom_change_log.csv"), r("material_master.csv")
md = lambda d: d.to_markdown(index=False)
L = ["# 00_BOM - Approved BOM v1.1 for Fruita Vitals Mango 200 ml (FV-MG-200)", "",
"*Illustrative model built from public information and synthetic data. Not company internal data.*", "",
"## 1. Approval record (honest account)",
"- **BOM v1.0** was built and approved in my Milestone 2 submission (reuse is allowed by the M4 brief). Its original AI dialogue is in the M2 package and is not reproduced here.",
"- **M4 dialogue (this session):** I asked whether to reuse v1.0 or rebuild; I chose *reuse M2 BOM v1.0*. Claude then proposed the upgrade to v1.1 (changes below); I replied *use your defaults* to the schema and scope questions. Approval of v1.1 is therefore **mine, given in that reply**; nothing was changed in quantities or yields.",
"- Raw materials and packaging quantities are unchanged from v1.0 (cost PKR 32.91 per pack). The extra items (indirect consumables, MRO spares, services, logistics consumables) are **ASSUMED** and exist to make a 25,000-line source-to-pay dataset possible.", "",
"## 2. Change log v1.0 -> v1.1", md(chg), "",
"## 3. Process flow (from routing_process.csv)", "```mermaid", "flowchart LR"]
for i, x in rt.iterrows(): L.append(f'  S{i}["{x.stage_sequence}. {x.stage_name}"]' + (f" --> S{i+1}" if i + 1 < len(rt) else ""))
L += ["```", "", md(rt[["stage_id", "stage_name", "equipment_id", "cycle_time_min", "scrap_rate_pct"]]), "",
"## 4. Machine / MRO map", f"{len(eq)} equipment items (all vendors/models ASSUMED, no public maintenance records) and {len(lk)} links to purchasable materials.", "",
md(lk.groupby(["eq_id", "link_type"]).agg(items=("material_id", "count"), materials=("material_id", lambda s: ", ".join(s[:6]) + (" ..." if len(s) > 6 else ""))).reset_index()), "",
"## 5. BOM validation (validation_report.csv)", md(val), "", "## 6. Requirements explosion for 1,000 packs", md(exp), "",
f"Total material cost per 1,000 packs: PKR {exp.cost_PKR_1000.sum():,.0f} (PKR {exp.cost_PKR_1000.sum()/1000:.2f} per pack).", "",
"## 7. Evidence and assumptions", "See `../00_Evidence/evidence_pack.csv` and `../00_Evidence/assumptions_register.csv` (also `assumptions_register.csv` in this folder for the v1.0 items)."]
open("BOM_README.md", "w").write("\n".join(L)); print("ok", len(L))

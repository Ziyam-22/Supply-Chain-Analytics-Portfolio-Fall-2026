# BOM v1.0 — Nestlé Fruita Vitals Mango 200 ml
## IBA Karachi — Supply Chain Analytics MGT-353 — Portfolio Milestone 2

> **IMPORTANT DISCLAIMER**
> This is an ILLUSTRATIVE TEACHING BOM developed for academic purposes at IBA Karachi.
> It is NOT Nestlé Pakistan's actual or proprietary Bill of Materials.
> All quantities, costs and process parameters are either publicly stated
> (product label / annual report — tagged REAL) or clearly labelled ASSUMED
> with stated rationale and low / base / high ranges.

---

## Files in 00_BOM/

| File | Description |
|---|---|
| `product_master.csv` | SKU definition — FV-MG-200 |
| `bom_header.csv` | BOM version, plant, output basis, yield |
| `bom_lines.csv` | Full multilevel BOM — 23 fields × 11 components |
| `material_master.csv` | 25 material records (direct, packaging, indirect, MRO) |
| `routing_process.csv` | 13-stage Shekhupura manufacturing routing |
| `equipment_master.csv` | 14 equipment records for aseptic juice line |
| `equipment_material_links.csv` | MRO / consumable links per equipment item |
| `supplier_category_map.csv` | 8 supplier records with sole-source flags |
| `requirements_explosion_1000_units.csv` | Gross requirements for 1,000 cartons |
| `requirements_explosion_monthly.csv` | Gross requirements for 1,300,000 cartons/month |
| `validation_report.csv` | 10 BOM validation checks (PASS / WARN / FAIL) |
| `assumptions_register.csv` | 10 key assumptions with low/base/high ranges |
| `data_dictionary.csv` | Field-level definitions for all tables |
| `README.md` | This file |

---

## Key Parameters (BOM v1.0)

| Parameter | Value | Tag |
|---|---|---|
| SKU | FV-MG-200 | REAL |
| Flavour | Mango | CONFIRMED |
| Plant | Shekhupura | CONFIRMED |
| Net fill | 200 ml | REAL |
| Packs per shipper | 27 | CONFIRMED |
| Overall yield | 97 % | ASSUMED A04 |
| Direct material cost | ≈ PKR 33 / carton | ASSUMED |
| Tetra Pak sleeve | CRITICAL — sole source | ASSUMED |
| Mango pulp | 12 % by vol | REAL |

## Seed
All reproducible Python code uses `numpy.random.seed(42)`.

## GitHub Structure
```
00_BOM/          ← this folder
01_data/         ← synthetic demand + inventory data (next phase)
02_analysis/     ← Excel + Python analysis notebooks
03_dashboards/   ← Power BI / Excel dashboard exports
```

## Next Step
Feed the approved BOM component IDs (RM-001 → PK-004), quantities, costs
and lead times into the **data-synthesis master prompt** to generate
the 25,000-row daily demand and inventory dataset.

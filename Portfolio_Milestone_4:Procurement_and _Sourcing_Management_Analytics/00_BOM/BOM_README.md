# 00_BOM - Approved BOM v1.1 for Fruita Vitals Mango 200 ml (FV-MG-200)

*Illustrative model built from public information and synthetic data. Not company internal data.*

## 1. Approval record (honest account)
- **BOM v1.0** was built and approved in my Milestone 2 submission (reuse is allowed by the M4 brief). Its original AI dialogue is in the M2 package and is not reproduced here.
- **M4 dialogue (this session):** I asked whether to reuse v1.0 or rebuild; I chose *reuse M2 BOM v1.0*. Claude then proposed the upgrade to v1.1 (changes below); I replied *use your defaults* to the schema and scope questions. Approval of v1.1 is therefore **mine, given in that reply**; nothing was changed in quantities or yields.
- Raw materials and packaging quantities are unchanged from v1.0 (cost PKR 32.91 per pack). The extra items (indirect consumables, MRO spares, services, logistics consumables) are **ASSUMED** and exist to make a 25,000-line source-to-pay dataset possible.

## 2. Change log v1.0 -> v1.1
| change_id   |   from_version |   to_version | table                      | change                                                                                                                      | reason                                                                     |
|:------------|---------------:|-------------:|:---------------------------|:----------------------------------------------------------------------------------------------------------------------------|:---------------------------------------------------------------------------|
| CHG-001     |              1 |          1.1 | bom_lines / product_master | parent_output_uom 'carton' -> 'pack' (one 200 ml Tetra Pak); quantities unchanged                                           | M3 uses pack->shipper(27)->pallet(60); avoids ambiguity                    |
| CHG-002     |              1 |          1.1 | equipment_material_links   | New table linking machines to MRO, indirect consumables and services                                                        | Brief requires machine/MRO purchasing from the same BOM; v1.0 lacked links |
| CHG-003     |              1 |          1.1 | material_master            | Extended with 5 extra indirect items, 34 extra MRO spares, 8 services, 5 logistics consumables; purchasing attributes added | Needed for source-to-pay and the 25,000-line scope                         |
| CHG-004     |              1 |          1.1 | supplier_category_map      | Replaced placeholders 'TBD' by fictional suppliers (SUP-001 keeps real name); 30 suppliers, material-supplier shares        | Realistic competition and dual sourcing                                    |
| CHG-005     |              1 |          1.1 | bom_lines                  | Quantities, yields and costs NOT changed                                                                                    | Keeps M2 inventory results comparable (PKR 32.91 per pack)                 |

## 3. Process flow (from routing_process.csv)
```mermaid
flowchart LR
  S0["1. RM Receiving & QC"] --> S1
  S1["2. Water Treatment"] --> S2
  S2["3. Ingredient Weighing"] --> S3
  S3["4. Blending & Mixing"] --> S4
  S4["5. Pasteurisation / UHT"] --> S5
  S5["6. Homogenisation"] --> S6
  S6["7. Aseptic Surge Tank"] --> S7
  S7["8. Tetra Pak Filling & Sealing"] --> S8
  S8["9. Straw Application"] --> S9
  S9["10. Coding / Date Marking"] --> S10
  S10["11. Vision Inspection"] --> S11
  S11["12. Secondary Packaging"] --> S12
  S12["13. Palletising"]
```

| stage_id   | stage_name                  | equipment_id   |   cycle_time_min |   scrap_rate_pct |
|:-----------|:----------------------------|:---------------|-----------------:|-----------------:|
| RT-010     | RM Receiving & QC           | EQ-010         |               60 |              0.5 |
| RT-020     | Water Treatment             | EQ-020         |               30 |              1   |
| RT-030     | Ingredient Weighing         | EQ-030         |               20 |              0.2 |
| RT-040     | Blending & Mixing           | EQ-040         |               10 |              0.5 |
| RT-050     | Pasteurisation / UHT        | EQ-050         |               30 |              0.3 |
| RT-060     | Homogenisation              | EQ-060         |               15 |              0.1 |
| RT-070     | Aseptic Surge Tank          | EQ-070         |               10 |              0.1 |
| RT-080     | Tetra Pak Filling & Sealing | EQ-080         |                5 |              0.5 |
| RT-090     | Straw Application           | EQ-090         |                2 |              0.1 |
| RT-100     | Coding / Date Marking       | EQ-100         |                1 |              0.1 |
| RT-110     | Vision Inspection           | EQ-110         |                1 |              0.3 |
| RT-120     | Secondary Packaging         | EQ-120         |               10 |              0.1 |
| RT-130     | Palletising                 | EQ-130         |               15 |              0   |

## 4. Machine / MRO map
14 equipment items (all vendors/models ASSUMED, no public maintenance records) and 52 links to purchasable materials.

| eq_id   | link_type   |   items | materials                                            |
|:--------|:------------|--------:|:-----------------------------------------------------|
| EQ-010  | consumes    |       1 | IC-006                                               |
| EQ-010  | maintains   |       2 | MRO-036, MRO-037                                     |
| EQ-010  | serviced_by |       2 | SV-002, SV-003                                       |
| EQ-020  | maintains   |       3 | MRO-005, MRO-010, MRO-011                            |
| EQ-030  | maintains   |       1 | MRO-038                                              |
| EQ-040  | maintains   |       3 | MRO-006, MRO-012, MRO-013                            |
| EQ-050  | maintains   |       4 | MRO-003, MRO-014, MRO-015, MRO-040                   |
| EQ-060  | maintains   |       3 | MRO-004, MRO-016, MRO-017                            |
| EQ-060  | serviced_by |       1 | SV-006                                               |
| EQ-070  | maintains   |       2 | MRO-018, MRO-019                                     |
| EQ-080  | consumes    |       1 | IC-001                                               |
| EQ-080  | lubricates  |       1 | IC-003                                               |
| EQ-080  | maintains   |       6 | MRO-001, MRO-002, MRO-007, MRO-008, MRO-009, MRO-039 |
| EQ-080  | serviced_by |       1 | SV-001                                               |
| EQ-090  | maintains   |       3 | MRO-020, MRO-021, MRO-022                            |
| EQ-100  | consumes    |       1 | IC-008                                               |
| EQ-100  | maintains   |       2 | MRO-023, MRO-024                                     |
| EQ-110  | maintains   |       2 | MRO-025, MRO-026                                     |
| EQ-120  | consumes    |       1 | IC-007                                               |
| EQ-120  | maintains   |       3 | MRO-027, MRO-028, MRO-029                            |
| EQ-130  | maintains   |       3 | MRO-030, MRO-031, MRO-032                            |
| EQ-140  | consumes    |       3 | IC-002, IC-004, IC-005                               |
| EQ-140  | maintains   |       3 | MRO-033, MRO-034, MRO-035                            |

## 5. BOM validation (validation_report.csv)
| check                                                     | status   | detail                                 |
|:----------------------------------------------------------|:---------|:---------------------------------------|
| V1 BOM component IDs exist in material master             | PASS     | 11 components                          |
| V2 No zero/negative quantities                            | PASS     | nan                                    |
| V3 No circular BOM (single level; parent not a component) | PASS     | nan                                    |
| V4 Yield in (0,100]                                       | PASS     | nan                                    |
| V5 gross_usage = quantity / yield                         | PASS     | gross-up arithmetic recomputed         |
| V6 Cost roll-up per 1,000 packs                           | PASS     | PKR 32.91 per pack (M2 value 32.91)    |
| V7 Equipment links reference valid equipment & materials  | PASS     | 52 links                               |
| V8 All purchasable materials have >=1 supplier            | PASS     | 75 purchasable materials, 30 suppliers |
| V9 Supplier shares sum to 1 per material                  | PASS     | nan                                    |
| V10 Version = 1.1 everywhere                              | PASS     | nan                                    |

## 6. Requirements explosion for 1,000 packs
| component_id   | component_name               | component_uom   | ordering_uom   |   quantity_per_parent |   scrap_yield_percent |   gross_per_1000 |   ordering_qty_1000 |   unit_cost_PKR |   cost_PKR_1000 |
|:---------------|:-----------------------------|:----------------|:---------------|----------------------:|----------------------:|-----------------:|--------------------:|----------------:|----------------:|
| RM-001         | Treated Water                | ml              | L              |            153.8      |                  97   |      158557      |         158.557     |             2.5 |          396.39 |
| RM-002         | Granulated Sugar             | g               | kg             |             21        |                  97   |       21649.5    |          21.6495    |           125   |         2706.19 |
| RM-003         | Mango Pulp / Concentrate     | g               | kg             |             24        |                  97   |       24742.3    |          24.7423    |           480   |        11876.3  |
| RM-004         | Citric Acid (Anhydrous)      | g               | kg             |              0.38     |                  97   |         391.753  |           0.391753  |           360   |          141.03 |
| RM-005         | Ascorbic Acid (Vitamin C)    | g               | kg             |              0.038    |                  97   |          39.1753 |           0.0391753 |          1100   |           43.09 |
| RM-006         | Permitted Mango Flavour      | g               | kg             |              0.08     |                  97   |          82.4742 |           0.0824742 |          1800   |          148.45 |
| RM-007         | Beta-Carotene Colour         | g               | kg             |              0.0048   |                  97   |           4.9485 |           0.0049485 |          4500   |           22.27 |
| PK-001         | Tetra Pak 200 ml Sleeve      | unit            | unit           |              1        |                  99.5 |        1005.03   |        1005.03      |            10   |        10050.2  |
| PK-002         | Polypropylene Straw (110 mm) | unit            | unit           |              1        |                 100   |        1000      |        1000         |             0.8 |          800    |
| PK-003         | Shipper Carton (27-pack)     | unit            | unit           |              0.037037 |                 100   |          37.037  |          37.037     |           160   |         5925.92 |
| PK-004         | PE Shrink Film               | kg              | kg             |              0.002    |                 100   |           2      |           2         |           400   |          800    |

Total material cost per 1,000 packs: PKR 32,910 (PKR 32.91 per pack).

## 7. Evidence and assumptions
See `../00_Evidence/evidence_pack.csv` and `../00_Evidence/assumptions_register.csv` (also `assumptions_register.csv` in this folder for the v1.0 items).
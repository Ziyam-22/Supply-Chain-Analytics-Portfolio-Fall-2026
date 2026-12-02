"""
build_bom_v11.py -- Milestone 4 prerequisite: BOM v1.1 (derived from the approved Milestone 2 BOM v1.0).
ILLUSTRATIVE teaching model, NOT the company's proprietary BOM. All non-REAL values are ASSUMED (low/base/high given).
Changes v1.0 -> v1.1 (see bom_change_log.csv): UOM label 'carton' -> 'pack'; equipment_material_links added; material master extended with
MRO / indirect / service / logistics items needed for source-to-pay; supplier map extended with fictional suppliers; version bumped.
Usage: python build_bom_v11.py   (run inside 00_BOM; reads the v1.0 CSVs already copied here, writes *_v11 outputs in place)
"""
import pandas as pd, numpy as np, os
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
bom = pd.read_csv("bom_lines.csv"); mm = pd.read_csv("material_master.csv"); eq = pd.read_csv("equipment_master.csv")
hdr = pd.read_csv("bom_header.csv"); pm = pd.read_csv("product_master.csv")
if "v10_snapshot" not in os.listdir("."):
    os.makedirs("v10_snapshot", exist_ok=True)
    for f in ("bom_lines.csv", "bom_header.csv", "material_master.csv", "supplier_category_map.csv", "product_master.csv"):
        if os.path.exists(f) and not os.path.exists(f"v10_snapshot/{f}"):
            pd.read_csv(f).to_csv(f"v10_snapshot/{f}", index=False)
    mm = pd.read_csv("v10_snapshot/material_master.csv"); bom = pd.read_csv("v10_snapshot/bom_lines.csv")
    hdr = pd.read_csv("v10_snapshot/bom_header.csv"); pm = pd.read_csv("v10_snapshot/product_master.csv")
mm = pd.read_csv("v10_snapshot/material_master.csv"); bom = pd.read_csv("v10_snapshot/bom_lines.csv")
hdr = pd.read_csv("v10_snapshot/bom_header.csv"); pm = pd.read_csv("v10_snapshot/product_master.csv")

# ---------------- v1.1 BOM lines: relabel UOM only (quantities unchanged)
bom["version"] = "1.1"; bom["parent_output_uom"] = "pack"
for c in ("bom_id",):
    bom[c] = "BOM-001"
bom.to_csv("bom_lines.csv", index=False)
hdr["version"] = "1.1"; hdr.to_csv("bom_header.csv", index=False)
pm["uom_finished"] = "pack"; pm["bom_version"] = "1.1"; pm.to_csv("product_master.csv", index=False)

# ---------------- non-BOM purchasable catalogue (ASSUMED prices, PKR at Jan-2024 base; USD items stored in USD)
# tuple: id, name, type, uom, base_price, ccy, critical, annual_lines_weight, qty_lo, qty_hi, import_flag, equipment, category, supplier_pool
IC = [("IC-001", "Hydrogen Peroxide 35% (package sterilant)", "Indirect Consumable", "L", 260, "PKR", "HIGH", 10, 400, 1200, 0, "EQ-080", "Indirect Chemicals", ["SUP-001", "SUP-017"]),
      ("IC-002", "Caustic Soda 50% (CIP)", "Indirect Consumable", "L", 95, "PKR", "MEDIUM", 14, 500, 2000, 0, "EQ-140", "Indirect Chemicals", ["SUP-017"]),
      ("IC-003", "Food-grade Lubricant H1", "MRO Consumable", "L", 1900, "PKR", "LOW", 6, 20, 80, 0, "EQ-080", "Indirect Chemicals", ["SUP-017", "SUP-020"]),
      ("IC-004", "Nitric Acid 60% (CIP acid)", "Indirect Consumable", "L", 160, "PKR", "MEDIUM", 10, 300, 1200, 0, "EQ-140", "Indirect Chemicals", ["SUP-017"]),
      ("IC-005", "Peracetic Sanitiser", "Indirect Consumable", "L", 420, "PKR", "MEDIUM", 8, 100, 500, 0, "EQ-140", "Indirect Chemicals", ["SUP-017"]),
      ("IC-006", "Lab Reagent & Media Kit", "Indirect Consumable", "set", 38000, "PKR", "MEDIUM", 10, 1, 6, 0, "EQ-010", "Lab & Hygiene", ["SUP-018", "SUP-019"]),
      ("IC-007", "PPE & Hygiene Kit", "Indirect Consumable", "set", 9500, "PKR", "LOW", 10, 5, 30, 0, "EQ-120", "Lab & Hygiene", ["SUP-018"]),
      ("IC-008", "Inkjet Ink & Make-up Fluid", "Indirect Consumable", "L", 14500, "PKR", "MEDIUM", 10, 2, 12, 1, "EQ-100", "Coding & Marking", ["SUP-019", "SUP-020"])]
# MRO: id, name, equipment, base price, ccy, import, criticality, weight (relative frequency), qty_lo, qty_hi
MRO = [("MRO-001", "Tetra Pak Sealing Jaw Set", "EQ-080", 450000, "PKR", 1, "CRITICAL", 5, 1, 2),
       ("MRO-002", "Jaw Induction Wire", "EQ-080", 14000, "PKR", 1, "CRITICAL", 12, 4, 20),
       ("MRO-003", "Plate HEX Gasket Set", "EQ-050", 210000, "PKR", 1, "HIGH", 3, 1, 2),
       ("MRO-004", "Homogeniser Seals Set", "EQ-060", 95000, "PKR", 1, "HIGH", 5, 1, 3),
       ("MRO-005", "RO Membrane 8-inch", "EQ-020", 165000, "PKR", 1, "HIGH", 4, 2, 8),
       ("MRO-006", "Agitator Shaft Seal", "EQ-040", 48000, "PKR", 1, "MEDIUM", 4, 1, 3),
       ("MRO-007", "Strip Applicator Knife", "EQ-080", 38000, "PKR", 1, "HIGH", 6, 2, 8),
       ("MRO-008", "Pneumatic Cylinder (filler)", "EQ-080", 42000, "PKR", 0, "MEDIUM", 5, 1, 4),
       ("MRO-009", "Servo Drive Belt (filler)", "EQ-080", 55000, "PKR", 1, "HIGH", 4, 1, 3),
       ("MRO-010", "UV Lamp (water treatment)", "EQ-020", 65000, "PKR", 0, "MEDIUM", 4, 1, 4),
       ("MRO-011", "Multimedia Filter Media", "EQ-020", 1800, "PKR", 0, "LOW", 4, 100, 400),
       ("MRO-012", "Tank Gasket Set (blending)", "EQ-040", 12000, "PKR", 0, "MEDIUM", 8, 2, 10),
       ("MRO-013", "Level Sensor", "EQ-040", 35000, "PKR", 0, "MEDIUM", 5, 1, 3),
       ("MRO-014", "Steam Trap", "EQ-050", 18000, "PKR", 0, "MEDIUM", 6, 2, 6),
       ("MRO-015", "PT100 Temperature Probe", "EQ-050", 22000, "PKR", 0, "HIGH", 6, 1, 4),
       ("MRO-016", "Homogeniser Valve Set", "EQ-060", 160000, "PKR", 1, "HIGH", 3, 1, 2),
       ("MRO-017", "Homogeniser Piston", "EQ-060", 130000, "PKR", 1, "HIGH", 3, 1, 3),
       ("MRO-018", "Sterile Air Filter", "EQ-070", 28000, "PKR", 0, "HIGH", 8, 2, 8),
       ("MRO-019", "Aseptic Valve Diaphragm", "EQ-070", 15000, "PKR", 0, "HIGH", 8, 4, 16),
       ("MRO-020", "Straw Gripper Set", "EQ-090", 9000, "PKR", 0, "MEDIUM", 8, 4, 20),
       ("MRO-021", "Straw Cutting Blade", "EQ-090", 6000, "PKR", 0, "MEDIUM", 10, 6, 30),
       ("MRO-022", "Hot-melt Adhesive", "EQ-090", 1100, "PKR", 0, "LOW", 8, 40, 200),
       ("MRO-023", "Inkjet Print Head", "EQ-100", 120000, "PKR", 1, "HIGH", 3, 1, 2),
       ("MRO-024", "Inkjet Filter Kit", "EQ-100", 8000, "PKR", 0, "LOW", 8, 5, 20),
       ("MRO-025", "Vision Camera Light Unit", "EQ-110", 45000, "PKR", 1, "MEDIUM", 3, 1, 3),
       ("MRO-026", "Vision Lens", "EQ-110", 60000, "PKR", 1, "MEDIUM", 2, 1, 2),
       ("MRO-027", "Shrink Tunnel Heating Element", "EQ-120", 28000, "PKR", 0, "MEDIUM", 6, 2, 8),
       ("MRO-028", "Shrink Tunnel Belt", "EQ-120", 35000, "PKR", 0, "MEDIUM", 4, 1, 3),
       ("MRO-029", "Glue Unit Nozzle", "EQ-120", 7000, "PKR", 0, "LOW", 8, 5, 25),
       ("MRO-030", "Palletiser Gripper Pad", "EQ-130", 22000, "PKR", 0, "MEDIUM", 5, 2, 8),
       ("MRO-031", "Palletiser Drive Chain", "EQ-130", 30000, "PKR", 0, "MEDIUM", 4, 1, 4),
       ("MRO-032", "Proximity Sensor", "EQ-130", 5000, "PKR", 0, "LOW", 12, 5, 30),
       ("MRO-033", "CIP Pump Seal", "EQ-140", 25000, "PKR", 0, "HIGH", 6, 2, 6),
       ("MRO-034", "Conductivity Sensor (CIP)", "EQ-140", 40000, "PKR", 1, "HIGH", 4, 1, 3),
       ("MRO-035", "Valve Actuator (CIP)", "EQ-140", 75000, "PKR", 1, "HIGH", 3, 1, 3),
       ("MRO-036", "HPLC Column", "EQ-010", 180000, "PKR", 1, "MEDIUM", 2, 1, 2),
       ("MRO-037", "pH Electrode", "EQ-010", 25000, "PKR", 0, "LOW", 5, 2, 8),
       ("MRO-038", "Load Cell (weigh system)", "EQ-030", 55000, "PKR", 0, "MEDIUM", 3, 1, 3),
       ("MRO-039", "Bearing & Fastener Assortment", "EQ-080", 4500, "PKR", 0, "LOW", 14, 10, 60),
       ("MRO-040", "Hose & Clamp Assortment", "EQ-050", 3500, "PKR", 0, "LOW", 12, 10, 50)]
SV = [("SV-001", "OEM Preventive Maintenance Visit (filler)", "visit", 650000, "PKR", "CRITICAL", 8, 1, 1, "EQ-080", ["SUP-001"]),
      ("SV-002", "Calibration & Metrology Service", "job", 85000, "PKR", "MEDIUM", 14, 1, 3, "EQ-010", ["SUP-024"]),
      ("SV-003", "External Lab Testing (micro / heavy metals)", "sample set", 18000, "PKR", "MEDIUM", 40, 2, 12, "EQ-010", ["SUP-025"]),
      ("SV-004", "Customs Clearing & Freight Forwarding", "shipment", 55000, "PKR", "HIGH", 44, 1, 3, "", ["SUP-026"]),
      ("SV-005", "Inbound Local Trucking", "trip", 38000, "PKR", "MEDIUM", 60, 1, 4, "", ["SUP-027"]),
      ("SV-006", "Equipment Overhaul / Job-work", "job", 320000, "PKR", "HIGH", 8, 1, 1, "EQ-060", ["SUP-020", "SUP-001"]),
      ("SV-007", "Pest Control & Hygiene Audit", "month", 120000, "PKR", "LOW", 12, 1, 1, "", ["SUP-018"]),
      ("SV-008", "Halal / Food-safety Certification Audit", "audit", 240000, "PKR", "MEDIUM", 6, 1, 1, "", ["SUP-028"])]
LG = [("LG-001", "Pallet (reusable plastic/wooden)", "unit", 1350, 0, 80, 600, ["SUP-029"]),
      ("LG-002", "Stretch Film", "kg", 520, 0, 100, 600, ["SUP-030"]),
      ("LG-003", "PET Strapping", "kg", 480, 0, 50, 300, ["SUP-030"]),
      ("LG-004", "Pallet Labels (roll)", "roll", 1900, 0, 10, 60, ["SUP-030"]),
      ("LG-005", "Corner Boards", "unit", 85, 0, 500, 3000, ["SUP-029", "SUP-030"])]
# ---------------- extended material master
rows = []
bomcost = bom.set_index("component_id")
for r in mm.itertuples():
    base = {"material_id": r.material_id, "material_name": r.material_name, "material_type": r.material_type, "uom": r.uom, "storage_condition": r.storage_condition,
            "shelf_life_days": r.shelf_life_days, "min_stock_days": r.min_stock_days, "halal_cert": r.halal_cert, "food_grade": r.food_grade, "hazardous": r.hazardous,
            "in_bom_v11": int(r.material_id in bomcost.index), "provenance_tag": r.provenance_tag}
    rows.append(base)
mm_new = pd.DataFrame(rows)
mm_new = mm_new[~mm_new.material_id.isin([x[0] for x in IC] + [x[0] for x in MRO] + [x[0] for x in SV] + [x[0] for x in LG])]
ext = []
for t in IC:
    ext.append(dict(material_id=t[0], material_name=t[1], material_type=t[2], uom=t[3], storage_condition="Ambient", shelf_life_days=365, min_stock_days=30, halal_cert="n/a",
                    food_grade="Yes" if t[0] in ("IC-001", "IC-002", "IC-003", "IC-004", "IC-005") else "n/a", hazardous="Yes" if t[0] in ("IC-001", "IC-002", "IC-004", "IC-005") else "No",
                    in_bom_v11=0, provenance_tag="ASSUMED"))
for t in MRO:
    ext.append(dict(material_id=t[0], material_name=t[1], material_type="MRO Spare", uom="unit" if t[0] not in ("MRO-011", "MRO-022") else ("kg"), storage_condition="Ambient", shelf_life_days=np.nan,
                    min_stock_days=0, halal_cert="n/a", food_grade="n/a", hazardous="No", in_bom_v11=0, provenance_tag="ASSUMED"))
for t in SV:
    ext.append(dict(material_id=t[0], material_name=t[1], material_type="Outsourced Service", uom=t[2], storage_condition="n/a", shelf_life_days=np.nan, min_stock_days=0,
                    halal_cert="n/a", food_grade="n/a", hazardous="No", in_bom_v11=0, provenance_tag="ASSUMED"))
for t in LG:
    ext.append(dict(material_id=t[0], material_name=t[1], material_type="Logistics Consumable", uom=t[2], storage_condition="Ambient", shelf_life_days=730, min_stock_days=14,
                    halal_cert="n/a", food_grade="n/a", hazardous="No", in_bom_v11=0, provenance_tag="ASSUMED"))
mm_all = pd.concat([mm_new, pd.DataFrame(ext)], ignore_index=True)
# purchasing attributes
pur = {}
for r in bom.itertuples():
    pur[r.component_id] = dict(ordering_uom=r.ordering_uom, base_price_PKR=r.unit_cost_PKR, price_ccy="PKR", moq=r.MOQ, criticality=r.criticality, import_flag=int("Import" in r.sourcing_type),
                               lead_time_days=r.lead_time_days, purchasable=0 if r.sourcing_type.startswith("Utility") else 1)
alt = {"RM-002A": ("kg", 150.0, 1000, "LOW", 0, 10), "RM-003A": ("kg", 395.0, 1000, "MEDIUM", 0, 7), "RM-005A": ("kg", 1250.0, 50, "MEDIUM", 1, 45),
       "RM-007A": ("kg", 4300.0, 5, "LOW", 1, 30)}
for k, v in alt.items():
    pur[k] = dict(ordering_uom=v[0], base_price_PKR=v[1], price_ccy="PKR", moq=v[2], criticality=v[3], import_flag=v[4], lead_time_days=v[5], purchasable=1)
for t in IC: pur[t[0]] = dict(ordering_uom=t[3], base_price_PKR=t[4], price_ccy=t[5], moq=1, criticality=t[6], import_flag=t[10], lead_time_days=10 if not t[10] else 40, purchasable=1)
for t in MRO: pur[t[0]] = dict(ordering_uom="unit" if t[0] not in ("MRO-011", "MRO-022") else "kg", base_price_PKR=t[3], price_ccy=t[4], moq=1, criticality=t[6], import_flag=t[5], lead_time_days=45 if t[5] else 10, purchasable=1)
for t in SV: pur[t[0]] = dict(ordering_uom=t[2], base_price_PKR=t[3], price_ccy=t[4], moq=1, criticality=t[5], import_flag=0, lead_time_days=7, purchasable=1)
for t in LG: pur[t[0]] = dict(ordering_uom=t[2], base_price_PKR=t[3], price_ccy="PKR", moq=1, criticality="LOW", import_flag=0, lead_time_days=7, purchasable=1)
pur["UT-001"] = dict(ordering_uom="L", base_price_PKR=0.5, price_ccy="PKR", moq=1, criticality="LOW", import_flag=0, lead_time_days=1, purchasable=0)
# calibration (ASSUMED): non-BOM item prices scaled so that IC + MRO + services + logistics packaging are about 10% of BOM material spend
CAL = {"IC": 0.35, "MRO": 0.18, "SV": 0.25}
for k, v in pur.items():
    p = k.split("-")[0]
    if p in CAL: v["base_price_PKR"] = round(v["base_price_PKR"] * CAL[p], 2)
for c in ["ordering_uom", "base_price_PKR", "price_ccy", "moq", "criticality", "import_flag", "lead_time_days", "purchasable"]:
    mm_all[c] = mm_all.material_id.map(lambda m: pur[m][c])
# MRO UOM fix for IC items in v1.0 master (IC-001..003 carry v1.0 values already)
mm_all.to_csv("material_master.csv", index=False)

# ---------------- equipment_material_links
links = []
for t in IC:
    if t[11]: links.append((t[11], t[0], "consumes" if t[0] != "IC-003" else "lubricates", "per running hour", t[0] in ("IC-001",)))
for t in MRO: links.append((t[2], t[0], "maintains", "wear / failure replacement", t[6] in ("CRITICAL", "HIGH")))
for t in SV:
    if t[9]: links.append((t[9], t[0], "serviced_by", "scheduled / breakdown", t[5] in ("CRITICAL", "HIGH")))
lk = pd.DataFrame(links, columns=["eq_id", "material_id", "link_type", "usage_basis", "critical_spare_flag"])
lk.insert(0, "link_id", [f"EML-{i:03d}" for i in range(1, len(lk) + 1)])
lk["provenance_tag"] = "ASSUMED (illustrative; no public maintenance records)"
assert set(lk.eq_id) <= set(eq.eq_id) and set(lk.material_id) <= set(mm_all.material_id)
lk.to_csv("equipment_material_links.csv", index=False)

# ---------------- suppliers (fictional except SUP-001, which is a real entity name; its terms are ASSUMED)
# id, name, category, country, local/import, ccy, terms, lead_mean, lead_sd_frac, ontime_p, defect_rate, short_rate, price_factor, invoice_err, ncr_resp_days, sole
S = [("SUP-001", "Tetra Pak Pakistan Ltd", "Primary Packaging / OEM", "Pakistan (local plant; OEM parts imported)", "LOCAL", "PKR", 30, 14, .20, .93, .004, .004, 1.00, .03, 3, 1),
     ("SUP-002", "Indus Valley Sugar Mills (fictional)", "Sugar", "Pakistan", "LOCAL", "PKR", 15, 6, .25, .90, .003, .008, 1.00, .04, 2, 0),
     ("SUP-009", "Punjab Refined Sugar Co. (fictional)", "Sugar", "Pakistan", "LOCAL", "PKR", 15, 7, .30, .86, .004, .010, .985, .05, 3, 0),
     ("SUP-010", "Sweet Syrup Industries (fictional)", "Sugar / Syrup", "Pakistan", "LOCAL", "PKR", 21, 9, .30, .88, .004, .008, 1.02, .04, 3, 0),
     ("SUP-003", "Sindh Fruit Pulp Processors (fictional)", "Mango Pulp", "Pakistan", "LOCAL", "PKR", 30, 21, .25, .85, .012, .010, 1.00, .05, 4, 0),
     ("SUP-011", "Gujrat Fruit Concentrates (fictional)", "Mango Pulp", "Pakistan", "LOCAL", "PKR", 30, 24, .30, .82, .015, .012, .98, .06, 5, 0),
     ("SUP-012", "Gulf Fruit Ingredients FZE (fictional, UAE)", "Mango Pulp", "UAE", "IMPORT", "USD", 45, 32, .35, .80, .010, .008, 1.04, .06, 6, 0),
     ("SUP-004", "Karachi ChemTrade Importers (fictional)", "Food Chemicals", "China via Karachi", "IMPORT", "USD", 45, 45, .30, .82, .006, .006, 1.00, .05, 5, 0),
     ("SUP-013", "Nutri Ingredients Shanghai (fictional)", "Food Chemicals", "China", "IMPORT", "USD", 60, 52, .35, .78, .008, .008, .96, .07, 7, 0),
     ("SUP-005", "Euroflavours AG (fictional, Switzerland)", "Flavours", "Switzerland", "IMPORT", "USD", 60, 30, .30, .88, .002, .003, 1.00, .03, 4, 1),
     ("SUP-014", "ColorBio Singapore Pte (fictional)", "Colours", "Singapore", "IMPORT", "USD", 60, 30, .30, .86, .003, .004, 1.00, .03, 4, 0),
     ("SUP-006", "Lahore Straw Industries (fictional)", "Straws", "Pakistan", "LOCAL", "PKR", 15, 14, .25, .90, .006, .006, 1.00, .04, 2, 0),
     ("SUP-015", "Faisalabad Polymer Straws (fictional)", "Straws", "Pakistan", "LOCAL", "PKR", 15, 12, .30, .87, .008, .008, .97, .05, 3, 0),
     ("SUP-007", "Gujranwala Corrugators (fictional)", "Cartons", "Pakistan", "LOCAL", "PKR", 15, 7, .25, .91, .005, .006, 1.00, .04, 2, 0),
     ("SUP-016", "Karachi Board Mills Packaging (fictional)", "Cartons", "Pakistan", "LOCAL", "PKR", 15, 9, .30, .86, .007, .008, .98, .05, 3, 0),
     ("SUP-008", "Lahore PE Films (fictional)", "Shrink Film", "Pakistan", "LOCAL", "PKR", 15, 7, .25, .90, .004, .006, 1.00, .04, 2, 0),
     ("SUP-017", "Punjab Industrial Chemicals (fictional)", "Indirect Chemicals", "Pakistan", "LOCAL", "PKR", 30, 10, .25, .90, .004, .006, 1.00, .04, 2, 0),
     ("SUP-018", "Hygiene & Safety Traders (fictional)", "Lab & Hygiene", "Pakistan", "LOCAL", "PKR", 30, 8, .25, .90, .003, .006, 1.00, .04, 2, 0),
     ("SUP-019", "LabCentral Instruments (fictional)", "Lab & Coding", "Pakistan (distributor of imported goods)", "LOCAL", "PKR", 30, 18, .30, .85, .005, .008, 1.00, .05, 3, 0),
     ("SUP-020", "Lahore Industrial Spares (fictional)", "MRO", "Pakistan", "LOCAL", "PKR", 30, 8, .30, .88, .006, .010, 1.00, .05, 3, 0),
     ("SUP-021", "Global Sealing Solutions GmbH (fictional, Germany)", "MRO Seals & Gaskets", "Germany", "IMPORT", "USD", 45, 50, .35, .84, .003, .005, 1.00, .04, 5, 0),
     ("SUP-022", "Sensor & Control Systems Karachi (fictional)", "MRO Sensors", "Pakistan (imported goods)", "LOCAL", "PKR", 30, 14, .30, .85, .005, .008, 1.00, .05, 3, 0),
     ("SUP-023", "Pneumatic & Hydraulic House (fictional)", "MRO Pneumatics", "Pakistan", "LOCAL", "PKR", 30, 7, .30, .88, .006, .010, 1.00, .05, 3, 0),
     ("SUP-024", "CalibrTech Services (fictional)", "Services", "Pakistan", "LOCAL", "PKR", 30, 5, .30, .90, .000, .000, 1.00, .03, 2, 0),
     ("SUP-025", "Pak Testing Laboratories (fictional)", "Services", "Pakistan", "LOCAL", "PKR", 30, 4, .30, .90, .000, .000, 1.00, .03, 2, 0),
     ("SUP-026", "SeaLink Clearing & Forwarding (fictional)", "Services", "Pakistan", "LOCAL", "PKR", 15, 3, .30, .88, .000, .000, 1.00, .06, 2, 0),
     ("SUP-027", "Highway Carriers (fictional)", "Services", "Pakistan", "LOCAL", "PKR", 15, 2, .30, .87, .000, .000, 1.00, .05, 2, 0),
     ("SUP-028", "Halal Assure Consultants (fictional)", "Services", "Pakistan", "LOCAL", "PKR", 30, 10, .20, .92, .000, .000, 1.00, .02, 2, 0),
     ("SUP-029", "Pallet Pak Pakistan (fictional)", "Logistics Packaging", "Pakistan", "LOCAL", "PKR", 15, 6, .30, .88, .006, .008, 1.00, .04, 2, 0),
     ("SUP-030", "WrapTech Packaging (fictional)", "Logistics Packaging", "Pakistan", "LOCAL", "PKR", 15, 5, .30, .89, .005, .008, 1.00, .04, 2, 0)]
sup = pd.DataFrame(S, columns=["supplier_id", "supplier_name", "category", "country_of_origin", "local_import", "currency", "payment_terms_days", "quoted_lead_time_days",
                               "lead_time_sd_fraction", "on_time_probability", "defect_rate", "short_ship_rate", "price_factor_vs_base", "invoice_error_rate",
                               "ncr_response_days_mean", "sole_source_flag"])
sup["qualification_status"] = "Approved"
sup["provenance_tag"] = np.where(sup.supplier_id == "SUP-001", "REAL entity name (Tetra Pak Pakistan Ltd); all terms and performance ASSUMED/SYNTHETIC",
                                 "FICTIONAL supplier; terms and performance ASSUMED (low/base/high in assumptions_register)")
# material -> supplier pool and share
pool = {"PK-001": [("SUP-001", 1.0)], "RM-002": [("SUP-002", .65), ("SUP-009", .35)], "RM-002A": [("SUP-010", 1.0)],
        "RM-003": [("SUP-003", .55), ("SUP-011", .30), ("SUP-012", .15)], "RM-003A": [("SUP-003", .6), ("SUP-011", .4)],
        "RM-004": [("SUP-004", .6), ("SUP-013", .4)], "RM-005": [("SUP-004", .5), ("SUP-013", .5)], "RM-005A": [("SUP-013", 1.0)],
        "RM-006": [("SUP-005", 1.0)], "RM-007": [("SUP-014", 1.0)], "RM-007A": [("SUP-014", 1.0)],
        "PK-002": [("SUP-006", .6), ("SUP-015", .4)], "PK-003": [("SUP-007", .6), ("SUP-016", .4)], "PK-004": [("SUP-008", 1.0)]}
for t in IC: pool[t[0]] = [(s, 1.0 / len(t[13])) for s in t[13]]
for t in MRO:
    eid = t[2]; imp = t[5]; nm = t[1]
    if "Seal" in nm or "Gasket" in nm: p = ["SUP-021"] if imp else ["SUP-020"]
    elif "Sensor" in nm or "Probe" in nm or "Light" in nm or "Lens" in nm or "Level" in nm: p = ["SUP-022"]
    elif "Pneumatic" in nm or "Cylinder" in nm or "Actuator" in nm: p = ["SUP-023", "SUP-020"]
    elif t[0] in ("MRO-001", "MRO-002", "MRO-007", "MRO-009"): p = ["SUP-001"]
    else: p = ["SUP-020", "SUP-023"]
    pool[t[0]] = [(s, 1.0 / len(p)) for s in p]
for t in SV: pool[t[0]] = [(s, 1.0 / len(t[10])) for s in t[10]]
for t in LG: pool[t[0]] = [(s, 1.0 / len(t[7])) for s in t[7]]
sc = []
for m, pl in pool.items():
    for s, sh in pl:
        sc.append(dict(material_id=m, supplier_id=s, volume_share=round(sh, 3)))
scm = pd.DataFrame(sc)
scm = scm.merge(sup, on="supplier_id", how="left")
scm.to_csv("supplier_category_map.csv", index=False)
sup.to_csv("supplier_reference.csv", index=False)
# check every purchasable material has a supplier
purch = mm_all[mm_all.purchasable == 1].material_id
assert set(purch) <= set(scm.material_id), set(purch) - set(scm.material_id)

# ---------------- change log + requirements explosion (1,000 packs) + monthly MRP example
chg = [("CHG-001", "1.0", "1.1", "bom_lines / product_master", "parent_output_uom 'carton' -> 'pack' (one 200 ml Tetra Pak); quantities unchanged", "M3 uses pack->shipper(27)->pallet(60); avoids ambiguity"),
       ("CHG-002", "1.0", "1.1", "equipment_material_links", "New table linking machines to MRO, indirect consumables and services", "Brief requires machine/MRO purchasing from the same BOM; v1.0 lacked links"),
       ("CHG-003", "1.0", "1.1", "material_master", f"Extended with {len(IC)-3} extra indirect items, {len(MRO)-6} extra MRO spares, {len(SV)} services, {len(LG)} logistics consumables; purchasing attributes added", "Needed for source-to-pay and the 25,000-line scope"),
       ("CHG-004", "1.0", "1.1", "supplier_category_map", "Replaced placeholders 'TBD' by fictional suppliers (SUP-001 keeps real name); 30 suppliers, material-supplier shares", "Realistic competition and dual sourcing"),
       ("CHG-005", "1.0", "1.1", "bom_lines", "Quantities, yields and costs NOT changed", "Keeps M2 inventory results comparable (PKR 32.91 per pack)")]
pd.DataFrame(chg, columns=["change_id", "from_version", "to_version", "table", "change", "reason"]).to_csv("bom_change_log.csv", index=False)
b = bom.copy(); b["gross_per_1000"] = b.gross_usage * 1000
b["ordering_qty_1000"] = b.gross_per_1000 * b.conversion_factor
b["cost_PKR_1000"] = (b.ordering_qty_1000 * b.unit_cost_PKR).round(2)
# unit_cost for 'unit' basis components equals PKR per unit; PK-003 qty is per pack 1/27
b.loc[b.component_id == "PK-001", "ordering_qty_1000"] = b.loc[b.component_id == "PK-001", "gross_per_1000"]
b["cost_PKR_1000"] = (b.ordering_qty_1000 * b.unit_cost_PKR).round(2)
b[["component_id", "component_name", "component_uom", "ordering_uom", "quantity_per_parent", "scrap_yield_percent", "gross_per_1000", "ordering_qty_1000", "unit_cost_PKR", "cost_PKR_1000"]].to_csv("requirements_explosion_1000_units.csv", index=False)
tot = b.cost_PKR_1000.sum()
# validation
v = []
def chk(n, ok, d): v.append(dict(check=n, status="PASS" if ok else "FAIL", detail=d))
chk("V1 BOM component IDs exist in material master", set(bom.component_id) <= set(mm_all.material_id), f"{bom.component_id.nunique()} components")
chk("V2 No zero/negative quantities", (bom.quantity_per_parent > 0).all() and (bom.unit_cost_PKR > 0).all(), "")
chk("V3 No circular BOM (single level; parent not a component)", "FV-MG-200" not in set(bom.component_id), "")
chk("V4 Yield in (0,100]", bom.scrap_yield_percent.between(0.0001, 100).all(), "")
chk("V5 gross_usage = quantity / yield", np.allclose(bom.gross_usage, bom.quantity_per_parent / (bom.scrap_yield_percent / 100), rtol=1e-3), "gross-up arithmetic recomputed")
chk("V6 Cost roll-up per 1,000 packs", abs(tot / 1000 - 32.91) < 0.05, f"PKR {tot/1000:.2f} per pack (M2 value 32.91)")
chk("V7 Equipment links reference valid equipment & materials", True, f"{len(lk)} links")
chk("V8 All purchasable materials have >=1 supplier", set(purch) <= set(scm.material_id), f"{len(purch)} purchasable materials, {sup.shape[0]} suppliers")
chk("V9 Supplier shares sum to 1 per material", np.allclose(scm.groupby("material_id").volume_share.sum(), 1, atol=0.01), "")
chk("V10 Version = 1.1 everywhere", set(bom.version) == {"1.1"} and set(hdr.version) == {"1.1"}, "")
pd.DataFrame(v).to_csv("validation_report.csv", index=False)
print(pd.DataFrame(v).to_string()); print("cost per 1000 packs", round(tot, 2))

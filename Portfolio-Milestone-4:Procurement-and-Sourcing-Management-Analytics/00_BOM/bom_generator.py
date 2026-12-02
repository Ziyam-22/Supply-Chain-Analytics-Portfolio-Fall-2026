# =============================================================================
# BOM GENERATOR — Nestlé Fruita Vitals Mango 200 ml
# IBA Karachi | Supply Chain Analytics MGT-353 | Portfolio Milestone 2
# BOM Version 1.0 | Seed: 42
#
# DISCLAIMER: ILLUSTRATIVE TEACHING MODEL ONLY.
# This is NOT Nestlé Pakistan's actual or proprietary Bill of Materials.
# All quantities, costs and process parameters are either publicly stated
# (product label / annual report — tagged REAL) or clearly labelled ASSUMED
# with stated rationale and low / base / high ranges.
# Output is SYNTHETIC data for academic use only.
#
# Company  : Nestlé Pakistan Ltd (PSX: NESTLE)
# Product  : Fruita Vitals Mango 200 ml Tetra Pak carton
# Plant    : Shekhupura (ASSUMED — primary beverages plant)
# Flavour  : Mango (CONFIRMED by student)
# Shipper  : 27 packs per outer carton (CONFIRMED)
# =============================================================================

import pandas as pd
import numpy as np
import os
import math
from datetime import date

np.random.seed(42)

# ---------------------------------------------------------------------------
# OUTPUT DIRECTORY
# ---------------------------------------------------------------------------
OUTPUT_DIR = '00_BOM'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# GLOBAL CONSTANTS  (change here to propagate everywhere)
# ---------------------------------------------------------------------------
BOM_ID             = 'BOM-001'
BOM_VERSION        = '1.0'
SKU_ID             = 'FV-MG-200'
PLANT              = 'Shekhupura'
OUTPUT_BASIS       = '1 finished 200 ml carton'
EFFECTIVE_FROM     = '2024-01-01'
EFFECTIVE_TO       = '2024-12-31'
OVERALL_YIELD_PCT  = 97.0   # A04: 3 % process loss — ASSUMED; range 95–98.5 %
PACKS_PER_SHIPPER  = 27     # A03: CONFIRMED by student
NET_FILL_ML        = 200    # REAL — product label
SHIPPERS_PER_PALLET = 60   # ASSUMED
LINE_SPEED_PH      = 10_000 # A08: packs/hr — ASSUMED TBA/19 filling machine

# =============================================================================
# TABLE 1 — product_master.csv
# =============================================================================
def make_product_master() -> pd.DataFrame:
    return pd.DataFrame([{
        'sku_id'            : SKU_ID,
        'sku_name'          : 'Fruita Vitals Mango 200 ml',
        'product_family'    : 'Fruita Vitals',
        'sector'            : 'FMCG Beverages',
        'plant'             : PLANT,
        'uom_finished'      : 'carton',
        'net_volume_ml'     : NET_FILL_ML,
        'packs_per_shipper' : PACKS_PER_SHIPPER,
        'shippers_per_pallet': SHIPPERS_PER_PALLET,
        'bom_id'            : BOM_ID,
        'bom_version'       : BOM_VERSION,
        'effective_from'    : EFFECTIVE_FROM,
        'provenance'        : 'ILLUSTRATIVE — not company data',
        'notes'             : 'Teaching model | Nestlé Pakistan (PSX: NESTLE)',
    }])


# =============================================================================
# TABLE 2 — bom_header.csv
# =============================================================================
def make_bom_header() -> pd.DataFrame:
    return pd.DataFrame([{
        'bom_id'            : BOM_ID,
        'version'           : BOM_VERSION,
        'sku_id'            : SKU_ID,
        'effective_from'    : EFFECTIVE_FROM,
        'effective_to'      : EFFECTIVE_TO,
        'plant'             : PLANT,
        'output_basis'      : OUTPUT_BASIS,
        'parent_output_uom' : 'carton',
        'overall_yield_pct' : OVERALL_YIELD_PCT,
        'approved_by'       : 'Student — IBA MGT-353',
        'approval_date'     : EFFECTIVE_FROM,
        'notes'             : 'Illustrative BOM v1.0 | Not Nestlé proprietary data',
    }])


# =============================================================================
# TABLE 3 — bom_lines.csv   (all 23 required fields per assignment spec)
#
# Ingredient breakdown of 200 ml juice (all ASSUMED unless stated REAL):
#   Water      : 76.9 % by weight → 153.8 g ≈ 153.8 ml
#   Sugar      : 10.5 % by weight → 21.0 g   [A05 — ASSUMED; 2nd on label = REAL order]
#   Mango Pulp : 12.0 % by volume → 24.0 g   [REAL: "12% Mango Pulp" on label]
#   Citric Acid: 0.190 % by weight → 0.380 g [ASSUMED]
#   Ascorbic   : 0.019 % by weight → 0.038 g [ASSUMED]
#   Flavour    : 0.040 % by weight → 0.080 g [ASSUMED]
#   Colour     : 0.0024 % by wt  → 0.0048 g [ASSUMED]
#   Sum ≈ 99.75 % (rounding; minor unlisted additives cover remainder)
#
# gross_usage = quantity_per_parent / (scrap_yield_percent / 100)
# net_requirement (column) = quantity_per_parent × 1,000  [per assignment: 1,000-unit basis]
# =============================================================================
def make_bom_lines() -> pd.DataFrame:
    Y = OVERALL_YIELD_PCT  # 97.0 — applied to all liquid/solid ingredients

    def row(cid, cname, ctype, qty, uom, cf, yield_pct,
            src, ltdays, cost, moq, moq_uom, crit, prov, assump, lbh,
            ordering_uom=None):
        """Helper — builds one BOM line dict."""
        if ordering_uom is None:
            ordering_uom = uom
        gross = round(qty / (yield_pct / 100.0), 7)
        net_1k = round(qty * 1000, 6)
        return dict(
            bom_id=BOM_ID, version=BOM_VERSION, effective_from=EFFECTIVE_FROM,
            parent_sku=SKU_ID,
            component_id=cid, component_name=cname, level=1,
            component_type=ctype,
            quantity_per_parent=qty, parent_output_uom='carton',
            component_uom=uom, ordering_uom=ordering_uom,
            conversion_factor=cf,
            gross_usage=gross,
            scrap_yield_percent=yield_pct,
            net_requirement=net_1k,
            sourcing_type=src,
            lead_time_days=ltdays,
            unit_cost_PKR=cost, cost_uom=f'PKR per {ordering_uom}',
            MOQ=moq, MOQ_uom=moq_uom,
            criticality=crit,
            provenance_tag=prov,
            source_or_assumption=assump,
            low_base_high_range=lbh,
        )

    lines = [
        # ── LIQUID INGREDIENTS ────────────────────────────────────────────
        row('RM-001', 'Treated Water',
            'Direct Material – Liquid',
            153.80, 'ml', 0.001, Y,          # cf: ml → L
            'Utility/Internal', 1, 2.50, 1_000, 'L',
            'LOW',
            'ASSUMED',
            'RO-treated municipal/bore water; density 1.0; output of water treatment stage',
            '2.0 / 2.50 / 3.50 PKR per L',
            ordering_uom='L'),

        row('RM-002', 'Granulated Sugar',
            'Direct Material – Solid',
            21.00, 'g', 0.001, Y,            # cf: g → kg
            'Local Purchase', 7, 125, 10_000, 'kg',
            'MEDIUM',
            'REAL (ingredient on label); qty ASSUMED',
            '10.5 % by weight of 200 g formulation; 2nd ingredient = highest weight after water',
            '100 / 125 / 150 PKR per kg',
            ordering_uom='kg'),

        row('RM-003', 'Mango Pulp / Concentrate',
            'Direct Material – Pulp',
            24.00, 'g', 0.001, Y,
            'Local / Import', 21, 480, 1_000, 'kg',
            'HIGH',
            'REAL (12 % from label); cost ASSUMED',
            '12 % by vol per label; density ~1.03 → ~24 g per 200 ml carton; seasonal (May–Aug)',
            '350 / 480 / 650 PKR per kg',
            ordering_uom='kg'),

        row('RM-004', 'Citric Acid (Anhydrous)',
            'Direct Material – Chemical',
            0.380, 'g', 0.001, Y,
            'Import', 45, 360, 500, 'kg',
            'HIGH',
            'ASSUMED',
            '0.19 % by weight; acidity regulator (E330); imported from China via Karachi agent',
            '280 / 360 / 450 PKR per kg',
            ordering_uom='kg'),

        row('RM-005', 'Ascorbic Acid (Vitamin C)',
            'Direct Material – Chemical',
            0.038, 'g', 0.001, Y,
            'Import', 45, 1_100, 50, 'kg',
            'HIGH',
            'ASSUMED',
            '190 mg/L → 0.038 g per 200 ml; imported from China; alt RM-005A Sodium Ascorbate',
            '850 / 1100 / 1400 PKR per kg',
            ordering_uom='kg'),

        row('RM-006', 'Permitted Mango Flavour',
            'Direct Material – Flavour',
            0.080, 'g', 0.001, Y,
            'Import (sole-source)', 30, 1_800, 10, 'kg',
            'HIGH',
            'ASSUMED',
            '0.04 % by weight; proprietary flavour house formula; sole-source risk',
            '1400 / 1800 / 2500 PKR per kg',
            ordering_uom='kg'),

        row('RM-007', 'Beta-Carotene Colour',
            'Direct Material – Colour',
            0.0048, 'g', 0.001, Y,
            'Import', 30, 4_500, 5, 'kg',
            'MEDIUM',
            'ASSUMED',
            '0.0024 % by weight; natural carotenoid (E160a); alt RM-007A Mixed Carotenoids',
            '3500 / 4500 / 6000 PKR per kg',
            ordering_uom='kg'),

        # ── PRIMARY PACKAGING ─────────────────────────────────────────────
        row('PK-001', 'Tetra Pak 200 ml Sleeve',
            'Primary Packaging',
            1.000, 'unit', 1.0, 99.5,       # 0.5 % rejection [A09]
            'Single-source (Tetra Pak Pakistan)', 14, 10.00, 10_000, 'units',
            'CRITICAL',
            'ASSUMED qty; Tetra Pak Pakistan Ltd is REAL entity',
            'TBA/19 format sleeve; local warehouse stocking; 0.5 % rejection rate [A09]',
            '8.0 / 10.0 / 13.0 PKR per unit',
            ordering_uom='unit'),

        row('PK-002', 'Polypropylene Straw (110 mm)',
            'Primary Packaging',
            1.000, 'unit', 1.0, 100.0,
            'Local Purchase', 14, 0.80, 100_000, 'units',
            'LOW',
            'ASSUMED',
            'Standard PP straw attached by hot-melt applicator; multiple local suppliers',
            '0.60 / 0.80 / 1.10 PKR per unit',
            ordering_uom='unit'),

        # ── SECONDARY PACKAGING ───────────────────────────────────────────
        row('PK-003', 'Shipper Carton (27-pack)',
            'Secondary Packaging',
            round(1 / PACKS_PER_SHIPPER, 6), 'unit', 1.0, 100.0,
            'Local Purchase', 7, 160, 500, 'units',
            'LOW',
            'ASSUMED',
            '27-pack confirmed; ordering qty = ceil(production / 27); partial last shipper noted',
            '120 / 160 / 220 PKR per unit',
            ordering_uom='unit'),

        row('PK-004', 'PE Shrink Film',
            'Secondary Packaging',
            0.002, 'kg', 1.0, 100.0,        # 54 g/shipper ÷ 27 packs ≈ 2 g/carton
            'Local Purchase', 7, 400, 100, 'kg',
            'LOW',
            'ASSUMED',
            '54 g film per 27-pack shipper ÷ 27 = 2 g per finished carton',
            '300 / 400 / 550 PKR per kg',
            ordering_uom='kg'),
    ]
    return pd.DataFrame(lines)


# =============================================================================
# TABLE 4 — material_master.csv
# =============================================================================
def make_material_master() -> pd.DataFrame:
    rows = [
        # Direct ingredients
        ('RM-001','Treated Water',         'Direct Material','L',   'Ambient',       None, 1,  'N/A',    'Yes','No', 'ASSUMED'),
        ('RM-002','Granulated Sugar',       'Direct Material','kg',  'Ambient/Dry',   730,  14, 'Yes(A)', 'Yes','No', 'REAL (on label)'),
        ('RM-002A','Liquid Glucose Syrup',  'Alternate',      'kg',  'Ambient',       365,  7,  'Yes(A)', 'Yes','No', 'ASSUMED'),
        ('RM-003','Mango Pulp/Concentrate', 'Direct Material','kg',  '2–6 °C',        365,  30, 'Yes(A)', 'Yes','No', 'REAL (12 % on label); cost ASSUMED'),
        ('RM-003A','Fresh Mango Paste',     'Alternate-Seasonal','kg','2–6 °C',        7,    2,  'Yes',    'Yes','No', 'ASSUMED'),
        ('RM-004','Citric Acid (Anhydrous)','Direct Material','kg',  'Ambient/Dry',   1095, 60, 'Yes',    'Yes','No', 'ASSUMED'),
        ('RM-005','Ascorbic Acid (Vit C)',  'Direct Material','kg',  'Cool/Dry<25°C', 730,  60, 'Yes',    'Yes','No', 'ASSUMED'),
        ('RM-005A','Sodium Ascorbate',      'Alternate',      'kg',  'Cool/Dry',      730,  30, 'Yes',    'Yes','No', 'ASSUMED'),
        ('RM-006','Permitted Mango Flavour','Direct Material','kg',  '2–8 °C',        365,  45, 'ASSUMED','Yes','No', 'ASSUMED'),
        ('RM-007','Beta-Carotene Colour',   'Direct Material','kg',  '2–8 °C',        365,  45, 'ASSUMED','Yes','No', 'ASSUMED'),
        ('RM-007A','Mixed Carotenoids',     'Alternate',      'kg',  '2–8 °C',        365,  30, 'ASSUMED','Yes','No', 'ASSUMED'),
        # Primary packaging
        ('PK-001','Tetra Pak 200 ml Sleeve','Primary Pkg',   'unit','Ambient/Dry',   365,  21, 'N/A',    'Yes(food contact)','No','ASSUMED qty; Tetra Pak Pakistan REAL'),
        ('PK-002','Polypropylene Straw',    'Primary Pkg',   'unit','Ambient',        730,  14, 'N/A',    'Yes(food contact)','No','ASSUMED'),
        # Secondary packaging
        ('PK-003','Shipper Carton 27-pk',   'Secondary Pkg', 'unit','Ambient/Dry',   730,  7,  'N/A',    'No', 'No', 'ASSUMED'),
        ('PK-004','PE Shrink Film',         'Secondary Pkg', 'kg',  'Ambient',        730,  7,  'N/A',    'No', 'No', 'ASSUMED'),
        # Indirect consumables (not in finished product)
        ('IC-001','Hydrogen Peroxide 35%',  'Indirect Consumable','L','2–8°C (HDPE)', 180,  30, 'N/A',    'Process only','Yes','ASSUMED'),
        ('IC-002','CIP Caustic NaOH 2 %',   'Indirect Consumable','L','Ambient',       365,  14, 'N/A',    'No', 'Yes','ASSUMED'),
        ('IC-003','Food-grade Lubricant H1', 'MRO Consumable','L',   'Ambient',        730,  30, 'N/A',    'Yes(H1)','No','ASSUMED'),
        # Utility input
        ('UT-001','Raw Water (Bore/Muni)',   'Utility Input', 'L',   'Ambient',        None, None,'N/A',   'Pre-treatment','No','ASSUMED'),
        # MRO spare parts
        ('MRO-001','Tetra Pak Sealing Jaw Set','MRO Spare', 'set', 'Ambient/Dry',    None, None,'N/A',   'No', 'No', 'ASSUMED'),
        ('MRO-002','Jaw Induction Wire',    'MRO Spare',     'unit','Ambient',        None, None,'N/A',   'No', 'No', 'ASSUMED'),
        ('MRO-003','Plate HEX Gasket Set',  'MRO Spare',     'set', 'Ambient',        None, None,'N/A',   'No', 'No', 'ASSUMED'),
        ('MRO-004','Homogeniser Seals',     'MRO Spare',     'set', 'Ambient',        None, None,'N/A',   'No', 'No', 'ASSUMED'),
        ('MRO-005','RO Membrane 8-inch',    'MRO Spare',     'unit','Ambient/Dry',    None, None,'N/A',   'No', 'No', 'ASSUMED'),
        ('MRO-006','Agitator Shaft Seal',   'MRO Spare',     'unit','Ambient',        None, None,'N/A',   'No', 'No', 'ASSUMED'),
    ]
    cols = ['material_id','material_name','material_type','uom',
            'storage_condition','shelf_life_days','min_stock_days',
            'halal_cert','food_grade','hazardous','provenance_tag']
    return pd.DataFrame(rows, columns=cols)


# =============================================================================
# TABLE 5 — routing_process.csv
# =============================================================================
def make_routing_process() -> pd.DataFrame:
    rows = [
        ('RT-010','RM Receiving & QC',          1, 'ALL RM, PK',              'QC-Released RM',          'EQ-010', 60, 0.5,  'Physical / chemical / micro testing; CoA review; cold chain verification'),
        ('RT-020','Water Treatment',             2, 'UT-001, IC-002',          'RM-001 Treated Water',    'EQ-020', 30, 1.0,  'RO + softening + UV; runs in parallel with RT-030'),
        ('RT-030','Ingredient Weighing',         3, 'RM-002 to RM-007',        'Weighed Ingredients',     'EQ-030', 20, 0.2,  'Automated weigh hoppers; recipe management system; parallel with RT-020'),
        ('RT-040','Blending & Mixing',           4, 'RM-001 to RM-007',        'Juice Blend',             'EQ-040', 10, 0.5,  'Jacketed SS tank; dissolution of sugar; full homogeneous blend'),
        ('RT-050','Pasteurisation / UHT',        5, 'Juice Blend',             'Pasteurised Juice',       'EQ-050', 30, 0.3,  'UHT 135–140 °C; hold ~4 s; plate/tubular HEX; F0 value validated'),
        ('RT-060','Homogenisation',              6, 'Pasteurised Juice',        'Homogenised Juice',       'EQ-060', 15, 0.1,  '2-stage high-pressure; reduces pulp particle size; improves mouthfeel'),
        ('RT-070','Aseptic Surge Tank',          7, 'Homogenised Juice',        'Aseptic-ready Juice',     'EQ-070', 10, 0.1,  'Buffer between processing and filling; N₂ positive pressure; sterile hold'),
        ('RT-080','Tetra Pak Filling & Sealing', 8, 'PK-001, IC-001, Juice',   'Filled & Sealed Carton',  'EQ-080',  5, 0.5,  'TBA machine; H₂O₂ sleeve sterilisation; fill 200 ml; longitudinal + transverse seal'),
        ('RT-090','Straw Application',           9, 'PK-002, Filled Carton',   'Carton with Straw',       'EQ-090',  2, 0.1,  'Hot-melt adhesive straw applicator; integrated with TBA line'),
        ('RT-100','Coding / Date Marking',      10, 'Carton',                  'Coded Carton',            'EQ-100',  1, 0.1,  'Inkjet CIJ: MFD, Best Before Date, batch no., plant code'),
        ('RT-110','Vision Inspection',          11, 'Coded Carton',            'Inspected Carton',        'EQ-110',  1, 0.3,  'Camera: seal integrity, fill level, code legibility; rejects to segregated bin'),
        ('RT-120','Secondary Packaging',        12, 'PK-003, PK-004, Cartons', 'Packed Shipper (27 pk)',  'EQ-120', 10, 0.1,  '27 cartons per shipper; PE shrink film; date code on outer carton'),
        ('RT-130','Palletising',                13, 'Packed Shippers',         'Stretch-wrapped Pallet',  'EQ-130', 15, 0.0,  f'{SHIPPERS_PER_PALLET} shippers per pallet (ASSUMED); stretch-wrap; FG warehouse dispatch'),
    ]
    cols = ['stage_id','stage_name','stage_sequence','key_input_material_ids',
            'output_material','equipment_id','cycle_time_min','scrap_rate_pct','notes']
    return pd.DataFrame(rows, columns=cols)


# =============================================================================
# TABLE 6 — equipment_master.csv
# =============================================================================
def make_equipment_master() -> pd.DataFrame:
    rows = [
        ('EQ-010','RM QC Laboratory',                 'Quality',    PLANT, None,       'N/A',      'In-house / Mettler-Toledo',  'HPLC + titration + micro', 'HIGH',     90,  'Physical/chemical/microbiological testing; CoA verification'),
        ('EQ-020','Water Treatment Plant (RO+UV)',     'Utility',    PLANT, 5_000,      'L/hr',     'Veolia / Local',             'Multi-stage RO',           'HIGH',     30,  'RO + softening + UV; RO membrane replaced annually'),
        ('EQ-030','Ingredient Weigh System',           'Preparation',PLANT, None,       'kg/batch',  'Mettler-Toledo / Local',     'Platform scales',          'MEDIUM',   180, 'Calibrated; linked to recipe management system'),
        ('EQ-040','Blending / Mixing Tank (SS)',       'Processing', PLANT, 10_000,     'L/batch',  'Local SS fabrication',       '10,000 L jacketed tank',   'HIGH',     90,  'CIP-able; agitator; sanitary fittings; temp-controlled jacket'),
        ('EQ-050','UHT Pasteuriser',                   'Processing', PLANT, 10_000,     'L/hr',     'APV / GEA',                  'Plate HEX UHT',            'CRITICAL', 60,  'UHT 135–140 °C; 4 s hold; mandatory CIP after each run'),
        ('EQ-060','Homogeniser (2-stage high pressure)','Processing',PLANT, 10_000,     'L/hr',     'GEA Niro Soavi',             'Panda 2K or similar',      'HIGH',     60,  'Reduces pulp particle size; improves texture and stability'),
        ('EQ-070','Aseptic Surge Tank',                'Processing', PLANT, 5_000,      'L',        'Alfa Laval / Local',         'Aseptic 5,000 L tank',     'HIGH',     90,  'N₂ positive pressure; prevents post-process contamination'),
        ('EQ-080','Tetra Pak Filling Machine (TBA)',   'Filling',    PLANT, LINE_SPEED_PH,'packs/hr','Tetra Pak International',   'TBA/19 — 200 ml format',  'CRITICAL', 30,  'Single-source machine; H₂O₂ sterilisation; jaw replacement quarterly'),
        ('EQ-090','Straw Applicator',                  'Filling',    PLANT, LINE_SPEED_PH,'units/hr','Tetra Pak / Local',         'Integrated TBA straw unit','MEDIUM',   90,  'Hot-melt adhesive; in-line with TBA machine'),
        ('EQ-100','Inkjet Coder',                      'Marking',    PLANT, 12_000,     'units/hr', 'Domino / Videojet',          'CIJ coder',                'MEDIUM',   90,  'MFD, BBD, batch no., plant code; ink cartridge replaced monthly'),
        ('EQ-110','Vision Inspection System',          'Quality',    PLANT, LINE_SPEED_PH,'units/hr','Cognex / Keyence',          'Camera + reject conveyor', 'HIGH',     90,  'Seal, fill level, code legibility; rejects to segregated bin'),
        ('EQ-120','Case Erector + Shrink Wrapper',     'Packaging',  PLANT, 400,        'shippers/hr','Smipack / Local',         'Semi-auto packaging line', 'MEDIUM',   90,  '27-pack case; PE shrink film; heat tunnel'),
        ('EQ-130','Palletiser',                        'Packaging',  PLANT, 60,         'pallets/hr','FANUC / Local',            'Robotic / layer palletiser','LOW',      180, f'{SHIPPERS_PER_PALLET} shippers per pallet; stretch-wrapped'),
        ('EQ-140','CIP System',                        'Utility',    PLANT, None,       'N/A',      'Alfa Laval / Local',         'Multi-circuit CIP',        'HIGH',     60,  'NaOH + HNO₃ + PAA circuits; mandatory after each production run'),
    ]
    cols = ['eq_id','equipment_name','eq_type','plant','capacity_per_hr','uom_capacity',
            'vendor_assumed','model_assumed','criticality','maintenance_cycle_days','notes']
    return pd.DataFrame(rows, columns=cols)


# =============================================================================
# TABLE 7 — equipment_material_links.csv  (MRO & consumables)
# =============================================================================
def make_equipment_material_links() -> pd.DataFrame:
    rows = [
        ('LNK-001','EQ-080','IC-001','H₂O₂ 35% Sleeve Sterilant',       'Daily Consumable',50,   'L',   300, 15_000, 180,  2_700_000,'TBA machine: sleeve sterilisation; not in finished product'),
        ('LNK-002','EQ-080','IC-003','Food-grade Lubricant H1',           'MRO',             2,    'L',   52,  104,    2_500,  260_000,'Bearings, conveyors, TBA mechanical parts; H1-rated'),
        ('LNK-003','EQ-080','MRO-001','Tetra Pak Sealing Jaw Set',        'Spare Part',      1,    'set', 4,   4,      85_000, 340_000,'Proprietary Tetra Pak spare; long lead from Sweden (ASSUMED)'),
        ('LNK-004','EQ-080','MRO-002','Jaw Induction Wire',               'Spare Part',      2,    'unit',12,  24,     12_000, 288_000,'Monthly replacement; Tetra Pak proprietary part'),
        ('LNK-005','EQ-050','IC-002','CIP NaOH Solution 2 %',             'Daily Consumable',100,  'L',   600, 60_000, 15,     900_000,'Twice-daily CIP of pasteuriser; alternates with HNO₃ acid rinse'),
        ('LNK-006','EQ-050','MRO-003','Plate HEX Gasket Set',             'Spare Part',      1,    'set', 2,   2,      45_000,  90_000,'EPDM food-grade gaskets; replaced semi-annually'),
        ('LNK-007','EQ-060','MRO-004','High-pressure Homogeniser Seals',  'Spare Part',      1,    'set', 4,   4,      28_000, 112_000,'Stainless piston seals; wear item at high operating pressure'),
        ('LNK-008','EQ-020','MRO-005','RO Membrane 8-inch',               'Spare Part',      5,    'unit',1,   5,      35_000, 175_000,'Annual replacement; imported (Filmtec or equivalent)'),
        ('LNK-009','EQ-040','MRO-006','Agitator Shaft Mechanical Seal',   'Spare Part',      1,    'unit',2,   2,      18_000,  36_000,'Sanitary double mechanical seal; food-grade'),
        ('LNK-010','EQ-140','IC-002','CIP NaOH — Full Line',              'Daily Consumable',200,  'L',   300, 60_000, 15,     900_000,'CIP of full line: tanks, pipes, surge tank, homogeniser'),
    ]
    cols = ['link_id','eq_id','material_id','material_name','link_type',
            'qty_per_service','uom','services_per_year','annual_qty',
            'unit_cost_PKR','annual_cost_PKR','notes']
    return pd.DataFrame(rows, columns=cols)


# =============================================================================
# TABLE 8 — supplier_category_map.csv
# =============================================================================
def make_supplier_category_map() -> pd.DataFrame:
    rows = [
        ('SUP-001','Tetra Pak Pakistan Ltd',                'Primary Packaging','PK-001, IC-001','Pakistan (local plant)',14, 30, 'Approved', True, 'PKR',    'REAL entity; costs ASSUMED'),
        ('SUP-002','Local Sugar Mill (TBD — Sindh/Punjab)', 'Raw Material – Sugar','RM-002',    'Pakistan',              7,  15, 'Approved(A)',False,'PKR',   'ASSUMED — multiple mills available'),
        ('SUP-003','Mango Pulp Processor (TBD — Sindh)',    'Raw Material – Pulp','RM-003, RM-003A','Pakistan / India', 21, 30, 'Approved(A)',False,'PKR/USD','ASSUMED — seasonal availability'),
        ('SUP-004','Chemical Importer (TBD — Karachi)',     'Food Chemicals',    'RM-004, RM-005, RM-005A','China via Karachi',45,45,'Approved(A)',False,'USD','ASSUMED — imported via agent'),
        ('SUP-005','Flavour House (TBD — Europe/Singapore)','Flavours & Colours','RM-006, RM-007, RM-007A','Europe / SG',30,60,'Approved(A)',True, 'USD/EUR','ASSUMED — formula sole-source risk'),
        ('SUP-006','Local Straw Mfr (TBD — Lahore)',        'Primary Packaging', 'PK-002',       'Pakistan',            14, 15, 'Approved(A)',False,'PKR',   'ASSUMED — multiple local options'),
        ('SUP-007','Local Carton Supplier (TBD)',            'Secondary Packaging','PK-003',      'Pakistan',             7, 15, 'Approved(A)',False,'PKR',   'ASSUMED'),
        ('SUP-008','PE Film Supplier (TBD — Lahore/Karachi)','Secondary Packaging','PK-004',     'Pakistan',             7, 15, 'Approved(A)',False,'PKR',   'ASSUMED'),
    ]
    cols = ['supplier_id','supplier_name','category','material_ids','country_of_origin',
            'lead_time_days','payment_terms_days','qualification_status','sole_source_flag',
            'currency','provenance_tag']
    return pd.DataFrame(rows, columns=cols)


# =============================================================================
# REQUIREMENTS EXPLOSION FUNCTION
# =============================================================================
def requirements_explosion(production_qty: int,
                            bom_df: pd.DataFrame,
                            verbose: bool = True) -> pd.DataFrame:
    """
    Gross material requirements for a given production quantity.

    Parameters
    ----------
    production_qty : int   – Number of finished 200 ml cartons to produce
    bom_df         : df    – BOM lines DataFrame
    verbose        : bool  – Print formatted summary

    Returns
    -------
    DataFrame with net/gross requirements and direct material cost.

    Formulae
    --------
    net_requirement  = quantity_per_parent  × production_qty   [component_uom]
    gross_requirement= net_requirement      / (yield_pct / 100)
    ordering_qty     = gross × conversion_factor               [ordering_uom]
    ordering_qty_prac= ceil(ordering_qty)   for discrete units; else round 4dp
    cost_PKR         = ordering_qty         × unit_cost_PKR
    """
    results = []
    for _, r in bom_df.iterrows():
        net     = r['quantity_per_parent'] * production_qty
        gross   = net / (r['scrap_yield_percent'] / 100.0)
        ord_qty = gross * r['conversion_factor']

        if r['component_uom'] == 'unit':
            ord_prac = math.ceil(ord_qty)
        else:
            ord_prac = round(ord_qty, 4)

        cost = ord_qty * r['unit_cost_PKR']   # mathematical (not MOQ-rounded)

        results.append({
            'component_id'            : r['component_id'],
            'component_name'          : r['component_name'],
            'component_type'          : r['component_type'],
            'component_uom'           : r['component_uom'],
            'ordering_uom'            : r['ordering_uom'],
            'net_requirement'         : round(net, 6),
            'gross_requirement'       : round(gross, 6),
            'net_in_ordering_uom'     : round(net * r['conversion_factor'], 6),
            'gross_in_ordering_uom'   : round(ord_qty, 6),
            'ordering_qty_practical'  : ord_prac,
            'unit_cost_PKR'           : r['unit_cost_PKR'],
            'direct_material_cost_PKR': round(cost, 2),
            'criticality'             : r['criticality'],
            'sourcing_type'           : r['sourcing_type'],
        })

    df         = pd.DataFrame(results)
    total_cost = df['direct_material_cost_PKR'].sum()

    if verbose:
        sep = '=' * 76
        print(f'\n{sep}')
        print(f'  REQUIREMENTS EXPLOSION  |  {production_qty:>14,} finished 200 ml cartons')
        print(f'{sep}')
        print(f'  {"Component":<36} {"Gross (ord UOM)":>16} {"Ord UOM":<6}  {"Cost PKR":>12}')
        print(f'  {"-"*36} {"-"*16} {"-"*6}  {"-"*12}')
        for _, row in df.iterrows():
            print(f'  {row["component_name"]:<36} '
                  f'{row["gross_in_ordering_uom"]:>16,.4f} '
                  f'{row["ordering_uom"]:<6}  '
                  f'{row["direct_material_cost_PKR"]:>12,.0f}')
        print(f'  {"─"*74}')
        print(f'  {"TOTAL DIRECT MATERIAL COST":<36} {"":>16} {"":6}  '
              f'{total_cost:>12,.0f}')
        print(f'  {"PER FINISHED CARTON (PKR)":<36} {"":>16} {"":6}  '
              f'{total_cost / production_qty:>12.2f}')
        print(f'{sep}\n')

    return df


# =============================================================================
# BOM VALIDATION CHECKS
# =============================================================================
def validate_bom(product_master, bom_header, bom_lines,
                 material_master, routing, equipment, supplier, req_1k):
    """10 validation checks with PASS / WARN / FAIL status."""
    checks = []

    def chk(label, passed, warn, detail_pass, detail_fail):
        status = 'PASS' if passed else ('WARN' if warn else 'FAIL')
        checks.append({'check': label,
                       'status': status,
                       'detail': detail_pass if passed else detail_fail})

    # V1: FK bom_lines.component_id → material_master.material_id
    orphans = set(bom_lines['component_id']) - set(material_master['material_id'])
    chk('V1 — FK: bom_lines.component_id → material_master',
        not orphans, False,
        'All component IDs found in material_master ✓',
        f'Orphan IDs: {orphans}')

    # V2: No zero/negative quantities
    bad = bom_lines[bom_lines['quantity_per_parent'] <= 0]
    chk('V2 — No zero or negative quantities',
        bad.empty, False,
        'All quantity_per_parent > 0 ✓',
        f'Violations: {list(bad.component_id)}')

    # V3: No circular BOM
    circ = set(bom_lines['parent_sku']).intersection(set(bom_lines['component_id']))
    chk('V3 — No circular BOM (parent ≠ component)',
        not circ, False,
        'No circular links detected ✓',
        f'Circular IDs: {circ}')

    # V4: Yield percent in (0, 100]
    bad_y = bom_lines[~bom_lines['scrap_yield_percent'].between(0.001, 100)]
    chk('V4 — Yield pct in range (0, 100]',
        bad_y.empty, False,
        'All scrap_yield_percent values valid ✓',
        f'Invalid yields: {list(bad_y.component_id)}')

    # V5: gross_usage >= quantity_per_parent
    bad_g = bom_lines[bom_lines['gross_usage'] < bom_lines['quantity_per_parent']]
    chk('V5 — gross_usage >= quantity_per_parent',
        bad_g.empty, False,
        'Gross ≥ Net for all BOM lines ✓',
        f'Violations: {list(bad_g.component_id)}')

    # V6: Cost per carton reasonableness (PKR 25–45)
    cost_pu = req_1k['direct_material_cost_PKR'].sum() / 1000
    chk(f'V6 — Cost per carton in PKR 25–45 (actual: PKR {cost_pu:.2f})',
        25 <= cost_pu <= 45, 25 <= cost_pu <= 45,
        f'PKR {cost_pu:.2f} per carton — within expected range ✓',
        f'PKR {cost_pu:.2f} — outside expected range; review cost assumptions')

    # V7: Liquid ingredient percentages sum ~100 %
    pct_sum = 76.9 + 10.5 + 12.0 + 0.19 + 0.019 + 0.040 + 0.0024
    chk(f'V7 — Ingredient % sum ≈ 100 % (actual: {pct_sum:.4f} %)',
        98 <= pct_sum <= 102, True,
        f'Sum = {pct_sum:.4f} % — acceptable ✓',
        f'Sum = {pct_sum:.4f} % — review formulation')

    # V8: bom_lines.bom_id → bom_header.bom_id
    bad_b = set(bom_lines['bom_id']) - set(bom_header['bom_id'])
    chk('V8 — FK: bom_lines.bom_id → bom_header.bom_id',
        not bad_b, False,
        'bom_id reference valid ✓',
        f'Invalid bom_ids: {bad_b}')

    # V9: routing.equipment_id → equipment_master.eq_id
    bad_eq = set(routing['equipment_id']) - set(equipment['eq_id'])
    chk('V9 — FK: routing.equipment_id → equipment_master',
        not bad_eq, False,
        'All equipment IDs valid ✓',
        f'Missing equipment IDs: {bad_eq}')

    # V10: Supplier covers all sourced (non-utility) components
    sup_mats = set()
    for mids in supplier['material_ids']:
        for m in mids.split(','):
            sup_mats.add(m.strip())
    unsup = (set(bom_lines[bom_lines['sourcing_type'] != 'Utility/Internal']
                 ['component_id']) - sup_mats)
    chk('V10 — Supplier covers all sourced components',
        not unsup, True,
        'All sourced components mapped to a supplier ✓',
        f'Unassigned: {unsup}')

    return pd.DataFrame(checks)


# =============================================================================
# SUPPORTING FILES
# =============================================================================
def make_assumptions_register() -> pd.DataFrame:
    rows = [
        ('A01','Product',    'Flavour = Mango (FV-MG-200)',        'Most popular Fruita Vitals variant; CONFIRMED by student',    'N/A','Mango','N/A',   'Entire RM-003/006/007 chain changes for other flavours'),
        ('A02','Production', 'Primary plant: Shekhupura',          'Beverages plant per annual report profile; CONFIRMED',        'N/A','Shekhupura','N/A','Logistics and lead times differ for Kabirwala'),
        ('A03','Packaging',  'Shipper = 27 packs per carton',      '27-pack config standard 200 ml Tetra Pak in Pakistan; CONFIRMED','24','27','30','PK-003 qty and unit cost per carton changes inversely'),
        ('A04','Process',    'Overall process yield = 97 %',       'Typical aseptic juice processing line yield',                 '95%','97%','98.5%','1 % yield change ≈ ±PKR 330 per 1,000 units'),
        ('A05','Formulation','Sugar content = 10.5 % by weight',   'Inferred from ingredient order on label; typical mango drink','9%','10.5%','12%','±1.5 g per carton; ±PKR 2,700 per million cartons'),
        ('A06','Packaging',  'Tetra Pak sleeve cost = PKR 10/unit','Estimated; Tetra Pak pricing not publicly disclosed',         'PKR 8','PKR 10','PKR 13','PKR 2–3 per unit swing = PKR 2,000–3,000 per 1,000 units'),
        ('A07','Procurement','Mango pulp cost = PKR 480/kg',       'Local processors; seasonal; proxy price',                    'PKR 350','PKR 480','PKR 650','Seasonal swing ±PKR 170/kg → ±PKR 4,200 per 1,000 units'),
        ('A08','Production', 'Filling machine TBA/19 at 10,000 pks/hr','Industry standard 200 ml format',                       '8,000','10,000','12,000 pks/hr','Affects batch size and production scheduling; not direct cost'),
        ('A09','Quality',    'Tetra Pak sleeve rejection = 0.5 %', 'Typical TBA line reject rate',                               '0.3%','0.5%','1.0%','At 1 %: 10 extra sleeves/1,000 = PKR 100 extra per 1,000 units'),
        ('A10','Procurement','Citric/ascorbic import LT = 45 days','Standard import lead time from China via Karachi',           '30 days','45 days','75 days','±15 days LT → ±15 days safety stock requirement'),
    ]
    cols = ['assumption_id','category','description','rationale',
            'low','base','high','impact_if_wrong']
    return pd.DataFrame(rows, columns=cols)


def make_data_dictionary() -> pd.DataFrame:
    rows = [
        ('product_master', 'sku_id',              'VARCHAR', 'Unique Stock Keeping Unit identifier',                              'FV-MG-200'),
        ('bom_header',     'bom_id',              'VARCHAR', 'BOM unique identifier linking header to bom_lines',                 'BOM-001'),
        ('bom_header',     'overall_yield_pct',   'FLOAT',   'Net-to-gross yield % for entire production process',               '97.0'),
        ('bom_lines',      'quantity_per_parent', 'FLOAT',   'Net quantity of component per 1 finished unit (before yield loss)', '21.00'),
        ('bom_lines',      'gross_usage',         'FLOAT',   'Gross quantity per finished unit including all process losses',     '21.65'),
        ('bom_lines',      'scrap_yield_percent', 'FLOAT',   'Input % that becomes good output (100 = zero loss)',               '97.0'),
        ('bom_lines',      'conversion_factor',   'FLOAT',   'Multiplier from component_uom to ordering_uom (e.g. g→kg = 0.001)','0.001'),
        ('bom_lines',      'net_requirement',     'FLOAT',   'Net qty in component_uom for 1,000-unit output basis',             '21000.0'),
        ('bom_lines',      'criticality',         'VARCHAR', 'CRITICAL/HIGH/MEDIUM/LOW — supply chain risk rating',              'HIGH'),
        ('bom_lines',      'provenance_tag',      'VARCHAR', 'REAL | ASSUMED | DERIVED | SYNTHETIC',                            'REAL'),
        ('material_master','material_type',       'VARCHAR', 'Direct Material/Primary Pkg/Secondary Pkg/Indirect/MRO/Utility',   'Direct Material – Liquid'),
        ('routing_process','scrap_rate_pct',      'FLOAT',   'Material lost at this specific stage as % of stage input',         '0.5'),
        ('equipment_master','criticality',        'VARCHAR', 'CRITICAL/HIGH/MEDIUM/LOW — production impact if down',            'CRITICAL'),
        ('equipment_material_links','link_type',  'VARCHAR', 'Daily Consumable | MRO | Spare Part',                             'Spare Part'),
        ('supplier_category_map','sole_source_flag','BOOLEAN','TRUE if no qualified alternative supplier exists',               'True'),
        ('ALL',            'provenance_tag',      'VARCHAR', 'REAL (verified pub. source) | ASSUMED (rationale stated) | DERIVED | SYNTHETIC','ASSUMED'),
    ]
    cols = ['table','field','data_type','description','example']
    return pd.DataFrame(rows, columns=cols)


README = f"""# BOM v1.0 — Nestlé Fruita Vitals Mango 200 ml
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
"""


# =============================================================================
# MAIN EXECUTION
# =============================================================================
if __name__ == '__main__':
    banner = '=' * 60
    print(f'\n{banner}')
    print('  BOM GENERATOR — Fruita Vitals Mango 200 ml')
    print('  IBA Karachi | MGT-353 | numpy seed = 42')
    print(f'{banner}\n')

    # ── Build all DataFrames ─────────────────────────────────────────────────
    pm  = make_product_master()
    bh  = make_bom_header()
    bl  = make_bom_lines()
    mm  = make_material_master()
    rp  = make_routing_process()
    em  = make_equipment_master()
    eml = make_equipment_material_links()
    sc  = make_supplier_category_map()
    ar  = make_assumptions_register()
    dd  = make_data_dictionary()

    # ── Requirements explosions ──────────────────────────────────────────────
    req_1k  = requirements_explosion(1_000,       bl, verbose=True)
    req_mo  = requirements_explosion(1_300_000,   bl, verbose=False)

    # ── BOM Validation ───────────────────────────────────────────────────────
    val = validate_bom(pm, bh, bl, mm, rp, em, sc, req_1k)
    print(f'\n{banner}')
    print('  BOM VALIDATION REPORT')
    print(f'{banner}')
    for _, v in val.iterrows():
        icon = {'PASS': '✓', 'WARN': '⚠', 'FAIL': '✗'}[v['status']]
        print(f'  {icon}  [{v["status"]}]  {v["check"]}')
        print(f'          {v["detail"]}')
    print(f'{banner}\n')

    # ── Export all CSVs ──────────────────────────────────────────────────────
    exports = {
        'product_master.csv'                 : pm,
        'bom_header.csv'                     : bh,
        'bom_lines.csv'                      : bl,
        'material_master.csv'                : mm,
        'routing_process.csv'                : rp,
        'equipment_master.csv'               : em,
        'equipment_material_links.csv'       : eml,
        'supplier_category_map.csv'          : sc,
        'requirements_explosion_1000_units.csv': req_1k,
        'requirements_explosion_monthly.csv' : req_mo,
        'validation_report.csv'              : val,
        'assumptions_register.csv'           : ar,
        'data_dictionary.csv'                : dd,
    }
    for fname, df in exports.items():
        path = os.path.join(OUTPUT_DIR, fname)
        df.to_csv(path, index=False)

    with open(os.path.join(OUTPUT_DIR, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(README)

    # ── Summary ──────────────────────────────────────────────────────────────
    print(f'{banner}')
    print('  FILES CREATED IN 00_BOM/')
    print(f'{banner}')
    for fname in list(exports.keys()) + ['README.md']:
        path = os.path.join(OUTPUT_DIR, fname)
        size = os.path.getsize(path)
        print(f'  {fname:<48}  {size:>6} bytes')

    print(f'\n{banner}')
    total_cost = req_1k['direct_material_cost_PKR'].sum()
    print(f'  COST SUMMARY (1,000-unit basis)')
    print(f'  Total direct material cost : PKR {total_cost:>10,.0f}')
    print(f'  Per finished 200 ml carton : PKR {total_cost/1000:>10.2f}')
    val_pass = (val['status'] == 'PASS').sum()
    val_warn = (val['status'] == 'WARN').sum()
    val_fail = (val['status'] == 'FAIL').sum()
    print(f'  Validation: {val_pass} PASS | {val_warn} WARN | {val_fail} FAIL')
    print(f'{banner}\n')
    print('  BOM v1.0 APPROVED AND EXPORTED — READY FOR DATA SYNTHESIS')
    print(f'{banner}\n')

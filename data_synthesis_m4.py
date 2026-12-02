"""
data_synthesis_m4.py -- Milestone 4: synthetic source-to-pay dataset for Nestle Pakistan (PSX: NESTLE), Fruita Vitals Mango 200 ml (FV-MG-200).
Illustrative model built from public information and synthetic data. NOT company internal data.
Reproducible: numpy default_rng(42). Inputs: ../00_BOM (approved BOM v1.1 tables) and the Milestone 3 demand table.
Usage: python data_synthesis_m4.py <bom_dir> <m3_data_dir> <out_dir>
Grain notes are in README.md / data_dictionary.csv. As-of date: 2026-11-30 (everything dated later is deliberately OPEN / not yet happened).
"""
import sys, os, math, zlib
import numpy as np, pandas as pd
from datetime import date, timedelta

BOM_DIR, M3_DIR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(42)
START, AS_OF = date(2024, 1, 1), date(2026, 11, 30)
N_LINES = 25000
SYN = "SYNTHETIC (seed 42)"
D = lambda x: x.isoformat() if x is not None else None


def snap(d):                                   # no Sunday transactions
    return d + timedelta(days=1) if d.weekday() == 6 else d


def mi(d):                                     # month index, 2024-01 = 0
    return (d.year - 2024) * 12 + d.month - 1


def mstart(i):
    y, m = divmod(i + 2024 * 12, 12)
    return date(y, m + 1, 1)


# ============================================================================ inputs
mm = pd.read_csv(f"{BOM_DIR}/material_master.csv").set_index("material_id")
bom = pd.read_csv(f"{BOM_DIR}/bom_lines.csv").set_index("component_id")
scm = pd.read_csv(f"{BOM_DIR}/supplier_category_map.csv")
sref = pd.read_csv(f"{BOM_DIR}/supplier_reference.csv").set_index("supplier_id")
eqm = pd.read_csv(f"{BOM_DIR}/equipment_master.csv")
eml = pd.read_csv(f"{BOM_DIR}/equipment_material_links.csv")
dem = pd.read_csv(f"{M3_DIR}/demand_monthly.csv")
prod_packs = (dem.groupby("month").fulfilled_demand_shippers.sum() * 27).to_dict()      # packs produced = packs fulfilled (finished stock steady)
MONTHS = [f"{2024 + i // 12}-{i % 12 + 1:02d}" for i in range(36)]
packs = np.array([prod_packs[m] for m in MONTHS], float)

# ============================================================================ macro paths (ASSUMED, low/base/high in assumptions_register)
FX0 = 281.0
anch = {-3: 282.0, 0: FX0, 11: 279.8, 22: 280.6, 34: 276.6, 35: 276.6}   # idx22 = Nov-2025 and idx34 = Nov-2026 are REAL anchors (SBP/ARY, E-items); other anchors ASSUMED
xs = sorted(anch)
fx = np.interp(np.arange(-3, 36), xs, [anch[k] for k in xs]) + rng.normal(0, 0.25, 39)
FX = {i: float(fx[i + 3]) for i in range(-3, 36)}
infl = {2023: 0.09, 2024: 0.09, 2025: 0.06, 2026: 0.07}                      # annual local price escalation
IDX_L, IDX_U = {0: 1.0}, {0: 1.0}
for i in range(1, 36):
    y = 2024 + i // 12
    IDX_L[i] = IDX_L[i - 1] * (1 + infl[y]) ** (1 / 12)
    IDX_U[i] = IDX_U[i - 1] * 1.02 ** (1 / 12)
for i in (-1, -2, -3):
    IDX_L[i] = IDX_L[i + 1] / (1 + infl[2023]) ** (1 / 12); IDX_U[i] = IDX_U[i + 1] / 1.02 ** (1 / 12)
PULP_SEAS = [1.10, 1.10, 1.06, 1.00, .93, .90, .90, .93, 1.00, 1.05, 1.10, 1.12]
NOISE = {}
for m in mm.index:
    a = np.zeros(39); e = rng.normal(0, 0.012, 39)
    for t in range(1, 39): a[t] = 0.7 * a[t - 1] + e[t]
    NOISE[m] = 1 + a
SUP_PARAM = sref.to_dict("index")


def market_ccy(m, ccy, i):
    """market list price of material m per ordering UOM in supplier currency ccy, month index i"""
    base = float(mm.loc[m, "base_price_PKR"]); s = PULP_SEAS[mstart(max(i, 0) if i >= 0 else 0).month - 1] if m in ("RM-003", "RM-003A") else 1.0
    if i < 0: s = 1.0
    nz = NOISE[m][i + 3]
    return base / FX0 * IDX_U[i] * nz * s if ccy == "USD" else base * IDX_L[i] * nz * s


def std_price(m, year):                        # budget/standard price in PKR (primary supplier currency)
    pool = scm[scm.material_id == m].sort_values("volume_share", ascending=False)
    ccy = pool.iloc[0].currency; i = mi(date(year, 1, 1))
    base = float(mm.loc[m, "base_price_PKR"])
    return round(base / FX0 * IDX_U[i] * round(FX[i]) if ccy == "USD" else base * IDX_L[i], 4)


# ============================================================================ organisation
SITES = [("P01", "Sheikhupura Beverages Plant (assumed site)", "Plant", "Sheikhupura, Punjab", 1), ("P02", "Kabirwala Backup Plant (speculative)", "Backup plant", "Kabirwala, Punjab", 0)]
DEPTS = [("DEP-PRC", "Procurement"), ("DEP-PRD", "Production"), ("DEP-QA", "Quality Assurance"), ("DEP-MNT", "Maintenance & Engineering"), ("DEP-SCM", "Supply Chain & Warehouse"), ("DEP-FIN", "Finance")]
sites_dept = []
for s in SITES:
    for d in DEPTS:
        sites_dept.append(dict(site_dept_id=f"{s[0]}-{d[0]}", site_id=s[0], site_name=s[1], site_type=s[2], location=s[3], department_id=d[0], department_name=d[1],
                               cost_center=f"CC-{s[0]}-{d[0][4:]}", is_producing_site=s[4], provenance_tag="ASSUMED (site names/structure illustrative); Sheikhupura plant is REAL per annual report profile (see evidence pack E1)"))
ROLES = ["Buyer", "Procurement Manager", "Head of Supply Chain", "Plant Manager", "Maintenance Manager", "QA Manager", "Finance Controller", "Planner", "Section Head", "Warehouse Supervisor"]
USERS = [dict(user_id=f"USR-{i:03d}", role=ROLES[i % len(ROLES)], department_id=DEPTS[i % len(DEPTS)][0], site_id="P01") for i in range(1, 41)]
user_by_role = {}
for u in USERS: user_by_role.setdefault(u["role"], []).append(u["user_id"])
pick_user = lambda role: user_by_role[role][int(rng.integers(len(user_by_role[role])))]
DEPT_BY_TYPE = {"Direct Material": "DEP-SCM", "Alternate": "DEP-SCM", "Primary Pkg": "DEP-SCM", "Secondary Pkg": "DEP-SCM", "Indirect Consumable": "DEP-PRD", "MRO Consumable": "DEP-MNT",
                "MRO Spare": "DEP-MNT", "Outsourced Service": "DEP-MNT", "Logistics Consumable": "DEP-SCM"}

# ============================================================================ consumption and BOM link (material_consumption_monthly)
cons_rows, CONS = [], {}
for m in bom.index:
    if mm.loc[m, "purchasable"] != 1: continue
    b = bom.loc[m]; unit_per_pack = float(b.gross_usage) * float(b.conversion_factor)
    if m == "PK-001": unit_per_pack = float(b.gross_usage)
    CONS[m] = packs * unit_per_pack
for i, mth in enumerate(MONTHS):
    for m, arr in CONS.items():
        cons_rows.append(dict(month=mth, material_id=m, bom_version="1.1", finished_packs_produced=int(packs[i]), net_requirement_ordering_uom=round(arr[i] * float(bom.loc[m, "scrap_yield_percent"]) / 100, 3),
                              gross_requirement_ordering_uom=round(arr[i], 3), ordering_uom=mm.loc[m, "ordering_uom"], standard_value_PKR=round(arr[i] * std_price(m, 2024 + i // 12), 0),
                              is_projected=int(mth == "2026-12"), provenance_tag="DERIVED (M3 fulfilled demand x 27 packs/shipper x BOM v1.1 gross usage)"))
consumption = pd.DataFrame(cons_rows)
# alternates: substitution shares of the primary requirement
ALT = {"RM-002A": ("RM-002", {6: .06, 7: .06, 8: .06, 9: .06}), "RM-003A": ("RM-003", {5: .12, 6: .14, 7: .14, 8: .10}), "RM-005A": ("RM-005", {2: .08, 5: .08, 8: .10, 11: .08}),
       "RM-007A": ("RM-007", {1: .10, 4: .10, 7: .12, 10: .10})}
for a, (p, sh) in ALT.items():
    arr = np.zeros(36)
    for i in range(36): arr[i] = CONS[p][i] * sh.get(i % 12 + 1, 0.0)
    CONS[a] = arr
    CONS[p] = CONS[p] - arr

# ============================================================================ raw line generation
DESIRED = {"PK-001": 560, "PK-002": 420, "PK-003": 420, "RM-002": 150, "RM-002A": 30, "RM-003": 300, "RM-003A": 40, "RM-004": 33, "RM-005": 30, "RM-005A": 8, "RM-006": 90,
           "RM-007": 36, "RM-007A": 8, "PK-004": 150}
raw = []   # dict rows: material_id, need_date, qty, site
for m, des in DESIRED.items():
    moq = float(mm.loc[m, "moq"]); step = max(moq / 5, 0.5) if moq >= 5 else 1
    ann = CONS[m][:35].sum() / 35 * 12
    lines_yr = max(4, min(des, int(ann / (moq * 1.3))))
    carry = 0.0; w = CONS[m] / CONS[m][:35].mean()
    for i in range(1, 36 + 0):            # need months 2024-02 .. 2026-12
        if i >= 36: break
        carry += CONS[m][i] * float(rng.normal(1.0, 0.02))
        n = int(round(lines_yr / 12 * w[i]))
        n = max(1, n) if carry >= moq else 0
        n = min(n, int(carry // moq)) if n else 0
        if n == 0: continue
        q_total = carry if i == 35 else carry * 0.97
        take = carry
        cuts = rng.dirichlet(np.full(n, 8.0)) * take
        for c in cuts:
            q = max(moq, math.ceil(c / step) * step)
            d0 = mstart(i) + timedelta(days=int(rng.integers(0, 27)))
            raw.append(dict(material_id=m, need_date=snap(d0), qty=float(q), site="P01"))
            take -= q
        carry = take
direct_n = len(raw)

# --- build lines with chain dates, so lines whose PO would fall after AS_OF are dropped first; then top up non-direct to exactly N_LINES
LEAD_MEAN = {}


def line_lead(m, s):
    sp = SUP_PARAM[s]; ml = float(mm.loc[m, "lead_time_days"])
    mean = 0.5 * ml + 0.5 * sp["quoted_lead_time_days"] if sp["local_import"] == "IMPORT" or mm.loc[m, "import_flag"] == 1 else ml
    return max(1, int(round(mean * math.exp(rng.normal(0, 0.12)))))


def pick_supplier(m):
    pl = scm[scm.material_id == m]
    return str(rng.choice(pl.supplier_id.values, p=pl.volume_share.values / pl.volume_share.sum()))


MRO_FAM = ["SUP-020", "SUP-022", "SUP-023", "SUP-021", "SUP-001"]
IND_FAM = {"Indirect Consumable": ["SUP-017", "SUP-018", "SUP-019"], "MRO Consumable": ["SUP-017", "SUP-020"], "Logistics Consumable": ["SUP-029", "SUP-030"]}
CONTRACT_COVERED = lambda m: (mm.loc[m, "material_type"] in ("Direct Material", "Alternate", "Primary Pkg", "Secondary Pkg", "Indirect Consumable", "Logistics Consumable")
                              or m in ("SV-001", "SV-004", "SV-005", "SV-007", "SV-008") or (m.startswith("MRO") and "SUP-001" in set(scm[scm.material_id == m].supplier_id)))
APPROVAL_DAYS = {1: (1, 1), 2: (2, 3), 3: (4, 6)}
TAX = lambda m, s: 0.0 if SUP_PARAM[s]["local_import"] == "IMPORT" else (0.16 if mm.loc[m, "material_type"] == "Outsourced Service" else 0.18)
lines = []


def build_line(r, forced_non_direct=False):
    m = r["material_id"]; mt = mm.loc[m, "material_type"]; need = r["need_date"]
    contracted = CONTRACT_COVERED(m)
    # --- sourcing method
    u = rng.random()
    if contracted:
        method = "EMERGENCY_SPOT" if u < 0.07 else "CONTRACT_CALLOFF"
    elif m.startswith("MRO") or mt in ("Outsourced Service",):
        method = "RFQ_COMPETITIVE" if (r["qty"] * float(mm.loc[m, "base_price_PKR"]) >= 12000 and m.startswith("MRO")) else "DIRECT_PO"
    else:
        method = "DIRECT_PO"
    # --- supplier and bids
    s = pick_supplier(m)
    bids = None
    if method == "RFQ_COMPETITIVE":
        inv = [x for x in MRO_FAM if x != s][:int(rng.integers(2, 4))]
        cands = [s] + inv
        bids = cands
    # --- timeline (backward from need date)
    lead = line_lead(m, s)
    buf = int(rng.integers(1, 6)) if SUP_PARAM[s]["local_import"] == "LOCAL" else int(rng.integers(5, 13))
    promised = need - timedelta(days=buf)
    po_issue = snap(promised - timedelta(days=lead))
    return dict(material_id=m, need_date=need, qty=r["qty"], site=r["site"], method=method, supplier=s, bidders=bids, lead=lead, promised=promised, po_issue=po_issue)


for r in raw:
    lines.append(build_line(r))
lines = [l for l in lines if START <= l["po_issue"] <= AS_OF or l["po_issue"] < START]
direct_kept = len(lines)

# ---- non-direct line generation up to exactly N_LINES (distributed by category and item weights)
R = N_LINES - direct_kept
cats = {"IC": 0.15, "MRO": 0.52, "SV": 0.24, "LG": 0.09}
items = {"IC": [m for m in mm.index if m.startswith("IC-")], "MRO": [m for m in mm.index if m.startswith("MRO-")], "SV": [m for m in mm.index if m.startswith("SV-")], "LG": [m for m in mm.index if m.startswith("LG-")]}
catalog_w = {}
import importlib.util
for m in items["IC"]: catalog_w[m] = {"IC-001": 10, "IC-002": 14, "IC-003": 6, "IC-004": 10, "IC-005": 8, "IC-006": 10, "IC-007": 10, "IC-008": 10}[m]
mro_w = {"MRO-001": 5, "MRO-002": 12, "MRO-003": 3, "MRO-004": 5, "MRO-005": 4, "MRO-006": 4, "MRO-007": 6, "MRO-008": 5, "MRO-009": 4, "MRO-010": 4, "MRO-011": 4, "MRO-012": 8, "MRO-013": 5,
         "MRO-014": 6, "MRO-015": 6, "MRO-016": 3, "MRO-017": 3, "MRO-018": 8, "MRO-019": 8, "MRO-020": 8, "MRO-021": 10, "MRO-022": 8, "MRO-023": 3, "MRO-024": 8, "MRO-025": 3, "MRO-026": 2,
         "MRO-027": 6, "MRO-028": 4, "MRO-029": 8, "MRO-030": 5, "MRO-031": 4, "MRO-032": 12, "MRO-033": 6, "MRO-034": 4, "MRO-035": 3, "MRO-036": 2, "MRO-037": 5, "MRO-038": 3, "MRO-039": 14, "MRO-040": 12}
catalog_w.update(mro_w)
catalog_w.update({"SV-001": 8, "SV-002": 14, "SV-003": 40, "SV-004": 44, "SV-005": 60, "SV-006": 8, "SV-007": 12, "SV-008": 6, "LG-001": 30, "LG-002": 40, "LG-003": 20, "LG-004": 10, "LG-005": 25})
QR = {"IC-001": (400, 1200), "IC-002": (500, 2000), "IC-003": (20, 80), "IC-004": (300, 1200), "IC-005": (100, 500), "IC-006": (1, 6), "IC-007": (5, 30), "IC-008": (2, 12),
      "SV-001": (1, 1), "SV-002": (1, 3), "SV-003": (2, 12), "SV-004": (1, 3), "SV-005": (1, 4), "SV-006": (1, 1), "SV-007": (1, 1), "SV-008": (1, 1),
      "LG-001": (80, 600), "LG-002": (100, 600), "LG-003": (50, 300), "LG-004": (10, 60), "LG-005": (500, 3000)}
for t in pd.read_csv(f"{BOM_DIR}/equipment_material_links.csv").itertuples(): pass
MRO_QR = {"MRO-001": (1, 2), "MRO-002": (4, 20), "MRO-003": (1, 2), "MRO-004": (1, 3), "MRO-005": (2, 8), "MRO-006": (1, 3), "MRO-007": (2, 8), "MRO-008": (1, 4), "MRO-009": (1, 3), "MRO-010": (1, 4),
          "MRO-011": (100, 400), "MRO-012": (2, 10), "MRO-013": (1, 3), "MRO-014": (2, 6), "MRO-015": (1, 4), "MRO-016": (1, 2), "MRO-017": (1, 3), "MRO-018": (2, 8), "MRO-019": (4, 16), "MRO-020": (4, 20),
          "MRO-021": (6, 30), "MRO-022": (40, 200), "MRO-023": (1, 2), "MRO-024": (5, 20), "MRO-025": (1, 3), "MRO-026": (1, 2), "MRO-027": (2, 8), "MRO-028": (1, 3), "MRO-029": (5, 25), "MRO-030": (2, 8),
          "MRO-031": (1, 4), "MRO-032": (5, 30), "MRO-033": (2, 6), "MRO-034": (1, 3), "MRO-035": (1, 3), "MRO-036": (1, 2), "MRO-037": (2, 8), "MRO-038": (1, 3), "MRO-039": (10, 60), "MRO-040": (10, 50)}
QR.update(MRO_QR)
alloc = {}
for c, share in cats.items():
    tot = int(round(R * share)); ws = np.array([catalog_w[m] for m in items[c]], float); ws /= ws.sum()
    cnt = np.floor(ws * tot).astype(int)
    for k in np.argsort(-(ws * tot - cnt))[: tot - cnt.sum()]: cnt[k] += 1
    for m, n in zip(items[c], cnt): alloc[m] = int(n)
diff = R - sum(alloc.values()); alloc["SV-005"] += diff
month_w_prod = packs[:35] / packs[:35].sum()
for m, n in alloc.items():
    typ = m.split("-")[0]
    w = month_w_prod if typ in ("IC", "LG") else np.full(35, 1 / 35.0)
    months = rng.choice(35, size=n, p=w)
    lo, hi = QR[m]
    for mo in months:
        po_d = mstart(int(mo)) + timedelta(days=int(rng.integers(0, 28)))
        qs = 0.3 if typ == "IC" else (0.25 if typ == "LG" else 1.0)
        q = float(max(1, int(round(math.exp(rng.uniform(math.log(max(lo, 1)), math.log(max(hi, lo + 1e-9)))) * qs))))
        if typ == "MRO": q = max(lo, min(hi, round(q * (0.8 + 0.4 * packs[int(mo)] / packs[:35].mean()))))
        site = "P02" if (typ in ("MRO", "SV") and rng.random() < 0.07 and m != "SV-004") else "P01"
        s = pick_supplier(m)
        tmp = build_line(dict(material_id=m, need_date=po_d + timedelta(days=30), qty=q, site=site))
        # for non-direct lines the PO date is chosen first; need date follows from lead time
        tmp["po_issue"] = snap(po_d); tmp["need_date"] = snap(tmp["po_issue"] + timedelta(days=tmp["lead"] + int(rng.integers(1, 6))))
        tmp["promised"] = tmp["po_issue"] + timedelta(days=tmp["lead"])
        lines.append(tmp)
assert len(lines) == N_LINES, (len(lines), N_LINES)
lines.sort(key=lambda l: (l["po_issue"], l["material_id"]))
for l in lines: l["lines_idx"] = None

# ============================================================================ pricing, supplier resolution (RFQ), contract assignment, chain dates
bids_rows, rfq_rows, bideval_rows, award_rows = [], [], [], []
seq = {"rfq": 0, "bid": 0, "aw": 0, "ev": 0}
BASE_UOM = lambda m: mm.loc[m, "ordering_uom"]


def ccy_of(s): return SUP_PARAM[s]["currency"]


def contract_id(s, m, y): return f"CT-{s}-{m}-{y}"


def contract_price(s, m, y):                       # FIXED price for contract year, in supplier currency (per ordering UOM)
    i = mi(date(y, 1, 1)); base = market_ccy(m, ccy_of(s), i) * SUP_PARAM[s]["price_factor_vs_base"]
    if m in ("RM-003", "RM-003A"): base = base / PULP_SEAS[0]       # annual index; seasonal factor applied monthly at call-off
    save = 0.005 + 0.015 * ((zlib.crc32(f'{s}|{m}|{y}'.encode()) % 100) / 100) if mm.loc[m, "material_type"] in ("Primary Pkg",) else 0.01 + 0.04 * ((zlib.crc32(f'{s}|{m}|{y}'.encode()) % 100) / 100)
    return base * (1 - save)


for l in lines:
    m, s = l["material_id"], l["supplier"]
    i_po = mi(l["po_issue"]) if l["po_issue"] >= START else 0
    # ----- RFQ lines: bids decide supplier and price
    if l["method"] == "RFQ_COMPETITIVE":
        rid = f"RFQ-{seq['rfq'] + 1:06d}"; seq["rfq"] += 1
        issue = snap(l["po_issue"] - timedelta(days=int(rng.integers(14, 28))))
        deadline = snap(issue + timedelta(days=int(rng.integers(4, 9))))
        award_d = snap(deadline + timedelta(days=int(rng.integers(1, 3))))
        bidders = l["bidders"]; mk = {}
        for b in bidders:
            ccy = ccy_of(b); p0 = market_ccy(m, ccy, max(mi(issue), -3)) * SUP_PARAM[b]["price_factor_vs_base"] * float(rng.uniform(0.98, 1.09))
            mk[b] = p0
        qual = {b: float(rng.uniform(60, 98)) for b in bidders}
        # convert to PKR for comparison
        pk = {b: mk[b] * (FX[mi(issue)] if ccy_of(b) == "USD" else 1.0) for b in bidders}
        low = min(pk.values())
        score = {b: 0.6 * (low / pk[b] * 100) + 0.4 * qual[b] for b in bidders}
        win = max(score, key=score.get)
        bafo = float(rng.uniform(0.0, 0.05))
        for b in bidders:
            seq["bid"] += 1
            comp_sc = round(low / pk[b] * 100, 2)
            bids_rows.append(dict(bid_id=f"BID-{seq['bid']:07d}", rfq_id=rid, supplier_id=b, bid_date=D(snap(issue + timedelta(days=int(rng.integers(2, (deadline - issue).days + 1))))), currency=ccy_of(b),
                                  initial_unit_price_ccy=round(mk[b], 4), final_unit_price_ccy=round(mk[b] * (1 - (bafo if b == win else 0)), 4), quoted_lead_time_days=int(SUP_PARAM[b]["quoted_lead_time_days"] * rng.uniform(0.85, 1.2)),
                                  quoted_payment_terms_days=int(SUP_PARAM[b]["payment_terms_days"]), compliant_flag=int(rng.random() > 0.04), is_winner=int(b == win), provenance_tag=SYN))
            seq["ev"] += 1
            bideval_rows.append(dict(evaluation_id=f"EVL-{seq['ev']:07d}", rfq_id=rid, supplier_id=b, technical_score=round(qual[b], 2), commercial_score=comp_sc, weight_technical=0.4, weight_commercial=0.6,
                                     total_score=round(score[b], 2), rank=0, evaluator_role="Procurement Manager", evaluation_date=D(award_d), provenance_tag=SYN))
        ranks = sorted(bidders, key=lambda b: -score[b])
        for rr in bideval_rows[-len(bidders):]: rr["rank"] = ranks.index(rr["supplier_id"]) + 1
        s = win; l["supplier"] = s
        price_ccy = mk[win] * (1 - bafo); init_ccy = mk[win]
        l.update(rfq_id=rid, rfq_issue=issue, rfq_deadline=deadline, award_date=award_d, n_bids=len(bidders))
        seq["aw"] += 1
        award_rows.append(dict(award_id=f"AWD-{seq['aw']:06d}", rfq_id=rid, supplier_id=s, material_id=m, award_date=D(award_d), award_type="SPOT_PO", awarded_share_pct=100,
                               award_unit_price_ccy=round(price_ccy, 4), currency=ccy_of(s), initial_unit_price_ccy=round(init_ccy, 4), expected_qty=l["qty"], negotiated_saving_PKR=0.0, contract_id=None,
                               award_basis="Weighted score 60% commercial / 40% technical", provenance_tag=SYN))
        l["award_row"] = len(award_rows) - 1
        l["price_ccy"] = price_ccy; l["initial_ccy"] = init_ccy; l["contract"] = None; l["reference_ccy"] = market_ccy(m, ccy_of(s), max(mi(issue), -3)) * SUP_PARAM[s]["price_factor_vs_base"]
        l["lead"] = line_lead(m, s)
        # timeline backwards from the (re-computed) lead
        l["promised"] = l["po_issue"] + timedelta(days=l["lead"])
        l["need_date"] = max(l["need_date"], l["promised"] + timedelta(days=int(rng.integers(1, 5))))
        l["pr_approved"] = snap(issue - timedelta(days=int(rng.integers(0, 3))))
    else:
        ccy = ccy_of(s); i_p = mi(l["po_issue"]) if l["po_issue"] >= START else 0
        mk = market_ccy(m, ccy, i_p) * SUP_PARAM[s]["price_factor_vs_base"]
        if l["method"] == "CONTRACT_CALLOFF":
            y = max(l["po_issue"].year, 2024); pr = contract_price(s, m, y)
            if m in ("RM-003", "RM-003A"): pr = pr * PULP_SEAS[l["po_issue"].month - 1]
            l["price_ccy"] = pr; l["initial_ccy"] = mk; l["contract"] = contract_id(s, m, y)
        elif l["method"] == "EMERGENCY_SPOT":
            l["price_ccy"] = mk * (1 + float(rng.uniform(0.04, 0.15))); l["initial_ccy"] = l["price_ccy"]; l["contract"] = None
        else:
            l["price_ccy"] = mk * float(rng.uniform(1.0, 1.03)); l["initial_ccy"] = l["price_ccy"]; l["contract"] = None
        l["reference_ccy"] = mk
        l["pr_approved"] = snap(l["po_issue"] - timedelta(days=int(rng.integers(2, 6)) if l["method"] != "EMERGENCY_SPOT" else int(rng.integers(0, 2))))
    earliest = min(l["pr_approved"] - timedelta(days=4), l.get("rfq_issue", date(2100, 1, 1)), l["po_issue"] - timedelta(days=4))
    if earliest < START:
        shift = (START - earliest).days + int(rng.integers(0, 3))
        for k in ("po_issue", "promised", "pr_approved"): l[k] = snap(l[k] + timedelta(days=shift))
        for k in ("rfq_issue", "rfq_deadline", "award_date"):
            if k in l: l[k] = l[k] + timedelta(days=shift)
    l["fx_po"] = FX[mi(l["po_issue"])] if ccy_of(l["supplier"]) == "USD" else 1.0
    l["price_pkr"] = l["price_ccy"] * l["fx_po"]
    l["ccy"] = ccy_of(l["supplier"])
    l["std_pkr"] = std_price(l["material_id"], l["po_issue"].year)
    l["value_pkr"] = l["qty"] * l["price_pkr"]
    l["tax_rate"] = TAX(l["material_id"], l["supplier"])

# ============================================================================ contracts (aggregate commitments), agreed rebates, tender RFQs
ct_acc = {}
for l in lines:
    if l["contract"]:
        c = ct_acc.setdefault(l["contract"], dict(s=l["supplier"], m=l["material_id"], y=int(l["contract"][-4:]), q=0.0, n=0, v=0.0))
        c["q"] += l["qty"]; c["n"] += 1; c["v"] += l["value_pkr"]
REBATE = {"Direct Material": 0.02, "Alternate": 0.0, "Primary Pkg": 0.025, "Secondary Pkg": 0.03, "Indirect Consumable": 0.02, "Logistics Consumable": 0.02, "Outsourced Service": 0.0, "MRO Spare": 0.0}
contracts, ct_info = [], {}
for cid, c in sorted(ct_acc.items()):
    m, s, y = c["m"], c["s"], c["y"]; mt = mm.loc[m, "material_type"]
    reb = REBATE.get(mt, 0.0) if m not in ("RM-006", "RM-007", "PK-001") else 0.02
    sole = int(len(scm[scm.material_id == m]) == 1)
    ct_info[cid] = dict(threshold=0.55 * c["q"], pct=reb)
    contracts.append(dict(contract_id=cid, supplier_id=s, material_id=m, valid_from=D(date(y, 1, 1)), valid_to=D(date(y, 12, 31)), currency=ccy_of(s), price_basis="INDEXED_SEASONAL" if m in ("RM-003", "RM-003A") else "FIXED_FOR_YEAR",
                          agreed_unit_price_ccy=round(contract_price(s, m, y), 4), ordering_uom=BASE_UOM(m), annual_commitment_qty=round(c["q"], 2), min_order_qty=float(mm.loc[m, "moq"]),
                          volume_rebate_threshold_qty=round(0.55 * c["q"], 2), volume_rebate_pct=reb * 100, payment_terms_days=int(SUP_PARAM[s]["payment_terms_days"]),
                          quoted_lead_time_days=int(SUP_PARAM[s]["quoted_lead_time_days"]), incoterm="CIF Karachi" if SUP_PARAM[s]["local_import"] == "IMPORT" else "DAP Plant",
                          sourcing_strategy="SOLE_SOURCE" if sole else "DUAL_OR_MULTI_SOURCE", supplier_share_pct=float(scm[(scm.material_id == m) & (scm.supplier_id == s)].volume_share.iloc[0] * 100),
                          status="ACTIVE" if y == 2026 else "EXPIRED", planned_calloff_lines=c["n"], provenance_tag=SYN + "; terms ASSUMED"))
contracts_df = pd.DataFrame(contracts)
# annual tenders (RFQ type TENDER) -> sourcing awards of type CONTRACT
TENDER = {}
for c in contracts:
    y = int(c["valid_from"][:4]); m = c["material_id"]
    pool = scm[scm.material_id == m]
    bidders = list(pool.supplier_id)
    first = (m, y) not in TENDER
    if first:
        seq["rfq"] += 1; TENDER[(m, y)] = (f"RFQ-{seq['rfq']:06d}", snap(date(y - 1, 10, 1) + timedelta(days=int(rng.integers(0, 40)))))
    rid, issue = TENDER[(m, y)]
    deadline = snap(issue + timedelta(days=18)); award_d = snap(deadline + timedelta(days=9))
    c["tender_rfq_id"] = rid
    if first:                                                              # one tender event per material-year
        for b in bidders:
            seq["bid"] += 1
            p0 = market_ccy(m, ccy_of(b), mi(date(y, 1, 1))) * SUP_PARAM[b]["price_factor_vs_base"] * float(rng.uniform(1.0, 1.06))
            fin = contract_price(b, m, y)
            bids_rows.append(dict(bid_id=f"BID-{seq['bid']:07d}", rfq_id=rid, supplier_id=b, bid_date=D(snap(issue + timedelta(days=int(rng.integers(3, 12))))), currency=ccy_of(b), initial_unit_price_ccy=round(p0, 4),
                                  final_unit_price_ccy=round(fin, 4), quoted_lead_time_days=int(SUP_PARAM[b]["quoted_lead_time_days"]), quoted_payment_terms_days=int(SUP_PARAM[b]["payment_terms_days"]),
                                  compliant_flag=1, is_winner=1, provenance_tag=SYN))
            tech = float(rng.uniform(65, 97)); pkb = p0 * (FX[mi(date(y, 1, 1))] if ccy_of(b) == "USD" else 1)
            seq["ev"] += 1
            bideval_rows.append(dict(evaluation_id=f"EVL-{seq['ev']:07d}", rfq_id=rid, supplier_id=b, technical_score=round(tech, 2), commercial_score=round(100 * min(1, SUP_PARAM[b]["price_factor_vs_base"] ** -1), 2), weight_technical=0.4,
                                     weight_commercial=0.6, total_score=round(0.4 * tech + 0.6 * 100 * min(1, SUP_PARAM[b]["price_factor_vs_base"] ** -1), 2), rank=1, evaluator_role="Head of Supply Chain", evaluation_date=D(award_d), provenance_tag=SYN))
        rfq_rows.append(dict(rfq_id=rid, rfq_type="TENDER" if len(bidders) > 1 else "SOLE_SOURCE_NEGOTIATION", material_id=m, category=mm.loc[m, "material_type"], issue_date=D(issue), bid_deadline=D(deadline), award_date=D(award_d),
                             n_suppliers_invited=len(bidders) + (1 if len(bidders) > 1 else 0), n_bids_received=len(bidders), estimated_annual_qty=c["annual_commitment_qty"], currency=c["currency"],
                             requested_by=pick_user("Procurement Manager"), related_pr_line_id=None, status="AWARDED", contract_year=y, provenance_tag=SYN))
    seq["aw"] += 1
    saving = max(0.0, (float(rng.uniform(0.01, 0.045)) if len(bidders) > 1 else float(rng.uniform(0.0, 0.015))))
    award_rows.append(dict(award_id=f"AWD-{seq['aw']:06d}", rfq_id=rid, supplier_id=c["supplier_id"], material_id=m, award_date=D(award_d), award_type="ANNUAL_CONTRACT", awarded_share_pct=c["supplier_share_pct"],
                           award_unit_price_ccy=c["agreed_unit_price_ccy"], currency=c["currency"], initial_unit_price_ccy=round(c["agreed_unit_price_ccy"] / (1 - saving), 4), expected_qty=c["annual_commitment_qty"],
                           negotiated_saving_PKR=0.0, contract_id=c["contract_id"], award_basis="Tender evaluation / negotiated renewal", provenance_tag=SYN))
contracts_df["tender_rfq_id"] = [c["tender_rfq_id"] for c in contracts]

# cumulative rebate assignment in PO order
cum = {}
for l in lines:
    l["agreed_disc_pct"] = 0.0
    if l["contract"]:
        info = ct_info[l["contract"]]; q0 = cum.get(l["contract"], 0.0)
        if q0 >= info["threshold"] and info["pct"] > 0: l["agreed_disc_pct"] = info["pct"] * 100
        cum[l["contract"]] = q0 + l["qty"]
    l["net_value_pkr"] = l["qty"] * l["price_pkr"] * (1 - l["agreed_disc_pct"] / 100)
# negotiated savings per line (vs market list price at PO date for supplier) and award rows
for l in lines:
    ref = l["reference_ccy"] * l["fx_po"]
    if l["method"] == "RFQ_COMPETITIVE":
        l["neg_saving_pkr"] = max(0.0, (l["initial_ccy"] - l["price_ccy"]) * l["fx_po"] * l["qty"])
        award_rows[l["award_row"]]["negotiated_saving_PKR"] = round(l["neg_saving_pkr"], 2)
    else:
        l["neg_saving_pkr"] = max(0.0, (ref - l["price_pkr"]) * l["qty"]) if l["method"] == "CONTRACT_CALLOFF" else 0.0
    l["maverick_premium_pkr"] = max(0.0, (l["price_pkr"] - ref) * l["qty"]) if l["method"] == "EMERGENCY_SPOT" else 0.0
    l["off_contract_flag"] = int(l["method"] == "EMERGENCY_SPOT")

# ============================================================================ PR and PO documents
for i, l in enumerate(lines):
    l["pr_approval_days"] = int(rng.integers(1, 4))
    if l["method"] == "RFQ_COMPETITIVE": pass
    l["pr_approved"] = min(l["pr_approved"], l["po_issue"])
    l["pr_created"] = snap(l["pr_approved"] - timedelta(days=l["pr_approval_days"]))
    if l["pr_created"] > l["pr_approved"]: l["pr_created"] = l["pr_approved"]
    l["pr_value"] = l["qty"] * l["price_pkr"]
    # PO approval level on header value later; line-level preliminary
dept_of = lambda m: DEPT_BY_TYPE.get(mm.loc[m, "material_type"], "DEP-SCM")
for l in lines:
    l["dept"] = "DEP-QA" if l["material_id"] in ("IC-006", "SV-003", "MRO-036", "MRO-037") else dept_of(l["material_id"])
    l["pr_cancel"] = 0
# PR headers: group same (dept, site, pr_created) up to 6 lines
pr_headers, pr_lines, pr_apps = [], [], []
buck = {}
for k, l in enumerate(lines):
    buck.setdefault((l["dept"], l["site"], l["pr_created"], l["pr_approved"]), []).append(k)
prn = 0
for (dept, site, d0, _pa), idxs in sorted(buck.items(), key=lambda x: (x[0][2], x[0][3], x[0][0], x[0][1])):
    for ch in range(0, len(idxs), 6):
        grp = idxs[ch:ch + 6]; prn += 1; hid = f"PR-{prn:06d}"
        tot = sum(lines[g]["pr_value"] for g in grp)
        lvl = 1 if tot < 100000 else (2 if tot < 1000000 else 3)
        requester = pick_user("Planner" if dept == "DEP-SCM" else "Maintenance Manager" if dept == "DEP-MNT" else "Section Head")
        approved_d = max(lines[g]["pr_approved"] for g in grp)
        pr_headers.append(dict(pr_id=hid, requester_id=requester, department_id=dept, site_id=site, pr_created_date=D(d0), pr_approved_date=D(approved_d), pr_type="STOCK_REPLENISHMENT" if dept == "DEP-SCM" else "MAINTENANCE_REPAIR_OPS" if dept == "DEP-MNT" else "OPERATIONAL",
                               priority="URGENT" if any(lines[g]["method"] == "EMERGENCY_SPOT" for g in grp) else "NORMAL", currency="PKR", total_estimated_value_PKR=round(tot, 2), approval_levels_required=lvl,
                               status="APPROVED", cost_center=f"CC-{site}-{dept[4:]}", budget_check_flag=1, provenance_tag=SYN))
        for j, g in enumerate(grp, 1):
            l = lines[g]; l["pr_id"] = hid; l["pr_line_id"] = f"{hid}-L{j}"
            pr_lines.append(dict(pr_line_id=l["pr_line_id"], pr_id=hid, line_no=j, material_id=l["material_id"], bom_version="1.1" if l["material_id"] in bom.index else None, requested_qty=l["qty"],
                                 uom=BASE_UOM(l["material_id"]), required_by_date=D(l["need_date"]), estimated_unit_price_PKR=round(l["std_pkr"], 4), estimated_value_PKR=round(l["qty"] * l["std_pkr"], 2),
                                 suggested_supplier_id=l["supplier"], need_driver="MRP: finished pack demand x BOM v1.1" if l["material_id"] in bom.index else "Maintenance plan / stock min-max",
                                 sourcing_method_planned=l["method"], line_status="CONVERTED_TO_PO", provenance_tag=SYN))
        # approvals
        base_d = d0
        for lv in range(1, lvl + 1):
            lo, hi = APPROVAL_DAYS[lv]
            ad = snap(base_d + timedelta(days=int(rng.integers(lo, hi + 1)) if lv > 1 else 0))
            pr_apps.append(dict(pr_approval_id=f"PRA-{len(pr_apps) + 1:06d}", pr_id=hid, approval_level=lv, approver_role=["Section Head", "Department Manager", "Head of Supply Chain"][lv - 1], approver_id=pick_user(["Section Head", "Plant Manager", "Head of Supply Chain"][lv - 1]),
                                submitted_date=D(base_d), decision_date=D(min(ad, approved_d)), decision="APPROVED", hours_to_decide=round((min(ad, approved_d) - base_d).days * 24 + float(rng.uniform(1, 8)), 1), comment="Within budget" if lv == 1 else "Approved", provenance_tag=SYN))
            base_d = min(ad, approved_d)
# extra rejected / cancelled PR lines (no PO): about 3.5% of PR lines
n_extra = int(0.035 * len(pr_lines))
mats = [m for m in mm.index if mm.loc[m, "purchasable"] == 1]
for k in range(n_extra):
    m = mats[int(rng.integers(len(mats)))]; dept = dept_of(m); d0 = START + timedelta(days=int(rng.integers(0, (AS_OF - START).days)))
    prn += 1; hid = f"PR-{prn:06d}"; q = float(mm.loc[m, "moq"]) * float(rng.integers(1, 4)); val = q * float(mm.loc[m, "base_price_PKR"]); st = "REJECTED" if rng.random() < 0.6 else "CANCELLED"
    pr_headers.append(dict(pr_id=hid, requester_id=pick_user("Planner"), department_id=dept, site_id="P01", pr_created_date=D(d0), pr_approved_date=None, pr_type="OPERATIONAL", priority="NORMAL", currency="PKR", total_estimated_value_PKR=round(val, 2),
                           approval_levels_required=1, status=st, cost_center=f"CC-P01-{dept[4:]}", budget_check_flag=int(st != "REJECTED"), provenance_tag=SYN))
    pr_lines.append(dict(pr_line_id=f"{hid}-L1", pr_id=hid, line_no=1, material_id=m, bom_version="1.1" if m in bom.index else None, requested_qty=q, uom=BASE_UOM(m), required_by_date=D(d0 + timedelta(days=30)),
                         estimated_unit_price_PKR=float(mm.loc[m, "base_price_PKR"]), estimated_value_PKR=round(val, 2), suggested_supplier_id=None, need_driver="Stock min-max", sourcing_method_planned=None, line_status=st, provenance_tag=SYN))
    pr_apps.append(dict(pr_approval_id=f"PRA-{len(pr_apps) + 1:06d}", pr_id=hid, approval_level=1, approver_role="Section Head", approver_id=pick_user("Section Head"), submitted_date=D(d0), decision_date=D(d0 + timedelta(days=2)),
                        decision="REJECTED" if st == "REJECTED" else "WITHDRAWN", hours_to_decide=48.0, comment="Duplicate / budget not available" if st == "REJECTED" else "Requirement withdrawn", provenance_tag=SYN))
# RFQ spot events -> rfq_events rows; link to PR lines
for l in lines:
    if l["method"] == "RFQ_COMPETITIVE":
        rfq_rows.append(dict(rfq_id=l["rfq_id"], rfq_type="SPOT_RFQ", material_id=l["material_id"], category=mm.loc[l["material_id"], "material_type"], issue_date=D(l["rfq_issue"]), bid_deadline=D(l["rfq_deadline"]),
                             award_date=D(l["award_date"]), n_suppliers_invited=l["n_bids"] + int(rng.integers(0, 2)), n_bids_received=l["n_bids"], estimated_annual_qty=None, currency=l["ccy"], requested_by=pick_user("Buyer"),
                             related_pr_line_id=l["pr_line_id"], status="AWARDED", contract_year=None, provenance_tag=SYN))
# PO headers: group (supplier, po_issue, site, currency) up to 8 lines
po_headers, po_lines, po_apps = [], [], []
buck = {}
for k, l in enumerate(lines): buck.setdefault((l["supplier"], l["po_issue"], l["site"]), []).append(k)
pon = 0
for (s, d0, site), idxs in sorted(buck.items(), key=lambda x: (x[0][1], x[0][0], x[0][2])):
    for ch in range(0, len(idxs), 8):
        grp = idxs[ch:ch + 8]; pon += 1; pid = f"PO-{pon:06d}"
        tot = sum(lines[g]["net_value_pkr"] for g in grp)
        lvl = 1 if tot < 500000 else (2 if tot < 5000000 else 3)
        approval_days = int(rng.integers(APPROVAL_DAYS[lvl][0], APPROVAL_DAYS[lvl][1] + 1))
        created = snap(d0 - timedelta(days=approval_days)); approved = d0
        pr_max = max(lines[g]["pr_approved"] for g in grp)
        created = max(created, pr_max)
        if created > approved: approved = created
        po_headers.append(dict(po_id=pid, supplier_id=s, site_id=site, buyer_id=pick_user("Buyer"), po_created_date=D(created), po_approved_date=D(approved), po_issue_date=D(max(approved, d0)), currency=ccy_of(s),
                               fx_rate_at_po=round(float(lines[grp[0]]["fx_po"]), 4), payment_terms_days=int(SUP_PARAM[s]["payment_terms_days"]), incoterm="CIF Karachi" if SUP_PARAM[s]["local_import"] == "IMPORT" else "DAP Plant",
                               po_type="CONTRACT_CALLOFF" if all(lines[g]["method"] == "CONTRACT_CALLOFF" for g in grp) else "STANDARD", approval_levels_required=lvl, total_net_value_PKR=round(tot, 2), status="ISSUED",
                               supplier_acknowledged_date=D(max(approved, d0) + timedelta(days=int(rng.integers(0, 3)))), provenance_tag=SYN))
        for j, g in enumerate(grp, 1):
            l = lines[g]; l["po_id"] = pid; l["po_line_id"] = f"{pid}-L{j}"; l["po_created"] = created; l["po_approved"] = approved; l["po_issue_d"] = max(approved, d0); l["po_lvl"] = lvl
        base_d = created
        for lv in range(1, lvl + 1):
            lo, hi = APPROVAL_DAYS[lv]
            ad = base_d + timedelta(days=int(rng.integers(lo, hi + 1)) if lv > 1 else 0)
            ad = min(max(ad, base_d), approved)
            po_apps.append(dict(po_approval_id=f"POA-{len(po_apps) + 1:06d}", po_id=pid, approval_level=lv, approver_role=["Buyer", "Procurement Manager", "Head of Supply Chain"][lv - 1], approver_id=pick_user(["Buyer", "Procurement Manager", "Head of Supply Chain"][lv - 1]),
                                submitted_date=D(base_d), decision_date=D(ad), decision="APPROVED", hours_to_decide=round((ad - base_d).days * 24 + float(rng.uniform(1, 6)), 1), delegated_flag=int(rng.random() < 0.05), provenance_tag=SYN))
            base_d = ad
# line status/cancel
for l in lines:
    l["cancel"] = int(rng.random() < 0.012 and l["promised"] > AS_OF - timedelta(days=200) or rng.random() < 0.006)
    l["cancel_date"] = l["po_issue_d"] + timedelta(days=int(rng.integers(1, 6))) if l["cancel"] else None
    if l["cancel"] and l["cancel_date"] > AS_OF: l["cancel"] = 0; l["cancel_date"] = None

# ============================================================================ fulfilment: shipments / GRN / inspection / NCR / communications
DISRUPT = [("EVT-01", "SUP-003", date(2024, 6, 10), date(2024, 7, 15), 10, "Flood-related pulp supply interruption (synthetic scenario)"),
           ("EVT-02", "SUP-005", date(2025, 7, 1), date(2025, 8, 31), 14, "Flavour house production line outage (synthetic scenario)"),
           ("EVT-03", "IMPORT", date(2025, 3, 1), date(2025, 4, 20), 8, "Karachi port congestion / customs delays (synthetic scenario)"),
           ("EVT-04", "SUP-001", date(2026, 2, 1), date(2026, 2, 28), 6, "Sleeve reel supply disruption (synthetic scenario)"),
           ("EVT-05", "SUP-002", date(2026, 8, 1), date(2026, 9, 15), 7, "Sugar mill crushing delay (synthetic scenario)")]
NCR_T = {"PULP": ["Brix below specification ({:.1f} vs 14.0 min)", "Off-odour / early fermentation in {} of {} drums", "Foreign matter (fibre, seed fragments) above limit"],
         "SUGAR": ["ICUMSA colour above limit", "Moisture above 0.1% limit", "Lumps / caking in {} of {} bags"],
         "SLEEVE": ["Print registration shift beyond tolerance", "Reel splice defects ({} per reel)", "Poor seal strength / delamination in lab test"],
         "STRAW": ["Straw length variance beyond +/-2 mm", "Wrapper seal failure in {}% of sample", "Oversized diameter, jams applicator"],
         "CARTON": ["Compression strength below specification", "Print smear / mis-registration", "Dimension variance vs drawing"],
         "FILM": ["Film thickness variance", "Poor shrink / tunnel marks"],
         "CHEM": ["Assay below specification ({:.1f}% vs 99.5% min)", "CoA missing or batch number mismatch", "Moisture / lumps in packaging"],
         "FLAV": ["Aroma profile deviation from approved standard", "Strength deviation vs reference ({:.1f}%)"],
         "MRO": ["Dimensional mismatch vs OEM drawing", "Wrong part number delivered", "Suspected non-OEM / unmarked part", "Damaged in transit", "Early wear within warranty"],
         "IND": ["Concentration outside specification ({:.1f}%)", "Leaking containers on arrival", "Short-dated material"],
         "LOG": ["Pallets without ISPM-15 stamp", "Film gauge below specification", "Out-of-size pallets"]}
RESP_T = ["Root cause identified as {}; containment and replacement offered", "Supplier lab confirms deviation; batch quarantined at source", "Supplier disputes finding; requests joint re-test", "Corrective action issued; 8D report attached",
          "Process drift at supplier line corrected; additional checks added"]
CA_T = ["Increase incoming sampling for next 3 lots", "Supplier to add in-line check and share CoA per lot", "Tooling / calibration corrected at supplier site", "Packing method revised to avoid transit damage", "Supplier audit scheduled; interim 100% inspection"]


def ncr_family(m):
    n = mm.loc[m, "material_name"]
    if m.startswith("RM-003"): return "PULP"
    if m.startswith("RM-002"): return "SUGAR"
    if m == "PK-001": return "SLEEVE"
    if m == "PK-002": return "STRAW"
    if m == "PK-003": return "CARTON"
    if m == "PK-004": return "FILM"
    if m in ("RM-004", "RM-005", "RM-005A"): return "CHEM"
    if m in ("RM-006", "RM-007", "RM-007A"): return "FLAV"
    if m.startswith("MRO"): return "MRO"
    if m.startswith("IC"): return "IND"
    if m.startswith("LG"): return "LOG"
    return "MRO"


shipments, grn_h, grn_l, qi, ncr, comm = [], [], [], [], [], []
n_ship = n_grn = n_qi = n_ncr = n_comm = 0
GRNB = {}          # (supplier, site, date) -> header id
GLC = {}
DEF_MULT = 1.0
ev_by_sup = {}
for e in DISRUPT: ev_by_sup.setdefault(e[1], []).append(e)


def disruption_days(s, d):
    extra = 0; flag = None
    for key in (s, "IMPORT" if SUP_PARAM[s]["local_import"] == "IMPORT" else None):
        for e in ev_by_sup.get(key, []) if key else []:
            if e[2] <= d <= e[3] and rng.random() < 0.85:
                extra = max(extra, e[4]); flag = e[0]
    return extra, flag


def add_comm(typ, ref, d, direction, sender, subject, body, sent):
    global n_comm
    n_comm += 1
    comm.append(dict(comm_id=f"COM-{n_comm:06d}", related_type=typ, related_id=ref, comm_date=D(d), direction=direction, channel=["EMAIL", "PORTAL", "PHONE_LOG"][int(rng.choice(3, p=[.7, .2, .1]))],
                     sender_role=sender, subject=subject, body_summary=body, sentiment=sent, provenance_tag=SYN))


for l in lines:
    s, m = l["supplier"], l["material_id"]; sp = SUP_PARAM[s]; imp = sp["local_import"] == "IMPORT"; svc = mm.loc[m, "material_type"] == "Outsourced Service"
    l["disruption_flag"] = None; l["delay_days"] = None; l["shipments"] = []
    if l["cancel"]: l["status"] = "CANCELLED"; continue
    # delivery timing
    extra, ev = disruption_days(s, l["promised"])
    if rng.random() < sp["on_time_probability"]: dly = -int(rng.integers(0, 3))
    else: dly = 1 + int(rng.exponential(9 if imp else 4))
    dly = min(dly + extra, 60); l["disruption_flag"] = ev; l["delay_days"] = dly
    arrival = l["promised"] + timedelta(days=dly)
    if arrival.weekday() == 6: arrival += timedelta(days=-1 if dly <= 0 else 1)
    split = rng.random() < (0.12 if imp else 0.07) and not svc and l["qty"] >= 2 * float(mm.loc[m, "moq"]) * 0.5
    nsh = 1 if not split else int(rng.choice([2, 3], p=[.75, .25]))
    fr = rng.dirichlet(np.full(nsh, 4.0)) if nsh > 1 else np.array([1.0])
    short_event = rng.random() < sp["short_ship_rate"] * 6 and not svc
    tot_ship = 0.0
    for k in range(nsh):
        qk = l["qty"] * fr[k]
        qk = round(qk, 2) if l["qty"] < 100 else float(round(qk))
        if k == nsh - 1: qk = round(l["qty"] - tot_ship, 2)
        if short_event and k == nsh - 1: qk = round(qk * (1 - float(rng.uniform(0.01, 0.06))), 2)
        tot_ship += qk
        a_k = snap(arrival + timedelta(days=int(rng.integers(2, 8)) * k)) if k else arrival
        if svc:
            ship_d = a_k - timedelta(days=0); transit = 0; clear = 0
        elif imp:
            transit = int(rng.integers(18, 36)); clear = int(rng.integers(3, 9)); ship_d = a_k - timedelta(days=transit + clear)
        else:
            transit = int(rng.integers(1, 3)); clear = 0; ship_d = a_k - timedelta(days=transit)
        ship_d = max(ship_d, l["po_issue_d"] + timedelta(days=1)) if not svc else max(ship_d, l["po_issue_d"])
        if ship_d > a_k: a_k = ship_d
        n_ship += 1; sid = f"ASN-{n_ship:06d}"
        sh = dict(asn_id=sid, po_line_id=l["po_line_id"], po_id=l["po_id"], supplier_id=s, shipment_seq=k + 1, shipped_qty=qk, uom=BASE_UOM(m), ship_date=D(ship_d), eta_date=D(l["promised"] if k == 0 else l["promised"] + timedelta(days=7 * k)),
                  actual_arrival_date=D(a_k) if a_k <= AS_OF else None, transport_mode="SERVICE" if svc else ("SEA_FREIGHT" if imp else "ROAD"), carrier_ref=f"CRR-{int(rng.integers(1000, 9999))}",
                  bill_of_lading_no=f"BL-{int(rng.integers(100000, 999999))}" if imp else None, customs_clearance_days=clear if imp else None, lot_batch_no=f"LOT-{s[-3:]}-{ship_d:%y%m%d}-{k + 1}",
                  pallets_or_packages=max(1, int(round(qk / max(float(mm.loc[m, "moq"]), 1)))), asn_status=None, provenance_tag=SYN)
        if ship_d > AS_OF:
            continue                                                    # not yet shipped, no ASN document
        sh["asn_status"] = "DELIVERED" if a_k <= AS_OF else "IN_TRANSIT"
        shipments.append(sh); l["shipments"].append((sid, qk, a_k, ship_d))
    # GRN lines for delivered shipments
    cum_acc = 0.0
    for (sid, qk, a_k, ship_d) in l["shipments"]:
        if a_k > AS_OF: continue
        gdate = a_k if rng.random() < 0.9 else snap(a_k + timedelta(days=1))
        if gdate > AS_OF: gdate = a_k
        short = (rng.random() < 0.015) and not svc
        recv = round(qk * (1 - (float(rng.uniform(0.005, 0.03)) if short else 0)), 2)
        key = (s, l["site"], gdate)
        if key not in GRNB:
            n_grn += 1; hid = f"GRN-{n_grn:06d}"; GRNB[key] = hid
            grn_h.append(dict(grn_id=hid, supplier_id=s, site_id=l["site"], grn_date=D(gdate), grn_type="SERVICE_ENTRY" if svc else "GOODS_RECEIPT", received_by=pick_user("Warehouse Supervisor"),
                              delivery_note_no=f"DN-{int(rng.integers(10000, 99999))}", storage_location="WH-RM" if m.startswith(("RM", "PK")) else "WH-STORES", posting_status="POSTED", provenance_tag=SYN))
        hid = GRNB[key]; GLC[hid] = GLC.get(hid, 0) + 1; gl_id = f"{hid}-{GLC[hid]}"
        # quality inspection (goods only)
        rej = 0.0; acc = recv; pend = 0.0; insp_date = None; qi_id = None; ncr_id = None
        if not svc:
            insp_date = snap(gdate + timedelta(days=int(rng.integers(0, 3))))
            if insp_date > AS_OF:
                pend = recv; acc = 0.0
            else:
                p_def = min(0.5, sp["defect_rate"] * 12 * DEF_MULT)
                if rng.random() < p_def:
                    rej = round(recv * (1.0 if rng.random() < 0.06 else float(rng.uniform(0.02, 0.25))), 2); acc = round(recv - rej, 2)
                n_qi += 1; qi_id = f"QI-{n_qi:06d}"
                sample = max(1, int(min(recv, 20 + 0.01 * recv)))
                qi.append(dict(inspection_id=qi_id, grn_line_id=gl_id, po_line_id=l["po_line_id"], material_id=m, inspection_date=D(insp_date), inspector_id=pick_user("QA Manager"), inspection_type="INCOMING_RM" if m.startswith(("RM", "PK")) else "INCOMING_MRO",
                               sample_size=sample, defects_found=int(round(sample * rej / max(recv, 1) * (1 + rng.random()))) if rej > 0 else 0, defect_rate_pct=round(100 * rej / recv, 3) if recv else 0, received_qty=recv, accepted_qty=acc, rejected_qty=rej,
                               inspection_result="REJECT_LOT" if rej >= recv and recv > 0 else ("PARTIAL_ACCEPT" if rej > 0 else "ACCEPT"), coa_verified_flag=int(m.startswith(("RM", "IC"))), provenance_tag=SYN))
                if rej > 0:
                    n_ncr += 1; ncr_id = f"NCR-{n_ncr:06d}"; fam = ncr_family(m)
                    t = NCR_T[fam][int(rng.integers(len(NCR_T[fam])))]
                    try: narr = t.format(*([float(rng.uniform(10.5, 13.8)) if "Brix" in t else float(rng.uniform(97, 99.3)) if "Assay" in t else float(rng.uniform(1, 4)) if "{:.1f}" in t else int(rng.integers(2, 9))] if "{" in t else []), *([int(rng.integers(20, 60))] if t.count("{}") == 2 else []))
                    except Exception: narr = t
                    if "{" in narr: narr = t.replace("{:.1f}", "x").replace("{}", "n")
                    informed = snap(insp_date + timedelta(days=int(rng.integers(0, 3)))); ack = informed + timedelta(days=max(0, int(rng.exponential(max(sp["ncr_response_days_mean"] / 3, 0.5)))))
                    resp = informed + timedelta(days=max(1, int(rng.exponential(sp["ncr_response_days_mean"]) + 1)))
                    res = resp + timedelta(days=int(rng.integers(2, 16)))
                    st = "CLOSED" if res <= AS_OF else ("AWAITING_CORRECTIVE_ACTION" if resp <= AS_OF else ("AWAITING_RESPONSE" if informed <= AS_OF else "OPEN"))
                    ncr.append(dict(ncr_id=ncr_id, inspection_id=qi_id, po_line_id=l["po_line_id"], supplier_id=s, material_id=m, raised_date=D(insp_date), defect_category=fam, defect_narrative=narr,
                                    severity="MAJOR" if rej / recv > 0.15 else "MINOR", rejected_qty=rej, supplier_informed_date=D(informed) if informed <= AS_OF else None,
                                    supplier_ack_date=D(ack) if ack <= AS_OF else None, supplier_response_date=D(resp) if resp <= AS_OF else None,
                                    supplier_response_narrative=RESP_T[int(rng.integers(len(RESP_T)))].format(["worn tooling", "raw material variation", "process drift", "packing damage"][int(rng.integers(4))]) if resp <= AS_OF else None,
                                    corrective_action=CA_T[int(rng.integers(len(CA_T)))] if resp <= AS_OF else None, resolution_date=D(res) if res <= AS_OF else None,
                                    resolution_type=["CREDIT_NOTE", "REPLACEMENT", "CREDIT_NOTE", "RETURN_TO_VENDOR"][int(rng.integers(4))] if res <= AS_OF else None, status=st,
                                    days_to_respond=(resp - informed).days if resp <= AS_OF else None, days_to_resolve=(res - insp_date).days if res <= AS_OF else None, provenance_tag=SYN))
                    for typ, dd, direc, sndr, sub, body, sen in [("NCR", informed, "OUTBOUND", "QA Manager", f"NCR {ncr_id} raised", f"Defect notified: {narr}", "NEGATIVE"),
                                                                 ("NCR", ack, "INBOUND", "Supplier", f"Acknowledgement {ncr_id}", "Supplier acknowledges receipt of NCR", "NEUTRAL"),
                                                                 ("NCR", resp, "INBOUND", "Supplier", f"Response {ncr_id}", "Root cause and corrective action submitted", "NEUTRAL"),
                                                                 ("NCR", res, "OUTBOUND", "Procurement", f"Closure {ncr_id}", "NCR closed; credit/replacement agreed", "POSITIVE")]:
                        if dd <= AS_OF: add_comm(typ, ncr_id, dd, direc, sndr, sub, body, sen)
        cum_acc += acc
        l.setdefault("grn_rows", []).append(gl_id)
        grn_l.append(dict(grn_line_id=gl_id, grn_id=hid, po_line_id=l["po_line_id"], asn_id=sid, material_id=m, received_qty=recv, accepted_qty=acc, rejected_qty=rej, pending_inspection_qty=pend, uom=BASE_UOM(m),
                          lot_batch_no=f"LOT-{s[-3:]}-{ship_d:%y%m%d}", expiry_date=D(gdate + timedelta(days=int(mm.loc[m, "shelf_life_days"]))) if pd.notna(mm.loc[m, "shelf_life_days"]) else None, inspection_id=qi_id, ncr_id=ncr_id,
                          grn_date=D(gdate), days_vs_promised=(gdate - l["promised"]).days, unit_price_at_po_ccy=round(l["price_ccy"], 4), customs_duty_est_PKR=round(recv * l["price_pkr"] * 0.05, 2) if imp and not svc else None,
                          provenance_tag=SYN))
        l.setdefault("grn_dates", []).append(gdate)
    # chasing comms for late lines
    if l["delay_days"] is not None and l["delay_days"] >= 6 and rng.random() < 0.6:
        cd = l["promised"] + timedelta(days=int(rng.integers(1, 4)))
        if cd <= AS_OF: add_comm("PO_LINE", l["po_line_id"], cd, "OUTBOUND", "Buyer", "Expedite request", f"Delivery overdue by {l['delay_days']} days; please confirm new date", "NEGATIVE")
        if cd + timedelta(days=1) <= AS_OF: add_comm("PO_LINE", l["po_line_id"], cd + timedelta(days=1), "INBOUND", "Supplier", "Revised delivery date", "Supplier confirms revised ETA", "NEUTRAL")
    got = sum(r["received_qty"] for r in grn_l[-len(l.get("grn_rows", [])):]) if l.get("grn_rows") else 0.0
    nrec = len(l.get("grn_rows", []))
    l["recv_total"] = got
    if nrec == 0: l["status"] = "OPEN"
    elif l["shipments"] and all(x[2] <= AS_OF for x in l["shipments"]) and len(l["shipments"]) == nsh: l["status"] = "CLOSED" if got >= l["qty"] * 0.97 else "CLOSED_SHORT"
    else: l["status"] = "PARTIAL"

grn_df = pd.DataFrame(grn_l)

# ============================================================================ invoices, three-way match, credit/debit notes
inv_h, inv_l, mx, cn = [], [], [], []
n_inv = n_il = n_mx = n_cn = 0
byline = {l["po_line_id"]: l for l in lines}
INVB = {}
glrows = {r["grn_line_id"]: r for r in grn_l}
gh_date = {r["grn_id"]: r for r in grn_h}
inv_lines_by_invoice = {}
cand = sorted([(r, byline[r["po_line_id"]]) for r in grn_l if r["received_qty"] > 0], key=lambda x: (x[0]["grn_date"], x[0]["grn_line_id"]))
dup_n = 0
for g, l in cand:
    s, m = l["supplier"], l["material_id"]; sp = SUP_PARAM[s]; imp = sp["local_import"] == "IMPORT"
    gd = date.fromisoformat(g["grn_date"]); lag = int(rng.integers(0, 6)) if imp else int(rng.integers(0, 11))
    inv_d = snap(gd + timedelta(days=lag))
    insp = date.fromisoformat(qi[int(g["inspection_id"][3:]) - 1]["inspection_date"]) if g["inspection_id"] else None
    if inv_d > AS_OF: continue
    expected_qty = g["accepted_qty"] if (insp is not None and insp <= inv_d) else g["received_qty"]
    bills_shipped = (g["rejected_qty"] > 0 and rng.random() < 0.65)        # supplier bills what it shipped, not what was accepted
    bill_qty = g["received_qty"] if bills_shipped or g["rejected_qty"] == 0 else g["accepted_qty"]
    if bill_qty <= 0: continue
    price_err = 0.0
    if rng.random() < sp["invoice_error_rate"] * 0.9: price_err = float(rng.uniform(0.012, 0.06)) * (1 if rng.random() < 0.85 else -1)
    inv_price_ccy = l["price_ccy"] * (1 + price_err)
    agreed = l["agreed_disc_pct"]; real = agreed
    if agreed > 0 and rng.random() < 0.18: real = 0.0
    fx_i = FX[mi(inv_d)] if sp["currency"] == "USD" else 1.0
    gross = bill_qty * inv_price_ccy * fx_i
    disc = gross * real / 100
    tax_rate = l["tax_rate"]; tax_err = rng.random() < 0.012 and tax_rate > 0
    tax_amt = (gross - disc) * (tax_rate - 0.02 if tax_err else tax_rate)
    # header batching
    key = (s, inv_d, l["site"])
    if key not in INVB or len(inv_lines_by_invoice[INVB[key]]) >= 25:
        n_inv += 1; iid = f"INV-{n_inv:06d}"; INVB[key] = iid; inv_lines_by_invoice[iid] = []
        due = inv_d + timedelta(days=int(sp["payment_terms_days"]))
        inv_h.append(dict(invoice_id=iid, supplier_invoice_no=f"SI-{s[-3:]}-{int(rng.integers(100000, 999999))}", supplier_id=s, site_id=l["site"], invoice_date=D(inv_d), received_date=D(snap(inv_d + timedelta(days=int(rng.integers(0, 3))))),
                          currency=sp["currency"], fx_rate_at_invoice=round(fx_i, 4), payment_terms_days=int(sp["payment_terms_days"]), due_date=D(due), invoice_type="STANDARD", status="POSTED", duplicate_flag=0,
                          total_gross_PKR=0.0, total_discount_PKR=0.0, total_tax_PKR=0.0, total_invoice_PKR=0.0, provenance_tag=SYN))
    iid = INVB[key]; n_il += 1; ilid = f"{iid}-{len(inv_lines_by_invoice[iid]) + 1}"
    inv_lines_by_invoice[iid].append(ilid)
    dup = rng.random() < 0.002
    inv_l.append(dict(invoice_line_id=ilid, invoice_id=iid, grn_line_id=g["grn_line_id"], po_line_id=l["po_line_id"], material_id=m, billed_qty=round(bill_qty, 2), uom=BASE_UOM(m), unit_price_ccy=round(inv_price_ccy, 4),
                      po_unit_price_ccy=round(l["price_ccy"], 4), fx_rate=round(fx_i, 4), gross_amount_PKR=round(gross, 2), agreed_discount_pct=round(agreed, 3), realised_discount_pct=round(real, 3),
                      discount_amount_PKR=round(disc, 2), tax_rate=round(tax_rate - (0.02 if tax_err else 0), 4), tax_amount_PKR=round(tax_amt, 2), net_amount_PKR=round(gross - disc + tax_amt, 2), expected_qty_at_match=round(expected_qty, 2),
                      duplicate_flag=0, provenance_tag=SYN))
    if dup:
        dup_n += 1; n_inv += 1; did = f"INV-{n_inv:06d}"; INVB[("DUP", did)] = did
        h0 = inv_h[[h["invoice_id"] for h in inv_h].index(iid)]
        inv_h.append({**h0, "invoice_id": did, "supplier_invoice_no": h0["supplier_invoice_no"], "invoice_date": D(snap(inv_d + timedelta(days=int(rng.integers(2, 9))))), "status": "BLOCKED_DUPLICATE", "duplicate_flag": 1,
                      "total_gross_PKR": 0.0, "total_discount_PKR": 0.0, "total_tax_PKR": 0.0, "total_invoice_PKR": 0.0})
        n_il += 1; dl = f"{did}-1"; inv_lines_by_invoice[did] = [dl]
        inv_l.append({**inv_l[-1], "invoice_line_id": dl, "invoice_id": did, "duplicate_flag": 1})
invl_df = pd.DataFrame(inv_l)
hdr_idx = {h["invoice_id"]: h for h in inv_h}
agg = invl_df.groupby("invoice_id").agg(g=("gross_amount_PKR", "sum"), d=("discount_amount_PKR", "sum"), t=("tax_amount_PKR", "sum"), n=("net_amount_PKR", "sum"))
for iid, r in agg.iterrows():
    hdr_idx[iid].update(total_gross_PKR=round(r.g, 2), total_discount_PKR=round(r.d, 2), total_tax_PKR=round(r.t, 2), total_invoice_PKR=round(r.n, 2))

# ---- three-way match exceptions
EXC_TOL_PRICE, EXC_TOL_QTY = 0.005, 0.01
ilx = {r["invoice_line_id"]: r for r in inv_l}
cn_by_invoice = {}
for r in inv_l:
    if r["duplicate_flag"]:
        n_mx += 1
        mx.append(dict(exception_id=f"MX-{n_mx:06d}", invoice_line_id=r["invoice_line_id"], invoice_id=r["invoice_id"], po_line_id=r["po_line_id"], exception_type="DUPLICATE_INVOICE", detected_date=hdr_idx[r["invoice_id"]]["invoice_date"],
                       po_value_ccy=None, invoice_value_ccy=None, variance_qty=None, variance_amount_PKR=r["net_amount_PKR"], held_amount_PKR=r["net_amount_PKR"], resolution_action="BLOCKED_NOT_PAID", resolved_date=hdr_idx[r["invoice_id"]]["invoice_date"],
                       resolution_days=0, status="CLOSED", owner_id=pick_user("Finance Controller"), provenance_tag=SYN)); continue
    l = byline[r["po_line_id"]]; inv_d = date.fromisoformat(hdr_idx[r["invoice_id"]]["invoice_date"]); sp = SUP_PARAM[l["supplier"]]
    found = []
    qd = r["billed_qty"] - r["expected_qty_at_match"]
    if qd > EXC_TOL_QTY * max(r["expected_qty_at_match"], 1e-9): found.append(("QTY_BILLED_GT_ACCEPTED", qd, r["net_amount_PKR"] * min(qd, r["billed_qty"]) / r["billed_qty"], 0.92))
    pdv = (r["unit_price_ccy"] - r["po_unit_price_ccy"]) / r["po_unit_price_ccy"]
    if abs(pdv) > EXC_TOL_PRICE: found.append(("PRICE_VARIANCE_MAJOR" if abs(pdv) > 0.02 else "PRICE_VARIANCE_MINOR", pdv, (r["unit_price_ccy"] - r["po_unit_price_ccy"]) * r["billed_qty"] * r["fx_rate"] * (1 - r["realised_discount_pct"] / 100) * (1 + l["tax_rate"]), 0.7 if abs(pdv) > 0.02 else 0.25))
    if r["agreed_discount_pct"] - r["realised_discount_pct"] > 0.05: found.append(("DISCOUNT_NOT_APPLIED", r["agreed_discount_pct"] - r["realised_discount_pct"], r["billed_qty"] * r["unit_price_ccy"] * r["fx_rate"] * (r["agreed_discount_pct"] - r["realised_discount_pct"]) / 100 * (1 + l["tax_rate"]), 0.55))
    if abs(r["tax_rate"] - l["tax_rate"]) > 0.001: found.append(("TAX_MISMATCH", r["tax_rate"] - l["tax_rate"], (l["tax_rate"] - r["tax_rate"]) * (r["gross_amount_PKR"] - r["discount_amount_PKR"]), 0.9))
    for typ, var, amt, p_recover in found:
        n_mx += 1
        det = snap(inv_d + timedelta(days=int(rng.integers(0, 3))))
        minor = typ == "PRICE_VARIANCE_MINOR" and abs(amt) < 5000
        recovered = (rng.random() < p_recover) and not minor
        res_d = snap(det + timedelta(days=int(rng.integers(5, 46)))) if not minor else det
        status = "CLOSED" if res_d <= AS_OF else "OPEN"
        action = "APPROVED_WITH_VARIANCE" if (minor or (not recovered and res_d <= AS_OF)) else ("CREDIT_NOTE_REQUESTED" if recovered else "PENDING")
        held = 0.0 if minor else abs(round(amt, 2))
        mx.append(dict(exception_id=f"MX-{n_mx:06d}", invoice_line_id=r["invoice_line_id"], invoice_id=r["invoice_id"], po_line_id=r["po_line_id"], exception_type=typ, detected_date=D(det),
                       po_value_ccy=round(r["po_unit_price_ccy"] * r["expected_qty_at_match"], 2), invoice_value_ccy=round(r["unit_price_ccy"] * r["billed_qty"], 2), variance_qty=round(qd, 2) if "QTY" in typ else None,
                       variance_amount_PKR=round(amt, 2), held_amount_PKR=held, resolution_action=action, resolved_date=D(res_d) if res_d <= AS_OF else None, resolution_days=(res_d - det).days if res_d <= AS_OF else None,
                       status=status, owner_id=pick_user("Finance Controller"), provenance_tag=SYN))
        if recovered and res_d <= AS_OF and amt > 0:
            amt = min(amt, r["net_amount_PKR"] - sum(c_["total_PKR"] for c_ in cn if c_["invoice_line_id"] == r["invoice_line_id"] and c_["note_type"] == "CREDIT"))
            if amt <= 0: continue
            n_cn += 1
            reason = {"QTY_BILLED_GT_ACCEPTED": "REJECTED_GOODS", "DISCOUNT_NOT_APPLIED": "DISCOUNT_RECOVERY", "TAX_MISMATCH": "TAX_CORRECTION"}.get(typ, "PRICE_CORRECTION")
            ex_tax = amt / (1 + l["tax_rate"]) if typ != "TAX_MISMATCH" else amt
            cn.append(dict(note_id=f"CDN-{n_cn:06d}", note_type="CREDIT", supplier_id=l["supplier"], invoice_id=r["invoice_id"], invoice_line_id=r["invoice_line_id"], exception_id=f"MX-{n_mx:06d}", po_line_id=r["po_line_id"],
                           note_date=D(res_d), reason_code=reason, amount_ex_tax_PKR=round(ex_tax, 2), tax_PKR=round(amt - ex_tax, 2), total_PKR=round(amt, 2), status="ISSUED", applied_to_payment_flag=0, provenance_tag=SYN))
            cn_by_invoice.setdefault(r["invoice_id"], []).append(cn[-1])
# ncr credit notes for rejected goods already billed (when NCR resolution is credit and not already credited via match exception)
credited_lines = {c["invoice_line_id"] for c in cn if c["reason_code"] == "REJECTED_GOODS"}
for r in inv_l:
    if r["duplicate_flag"]: continue
    g = glrows[r["grn_line_id"]]
    if g["ncr_id"] and r["invoice_line_id"] not in credited_lines and r["billed_qty"] > g["accepted_qty"] + 1e-9:
        pass                                          # already captured as QTY_BILLED_GT_ACCEPTED where applicable
# debit notes (supplier under-billed): small share of lines
for r in inv_l:
    if r["duplicate_flag"] or rng.random() > 0.004: continue
    l = byline[r["po_line_id"]]; inv_d = date.fromisoformat(hdr_idx[r["invoice_id"]]["invoice_date"]); dd = snap(inv_d + timedelta(days=int(rng.integers(8, 40))))
    if dd > AS_OF: continue
    amt = r["gross_amount_PKR"] * float(rng.uniform(0.01, 0.04)) * (1 + l["tax_rate"]); n_cn += 1
    cn.append(dict(note_id=f"CDN-{n_cn:06d}", note_type="DEBIT", supplier_id=l["supplier"], invoice_id=r["invoice_id"], invoice_line_id=r["invoice_line_id"], exception_id=None, po_line_id=r["po_line_id"], note_date=D(dd),
                   reason_code="UNDERBILLING_CORRECTION", amount_ex_tax_PKR=round(amt / (1 + l["tax_rate"]), 2), tax_PKR=round(amt - amt / (1 + l["tax_rate"]), 2), total_PKR=round(amt, 2), status="ISSUED", applied_to_payment_flag=0, provenance_tag=SYN))
    cn_by_invoice.setdefault(r["invoice_id"], []).append(cn[-1])
# supplier price / payment queries
for e in mx[:: 9]:
    d0 = date.fromisoformat(e["detected_date"])
    add_comm("INVOICE_EXCEPTION", e["exception_id"], d0, "OUTBOUND", "Accounts Payable", f"Query on {e['exception_type']}", "AP requests corrected invoice or credit note", "NEGATIVE")

# ============================================================================ payments
mx_by_inv = {}
for e in mx:
    mx_by_inv.setdefault(e["invoice_id"], []).append(e)
pay_h, pay_a = [], []
n_pay = n_pa = 0
PAYB = {}
CNH = {}
for h in inv_h:
    if h["duplicate_flag"]: h["net_due_PKR"] = 0.0; h["paid_PKR"] = 0.0; continue
    iid = h["invoice_id"]; total = h["total_invoice_PKR"]
    inv_d = date.fromisoformat(h["invoice_date"]); due = date.fromisoformat(h["due_date"]); sp = SUP_PARAM[h["supplier_id"]]
    credits = cn_by_invoice.get(iid, [])
    exs = [e for e in mx_by_inv.get(iid, []) if e["held_amount_PKR"] > 0 and e["exception_type"] != "DUPLICATE_INVOICE"]
    late = rng.random() > 0.80
    pay1 = snap(due + timedelta(days=int(rng.integers(3, 31)) if late else int(rng.integers(-3, 4))))
    pay1 = max(pay1, inv_d + timedelta(days=1))
    def held_at(d): return sum(e["held_amount_PKR"] for e in exs if (e["resolved_date"] is None or date.fromisoformat(e["resolved_date"]) > d))
    def credits_at(d): return sum((c["total_PKR"] if c["note_type"] == "CREDIT" else -c["total_PKR"]) for c in credits if date.fromisoformat(c["note_date"]) <= d)
    net_due_final = total - credits_at(AS_OF)
    h["net_due_PKR"] = round(net_due_final, 2)
    partial_choice = rng.random() < 0.05 and not exs                          # voluntary instalment
    schedule = []
    if pay1 <= AS_OF:
        amt1 = total - held_at(pay1) - credits_at(pay1) if not partial_choice else (total - credits_at(pay1)) * 0.6
        amt1 = max(0.0, round(amt1, 2))
        if amt1 > 0: schedule.append((pay1, amt1))
        paid = amt1
        resid = round(net_due_final - paid, 2)
        if resid > 0.5:
            unresolved = [e for e in exs if e["resolved_date"] is None]
            if partial_choice: d2 = snap(pay1 + timedelta(days=int(rng.integers(7, 26))))
            elif exs and not unresolved: d2 = snap(max(date.fromisoformat(e["resolved_date"]) for e in exs) + timedelta(days=int(rng.integers(3, 16))))
            else: d2 = None
            if d2 and d2 <= AS_OF and not (unresolved and not partial_choice):
                amt2 = round(total - credits_at(d2) - paid, 2)
                if amt2 > 0.5: schedule.append((d2, amt2)); paid += amt2
        h["paid_PKR"] = round(paid, 2)
    else:
        h["paid_PKR"] = 0.0
    for (pd_, amt) in schedule:
        key = (h["supplier_id"], pd_)
        if key not in PAYB:
            n_pay += 1; pid = f"PAY-{n_pay:06d}"; PAYB[key] = pid
            fxp = FX[mi(pd_)] if sp["currency"] == "USD" else 1.0
            pay_h.append(dict(payment_id=pid, supplier_id=h["supplier_id"], payment_date=D(pd_), payment_method="TT_SWIFT" if sp["currency"] == "USD" else ("RTGS" if rng.random() < 0.8 else "CHEQUE"), currency="PKR",
                              fx_rate_at_payment=round(fxp, 4), bank_reference=f"BNK-{int(rng.integers(10000000, 99999999))}", payment_run_id=f"RUN-{pd_:%Y%m%d}", status="CLEARED", total_cash_PKR=0.0, provenance_tag=SYN))
        pid = PAYB[key]; n_pa += 1
        fxi = h["fx_rate_at_invoice"]; fxp = FX[mi(pd_)] if sp["currency"] == "USD" else 1.0
        cash = amt * (fxp / fxi if sp["currency"] == "USD" else 1.0)
        pay_a.append(dict(allocation_id=f"PAL-{n_pa:07d}", payment_id=pid, invoice_id=iid, allocation_date=D(pd_), allocated_amount_PKR_at_invoice_fx=round(amt, 2), invoice_fx=fxi, payment_fx=round(fxp, 4), cash_PKR=round(cash, 2),
                          fx_variance_PKR=round(cash - amt, 2), days_vs_due=(pd_ - due).days, allocation_type="FULL" if abs(amt - net_due_final) < 1 else "PARTIAL", provenance_tag=SYN))
paya = pd.DataFrame(pay_a); cash = paya.groupby("payment_id").cash_PKR.sum()
for p in pay_h: p["total_cash_PKR"] = round(float(cash.get(p["payment_id"], 0)), 2)
# payment status chatter for overdue
for h in inv_h:
    if not h["duplicate_flag"] and date.fromisoformat(h["due_date"]) < AS_OF and h["paid_PKR"] + 1 < h["net_due_PKR"] and rng.random() < 0.15:
        add_comm("INVOICE", h["invoice_id"], min(AS_OF, date.fromisoformat(h["due_date"]) + timedelta(days=int(rng.integers(5, 20)))), "INBOUND", "Supplier", "Payment status enquiry", "Supplier asks for payment date of overdue invoice", "NEGATIVE")

# ============================================================================ master tables, PO line table and fact table
po_line_rows = []
for l in lines:
    m = l["material_id"]
    po_line_rows.append(dict(po_line_id=l["po_line_id"], po_id=l["po_id"], line_no=int(l["po_line_id"].split("-L")[1]), pr_line_id=l["pr_line_id"], material_id=m, bom_version="1.1" if m in bom.index else None, contract_id=l["contract"], rfq_id=l.get("rfq_id"),
                             sourcing_method=l["method"], ordered_qty=l["qty"], uom=BASE_UOM(m), unit_price_ccy=round(l["price_ccy"], 4), currency=l["ccy"], fx_rate_at_po=round(l["fx_po"], 4), unit_price_PKR=round(l["price_pkr"], 4),
                             standard_price_PKR=l["std_pkr"], agreed_volume_discount_pct=round(l["agreed_disc_pct"], 3), tax_rate=l["tax_rate"], line_net_value_PKR=round(l["net_value_pkr"], 2), required_by_date=D(l["need_date"]),
                             promised_date=D(l["promised"]), quoted_lead_time_days=l["lead"], off_contract_flag=l["off_contract_flag"], criticality=mm.loc[m, "criticality"], ship_to_site=l["site"], line_status=l["status"],
                             cancel_date=D(l["cancel_date"]), provenance_tag=SYN))
pol = pd.DataFrame(po_line_rows)
# approvals per PO already built; materials_machines (one table, record_type)
mat_tbl = mm.reset_index().assign(record_type="MATERIAL")
mat_tbl["standard_price_2026_PKR"] = [std_price(x, 2026) if mm.loc[x, "purchasable"] == 1 else None for x in mat_tbl.material_id]
eq_tbl = eqm.rename(columns={"eq_id": "equipment_id"}).assign(record_type="EQUIPMENT")
materials_machines = pd.concat([mat_tbl, eq_tbl], ignore_index=True)
product_bom = pd.read_csv(f"{BOM_DIR}/bom_lines.csv").merge(pd.read_csv(f"{BOM_DIR}/product_master.csv")[["sku_id", "sku_name", "net_volume_ml", "packs_per_shipper", "shippers_per_pallet"]], left_on="parent_sku", right_on="sku_id", how="left")
supplier_master = sref.reset_index()
supplier_master["site_scope"] = "P01;P02"
supplier_master["onboarding_date"] = [D(START - timedelta(days=int(rng.integers(200, 2500)))) for _ in range(len(supplier_master))]
supplier_master["contact_role"] = "Key Account Manager"
supplier_master["risk_tier"] = np.where(supplier_master.sole_source_flag == 1, "HIGH", np.where(supplier_master.local_import == "IMPORT", "MEDIUM", "LOW"))
supplier_master["bank_country"] = np.where(supplier_master.local_import == "IMPORT", "FOREIGN", "PK")
fxdf = pd.DataFrame([dict(month=f"{2024 + (i // 12) if i >= 0 else 2023}-{(i % 12) + 1:02d}", month_index=i, usd_pkr=round(FX[i], 4), local_price_index=round(IDX_L[i], 5), usd_price_index=round(IDX_U[i], 5), provenance_tag="ASSUMED (low/base/high in assumptions_register)") for i in range(-3, 36)])
disr = pd.DataFrame([dict(event_id=e[0], supplier_scope=e[1], start_date=D(e[2]), end_date=D(e[3]), added_delay_days=e[4], description=e[5], provenance_tag="SYNTHETIC scenario event (not a real incident)") for e in DISRUPT])

# --- fact table: one row per PO line; every child aggregated BEFORE joining
f = pol.copy()
grn_df["grn_date_dt"] = pd.to_datetime(grn_df.grn_date)
ga = grn_df.groupby("po_line_id").agg(n_grn=("grn_line_id", "count"), first_grn_date=("grn_date", "min"), last_grn_date=("grn_date", "max"), received_qty=("received_qty", "sum"), accepted_qty=("accepted_qty", "sum"),
                                       rejected_qty=("rejected_qty", "sum"), pending_inspection_qty=("pending_inspection_qty", "sum")).reset_index()
nca = pd.DataFrame(ncr).groupby("po_line_id").agg(n_ncr=("ncr_id", "count"), ncr_open=("status", lambda x: int((x != "CLOSED").sum())), ncr_days_to_resolve=("days_to_resolve", "max")).reset_index() if ncr else pd.DataFrame(columns=["po_line_id"])
ia = invl_df[invl_df.duplicate_flag == 0].merge(pd.DataFrame(inv_h)[["invoice_id", "invoice_date", "due_date"]], on="invoice_id").groupby("po_line_id").agg(
    n_invoice_lines=("invoice_line_id", "count"), billed_qty=("billed_qty", "sum"), invoiced_gross_PKR=("gross_amount_PKR", "sum"), invoiced_discount_PKR=("discount_amount_PKR", "sum"), invoiced_tax_PKR=("tax_amount_PKR", "sum"),
    invoiced_total_PKR=("net_amount_PKR", "sum"), first_invoice_date=("invoice_date", "min"), last_due_date=("due_date", "max")).reset_index()
cdf = pd.DataFrame(cn)
ca = cdf.assign(sgn=np.where(cdf.note_type == "CREDIT", 1, -1)).assign(v=lambda x: x.total_PKR * x.sgn).groupby("po_line_id").v.sum().rename("credit_notes_net_PKR").reset_index() if len(cdf) else pd.DataFrame(columns=["po_line_id", "credit_notes_net_PKR"])
# payment per po line: allocate invoice-level paid amount to its lines pro rata to net invoice amount (documented allocation rule)
invtot = invl_df[invl_df.duplicate_flag == 0].groupby("invoice_id").net_amount_PKR.sum().rename("inv_tot")
hh = pd.DataFrame(inv_h).set_index("invoice_id")
il2 = invl_df[invl_df.duplicate_flag == 0].join(invtot, on="invoice_id").join(hh[["paid_PKR"]], on="invoice_id")
il2["paid_alloc_PKR"] = il2.paid_PKR * il2.net_amount_PKR / il2.inv_tot
pa = il2.groupby("po_line_id").paid_alloc_PKR.sum().reset_index()
mxa = pd.DataFrame(mx)
mxa = mxa[mxa.exception_type != "DUPLICATE_INVOICE"].groupby("po_line_id").agg(n_match_exceptions=("exception_id", "count"), exception_value_PKR=("variance_amount_PKR", "sum")).reset_index() if len(mx) else pd.DataFrame(columns=["po_line_id"])
for t in (ga, nca, ia, ca, pa, mxa): f = f.merge(t, on="po_line_id", how="left")
for c in ["n_grn", "received_qty", "accepted_qty", "rejected_qty", "pending_inspection_qty", "n_ncr", "ncr_open", "n_invoice_lines", "billed_qty", "invoiced_gross_PKR", "invoiced_discount_PKR", "invoiced_tax_PKR", "invoiced_total_PKR",
          "credit_notes_net_PKR", "paid_alloc_PKR", "n_match_exceptions", "exception_value_PKR"]:
    f[c] = f[c].fillna(0)
pr_idx = pd.DataFrame(pr_headers).set_index("pr_id"); po_idx = pd.DataFrame(po_headers).set_index("po_id")
f["supplier_id"] = f.po_id.map(po_idx.supplier_id); f["site_id"] = f.po_id.map(po_idx.site_id)
f["pr_created_date"] = f.pr_line_id.str.rsplit("-L", n=1).str[0].map(pr_idx.pr_created_date)
f["pr_approved_date"] = f.pr_line_id.str.rsplit("-L", n=1).str[0].map(pr_idx.pr_approved_date)
f["po_issue_date"] = f.po_id.map(po_idx.po_issue_date); f["po_approved_date"] = f.po_id.map(po_idx.po_approved_date)
f["supplier_local_import"] = f.supplier_id.map(sref.local_import); f["material_type"] = f.material_id.map(mm.material_type)
f["category_group"] = f.material_type.map({"Direct Material": "Direct materials", "Alternate": "Direct materials", "Alternate-Seasonal": "Direct materials", "Utility Input": "Direct materials", "Primary Pkg": "Packaging", "Secondary Pkg": "Packaging", "Indirect Consumable": "Indirect / MRO consumables",
                                          "MRO Consumable": "Indirect / MRO consumables", "MRO Spare": "MRO spares", "Outsourced Service": "Services", "Logistics Consumable": "Logistics packaging"})
f["ordered_value_net_PKR"] = f.line_net_value_PKR.where(f.line_status != "CANCELLED", 0.0)
f["committed_PKR"] = f.ordered_value_net_PKR * (1 + f.tax_rate)
f["standard_value_PKR"] = f.ordered_qty * f.standard_price_PKR
f["ppv_PKR"] = (f.unit_price_PKR - f.standard_price_PKR) * f.ordered_qty * (f.line_status != "CANCELLED")
f["negotiated_saving_PKR"] = [round(l["neg_saving_pkr"], 2) if not l["cancel"] else 0.0 for l in lines]
f["maverick_premium_PKR"] = [round(l["maverick_premium_pkr"], 2) if not l["cancel"] else 0.0 for l in lines]
f["on_time_flag"] = np.where(f.first_grn_date.notna(), (pd.to_datetime(f.last_grn_date) <= pd.to_datetime(f.promised_date)).astype(int), np.nan)
f["delivery_delay_days"] = (pd.to_datetime(f.last_grn_date) - pd.to_datetime(f.promised_date)).dt.days
f["in_full_flag"] = np.where(f.n_grn > 0, (f.received_qty >= f.ordered_qty * 0.98).astype(int), np.nan)
f["otif_flag"] = np.where(f.n_grn > 0, ((f.on_time_flag == 1) & (f.in_full_flag == 1)).astype(int), np.nan)
f["quality_accept_pct"] = np.where(f.received_qty > 0, 100 * f.accepted_qty / f.received_qty, np.nan)
f["open_order_qty"] = np.where(f.line_status.isin(["OPEN", "PARTIAL"]), (f.ordered_qty - f.received_qty).clip(lower=0), 0.0)
f["pr_to_po_cycle_days"] = (pd.to_datetime(f.po_issue_date) - pd.to_datetime(f.pr_created_date)).dt.days
f["po_created_date"] = f.po_id.map(po_idx.po_created_date)
f["po_approval_days"] = (pd.to_datetime(f.po_approved_date) - pd.to_datetime(f.po_created_date)).dt.days
f["leakage_missed_discount_PKR"] = 0.0
miss = invl_df[invl_df.duplicate_flag == 0].assign(v=lambda x: (x.agreed_discount_pct - x.realised_discount_pct) / 100 * x.billed_qty * x.unit_price_ccy * x.fx_rate).groupby("po_line_id").v.sum()
f["leakage_missed_discount_PKR"] = f.po_line_id.map(miss).fillna(0).clip(lower=0).round(2)
pv = invl_df[invl_df.duplicate_flag == 0].assign(v=lambda x: (x.unit_price_ccy - x.po_unit_price_ccy) * x.billed_qty * x.fx_rate).groupby("po_line_id").v.sum()
f["invoice_price_variance_PKR"] = f.po_line_id.map(pv).fillna(0).round(2)
f["net_invoiced_after_credits_PKR"] = (f.invoiced_total_PKR - f.credit_notes_net_PKR).round(2)
f["outstanding_PKR"] = (f.net_invoiced_after_credits_PKR - f.paid_alloc_PKR).round(2)
f["is_open_case"] = ((f.line_status.isin(["OPEN", "PARTIAL"])) | (f.outstanding_PKR > 1) | (f.ncr_open > 0)).astype(int)
f["grain"] = "one row per PO line (po_line_id)"
f["provenance_tag"] = "DERIVED from synthetic child tables (each child aggregated to PO-line level before joining)"
fact = f

# ============================================================================ write
def W(df, name): df.to_csv(f"{OUT}/{name}.csv", index=False)


W(pd.DataFrame(sites_dept), "company_sites_departments"); W(product_bom, "product_bom"); W(materials_machines, "materials_machines"); W(supplier_master, "supplier_master")
W(contracts_df, "contracts_price_agreements"); W(pd.DataFrame(pr_headers), "pr_headers"); W(pd.DataFrame(pr_lines), "pr_lines"); W(pd.DataFrame(pr_apps), "pr_approvals")
W(pd.DataFrame(rfq_rows).sort_values("rfq_id"), "rfq_events"); W(pd.DataFrame(bids_rows), "supplier_bids"); W(pd.DataFrame(bideval_rows), "bid_evaluations"); W(pd.DataFrame(award_rows), "sourcing_awards")
W(pd.DataFrame(po_headers), "po_headers"); W(pol, "po_lines"); W(pd.DataFrame(po_apps), "po_approval_history"); W(pd.DataFrame(shipments), "shipments_asn")
W(pd.DataFrame(grn_h), "grn_headers"); W(grn_df.drop(columns=["grn_date_dt"]), "grn_lines"); W(pd.DataFrame(qi), "quality_inspections"); W(pd.DataFrame(ncr), "ncr_cases"); W(pd.DataFrame(comm), "supplier_communications")
W(pd.DataFrame(inv_h), "invoice_headers"); W(invl_df, "invoice_lines"); W(pd.DataFrame(mx), "three_way_match_exceptions"); W(pd.DataFrame(cn), "credit_debit_notes")
W(pd.DataFrame(pay_h), "payment_headers"); W(paya, "payment_allocations"); W(fact, "p2p_po_line_fact")
W(consumption, "material_consumption_monthly"); W(fxdf, "fx_price_index_monthly"); W(disr, "supplier_disruption_events"); W(eml, "equipment_material_links")
print("PO lines", len(pol), "| PR lines", len(pr_lines), "| RFQ", len(rfq_rows), "| bids", len(bids_rows), "| POs", len(po_headers), "| ASN", len(shipments), "| GRN lines", len(grn_l), "| QI", len(qi), "| NCR", len(ncr),
      "| invoices", len(inv_h), "| inv lines", len(inv_l), "| exceptions", len(mx), "| notes", len(cn), "| payments", len(pay_h), "| allocations", len(pay_a), "| comms", len(comm))

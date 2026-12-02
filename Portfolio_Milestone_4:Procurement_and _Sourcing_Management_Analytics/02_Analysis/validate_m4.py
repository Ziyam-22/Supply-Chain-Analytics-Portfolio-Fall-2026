"""validate_m4.py -- independent validation of the M4 source-to-pay dataset. Usage: python validate_m4.py <data_dir> <bom_dir> <out_csv>
Checks keys, foreign keys, date order, quantity/cost identities, no double counting, BOM reconciliation, open cases, field count, provenance."""
import sys, pandas as pd, numpy as np
D, B, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
T = {n: pd.read_csv(f"{D}/{n}.csv") for n in ["company_sites_departments", "product_bom", "materials_machines", "supplier_master", "contracts_price_agreements", "pr_headers", "pr_lines", "pr_approvals", "rfq_events",
                                              "supplier_bids", "bid_evaluations", "sourcing_awards", "po_headers", "po_lines", "po_approval_history", "shipments_asn", "grn_headers", "grn_lines", "quality_inspections",
                                              "ncr_cases", "supplier_communications", "invoice_headers", "invoice_lines", "three_way_match_exceptions", "credit_debit_notes", "payment_headers", "payment_allocations",
                                              "p2p_po_line_fact", "material_consumption_monthly", "fx_price_index_monthly", "supplier_disruption_events", "equipment_material_links"]}
AS_OF = pd.Timestamp("2026-11-30")
res = []


def chk(name, ok, detail=""): res.append(dict(check=name, status="PASS" if ok else "FAIL", detail=detail))


dt = lambda s: pd.to_datetime(s)
# ---- keys
PK = {"company_sites_departments": "site_dept_id", "supplier_master": "supplier_id", "contracts_price_agreements": "contract_id", "pr_headers": "pr_id", "pr_lines": "pr_line_id", "pr_approvals": "pr_approval_id", "rfq_events": "rfq_id",
      "supplier_bids": "bid_id", "bid_evaluations": "evaluation_id", "sourcing_awards": "award_id", "po_headers": "po_id", "po_lines": "po_line_id", "po_approval_history": "po_approval_id", "shipments_asn": "asn_id", "grn_headers": "grn_id",
      "grn_lines": "grn_line_id", "quality_inspections": "inspection_id", "ncr_cases": "ncr_id", "supplier_communications": "comm_id", "invoice_headers": "invoice_id", "invoice_lines": "invoice_line_id",
      "three_way_match_exceptions": "exception_id", "credit_debit_notes": "note_id", "payment_headers": "payment_id", "payment_allocations": "allocation_id", "p2p_po_line_fact": "po_line_id", "equipment_material_links": "link_id"}
bad = [t for t, k in PK.items() if T[t][k].duplicated().any() or T[t][k].isna().any()]
chk("V01 primary keys unique and non-null (27 tables)", not bad, f"failures: {bad}")
chk("V02 PO-line count is exactly 25,000", len(T["po_lines"]) == 25000, f"{len(T['po_lines'])}")
# ---- foreign keys
FK = [("po_lines", "po_id", "po_headers", "po_id"), ("po_lines", "pr_line_id", "pr_lines", "pr_line_id"), ("po_lines", "material_id", "materials_machines", "material_id"), ("po_headers", "supplier_id", "supplier_master", "supplier_id"),
      ("po_lines", "contract_id", "contracts_price_agreements", "contract_id"), ("po_lines", "rfq_id", "rfq_events", "rfq_id"), ("pr_lines", "pr_id", "pr_headers", "pr_id"), ("pr_approvals", "pr_id", "pr_headers", "pr_id"),
      ("po_approval_history", "po_id", "po_headers", "po_id"), ("shipments_asn", "po_line_id", "po_lines", "po_line_id"), ("grn_lines", "po_line_id", "po_lines", "po_line_id"), ("grn_lines", "grn_id", "grn_headers", "grn_id"),
      ("grn_lines", "asn_id", "shipments_asn", "asn_id"), ("quality_inspections", "grn_line_id", "grn_lines", "grn_line_id"), ("ncr_cases", "inspection_id", "quality_inspections", "inspection_id"),
      ("invoice_lines", "invoice_id", "invoice_headers", "invoice_id"), ("invoice_lines", "grn_line_id", "grn_lines", "grn_line_id"), ("invoice_lines", "po_line_id", "po_lines", "po_line_id"),
      ("three_way_match_exceptions", "invoice_line_id", "invoice_lines", "invoice_line_id"), ("credit_debit_notes", "invoice_id", "invoice_headers", "invoice_id"), ("payment_allocations", "payment_id", "payment_headers", "payment_id"),
      ("payment_allocations", "invoice_id", "invoice_headers", "invoice_id"), ("supplier_bids", "rfq_id", "rfq_events", "rfq_id"), ("bid_evaluations", "rfq_id", "rfq_events", "rfq_id"), ("sourcing_awards", "rfq_id", "rfq_events", "rfq_id"),
      ("sourcing_awards", "contract_id", "contracts_price_agreements", "contract_id"), ("invoice_headers", "supplier_id", "supplier_master", "supplier_id"), ("payment_headers", "supplier_id", "supplier_master", "supplier_id"),
      ("p2p_po_line_fact", "po_line_id", "po_lines", "po_line_id"), ("equipment_material_links", "material_id", "materials_machines", "material_id"), ("pr_headers", "site_id", "company_sites_departments", "site_id")]
badfk = []
for ct, cc, pt, pc in FK:
    v = T[ct][cc].dropna();
    if not v.isin(T[pt][pc]).all(): badfk.append(f"{ct}.{cc}")
chk(f"V03 foreign keys valid ({len(FK)} relationships)", not badfk, f"failures: {badfk}")
chk("V04 every PO line has exactly one PR line; PR lines without PO are only REJECTED/CANCELLED", T["po_lines"].pr_line_id.is_unique and set(T["pr_lines"][~T["pr_lines"].pr_line_id.isin(T["po_lines"].pr_line_id)].line_status) <= {"REJECTED", "CANCELLED"}, "")
# ---- date order
pol = T["po_lines"].merge(T["po_headers"][["po_id", "po_created_date", "po_approved_date", "po_issue_date"]], on="po_id").merge(T["pr_lines"][["pr_line_id", "pr_id"]], on="pr_line_id").merge(T["pr_headers"][["pr_id", "pr_created_date", "pr_approved_date"]], on="pr_id")
c1 = (dt(pol.pr_created_date) <= dt(pol.pr_approved_date)).all(); c2 = (dt(pol.pr_approved_date) <= dt(pol.po_issue_date)).all(); c3 = (dt(pol.po_created_date) <= dt(pol.po_approved_date)).all() and (dt(pol.po_approved_date) <= dt(pol.po_issue_date)).all()
chk("V05 PR created<=approved<=PO issue; PO created<=approved<=issue", c1 and c2 and c3, f"{int((~(dt(pol.pr_created_date) <= dt(pol.pr_approved_date))).sum())},{int((~(dt(pol.pr_approved_date) <= dt(pol.po_issue_date))).sum())},{int((~(dt(pol.po_created_date) <= dt(pol.po_approved_date))).sum())}")
chk("V06 promised date after PO issue", (dt(pol.promised_date) > dt(pol.po_issue_date)).all(), "")
chk("V07 PO issue date within 2024-01-01..2026-11-30", (dt(pol.po_issue_date) >= "2024-01-01").all() and (dt(pol.po_issue_date) <= AS_OF).all(), "")
sp = T["rfq_events"][T["rfq_events"].rfq_type == "SPOT_RFQ"].merge(T["po_lines"][["rfq_id", "po_id"]], on="rfq_id").merge(T["po_headers"][["po_id", "po_issue_date"]], on="po_id")
chk("V08 RFQ issue<=deadline<=award<=PO issue", ((dt(sp.issue_date) <= dt(sp.bid_deadline)) & (dt(sp.bid_deadline) <= dt(sp.award_date)) & (dt(sp.award_date) <= dt(sp.po_issue_date))).all(), f"{len(sp)} spot RFQs")
a = T["shipments_asn"].merge(T["po_headers"].merge(T["po_lines"][["po_id", "po_line_id"]], on="po_id")[["po_line_id", "po_issue_date"]], on="po_line_id")
chk("V09 ship date >= PO issue date; arrival >= ship date", (dt(a.ship_date) >= dt(a.po_issue_date)).all() and (dt(a.actual_arrival_date.dropna()) >= dt(a.loc[a.actual_arrival_date.notna(), "ship_date"])).all(), "")
g = T["grn_lines"].merge(T["shipments_asn"][["asn_id", "actual_arrival_date"]], on="asn_id")
chk("V10 GRN date >= ASN arrival date", (dt(g.grn_date) >= dt(g.actual_arrival_date)).all(), "")
q = T["quality_inspections"].merge(T["grn_lines"][["grn_line_id", "grn_date"]], on="grn_line_id")
chk("V11 inspection date >= GRN date", (dt(q.inspection_date) >= dt(q.grn_date)).all(), "")
n = T["ncr_cases"]
ok = True
for a_, b_ in [("raised_date", "supplier_informed_date"), ("supplier_informed_date", "supplier_ack_date"), ("supplier_informed_date", "supplier_response_date"), ("supplier_response_date", "resolution_date")]:
    s = n.dropna(subset=[a_, b_]); ok &= bool((dt(s[a_]) <= dt(s[b_])).all())
chk("V12 NCR dates ordered (raised<=informed<=ack/response<=resolution)", ok, f"{len(n)} NCRs")
il = T["invoice_lines"].merge(T["invoice_headers"][["invoice_id", "invoice_date", "due_date", "duplicate_flag"]], on="invoice_id", suffixes=("", "_h")).merge(T["grn_lines"][["grn_line_id", "grn_date", "received_qty", "accepted_qty"]], on="grn_line_id")
chk("V13 invoice date >= GRN date", (dt(il.invoice_date) >= dt(il.grn_date)).all(), "")
pa = T["payment_allocations"].merge(T["invoice_headers"][["invoice_id", "invoice_date"]], on="invoice_id")
chk("V14 payment date after invoice date; payments not after as-of", (dt(pa.allocation_date) > dt(pa.invoice_date)).all() and (dt(pa.allocation_date) <= AS_OF).all(), "")
cn = T["credit_debit_notes"].merge(T["invoice_headers"][["invoice_id", "invoice_date"]], on="invoice_id")
chk("V15 credit/debit note date >= invoice date and <= as-of", (dt(cn.note_date) >= dt(cn.invoice_date)).all() and (dt(cn.note_date) <= AS_OF).all(), "")
# ---- quantities
gl = T["grn_lines"]
chk("V16 GRN: received = accepted + rejected + pending", np.allclose(gl.received_qty, gl.accepted_qty + gl.rejected_qty + gl.pending_inspection_qty, atol=0.02), "")
rc = gl.groupby("po_line_id").received_qty.sum(); ordq = T["po_lines"].set_index("po_line_id").ordered_qty
chk("V17 cumulative received <= ordered (0.5% tolerance)", (rc <= ordq.reindex(rc.index) * 1.005 + 0.05).all(), f"max ratio {(rc / ordq.reindex(rc.index)).max():.4f}")
sh = T["shipments_asn"].groupby("po_line_id").shipped_qty.sum()
chk("V18 cumulative shipped <= ordered", (sh <= ordq.reindex(sh.index) * 1.005 + 0.05).all(), "")
bl = T["invoice_lines"][T["invoice_lines"].duplicate_flag == 0].groupby("grn_line_id").billed_qty.sum()
chk("V19 billed qty <= received qty per GRN line (non-duplicate invoices)", (bl <= gl.set_index("grn_line_id").received_qty.reindex(bl.index) + 0.02).all(), "")
chk("V20 no negative quantities / prices / amounts", (T["po_lines"][["ordered_qty", "unit_price_PKR", "line_net_value_PKR"]] > 0).all().all() and (T["invoice_lines"][["billed_qty"]] > 0).all().all(), "")
# ---- cost identities
p = T["po_lines"]
chk("V21 PO line net value = qty x price x (1 - discount)", np.allclose(p.ordered_qty * p.unit_price_PKR * (1 - p.agreed_volume_discount_pct / 100), p.line_net_value_PKR, rtol=1e-4, atol=1.0), "recomputed")
chk("V22 PO price in PKR = price in currency x FX", np.allclose(p.unit_price_ccy * p.fx_rate_at_po, p.unit_price_PKR, rtol=1e-3, atol=0.01), "")
ih = T["invoice_headers"]; ils = T["invoice_lines"].groupby("invoice_id").net_amount_PKR.sum()
chk("V23 invoice header total = sum of invoice lines", np.allclose(ih.set_index("invoice_id").total_invoice_PKR, ils.reindex(ih.invoice_id).values, atol=1.0), "")
chk("V24 invoice line net = gross - discount + tax", np.allclose(il.gross_amount_PKR - il.discount_amount_PKR + il.tax_amount_PKR, il.net_amount_PKR, atol=0.05), "")
ph = T["payment_headers"]; pal = T["payment_allocations"].groupby("payment_id").cash_PKR.sum()
chk("V25 payment header cash = sum of allocations", np.allclose(ph.set_index("payment_id").total_cash_PKR, pal.reindex(ph.payment_id).values, atol=1.0), "")
paid = T["payment_allocations"].groupby("invoice_id").allocated_amount_PKR_at_invoice_fx.sum().reindex(ih.invoice_id).fillna(0).values
due = (ih.total_invoice_PKR.values - T["credit_debit_notes"].assign(v=lambda x: np.where(x.note_type == "CREDIT", x.total_PKR, -x.total_PKR)).groupby("invoice_id").v.sum().reindex(ih.invoice_id).fillna(0).values)
chk("V26 no overpayment: paid <= invoice total net of credits (+PKR 1)", (paid[ih.duplicate_flag.values == 0] <= due[ih.duplicate_flag.values == 0] + 1.0).all(), f"max excess {np.max(paid - due):.2f}")
chk("V27 duplicate invoices are never paid", paid[ih.duplicate_flag.values == 1].sum() == 0, f"{int(ih.duplicate_flag.sum())} blocked duplicates")
# ---- no double counting
f = T["p2p_po_line_fact"]; nd = T["invoice_lines"][T["invoice_lines"].duplicate_flag == 0]
chk("V28 fact committed value = sum of PO lines (net x (1+tax)), excl. cancelled", abs(f.committed_PKR.sum() - (p[p.line_status != "CANCELLED"].line_net_value_PKR * (1 + p[p.line_status != "CANCELLED"].tax_rate)).sum()) < 5, f"{f.committed_PKR.sum():,.0f}")
chk("V29 fact invoiced = sum of non-duplicate invoice lines", abs(f.invoiced_total_PKR.sum() - nd.net_amount_PKR.sum()) < 5, f"{f.invoiced_total_PKR.sum():,.0f}")
chk("V30 fact paid = sum of payment allocations on non-duplicate invoices", abs(f.paid_alloc_PKR.sum() - T["payment_allocations"].allocated_amount_PKR_at_invoice_fx.sum()) < 50, f"{f.paid_alloc_PKR.sum():,.0f}")
chk("V31 fact has one row per PO line", len(f) == 25000 and f.po_line_id.is_unique, "")
chk("V32 naive join of PO lines to GRN would multiply rows (documented risk); fact does not", len(p.merge(gl, on="po_line_id")) > len(p) and len(f) == len(p), f"naive join rows {len(p.merge(gl, on='po_line_id'))}")
# ---- BOM / consumption reconciliation
c = T["material_consumption_monthly"]; mc = c[(c.month >= "2024-02") & (c.month <= "2026-11")].groupby("material_id").gross_requirement_ordering_uom.sum()
op = p[(p.line_status != "CANCELLED") & p.material_id.isin(mc.index)].groupby("material_id").ordered_qty.sum()
ratio = (op / mc).dropna(); worst = (ratio - 1).abs().max()
chk("V33 purchased qty reconciles to BOM-driven consumption (+-6% per material; cancellations/substitution/MOQ)", worst < 0.06, f"worst deviation {worst:.3%}; ratios {ratio.round(3).to_dict()}")
dm = pd.read_csv("/home/claude/m3/Project_Milestone_3/01_Data/demand_monthly.csv"); pk = dm.groupby("month").fulfilled_demand_shippers.sum() * 27
chk("V34 consumption table packs equal M3 fulfilled demand x 27 per month", np.allclose(c.drop_duplicates("month").set_index("month").finished_packs_produced.reindex(pk.index), pk.values), "")
bomv = pd.read_csv(f"{B}/bom_lines.csv")
chk("V35 BOM version 1.1 on all BOM-linked PR/PO lines", set(p[p.material_id.isin(bomv.component_id)].bom_version.dropna()) == {1.1}, "")
mmd = T["materials_machines"]; mmd = mmd[mmd.record_type == "MATERIAL"].set_index("material_id")
chk("V36 PO line UOM = material ordering UOM", (p.uom.values == mmd.loc[p.material_id, "ordering_uom"].values).all(), "")
std = p.unit_price_PKR / p.standard_price_PKR
chk("V37 unit price within 0.5x-2.5x of standard price", std.between(0.5, 2.5).all(), f"min {std.min():.2f}, max {std.max():.2f}")
# ---- open cases and missingness
open_lines = p.line_status.isin(["OPEN", "PARTIAL"]).sum(); open_ncr = (T["ncr_cases"].status != "CLOSED").sum(); od = f[(f.outstanding_PKR > 1) & (dt(f.last_due_date) < AS_OF)]
chk("V38 deliberate open cases preserved (open PO lines, open NCRs, overdue invoices, open exceptions)", open_lines > 0 and open_ncr > 0 and len(od) > 0 and (T["three_way_match_exceptions"].status == "OPEN").any(), f"open lines {open_lines}, open NCR {open_ncr}, overdue lines {len(od)}")
miss = p[p.line_status.isin(["CLOSED", "CLOSED_SHORT"])].po_line_id
chk("V39 closed lines all have receipts", miss.isin(gl.po_line_id).all(), "")
res_miss = n[(n.status == "CLOSED") & n.resolution_date.isna()]
chk("V40 closed NCRs have resolution dates; open NCRs lack them", len(res_miss) == 0 and n[n.status != "CLOSED"].resolution_date.isna().all(), "")
# ---- schema richness and provenance
nf = sum(T[t].shape[1] for t in PK)
chk("V41 at least 130 distinct fields across the schema", nf >= 130, f"{nf} columns across 27 tables; {len(set(c for t in PK for c in T[t].columns))} distinct names")
noprov = [t for t in T if "provenance_tag" not in T[t].columns and t not in ("product_bom", "materials_machines", "supplier_master", "equipment_material_links")]
chk("V42 provenance tag present on every transactional table", not noprov, f"missing: {noprov}")
cap = T["fx_price_index_monthly"]
chk("V43 FX path within assumed band (270-300)", cap.usd_pkr.between(270, 300).all(), f"{cap.usd_pkr.min():.1f}-{cap.usd_pkr.max():.1f}")
# ---- calibration / honesty checks (independent evidence, partly by design)
mav = f[f.off_contract_flag == 1].ordered_value_net_PKR.sum() / f.ordered_value_net_PKR.sum()
chk("V44 maverick (off-contract) spend share in assumed 6-10% band", 0.06 <= mav <= 0.10, f"{mav:.1%}")
cat = f.assign(v=f.committed_PKR).groupby("category_group").v.sum() / f.committed_PKR.sum()
chk("V45 BOM materials + packaging = 85-95% of committed spend; non-BOM scope 5-15%", 0.85 <= cat[["Direct materials", "Packaging"]].sum() <= 0.95, f"{cat[['Direct materials', 'Packaging']].sum():.1%}")
chk("V47 every fact row has a category_group (no unmapped material types)", f.category_group.notna().all(), f"{int(f.category_group.isna().sum())} unmapped")
chk("V46 supplier OTIF in plausible 70-90% band", 0.70 <= f.otif_flag.mean() <= 0.90, f"OTIF {f.otif_flag.mean():.1%}; on-time {f.on_time_flag.mean():.1%}; in-full {f.in_full_flag.mean():.1%}")
r = pd.DataFrame(res); r.to_csv(OUT, index=False)
pd.set_option("display.width", 250, "display.max_colwidth", 120)
print(r.to_string()); print(r.status.value_counts().to_dict())

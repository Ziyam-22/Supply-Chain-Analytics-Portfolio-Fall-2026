"""analysis_m4.py -- Steps 3-8: KPIs, supplier scorecards, segmentation. Usage: python analysis_m4.py <data_dir> <out_dir>"""
import sys, pandas as pd, numpy as np
D, O = sys.argv[1], sys.argv[2]
rd = lambda n: pd.read_csv(f"{D}/{n}.csv")
f = rd("p2p_po_line_fact"); po = rd("po_headers"); sup = rd("supplier_master"); gl = rd("grn_lines"); ncr = rd("ncr_cases"); mx = rd("three_way_match_exceptions"); ih = rd("invoice_headers"); il = rd("invoice_lines")
cn = rd("credit_debit_notes"); pa = rd("payment_allocations"); ph = rd("payment_headers"); qi = rd("quality_inspections"); pr = rd("pr_headers"); rfq = rd("rfq_events"); bids = rd("supplier_bids"); aw = rd("sourcing_awards")
AS_OF = pd.Timestamp("2026-11-30"); dt = pd.to_datetime
f["po_month"] = dt(f.po_issue_date).dt.strftime("%Y-%m"); f["year"] = dt(f.po_issue_date).dt.year
ok = f[f.line_status != "CANCELLED"].copy()
ok["net_ex_tax"] = ok.ordered_value_net_PKR
ltm = ok[(dt(ok.po_issue_date) > AS_OF - pd.DateOffset(years=1))]
# ---- first receipt and lead time
fg = gl.groupby("po_line_id").grn_date.min().rename("first_grn"); ok = ok.merge(fg, on="po_line_id", how="left")
ok["actual_lead"] = (dt(ok.first_grn) - dt(ok.po_issue_date)).dt.days
ok["lead_var"] = ok.actual_lead - ok.quoted_lead_time_days
# ---- supplier scorecard
rows = []
cn_c = cn[cn.note_type == "CREDIT"].groupby("po_line_id").total_PKR.sum()
for s, g in ok.groupby("supplier_id"):
    sd = sup.set_index("supplier_id").loc[s]
    rec = g[g.n_grn > 0]
    ncrs = ncr[ncr.supplier_id == s]
    ex = mx[mx.po_line_id.isin(g.po_line_id) & (mx.exception_type != "DUPLICATE_INVOICE")]
    il_s = il[il.po_line_id.isin(g.po_line_id) & (il.duplicate_flag == 0)]
    rows.append(dict(supplier_id=s, supplier_name=sd.supplier_name, category=sd.category, local_import=sd.local_import, sole_source=int(sd.sole_source_flag), po_lines=len(g), committed_PKR_M=g.committed_PKR.sum() / 1e6,
                     otif_pct=100 * rec.otif_flag.mean(), on_time_pct=100 * rec.on_time_flag.mean(), in_full_pct=100 * rec.in_full_flag.mean(), lead_time_mean_var_days=rec.lead_var.mean(), lead_time_sd_days=rec.actual_lead.std(),
                     quality_accept_pct=100 * rec.accepted_qty.sum() / max(rec.received_qty.sum(), 1), ncr_count=len(ncrs), ncr_resp_days=ncrs.days_to_respond.mean() if len(ncrs) else np.nan,
                     ncr_resolve_days=ncrs.days_to_resolve.mean() if len(ncrs) else np.nan, invoice_exception_pct=100 * ex.invoice_line_id.nunique() / max(len(il_s), 1),
                     price_variance_pct=100 * g.invoice_price_variance_PKR.sum() / max(g.invoiced_gross_PKR.sum(), 1), contract_compliance_pct=100 * (1 - g[g.off_contract_flag == 1].ordered_value_net_PKR.sum() / max(g.ordered_value_net_PKR.sum(), 1)),
                     negotiated_saving_PKR_M=g.negotiated_saving_PKR.sum() / 1e6))
sc = pd.DataFrame(rows)
sc["spend_share_pct"] = 100 * sc.committed_PKR_M / sc.committed_PKR_M.sum()
z = lambda x: (x - x.mean()) / (x.std() + 1e-9)
sc["performance_score"] = (0.30 * sc.otif_pct.clip(0, 100) + 0.25 * sc.quality_accept_pct.clip(0, 100) + 0.15 * (100 - sc.invoice_exception_pct.clip(0, 100)) + 0.15 * sc.contract_compliance_pct + 0.15 * (100 - (sc.lead_time_sd_days.fillna(0) * 3).clip(0, 100)))
sc["supply_risk_score"] = (sc.sole_source * 40 + (sc.local_import == "IMPORT") * 25 + (100 - sc.otif_pct) * 1.0 + (100 - sc.quality_accept_pct) * 2).clip(0, 100)
sp_med, rk_med = sc.committed_PKR_M.median(), 35
def seg(r):
    hi_s, hi_r = r.committed_PKR_M >= sp_med, r.supply_risk_score >= rk_med
    return "Strategic (high spend, high risk)" if hi_s and hi_r else "Leverage (high spend, low risk)" if hi_s else "Bottleneck (low spend, high risk)" if hi_r else "Routine (low spend, low risk)"
sc["segment"] = sc.apply(seg, axis=1)
sc.round(3).to_csv(f"{O}/supplier_scorecard.csv", index=False)
# ---- monthly trends
mt = ok.groupby("po_month").agg(po_lines=("po_line_id", "count"), committed_PKR_M=("committed_PKR", lambda x: x.sum() / 1e6), invoiced_PKR_M=("invoiced_total_PKR", lambda x: x.sum() / 1e6),
                                 paid_PKR_M=("paid_alloc_PKR", lambda x: x.sum() / 1e6), otif_pct=("otif_flag", lambda x: 100 * x.mean()), pr_to_po_days=("pr_to_po_cycle_days", "mean"), po_approval_days=("po_approval_days", "mean"),
                                 maverick_PKR_M=("maverick_premium_PKR", lambda x: x.sum() / 1e6), neg_saving_PKR_M=("negotiated_saving_PKR", lambda x: x.sum() / 1e6),
                                 leak_disc_PKR_M=("leakage_missed_discount_PKR", lambda x: x.sum() / 1e6), ppv_PKR_M=("ppv_PKR", lambda x: x.sum() / 1e6), ncr_count=("n_ncr", "sum"), exception_lines=("n_match_exceptions", lambda x: int((x > 0).sum()))).reset_index()
mt.round(3).to_csv(f"{O}/monthly_trends.csv", index=False)
# ---- headline KPIs
paid_total = pa.allocated_amount_PKR_at_invoice_fx.sum()
inv_nd = ih[ih.duplicate_flag == 0]
cn_net = cn.assign(v=np.where(cn.note_type == "CREDIT", cn.total_PKR, -cn.total_PKR)).v.sum()
inv_total = inv_nd.total_invoice_PKR.sum()
ap_out = (f.outstanding_PKR).clip(lower=0).sum()
due_inv = inv_nd.merge(pa.groupby("invoice_id").allocated_amount_PKR_at_invoice_fx.sum().rename("paid"), on="invoice_id", how="left").fillna({"paid": 0})
crn = cn.assign(v=np.where(cn.note_type == "CREDIT", cn.total_PKR, -cn.total_PKR)).groupby("invoice_id").v.sum()
due_inv["net_due"] = due_inv.total_invoice_PKR - due_inv.invoice_id.map(crn).fillna(0); due_inv["bal"] = (due_inv.net_due - due_inv.paid).clip(lower=0)
due_inv["overdue"] = np.where(dt(due_inv.due_date) < AS_OF, due_inv.bal, 0); due_inv["due30"] = np.where((dt(due_inv.due_date) >= AS_OF) & (dt(due_inv.due_date) <= AS_OF + pd.Timedelta(days=30)), due_inv.bal, 0)
ltm_inv = inv_nd[dt(inv_nd.invoice_date) > AS_OF - pd.DateOffset(years=1)].total_invoice_PKR.sum()
k = {}
k["committed_total_PKR_M"] = ok.committed_PKR.sum() / 1e6; k["invoiced_total_PKR_M"] = inv_total / 1e6; k["credit_notes_net_PKR_M"] = cn_net / 1e6; k["paid_total_PKR_M"] = paid_total / 1e6
k["open_commitment_not_yet_invoiced_PKR_M"] = (ok.committed_PKR.sum() - ok.invoiced_total_PKR.sum()) / 1e6
k["ap_balance_PKR_M"] = due_inv.bal.sum() / 1e6; k["ap_overdue_PKR_M"] = due_inv.overdue.sum() / 1e6; k["ap_due_next_30d_PKR_M"] = due_inv.due30.sum() / 1e6
k["dpo_days"] = due_inv.bal.sum() / (ltm_inv / 365)
k["otif_pct"] = 100 * ok.otif_flag.mean(); k["on_time_pct"] = 100 * ok.on_time_flag.mean(); k["in_full_pct"] = 100 * ok.in_full_flag.mean()
k["quality_accept_pct"] = 100 * ok.accepted_qty.sum() / ok.received_qty.sum()
k["pr_to_po_days_mean"] = ok.pr_to_po_cycle_days.mean(); k["po_approval_days_mean"] = ok.po_approval_days.mean()
k["ppv_PKR_M"] = ok.ppv_PKR.sum() / 1e6; k["negotiated_savings_PKR_M"] = ok.negotiated_saving_PKR.sum() / 1e6
k["maverick_premium_PKR_M"] = ok.maverick_premium_PKR.sum() / 1e6; k["missed_discount_PKR_M"] = ok.leakage_missed_discount_PKR.sum() / 1e6
over = il[(il.duplicate_flag == 0)]; ovr = ((over.unit_price_ccy - over.po_unit_price_ccy).clip(lower=0) * over.billed_qty * over.fx_rate).sum()
k["invoice_overbilling_PKR_M"] = ovr / 1e6
rec_credit = cn[(cn.note_type == "CREDIT") & cn.reason_code.isin(["PRICE_CORRECTION", "DISCOUNT_RECOVERY"])].total_PKR.sum()
k["recovered_by_credit_notes_PKR_M"] = rec_credit / 1e6
k["leakage_total_PKR_M"] = k["maverick_premium_PKR_M"] + k["missed_discount_PKR_M"] + k["invoice_overbilling_PKR_M"]
k["realised_savings_PKR_M"] = k["negotiated_savings_PKR_M"] - k["leakage_total_PKR_M"] + k["recovered_by_credit_notes_PKR_M"]
k["savings_realisation_pct"] = 100 * k["realised_savings_PKR_M"] / k["negotiated_savings_PKR_M"]
k["contract_compliance_pct_of_spend"] = 100 * (1 - ok[ok.off_contract_flag == 1].ordered_value_net_PKR.sum() / ok.ordered_value_net_PKR.sum())
k["match_exception_rate_pct"] = 100 * mx[mx.exception_type != "DUPLICATE_INVOICE"].invoice_line_id.nunique() / len(il[il.duplicate_flag == 0])
k["ncr_open"] = int((ncr.status != "CLOSED").sum()); k["ncr_avg_resolution_days"] = ncr.days_to_resolve.mean()
cat = ok.groupby("category_group").committed_PKR.sum(); k["top5_supplier_share_pct"] = sc.sort_values("committed_PKR_M", ascending=False).spend_share_pct.head(5).sum()
k["hhi_supplier"] = float(((sc.spend_share_pct / 100) ** 2).sum() * 10000)
sole = sc[sc.sole_source == 1].spend_share_pct.sum(); k["sole_source_spend_share_pct"] = sole
k["import_usd_spend_share_pct"] = 100 * ok[ok.currency == "USD"].committed_PKR.sum() / ok.committed_PKR.sum()
k["open_po_lines"] = int(ok.line_status.isin(["OPEN", "PARTIAL"]).sum()); k["open_order_value_PKR_M"] = ok[ok.line_status.isin(["OPEN", "PARTIAL"])].committed_PKR.sum() / 1e6
pd.DataFrame([dict(kpi=a, value=round(float(b), 3)) for a, b in k.items()]).to_csv(f"{O}/kpi_summary.csv", index=False)
cat_df = ok.groupby("category_group").agg(po_lines=("po_line_id", "count"), committed_PKR_M=("committed_PKR", lambda x: x.sum() / 1e6), otif_pct=("otif_flag", lambda x: 100 * x.mean()), maverick_PKR_M=("maverick_premium_PKR", lambda x: x.sum() / 1e6)).reset_index()
cat_df.round(3).to_csv(f"{O}/spend_by_category.csv", index=False)
# sourcing method competitiveness
meth = ok.groupby("sourcing_method").agg(lines=("po_line_id", "count"), spend_PKR_M=("committed_PKR", lambda x: x.sum() / 1e6), avg_neg_saving_pct=("negotiated_saving_PKR", "sum")).reset_index()
meth["neg_saving_pct_of_spend"] = 100 * meth.avg_neg_saving_pct / (ok.groupby("sourcing_method").ordered_value_net_PKR.sum().values)
meth.drop(columns="avg_neg_saving_pct").round(3).to_csv(f"{O}/sourcing_methods.csv", index=False)
rf = rfq[rfq.rfq_type == "SPOT_RFQ"].copy(); rf["cycle_days"] = (dt(rf.award_date) - dt(rf.issue_date)).dt.days
pd.DataFrame([dict(metric="spot RFQ cycle days (issue to award), mean", value=rf.cycle_days.mean()), dict(metric="bids per spot RFQ, mean", value=rf.n_bids_received.mean()),
              dict(metric="spot RFQs", value=len(rf)), dict(metric="tenders / negotiations", value=int((rfq.rfq_type != "SPOT_RFQ").sum()))]).round(3).to_csv(f"{O}/sourcing_cycle.csv", index=False)
due_inv.round(2).to_csv(f"{O}/ap_ageing_detail.csv", index=False)
pd.set_option("display.width", 220); print(pd.DataFrame([dict(kpi=a, value=round(float(b), 2)) for a, b in k.items()]).to_string())
print(sc[["supplier_id", "category", "committed_PKR_M", "otif_pct", "quality_accept_pct", "lead_time_sd_days", "supply_risk_score", "segment"]].round(1).to_string())

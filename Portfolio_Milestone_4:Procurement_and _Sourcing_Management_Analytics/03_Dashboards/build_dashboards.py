"""build_dashboards.py -- builds M4_Dashboards.html (Procurement Manager, COO, CEO) from the synthetic dataset and analysis outputs.
Usage: python build_dashboards.py <data_dir> <analysis_dir> <out_html>
All figures: SYNTHETIC / DERIVED. Label required by the brief is printed on every page."""
import sys, json
import pandas as pd, numpy as np

D, A, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
f = pd.read_csv(f"{D}/p2p_po_line_fact.csv"); f = f[f.line_status != "CANCELLED"].copy()
f["month"] = f.po_issue_date.str[:7]
for c in ["otif_flag", "on_time_flag", "in_full_flag"]: f[c + "_n"] = f[c].notna().astype(int)
g = f.groupby(["month", "category_group", "supplier_id"]).agg(
    lines=("po_line_id", "count"), committed=("committed_PKR", "sum"), invoiced=("invoiced_total_PKR", "sum"), paid=("paid_alloc_PKR", "sum"), credits=("credit_notes_net_PKR", "sum"),
    otif=("otif_flag", "sum"), otif_n=("otif_flag_n", "sum"), ontime=("on_time_flag", "sum"), infull=("in_full_flag", "sum"), maverick=("maverick_premium_PKR", "sum"), negsav=("negotiated_saving_PKR", "sum"),
    missdisc=("leakage_missed_discount_PKR", "sum"), ppv=("ppv_PKR", "sum"), ncr=("n_ncr", "sum"), excl=("n_match_exceptions", "sum"), prpo=("pr_to_po_cycle_days", "sum"), prpo_n=("pr_to_po_cycle_days", "count"),
    rej=("rejected_qty", "sum"), outst=("outstanding_PKR", "sum")).reset_index()
cube = {c: (g[c].round(2) if g[c].dtype.kind == "f" else g[c]).tolist() for c in g.columns}
sup = pd.read_csv(f"{A}/supplier_scorecard.csv"); sup = sup[["supplier_id", "supplier_name", "category", "sole_source", "local_import", "committed_PKR_M", "otif_pct", "quality_accept_pct", "lead_time_sd_days", "supply_risk_score", "performance_score", "segment", "spend_share_pct"]].round(2)
sc = pd.read_csv(f"{A}/scenario_results.csv"); sens = pd.read_csv(f"{A}/sensitivity_reversal.csv"); kpi = pd.read_csv(f"{A}/kpi_summary.csv").set_index("kpi").value.to_dict()
par = {r.parameter: r.value for r in pd.read_csv(f"{A}/scenario_parameters.csv").itertuples()}
PAR = {k: float(par[k]) for k in ["hedge_ratio", "hedge_cost", "local_shift", "local_premium", "price_lock_share", "price_lock_fraction_of_year", "price_lock_premium", "compliance_gain", "invoice_recovery", "rej_unrecovered", "rej_expedite", "ncr_admin_cost", "quality_cut", "quality_prog_cost", "dual_qual_cost", "dual_share", "dual_premium"]}
mat = pd.read_csv(f"{A}/scenario_inputs_by_material.csv"); sole_m = set(mat[(mat.sole == 1) & (mat.material != "PK-001")].material)
ltm = f[pd.to_datetime(f.po_issue_date) > pd.Timestamp("2025-11-30")].copy()
ltm["usd"] = ltm.ordered_value_net_PKR.where(ltm.currency == "USD", 0.0); ltm["pulp"] = ltm.ordered_value_net_PKR.where((ltm.currency == "USD") & ltm.material_id.isin(["RM-003", "RM-003A"]), 0.0)
ltm["direct"] = ltm.ordered_value_net_PKR.where(ltm.category_group.isin(["Direct materials", "Packaging"]), 0.0); ltm["rejv"] = ltm.rejected_qty * ltm.unit_price_PKR
ltm["sole"] = ltm.ordered_value_net_PKR.where(ltm.material_id.isin(sole_m), 0.0); ltm["leakw"] = ltm.leakage_missed_discount_PKR + ltm.invoice_price_variance_PKR.clip(lower=0)
dg = ltm.groupby(["category_group", "supplier_id"]).agg(spend=("ordered_value_net_PKR", "sum"), usd=("usd", "sum"), pulp=("pulp", "sum"), direct=("direct", "sum"), mav=("maverick_premium_PKR", "sum"), rej=("rejv", "sum"), ncr=("n_ncr", "sum"), sole=("sole", "sum"), leakw=("leakw", "sum")).reset_index()
unrec0 = float(sc[(sc.scenario == "S0_Base") & sc.decision.str.startswith("Base")].unrecovered_invoice_leakage.iloc[0]) * 1e6
dg["unrec"] = unrec0 * dg.leakw / dg.leakw.sum()
DRV = {c: (dg[c].round(2).tolist() if c not in ("category_group", "supplier_id") else dg[c].tolist()) for c in dg.columns if c != "leakw"}
sc = sc[["scenario", "decision", "total_procurement_cost_PKR_M", "lost_days", "availability_pct", "saving_vs_baseline_PKR_M", "holding_cost", "lost_production_cost"]]
sens = sens[["assumption", "benefit_at_low_PKR_M", "benefit_at_base_PKR_M", "benefit_at_high_PKR_M", "swing_PKR_M", "reverses_recommendation"]]
DATA = dict(drv=DRV, par=PAR, cube=cube, sup=sup.to_dict("records"), sc=sc.to_dict("records"), sens=sens.to_dict("records"), kpi=kpi)

HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>M4 Procurement Dashboards - Fruita Vitals Mango 200 ml (FV-MG-200)</title>
<style>
:root{--bg:#fff;--ink:#191919;--ink2:#666;--grid:#e6e6e6;--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--bad:#c62828;--good:#008a17;--card:#fafafa;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#333;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--bad:#eb6263;--good:#0aac23;--card:#222;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:12px 20px;border-bottom:1px solid var(--grid)}h1{font-size:18px;margin:0}.label{font-size:12px;color:var(--bad);font-style:italic;margin-top:2px}
nav{display:flex;gap:4px;padding:8px 20px;border-bottom:1px solid var(--grid)}nav button{border:0;background:none;color:var(--ink2);padding:8px 14px;font:inherit;cursor:pointer;border-bottom:2px solid transparent}
nav button.on{color:var(--ink);border-color:var(--s1);font-weight:600}
.filters{display:flex;gap:16px;flex-wrap:wrap;padding:10px 20px;align-items:flex-end}.filters label{font-size:12px;color:var(--ink2);display:flex;flex-direction:column;gap:2px}
select{font:inherit;background:var(--bg);color:var(--ink);border:1px solid var(--grid);border-radius:4px;padding:3px 6px}
main{padding:0 20px 30px}section{display:none}section.on{display:block}
.tiles{display:flex;gap:12px;flex-wrap:wrap;margin:8px 0 14px}.tile{background:var(--card);border:1px solid var(--grid);border-radius:8px;padding:10px 14px;min-width:150px}
.tile .v{font-size:24px;font-weight:650}.tile .k{font-size:12px;color:var(--ink2)}.tile .n{font-size:11px;color:var(--ink2)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px}.card{border:1px solid var(--grid);border-radius:8px;padding:10px 12px;background:var(--card)}
.card h3{margin:0 0 4px;font-size:14px}.card .sub{font-size:11px;color:var(--ink2);margin-bottom:4px}
.box{border-left:4px solid var(--s1);background:var(--card);padding:8px 12px;margin:12px 0;border-radius:0 6px 6px 0}.box.rec{border-color:var(--s2)}
table{border-collapse:collapse;width:100%;font-size:12px}th,td{padding:4px 6px;border-bottom:1px solid var(--grid);text-align:right}th:first-child,td:first-child{text-align:left}th{color:var(--ink2);font-weight:600}
.bad{color:var(--bad);font-weight:600}.good{color:var(--good);font-weight:600}svg text{fill:var(--ink2);font-size:11px}.tip{position:fixed;pointer-events:none;background:var(--bg);color:var(--ink);border:1px solid var(--grid);padding:4px 8px;border-radius:4px;font-size:12px;display:none;box-shadow:0 2px 6px #0003}
.leg{font-size:11px;color:var(--ink2);display:flex;gap:12px;flex-wrap:wrap;margin-top:2px}.leg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
</style></head><body>
<header><h1>Fruita Vitals Mango 200 ml (FV-MG-200) - Procurement Analytics, Milestone 4</h1>
<div class="label">Illustrative model built from public information and synthetic data. Not company internal data.</div></header>
<nav id="nav"><button data-t="pm" class="on">Procurement Manager</button><button data-t="coo">COO</button><button data-t="ceo">CEO</button></nav>
<div class="filters"><label>Year<select id="fy"><option value="all">All 36 months</option><option>2024</option><option>2025</option><option>2026</option></select></label>
<label>Category group<select id="fc"><option value="all">All</option></select></label><label>Supplier<select id="fs"><option value="all">All</option></select></label>
<span style="font-size:11px;color:var(--ink2)">Units: PKR million unless stated. Category and Supplier slicers drive all three tabs (CEO tab: costs are recomputed for the slice; holding, lost-production and programme costs are allocated by the slice's share of direct + packaging spend). Year slicer does not apply to the CEO tab (scenario model = last twelve months, Dec 2025 - Nov 2026).</span></div>
<main>
<section id="pm" class="on"><div class="tiles" id="pm_t"></div><div class="grid"><div class="card"><h3>Committed spend vs invoiced vs paid, by month</h3><div class="sub">PKR M. Trend view</div><div id="c_trend"></div><div class="leg"><span><i style="background:var(--s1)"></i>Committed</span><span><i style="background:var(--s2)"></i>Invoiced</span><span><i style="background:var(--s3)"></i>Paid</span></div></div>
<div class="card"><h3>Leakage by month</h3><div class="sub">PKR M. Maverick premium + missed discounts</div><div id="c_leak"></div><div class="leg"><span><i style="background:var(--s2)"></i>Maverick premium</span><span><i style="background:var(--s4)"></i>Missed discounts</span></div></div>
<div class="card"><h3>Exception view: suppliers with weakest OTIF (spend over PKR 5 M)</h3><div class="sub">OTIF %, bar; threshold line 85% (ASSUMED target)</div><div id="c_otif"></div></div>
<div class="card"><h3>Exception view: top suppliers by leakage and match exceptions</h3><div class="sub">Sorted by maverick + missed discount, PKR M</div><div id="c_tab"></div></div></div>
<div class="box"><b>Insight.</b> <span id="pm_i"></span></div><div class="box rec"><b>Recommendation.</b> <span id="pm_r"></span></div></section>
<section id="coo"><div class="tiles" id="coo_t"></div><div class="grid"><div class="card"><h3>OTIF, on-time and in-full % by month</h3><div class="sub">% of receipted lines. Trend view</div><div id="c_otif_t"></div><div class="leg"><span><i style="background:var(--s1)"></i>OTIF</span><span><i style="background:var(--s3)"></i>On-time</span><span><i style="background:var(--s4)"></i>In-full</span></div></div>
<div class="card"><h3>Supplier segmentation (spend vs supply risk)</h3><div class="sub">x: spend share %, y: supply-risk score (0-100). Kraljic-style. Dashed = median spend / risk threshold 35</div><div id="c_seg"></div></div>
<div class="card"><h3>PR-to-PO cycle and NCR count by month</h3><div class="sub">days (line) ; NCR count (bars)</div><div id="c_cyc"></div></div>
<div class="card"><h3>Scenario: availability and lost production days</h3><div class="sub">Baseline vs improved decision (full-year LTM model, ASSUMED parameters)</div><div id="c_av"></div><div class="leg"><span><i style="background:var(--s2)"></i>Baseline</span><span><i style="background:var(--s1)"></i>Improved</span></div></div></div>
<div class="box"><b>Insight.</b> <span id="coo_i"></span></div><div class="box rec"><b>Recommendation.</b> <span id="coo_r"></span></div></section>
<section id="ceo"><div class="tiles" id="ceo_t"></div><div class="grid"><div class="card"><h3>Annual saving from the improved package, by scenario</h3><div class="sub">PKR M per year vs baseline decision (last twelve months). Totals in the table</div><div id="c_sc"></div></div>
<div class="card"><h3>What would reverse the recommendation?</h3><div class="sub">Annual net benefit of the improved package (PKR M) at low / high value of each assumption; network sensitivities scaled to the selected slice's base benefit. Negative = reverses</div><div id="c_sens"></div></div></div>
<div class="box"><b>Insight.</b> <span id="ceo_i"></span></div><div class="box rec"><b>Recommendation.</b> <span id="ceo_r"></span></div></section>
</main><div class="tip" id="tip"></div>
<script>
const DATA=__DATA__;const C=DATA.cube,N=C.month.length,$=id=>document.getElementById(id);const fmt=(x,d=1)=>Number(x).toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:d});
const S1='var(--s1)',S2='var(--s2)',S3='var(--s3)',S4='var(--s4)';const tip=$('tip');
function showTip(e,t){tip.style.display='block';tip.innerHTML=t;tip.style.left=Math.min(e.clientX+12,innerWidth-200)+'px';tip.style.top=(e.clientY+12)+'px'}function hideTip(){tip.style.display='none'}
// slicer options
[...new Set(C.category_group)].sort().forEach(v=>$('fc').add(new Option(v,v)));DATA.sup.forEach(s=>$('fs').add(new Option(s.supplier_id+' '+s.supplier_name.replace(' (fictional)',''),s.supplier_id)));
const rows=()=>{const y=$('fy').value,c=$('fc').value,s=$('fs').value;const idx=[];for(let i=0;i<N;i++){if((y==='all'||C.month[i].startsWith(y))&&(c==='all'||C.category_group[i]===c)&&(s==='all'||C.supplier_id[i]===s))idx.push(i)}return idx};
const sum=(idx,k)=>idx.reduce((a,i)=>a+C[k][i],0);
function bymonth(idx,keys){const m={};idx.forEach(i=>{const k=C.month[i];m[k]=m[k]||{month:k};keys.forEach(c=>m[k][c]=(m[k][c]||0)+C[c][i])});return Object.values(m).sort((a,b)=>a.month<b.month?-1:1)}
function tiles(el,arr){$(el).innerHTML=arr.map(t=>`<div class="tile"><div class="k">${t[0]}</div><div class="v">${t[1]}</div><div class="n">${t[2]||''}</div></div>`).join('')}
function lineChart(el,ms,series,o={}){const W=520,H=210,L=44,R=10,T=10,B=26;let mx=Math.max(...series.flatMap(s=>ms.map(m=>s.f(m))),1)*1.08,mn=o.min!=null?o.min:0;const x=i=>L+i*(W-L-R)/Math.max(ms.length-1,1),y=v=>H-B-(v-mn)/(mx-mn||1)*(H-T-B);
let g='';for(let k=0;k<=4;k++){const v=mn+(mx-mn)*k/4;g+=`<line x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}" stroke="var(--grid)"/><text x="${L-4}" y="${y(v)+4}" text-anchor="end">${fmt(v,o.d||0)}</text>`}
ms.forEach((m,i)=>{if(i%Math.ceil(ms.length/8)===0)g+=`<text x="${x(i)}" y="${H-8}" text-anchor="middle">${m.month.slice(2)}</text>`});
series.forEach(s=>{g+=`<polyline fill="none" stroke="${s.c}" stroke-width="2" points="${ms.map((m,i)=>x(i)+','+y(s.f(m))).join(' ')}"/>`});
g+=ms.map((m,i)=>`<rect x="${x(i)-6}" y="${T}" width="12" height="${H-T-B}" fill="transparent" data-i="${i}"/>`).join('');
$(el).innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="100%">${g}</svg>`;$(el).querySelectorAll('rect').forEach(r=>{r.onmousemove=e=>{const m=ms[+r.dataset.i];showTip(e,'<b>'+m.month+'</b><br>'+series.map(s=>s.n+': '+fmt(s.f(m),o.d||1)).join('<br>'))};r.onmouseleave=hideTip})}
function barChart(el,items,o={}){const W=520,rowH=22,H=items.length*rowH+24,L=o.L||150;const mx=Math.max(...items.map(i=>i.v),o.ref||0,1)*1.1;let g='';
items.forEach((it,k)=>{const w=(W-L-60)*it.v/mx;g+=`<text x="${L-6}" y="${k*rowH+15}" text-anchor="end">${it.l}</text><path d="M${L},${k*rowH+3} h${Math.max(w-4,0)} a4,4 0 0 1 4,4 v6 a4,4 0 0 1 -4,4 h-${Math.max(w-4,0)} z" fill="${it.c||S1}" data-k="${k}"/><text x="${L+w+4}" y="${k*rowH+15}">${fmt(it.v,o.d==null?1:o.d)}</text>`});
if(o.ref!=null){const rx=L+(W-L-60)*o.ref/mx;g+=`<line x1="${rx}" x2="${rx}" y1="0" y2="${H-20}" stroke="var(--bad)" stroke-dasharray="4 3"/><text x="${rx}" y="${H-6}" text-anchor="middle">${o.refl}</text>`}
$(el).innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="100%">${g}</svg>`;$(el).querySelectorAll('path').forEach(p=>{p.onmousemove=e=>{const it=items[+p.dataset.k];showTip(e,'<b>'+it.l+'</b><br>'+(it.t||fmt(it.v,o.d==null?1:o.d)))};p.onmouseleave=hideTip})}
function groupedBars(el,cats,a,b,unit,d=1){const W=520,H=240,L=44,B=48,T=10;const mx=(Math.max(...a,...b)*1.1)||1,mn=0;const bw=(W-L-10)/cats.length;let g='';
for(let k=0;k<=4;k++){const v=mx*k/4,yy=H-B-(H-B-T)*k/4;g+=`<line x1="${L}" x2="${W-10}" y1="${yy}" y2="${yy}" stroke="var(--grid)"/><text x="${L-4}" y="${yy+4}" text-anchor="end">${fmt(v,0)}</text>`}
cats.forEach((c,i)=>{const hA=(H-B-T)*a[i]/mx,hB=(H-B-T)*b[i]/mx,x0=L+i*bw+bw*.12,w=bw*.34;
g+=`<path d="M${x0},${H-B} v-${Math.max(hA-4,0)} a4,4 0 0 1 4,-4 h${w-8} a4,4 0 0 1 4,4 v${Math.max(hA-4,0)} z" fill="${S2}" data-i="${i}"/><path d="M${x0+w+2},${H-B} v-${Math.max(hB-4,0)} a4,4 0 0 1 4,-4 h${w-8} a4,4 0 0 1 4,4 v${Math.max(hB-4,0)} z" fill="${S1}" data-i="${i}"/>`;
g+=`<text x="${L+i*bw+bw/2}" y="${H-B+14}" text-anchor="middle">${c.split(' ')[0]}</text><text x="${L+i*bw+bw/2}" y="${H-B+26}" text-anchor="middle">${c.split(' ').slice(1).join(' ')}</text>`});
$(el).innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="100%">${g}</svg>`;$(el).querySelectorAll('path').forEach(p=>{p.onmousemove=e=>{const i=+p.dataset.i;showTip(e,'<b>'+cats[i]+'</b><br>Baseline: '+fmt(a[i],d)+' '+unit+'<br>Improved: '+fmt(b[i],d)+' '+unit)};p.onmouseleave=hideTip})}
const SC=DATA.sc,scn=n=>[...new Set(SC.map(r=>r.scenario))].map(s=>SC.find(r=>r.scenario===s&&r.decision.startsWith(n)));

function ceoRows(){const c=$('fc').value,sp=$('fs').value,D=DATA.drv,P=DATA.par;const a={spend:0,usd:0,pulp:0,direct:0,mav:0,rej:0,ncr:0,sole:0,unrec:0};const tot={direct:0};
for(let i=0;i<D.spend.length;i++){tot.direct+=D.direct[i];if((c==='all'||D.category_group[i]===c)&&(sp==='all'||D.supplier_id[i]===sp)){for(const k in a)a[k]+=D[k][i]}}
const w=tot.direct?a.direct/tot.direct:0;
const out=SC.map(r=>{const imp=r.decision.startsWith('Improved')?1:0,fx=r.scenario==='S2_FX+15'?.15:0,mt=r.scenario==='S3_Material+12'?.12:0,dm=r.scenario==='S4_Defects x2'?2:1;
const fxc=a.usd*fx*(1-P.hedge_ratio*imp)-imp*a.pulp*P.local_shift*fx*(1-P.hedge_ratio),hed=imp*(a.usd*P.hedge_ratio*P.hedge_cost+a.pulp*P.local_shift*P.local_premium);
const mc=a.direct*mt-imp*a.direct*P.price_lock_share*mt*P.price_lock_fraction_of_year,lk=(imp&&mt>0)?a.direct*P.price_lock_share*P.price_lock_premium:0;
const mv=a.mav*(1-P.compliance_gain*imp)*(1+mt),un=a.unrec*(1-P.invoice_recovery*imp),q=(a.rej*(P.rej_unrecovered+P.rej_expedite)+a.ncr*P.ncr_admin_cost)*dm*(1-P.quality_cut*imp);
const pr=imp*((P.dual_qual_cost/3+P.quality_prog_cost)*w+a.sole*P.dual_share*P.dual_premium);
const tot=(a.spend+fxc+hed+mc+lk+mv+un+q+pr)/1e6+(r.holding_cost+r.lost_production_cost)*w;
return {scenario:r.scenario,decision:r.decision,total_procurement_cost_PKR_M:tot,lost_days:r.lost_days*w}});
out.forEach(r=>{const bb=out.find(x=>x.scenario===r.scenario&&x.decision.startsWith('Base'));r.saving_vs_baseline_PKR_M=bb.total_procurement_cost_PKR_M-r.total_procurement_cost_PKR_M});
return {rows:out,w,a}}
function render(){const idx=rows();const L=sum(idx,'lines'),com=sum(idx,'committed')/1e6,inv=sum(idx,'invoiced')/1e6,paid=sum(idx,'paid')/1e6,cr=sum(idx,'credits')/1e6,otif=100*sum(idx,'otif')/Math.max(sum(idx,'otif_n'),1),ont=100*sum(idx,'ontime')/Math.max(sum(idx,'otif_n'),1),inf=100*sum(idx,'infull')/Math.max(sum(idx,'otif_n'),1);
const mav=sum(idx,'maverick')/1e6,md=sum(idx,'missdisc')/1e6,ns=sum(idx,'negsav')/1e6,ppv=sum(idx,'ppv')/1e6,exc=sum(idx,'excl'),prpo=sum(idx,'prpo')/Math.max(sum(idx,'prpo_n'),1),ncr=sum(idx,'ncr');
tiles('pm_t',[['Committed spend',fmt(com,0),'PKR M, '+fmt(L,0)+' PO lines'],['Invoiced / paid',fmt(inv,0)+' / '+fmt(paid,0),'PKR M; credit notes '+fmt(cr,1)],['Leakage',fmt(mav+md,1),'PKR M (maverick '+fmt(mav,1)+', missed disc. '+fmt(md,1)+')'],['Negotiated savings',fmt(ns,1),'PKR M; PPV '+fmt(ppv,1)+' (neg. = favourable)'],['PR to PO cycle',fmt(prpo,1)+' d','mean days'],['Match exceptions',fmt(exc,0),'lines flagged']]);
const ms=bymonth(idx,['committed','invoiced','paid','maverick','missdisc','otif','otif_n','ontime','infull','ncr','prpo','prpo_n']);
lineChart('c_trend',ms,[{n:'Committed',c:S1,f:m=>m.committed/1e6},{n:'Invoiced',c:S2,f:m=>m.invoiced/1e6},{n:'Paid',c:S3,f:m=>m.paid/1e6}],{d:0});
lineChart('c_leak',ms,[{n:'Maverick',c:S2,f:m=>m.maverick/1e6},{n:'Missed discounts',c:S4,f:m=>m.missdisc/1e6}],{d:2});
// supplier aggregates under current filters
const bs={};idx.forEach(i=>{const k=C.supplier_id[i];bs[k]=bs[k]||{id:k,com:0,otif:0,n:0,mav:0,md:0,exc:0};bs[k].com+=C.committed[i]/1e6;bs[k].otif+=C.otif[i];bs[k].n+=C.otif_n[i];bs[k].mav+=C.maverick[i]/1e6;bs[k].md+=C.missdisc[i]/1e6;bs[k].exc+=C.excl[i]});
const nm=id=>(DATA.sup.find(s=>s.supplier_id===id)||{supplier_name:id}).supplier_name.replace(' (fictional)','').slice(0,26);
const w=Object.values(bs).filter(s=>s.com>5&&s.n>0).map(s=>({l:s.id+' '+nm(s.id),v:100*s.otif/s.n,c:100*s.otif/s.n<85?S2:S1,t:'OTIF '+fmt(100*s.otif/s.n)+'% on PKR '+fmt(s.com,0)+' M'})).sort((a,b)=>a.v-b.v).slice(0,10);
barChart('c_otif',w,{L:215,ref:85,refl:'85% target',d:1});
const lk=Object.values(bs).sort((a,b)=>(b.mav+b.md)-(a.mav+a.md)).slice(0,8);
$('c_tab').innerHTML='<table><tr><th>Supplier</th><th>Spend</th><th>Maverick</th><th>Missed disc.</th><th>Match exc.</th></tr>'+lk.map(s=>`<tr><td>${s.id} ${nm(s.id)}</td><td>${fmt(s.com,0)}</td><td>${fmt(s.mav,2)}</td><td>${fmt(s.md,2)}</td><td>${fmt(s.exc,0)}</td></tr>`).join('')+'</table>';
const top=lk[0]||{id:'-',mav:0,md:0};const share=100*(mav+md)/Math.max(com,1);
$('pm_i').textContent='In the selected view leakage is PKR '+fmt(mav+md,1)+' M ('+fmt(share,2)+'% of committed spend); '+(top.id!=='-'?top.id+' '+nm(top.id)+' is the largest source. ':'')+'Negotiated savings of PKR '+fmt(ns,1)+' M are only realised if maverick buying and missed discounts are controlled.';
$('pm_r').textContent='Block off-contract POs where a valid contract exists (PR system hard stop with reason code) and add an automatic early-payment-discount check in three-way match; review the supplier at the top of the leakage table first.';
// COO
tiles('coo_t',[['OTIF',fmt(otif)+'%','target 85% (ASSUMED)'],['On-time / In-full',fmt(ont,0)+'% / '+fmt(inf,0)+'%','share of receipted lines'],['NCR count',fmt(ncr,0),'quality cases'],['PR to PO',fmt(prpo,1)+' d','mean cycle'],['Sole-source spend',fmt(100*DATA.kpi.sole_source_spend_share_pct/100,1)+'%','full period, all suppliers']]);
lineChart('c_otif_t',ms,[{n:'OTIF',c:S1,f:m=>100*m.otif/Math.max(m.otif_n,1)},{n:'On-time',c:S3,f:m=>100*m.ontime/Math.max(m.otif_n,1)},{n:'In-full',c:S4,f:m=>100*m.infull/Math.max(m.otif_n,1)}],{min:50,d:0});
lineChart('c_cyc',ms,[{n:'PR to PO days',c:S1,f:m=>m.prpo/Math.max(m.prpo_n,1)},{n:'NCR count',c:S2,f:m=>m.ncr}],{d:1});
// segmentation scatter (full period, not sliced)
{const W=520,H=250,L=44,B=28,T=10,sp=DATA.sup,mxx=Math.max(...sp.map(s=>s.spend_share_pct))*1.08,xs=v=>L+(W-L-14)*Math.sqrt(v)/Math.sqrt(mxx),ys=v=>H-B-(H-B-T)*v/100;const med=[...sp.map(s=>s.spend_share_pct)].sort((a,b)=>a-b)[Math.floor(sp.length/2)];
const col={'Strategic':S2,'Leverage':S1,'Bottleneck':S4,'Routine':S3};let g=`<line x1="${xs(med)}" x2="${xs(med)}" y1="${T}" y2="${H-B}" stroke="var(--grid)" stroke-dasharray="4 3"/><line x1="${L}" x2="${W-14}" y1="${ys(35)}" y2="${ys(35)}" stroke="var(--grid)" stroke-dasharray="4 3"/><text x="${L}" y="${H-8}">spend share % (sqrt scale)</text><text x="4" y="${T+8}">risk</text>`;
sp.forEach((s,i)=>{g+=`<circle cx="${xs(s.spend_share_pct)}" cy="${ys(s.supply_risk_score)}" r="${6}" fill="${col[s.segment.split(' ')[0]]||S1}" stroke="var(--bg)" stroke-width="2" data-i="${i}"/>`});
$('c_seg').innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="100%">${g}</svg><div class="leg"><span><i style="background:var(--s2)"></i>Strategic</span><span><i style="background:var(--s1)"></i>Leverage</span><span><i style="background:var(--s4)"></i>Bottleneck</span><span><i style="background:var(--s3)"></i>Routine</span></div>`;
$('c_seg').querySelectorAll('circle').forEach(c=>{c.onmousemove=e=>{const s=sp[+c.dataset.i];showTip(e,'<b>'+s.supplier_id+' '+s.supplier_name+'</b><br>'+s.segment+'<br>Spend '+fmt(s.spend_share_pct)+'% | risk '+fmt(s.supply_risk_score,0)+' | OTIF '+fmt(s.otif_pct)+'%')};c.onmouseleave=hideTip})}
const CR=ceoRows();const scn2=n=>[...new Set(CR.rows.map(r=>r.scenario))].map(sn=>CR.rows.find(r=>r.scenario===sn&&r.decision.startsWith(n)));const b=scn2('Baseline'),im=scn2('Improved');groupedBars('c_av',b.map(r=>r.scenario.replace('_',' ')),b.map(r=>r.lost_days),im.map(r=>r.lost_days),'lost production days / yr',1);
const s1b=b.find(r=>r.scenario==='S1_SupplierFailure'),s1i=im.find(r=>r.scenario==='S1_SupplierFailure');
$('coo_i').textContent='Delivery reliability, not quality, is the operational weak point: OTIF is '+fmt(otif)+'% against an assumed 85% target and in-full is high ('+fmt(inf,0)+'%) while on-time lags ('+fmt(ont,0)+'%). In the supplier-failure scenario the baseline loses about '+fmt(s1b.lost_days,0)+' production days a year versus '+fmt(s1i.lost_days,0)+' with the improved package.';
$('coo_r').textContent='Qualify a second flavour source and top up safety stock on critical sole-source inputs (flavour, Tetra Pak packaging); set OTIF improvement plans with the five lowest-OTIF suppliers above and review monthly.';
// CEO
const s0b=b[0],s0i=im[0];const worst=b.reduce((a,r)=>r.total_procurement_cost_PKR_M>a.total_procurement_cost_PKR_M?r:a);
tiles('ceo_t',[['Annual procurement cost (baseline)',fmt(s0b.total_procurement_cost_PKR_M,0),'PKR M, LTM, '+(($('fc').value==='all'&&$('fs').value==='all')?'whole network':'selected slice')+' incl. leakage, quality, holding, disruption'],['Improved package benefit',fmt(s0b.total_procurement_cost_PKR_M-s0i.total_procurement_cost_PKR_M,1),'PKR M per year, base case'],['Best case benefit (lead time +25%)',fmt(im.find(r=>r.scenario==='S5_LeadTime+25').saving_vs_baseline_PKR_M,1),'PKR M'],['Worst scenario cost (baseline)',fmt(worst.total_procurement_cost_PKR_M,0),worst.scenario.replace('_',' ')]]);
barChart('c_sc',b.map((r,i)=>({l:r.scenario.replace('_',' '),v:im[i].saving_vs_baseline_PKR_M,c:S1,t:'Baseline '+fmt(r.total_procurement_cost_PKR_M,0)+' vs improved '+fmt(im[i].total_procurement_cost_PKR_M,0)+' PKR M'})),{L:130,d:1});
$('c_sc').insertAdjacentHTML('beforeend','<table><tr><th>Scenario</th><th>Baseline</th><th>Improved</th><th>Saving</th></tr>'+b.map((r,i)=>`<tr><td>${r.scenario.replace('_',' ')}</td><td>${fmt(r.total_procurement_cost_PKR_M,0)}</td><td>${fmt(im[i].total_procurement_cost_PKR_M,0)}</td><td>${fmt(im[i].saving_vs_baseline_PKR_M,1)}</td></tr>`).join('')+'</table>');
const netS0=(()=>{const bb=scn('Baseline')[0],ii=scn('Improved')[0];return bb.total_procurement_cost_PKR_M-ii.total_procurement_cost_PKR_M})();const kf=netS0?(b[0].total_procurement_cost_PKR_M-im[0].total_procurement_cost_PKR_M)/netS0:0;
const sn=DATA.sens.map(r=>({l:r.assumption.replace(/ \(.*\)/,''),lo:r.benefit_at_low_PKR_M*kf,hi:r.benefit_at_high_PKR_M*kf,rev:r.reverses_recommendation.startsWith('YES')}));
{const W=520,rowH=26,H=sn.length*rowH+34,L=250;const all=sn.flatMap(s=>[s.lo,s.hi,0]);const mn=Math.min(...all),mx=Math.max(...all),xx=v=>L+(W-L-20)*(v-mn)/(mx-mn||1);let g=`<line x1="${xx(0)}" x2="${xx(0)}" y1="0" y2="${H-24}" stroke="var(--bad)"/><text x="${xx(0)}" y="${H-8}" text-anchor="middle">0 = break-even</text>`;
sn.forEach((s,k)=>{const a=Math.min(s.lo,s.hi),c=Math.max(s.lo,s.hi);g+=`<text x="${L-6}" y="${k*rowH+16}" text-anchor="end">${s.l}</text><rect x="${xx(a)}" y="${k*rowH+5}" width="${Math.max(xx(c)-xx(a),2)}" height="14" rx="3" fill="${s.rev?S2:S1}" data-k="${k}"/>`});
$('c_sens').innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="100%">${g}</svg><div class="leg"><span><i style="background:var(--s1)"></i>Benefit stays positive</span><span><i style="background:var(--s2)"></i>Can turn negative</span></div>`;
$('c_sens').querySelectorAll('rect').forEach(r=>{r.onmousemove=e=>{const s=sn[+r.dataset.k];showTip(e,'<b>'+s.l+'</b><br>Benefit at low: '+fmt(s.lo,1)+' | at high: '+fmt(s.hi,1)+' PKR M')};r.onmouseleave=hideTip})}
const neg=DATA.sens.filter(r=>r.reverses_recommendation.startsWith('YES')).map(r=>r.assumption);
$('ceo_i').textContent='The improved package lowers total procurement cost in every scenario (PKR '+fmt(s0b.total_procurement_cost_PKR_M-s0i.total_procurement_cost_PKR_M,1)+' M a year in the base case, more under supplier failure, material cost +12% and longer lead times). The recommendation reverses only if: '+(neg.length?neg.join('; '):'none of the tested assumptions')+'.';
$('ceo_r').textContent='Approve the package in stages: first the no-regret items (maverick control, invoice and discount recovery, safety stock reset); then the second flavour source and a quality programme only if its cost stays below the break-even in the sensitivity chart. Replace all ASSUMED inputs with real company data before committing capital.'}
document.querySelectorAll('#nav button').forEach(b=>b.onclick=()=>{document.querySelectorAll('#nav button,section').forEach(e=>e.classList.remove('on'));b.classList.add('on');$(b.dataset.t).classList.add('on')});
['fy','fc','fs'].forEach(i=>$(i).onchange=render);render();
</script></body></html>"""
open(OUT, "w").write(HTML.replace("__DATA__", json.dumps(DATA, separators=(",", ":"), default=float)))
print("written", OUT, round(len(HTML) / 1024), "KB template; cube rows", len(g))

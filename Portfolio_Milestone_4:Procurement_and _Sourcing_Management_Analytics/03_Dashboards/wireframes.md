# Dashboard wireframes (build: 03_Dashboards/build_dashboards.py -> M4_Dashboards.html)
Every page header: "Illustrative model built from public information and synthetic data. Not company internal data." Slicers (Year, Category group, Supplier) sit in one row under the tabs.
```
PROCUREMENT MANAGER   [tiles: Committed | Invoiced/Paid | Leakage | Negotiated savings | PR->PO days | Match exceptions]
  [Trend: committed/invoiced/paid by month]      [Trend: leakage by month]
  [Exception: lowest-OTIF suppliers + 85% line]  [Exception table: top leakage suppliers]
  Insight box | Recommendation box
COO                   [tiles: OTIF | On-time/In-full | NCR | PR->PO | Sole-source share]
  [Trend: OTIF/on-time/in-full]   [Scatter: spend vs supply risk, 4 segments]
  [Trend: PR->PO days + NCR]      [Bars: lost production days, baseline vs improved, 6 scenarios]
  Insight | Recommendation
CEO                   [tiles: Baseline cost | Package benefit | Best case | Worst scenario]
  [Bars: saving by scenario + table]   [Range bars: assumption sensitivity, break-even line]
  Insight | Recommendation
```

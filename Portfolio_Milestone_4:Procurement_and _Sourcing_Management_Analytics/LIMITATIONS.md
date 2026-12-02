# Limitations and Honest Boundaries
1. **All records are synthetic.** No Nestlé internal data was used. Only Tetra Pak Pakistan Ltd's existence as a packaging supplier to Nestlé Pakistan is REAL (E5); its terms, prices and performance are invented.
2. **Calibration is by design:** I chose bands (OTIF 70-90%, maverick 6-10%, BOM+packaging 85-95% of spend) and checks V44-V46 confirm the generator lands inside them. This shows internal consistency, not realism.
3. **25,000 lines for one SKU** is reachable only with many MRO, indirect, service and logistics lines (about 75% of lines but about 11% of spend). Item-level MRO frequencies are inflated and must not be used for real planning.
4. **FX:** USD/PKR anchors for Nov-2025 (~280.6) and Nov-2026 (~276.6) are REAL (E6); the rest of the path is ASSUMED. USD spend is only about 6.7% of spend, so FX results are small.
5. **Scenario engine:** margin per pack, outage probabilities/durations, hedge and second-source terms, quality-programme effect are ASSUMED. The baseline holds safety stock fixed at current lead-time variability, so the lead-time scenario favours the improved package partly because it re-sets stock; I treat the base-case saving (PKR 15.9 m) as the headline. Baseline unavailability (about 22 days a year) is a model output, not an observation.
6. **Supplier scorecard** is validated by construction (parameters generate the outcomes). Independent evidence is the 46-check suite, three raw-table recalculations and byte-reproducible regeneration.
7. **Excel:** the workbook recreates the deterministic cost components with formulas; holding and lost-production costs are pasted Python values. Power Query steps are written for you to run and were **not executed** here.
8. **Dashboards** are HTML with a precomputed month x category x supplier cube; the CEO tab is not sliceable (LTM scenario model).
9. Dec 2026 is not generated (as-of date 30 Nov 2026). Open POs, GRNs, invoices, NCRs and payments are deliberate.

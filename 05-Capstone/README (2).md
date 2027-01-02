# Capstone: Supply Chain Control Tower
One file, `Fruita_Vitals_Control_Tower.html`, joins the four milestones into one decision system. Download it and double-click to open. It works offline.

| Chapter | Question it answers |
|---|---|
| 1 The brief | What is the business problem? |
| 2 Boardroom | How healthy is the supply chain in 60 seconds? |
| 3 Demand | What is likely next? |
| 4 Inventory | Where will we run short? |
| 5 Procurement | Why are deliveries late, and where do savings leak? |
| 6 Early warning (ML) | Which purchase orders will be late? |
| 7 Network and risk | What breaks the network? |
| 8 Decision room | What happens if one assumption changes? |
| 9 Evidence | Can the board trust the numbers? |

## How the modules connect
Demand forecast → DC reorder points → plant output → bill of materials → purchase orders → ML alerts → action.

## Machine learning in short
- **Target:** purchase order line delivered after its promised date (20% of lines).
- **Method:** logistic regression. Trained on 2024 to June 2025, validated on July to December 2025, tested on 7,590 lines from 2026.
- **Result at the 25% threshold:** recall 22%, precision 29%, AUC 0.59. The riskiest tenth is late 30% of the time, the safest tenth 13%.
- **Two hard rules sit above the model:** already overdue, or an import not shipped 21 days before its due date.
- **Limit:** most lateness in this data is random, so treat scores as warnings.

## Files
| File | Content |
|---|---|
| `Fruita_Vitals_Control_Tower.html` | The dashboard |
| `Fruita_Vitals_Capstone.ipynb` | Notebook that rebuilds the results and checks 14 numbers against the dashboard |
| `Fruita_Vitals_Capstone_Workbook.xlsx` | Excel workbook with live formulas |
| `Capstone_Final_Report.pdf` | Final report |
| `Capstone_Final_Presentation.pptx` | Final presentation |
| `Board_Recommendation.pdf` | One-page memo for management |
| `Supply_Chain_Maps_and_Findings.pdf` | Supply chain maps and findings |
| `po_risk_register.csv` | All 304 open order lines with risk, band and action |
| `demand_forecast_next_4_months.csv` | Forecast and 80% range |
| `replenishment_orders_30Nov2026.csv` | Stock, reorder point and order size for 8 DCs |
| `kpi_definitions.csv` | Meaning, formula, period, unit and source of every KPI |

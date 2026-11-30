"""
package_submission.py
=====================
IBA Karachi | MGT-353 | Portfolio Milestone 2
Nestlé Pakistan — Fruita Vitals Inventory Analytics

Creates the final LMS submission ZIP and validates all required deliverables.
Run from the project root directory.

Usage:
    python package_submission.py

Output:
    MGT353_Portfolio_M2_[StudentName].zip
    submission_checklist.txt
"""

import os
import zipfile
import hashlib
import datetime

# ── Configuration ──────────────────────────────────────────────────────────────
STUDENT_NAME  = "STUDENT_NAME_HERE"           # Replace before submitting
STUDENT_ID    = "STUDENT_ID_HERE"
GITHUB_URL    = "https://github.com/GITHUB_USERNAME/nestle-fruita-vitals-scm-mgt353"
ZIP_NAME      = f"MGT353_Portfolio_M2_{STUDENT_NAME.replace(' ','_')}.zip"

# Required deliverables — check these all exist before zipping
REQUIRED_FILES = {
    # BOM deliverables (00_BOM/)
    "00_BOM/bom_generator.py"              : "BOM Python generator (seed 42)",
    "00_BOM/product_master.csv"            : "Product master",
    "00_BOM/bom_header.csv"                : "BOM header",
    "00_BOM/bom_lines.csv"                 : "BOM lines (23 columns)",
    "00_BOM/material_master.csv"           : "Material master",
    "00_BOM/routing_process.csv"           : "Routing process",
    "00_BOM/equipment_master.csv"          : "Equipment master",
    "00_BOM/equipment_material_links.csv"  : "Equipment-MRO links",
    "00_BOM/supplier_category_map.csv"     : "Supplier category map",
    "00_BOM/requirements_explosion_1000_units.csv" : "Requirements explosion 1,000 units",
    "00_BOM/validation_report.csv"         : "BOM validation report",
    "00_BOM/assumptions_register.csv"      : "BOM assumptions register",
    "00_BOM/data_dictionary.csv"           : "BOM data dictionary",
    "00_BOM/README.md"                     : "BOM README",
    # Synthetic data (01_data/)
    "01_data/data_synthesis.py"            : "Data synthesis Python (seed 42)",
    "01_data/demand_daily.csv"             : "demand_daily (26,304 rows)",
    "01_data/inventory_daily.csv"          : "inventory_daily (26,304 rows)",
    "01_data/replenishment_orders.csv"     : "replenishment_orders (~1,241 rows)",
    "01_data/costs_and_policy.csv"         : "costs_and_policy (24 rows)",
    "01_data/suppliers_and_lead_times.csv" : "suppliers_and_lead_times (24 rows)",
    "01_data/exceptions.csv"               : "exceptions (~2,943 rows)",
    "01_data/synthesis_validation.csv"     : "Synthesis validation report",
    # Analysis (02_analysis/)
    "02_analysis/inventory_analysis.py"            : "Analysis Python (Steps 2-7)",
    "02_analysis/step2_demand_stats.csv"           : "Step 2: Demand statistics",
    "02_analysis/step2_lt_stats.csv"               : "Step 2: Lead-time statistics",
    "02_analysis/step3_safety_stock_rop.csv"        : "Step 3: Safety stock and ROP",
    "02_analysis/step4_eoq_policy.csv"             : "Step 4: EOQ and SC cost",
    "02_analysis/step5_abc_xyz_performance.csv"    : "Step 5: ABC/XYZ performance",
    "02_analysis/step5_slow_movers.csv"            : "Step 5: Slow movers",
    "02_analysis/step6_policy_comparison.csv"      : "Step 6: Policy comparison",
    "02_analysis/step6_sensitivity.csv"            : "Step 6: Sensitivity analysis",
    "02_analysis/step7_assumption_failures.csv"    : "Step 7: Assumption failures",
    "02_analysis/step7_demand_lt_correlation.csv"  : "Step 7: Demand-LT correlation",
    "02_analysis/kpi_inventory_manager.csv"        : "KPI: Inventory Manager",
    "02_analysis/kpi_coo.csv"                      : "KPI: COO",
    "02_analysis/kpi_ceo.csv"                      : "KPI: CEO",
    "02_analysis/reconciliation_excel.csv"         : "Excel reconciliation table",
    # Dashboards (03_dashboards/)
    "03_dashboards/fruita_vitals_dashboard.html"   : "Three-tab interactive dashboard",
    # Root level
    "management_recommendation.md"                : "1-2 page management recommendation",
    "kpi_catalogue.csv"                            : "KPI catalogue (20 KPIs)",
    "ai_error_correction_log.csv"                  : "AI error/correction log",
    "requirements.txt"                             : "Python dependencies",
    "README.md"                                    : "Project README",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()[:12]


def check_deliverables():
    print("\n── Deliverable check ───────────────────────────────────────────")
    missing, found = [], []
    for path, desc in REQUIRED_FILES.items():
        if os.path.exists(path):
            size_kb = os.path.getsize(path) / 1024
            found.append((path, desc, size_kb))
            print(f"  ✓  {path:<55} {size_kb:>7.1f} KB")
        else:
            missing.append((path, desc))
            print(f"  ✗  {path:<55} MISSING — {desc}")
    return found, missing


def build_zip(found):
    print(f"\n── Building ZIP: {ZIP_NAME} ─────────────────────────────────────")
    with zipfile.ZipFile(ZIP_NAME, 'w', zipfile.ZIP_DEFLATED) as zf:
        for path, desc, _ in found:
            zf.write(path)
            print(f"  + {path}")
        # Add a submission manifest
        manifest = (
            f"# Submission Manifest\n"
            f"Student : {STUDENT_NAME} ({STUDENT_ID})\n"
            f"Date    : {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            f"GitHub  : {GITHUB_URL}\n"
            f"Files   : {len(found)}\n\n"
            + "\n".join(f"{p}  |  {d}" for p, d, _ in found)
        )
        zf.writestr("MANIFEST.txt", manifest)
    zip_mb = os.path.getsize(ZIP_NAME) / (1024*1024)
    print(f"\n  ZIP created: {ZIP_NAME}  ({zip_mb:.1f} MB)")
    return zip_mb


def write_checklist(found, missing):
    with open("submission_checklist.txt", "w") as f:
        f.write(f"MGT-353 Portfolio Milestone 2 — Submission Checklist\n")
        f.write(f"Student: {STUDENT_NAME}  |  ID: {STUDENT_ID}\n")
        f.write(f"GitHub:  {GITHUB_URL}\n")
        f.write(f"Date:    {datetime.datetime.now().strftime('%Y-%m-%d')}\n")
        f.write("="*65 + "\n\n")
        f.write(f"FOUND ({len(found)} of {len(REQUIRED_FILES)}):\n")
        for p, d, kb in found:
            f.write(f"  [X] {p:<52} {kb:>7.1f} KB  —  {d}\n")
        if missing:
            f.write(f"\nMISSING ({len(missing)}):\n")
            for p, d in missing:
                f.write(f"  [ ] {p:<52}  —  {d}\n")
        f.write("\nBEFORE SUBMIT — verify:\n")
        f.write("  [ ] GitHub repo is public and URL is correct in README\n")
        f.write("  [ ] All CSV files open correctly in Excel\n")
        f.write("  [ ] Python scripts run with 'python bom_generator.py' and 'python data_synthesis.py'\n")
        f.write("  [ ] Dashboard opens in browser and all 3 tabs load\n")
        f.write("  [ ] Seed 42 produces same row counts (demand_daily: 26,304; inventory_daily: 26,304)\n")
        f.write("  [ ] All public data claims are verifiable; all synthetic rows labelled SYNTHETIC\n")
        f.write("  [ ] Every team member can explain EOQ formula, ROP formula and ABC/XYZ classification\n")
        f.write("  [ ] Management recommendation includes 3 independently checked calculations\n")
    print("  Checklist written: submission_checklist.txt")


if __name__ == "__main__":
    print("MGT-353 Portfolio Milestone 2 — Submission Packager")
    print("="*60)
    found, missing = check_deliverables()
    if missing:
        print(f"\n  ⚠  {len(missing)} file(s) missing — resolve before submitting")
    else:
        print(f"\n  ✓  All {len(REQUIRED_FILES)} deliverables found")
    if found:
        build_zip(found)
    write_checklist(found, missing)
    print("\nDone. Upload ZIP to IBA LMS and paste GitHub URL in the submission form.")

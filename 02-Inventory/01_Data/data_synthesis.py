# =============================================================================
# DATA SYNTHESIS — Nestlé Fruita Vitals 200 ml (Product Family)
# IBA Karachi | Supply Chain Analytics MGT-353 | Portfolio Milestone 2
#
# DISCLAIMER: ALL DATA IS SYNTHETIC — generated for academic purposes only.
# Not Nestlé Pakistan internal data. All quantities, prices and events are
# simulated to reflect realistic FMCG supply-chain conditions in Pakistan.
# Every row carries provenance_tag = 'SYNTHETIC'.
#
# Output tables (01_data/):
#   demand_daily.csv              26,304 rows  (3 SKU × 8 DC × 1,096 days)
#   inventory_daily.csv           26,304 rows  (same grain as demand_daily)
#   replenishment_orders.csv      ~850  rows
#   costs_and_policy.csv             24 rows   (3 SKU × 8 DC)
#   suppliers_and_lead_times.csv     24 rows
#   exceptions.csv                ~500 rows
#   synthesis_validation.csv         10 checks
#
# numpy / rng seed = 42 | Date range: 2024-01-01 → 2026-12-31 (36 months)
# =============================================================================

import pandas as pd
import numpy as np
import math
import os
from datetime import date, timedelta
from collections import defaultdict

np.random.seed(42)
rng = np.random.default_rng(42)

OUTPUT_DIR = '01_data'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# CONSTANTS  (all ASSUMED unless noted REAL)
# ---------------------------------------------------------------------------
PACKS_PER_SHIPPER      = 27       # CONFIRMED
LOT_SIZE_CARTONS       = 27       # order must be multiple of 1 shipper
MOQ_CARTONS            = 540      # 20 shippers — minimum dispatch (ASSUMED)
ORDERING_COST_PKR      = 2_500    # PKR per replenishment order (ASSUMED)
ANNUAL_HOLDING_RATE    = 0.25     # 25 % of unit value per year (ASSUMED)
SHORTAGE_COST_PKR      = 8        # PKR per lost-sale carton per day (ASSUMED)
SHELF_LIFE_DAYS        = 180      # 6 months — Fruita Vitals (ASSUMED)
SLOW_MOVER_DAYS        = 60       # flag if DoS > 60 days (ASSUMED)
DAMAGE_RATE            = 0.0008   # 0.08 % of issues per day (ASSUMED)
RETURN_RATE            = 0.008    # 0.8 % of prior-day fulfilled (ASSUMED)
PARTIAL_DELIVERY_PROB  = 0.10     # 10 % orders arrive partially (ASSUMED)
DISRUPTION_PER_YEAR    = 2        # extra-delay events per route per year

# Unit cost by SKU (PKR — from BOM cost roll-up; Apple/Grape ASSUMED variants)
UNIT_COST_PKR = {'FV-MG-200': 32.91, 'FV-AP-200': 32.50, 'FV-GR-200': 33.20}

# ---------------------------------------------------------------------------
# DATE RANGE
# ---------------------------------------------------------------------------
START_DATE = date(2024, 1, 1)
END_DATE   = date(2026, 12, 31)
ALL_DATES  = [START_DATE + timedelta(days=i)
              for i in range((END_DATE - START_DATE).days + 1)]  # 1,096 days

# ---------------------------------------------------------------------------
# SKU DEFINITIONS
# ---------------------------------------------------------------------------
SKUS = {
    'FV-MG-200': {'name': 'Fruita Vitals Mango 200ml',  'bom_id': 'BOM-001', 'cv': 0.20},
    'FV-AP-200': {'name': 'Fruita Vitals Apple 200ml',  'bom_id': 'BOM-002', 'cv': 0.22},
    'FV-GR-200': {'name': 'Fruita Vitals Grape 200ml',  'bom_id': 'BOM-003', 'cv': 0.28},
}

# ---------------------------------------------------------------------------
# LOCATIONS  (8 distribution centres; plant = Shekhupura)
# lt_avg / lt_std = transit days from Shekhupura (ASSUMED)
# ---------------------------------------------------------------------------
LOCATIONS = {
    'DC-KHI': {'name': 'Karachi DC',    'region': 'South',         'lt_avg': 4.0, 'lt_std': 0.80},
    'DC-LHR': {'name': 'Lahore DC',     'region': 'Central',       'lt_avg': 1.5, 'lt_std': 0.30},
    'DC-ISB': {'name': 'Islamabad DC',  'region': 'North',         'lt_avg': 2.5, 'lt_std': 0.50},
    'DC-FSD': {'name': 'Faisalabad DC', 'region': 'Central',       'lt_avg': 1.5, 'lt_std': 0.30},
    'DC-MUL': {'name': 'Multan DC',     'region': 'South-Central', 'lt_avg': 2.5, 'lt_std': 0.50},
    'DC-PES': {'name': 'Peshawar DC',   'region': 'North-West',    'lt_avg': 4.0, 'lt_std': 0.80},
    'DC-HYD': {'name': 'Hyderabad DC',  'region': 'South',         'lt_avg': 3.0, 'lt_std': 0.60},
    'DC-QTA': {'name': 'Quetta DC',     'region': 'West',          'lt_avg': 5.0, 'lt_std': 1.20},
}

# ---------------------------------------------------------------------------
# BASE DAILY DEMAND  (cartons, before seasonality; ASSUMED)
# Mango ~60 %, Apple ~25 %, Grape ~15 % of total Fruita Vitals volume
# ---------------------------------------------------------------------------
BASE_DEMAND = {
    ('FV-MG-200','DC-KHI'): 500, ('FV-MG-200','DC-LHR'): 400,
    ('FV-MG-200','DC-ISB'): 180, ('FV-MG-200','DC-FSD'): 160,
    ('FV-MG-200','DC-MUL'): 130, ('FV-MG-200','DC-PES'): 100,
    ('FV-MG-200','DC-HYD'):  90, ('FV-MG-200','DC-QTA'):  50,
    ('FV-AP-200','DC-KHI'): 208, ('FV-AP-200','DC-LHR'): 167,
    ('FV-AP-200','DC-ISB'):  75, ('FV-AP-200','DC-FSD'):  67,
    ('FV-AP-200','DC-MUL'):  54, ('FV-AP-200','DC-PES'):  42,
    ('FV-AP-200','DC-HYD'):  38, ('FV-AP-200','DC-QTA'):  21,
    ('FV-GR-200','DC-KHI'): 125, ('FV-GR-200','DC-LHR'): 100,
    ('FV-GR-200','DC-ISB'):  45, ('FV-GR-200','DC-FSD'):  40,
    ('FV-GR-200','DC-MUL'):  33, ('FV-GR-200','DC-PES'):  25,
    ('FV-GR-200','DC-HYD'):  23, ('FV-GR-200','DC-QTA'):  13,
}

# ---------------------------------------------------------------------------
# SEASONAL FACTORS  (Jan=1 … Dec=12; Pakistan juice market; ASSUMED)
# Peak: June (summer); trough: December (winter)
# ---------------------------------------------------------------------------
MONTHLY_FACTORS = {
    1: 0.78, 2: 0.82, 3: 1.05, 4: 1.25,
    5: 1.35, 6: 1.45, 7: 1.40, 8: 1.30,
    9: 1.00,10: 0.88,11: 0.82,12: 0.75,
}

# ---------------------------------------------------------------------------
# RAMADAN & EID CALENDARS  (approximate; subject to moon sighting)
# ---------------------------------------------------------------------------
_RAMADAN_RANGES = [
    (date(2024, 3, 11), date(2024, 4,  9)),
    (date(2025, 3,  1), date(2025, 3, 29)),
    (date(2026, 2, 18), date(2026, 3, 19)),
]
RAMADAN_SET = set()
for _s, _e in _RAMADAN_RANGES:
    _d = _s
    while _d <= _e:
        RAMADAN_SET.add(_d); _d += timedelta(days=1)

PRE_RAMADAN_SET = set()
for _s, _e in _RAMADAN_RANGES:
    for _off in range(1, 8):
        PRE_RAMADAN_SET.add(_s - timedelta(days=_off))

_EID_ANCHORS = [
    date(2024, 4, 10), date(2024, 6, 17),   # Eid-ul-Fitr, Eid-ul-Adha 2024
    date(2025, 3, 30), date(2025, 6,  7),
    date(2026, 3, 20), date(2026, 5, 27),
]
EID_DAYS, PRE_EID_DAYS = set(), set()
for _a in _EID_ANCHORS:
    for _off in range(3):  EID_DAYS.add(_a + timedelta(days=_off))
    for _off in range(1, 4): PRE_EID_DAYS.add(_a - timedelta(days=_off))

# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------
def demand_multiplier(dt: date, sku_id: str) -> float:
    """Combined seasonal + calendar event multiplier for one day."""
    m = MONTHLY_FACTORS[dt.month]
    if dt in RAMADAN_SET:      m *= 1.40
    elif dt in PRE_RAMADAN_SET: m *= 1.18
    if dt in PRE_EID_DAYS:     m *= 1.22
    elif dt in EID_DAYS:       m *= 0.55   # holiday — low offtake
    if sku_id == 'FV-GR-200':  m = m * 0.88 + 0.10  # dampen Grape seasonality
    return round(m, 4)


def generate_promo_dates(sku_id: str, loc_id: str, n_per_yr: float = 2.5):
    """Random promotional windows (~5–14 days each, 2–3 per year per pair)."""
    days = set()
    for yr in [2024, 2025, 2026]:
        n = max(1, int(round(np.random.normal(n_per_yr, 0.5))))
        for _ in range(n):
            start_doy = np.random.randint(1, 330)
            promo_start = date(yr, 1, 1) + timedelta(days=int(start_doy))
            dur = int(np.random.randint(5, 15))
            for d in range(dur):
                day = promo_start + timedelta(days=d)
                if START_DATE <= day <= END_DATE:
                    days.add(day)
    return days


def generate_disruption_dates(loc_id: str, n_per_yr: int = DISRUPTION_PER_YEAR):
    """Dates when a supplier disruption adds 2–5 extra lead-time days."""
    days = set()
    for yr in [2024, 2025, 2026]:
        n = max(0, int(round(np.random.normal(n_per_yr, 0.4))))
        for _ in range(n):
            doy = np.random.randint(1, 365)
            d = date(yr, 1, 1) + timedelta(days=int(doy))
            if START_DATE <= d <= END_DATE:
                days.add(d)
    return days


def round_to_lot(qty: float, lot: int = LOT_SIZE_CARTONS, moq: int = MOQ_CARTONS) -> int:
    return max(moq, math.ceil(qty / lot) * lot)


def baseline_rop(avg_d: float, avg_lt: float) -> int:
    """Suboptimal ROP: no safety stock — generates stockouts during peaks."""
    return round_to_lot(avg_d * avg_lt)


def baseline_oq(avg_d: float, cycle_days: int = 21) -> int:
    """Order qty = 3-week supply (not EOQ; creates cost inefficiency)."""
    return round_to_lot(avg_d * cycle_days)


def optimal_rop(avg_d: float, avg_lt: float,
                std_d: float, std_lt: float, z: float = 1.645) -> int:
    """
    ROP with safety stock (independent variable demand AND lead time):
        σ_DLT = √(avg_LT × σd² + d̄² × σL²)
        ROP   = d̄ × L̄ + Z × σ_DLT
    """
    sigma_dlt = math.sqrt(avg_lt * std_d**2 + avg_d**2 * std_lt**2)
    return round_to_lot(avg_d * avg_lt + z * sigma_dlt)


def eoq(annual_d: float, unit_cost: float,
        S: float = ORDERING_COST_PKR, r: float = ANNUAL_HOLDING_RATE) -> int:
    """EOQ = √(2DS / H)   where H = unit_cost × r."""
    H = unit_cost * r
    if H <= 0 or annual_d <= 0:
        return MOQ_CARTONS
    return round_to_lot(math.sqrt(2 * annual_d * S / H))


# =============================================================================
# MAIN SIMULATION
# Generates demand_daily, inventory_daily, replenishment_orders, exceptions
# =============================================================================
def run_simulation():
    demand_rows, inventory_rows, orders_list, exceptions_list = [], [], [], []
    po_ctr = [0]

    def new_po(dt, sku, loc, emergency=False):
        po_ctr[0] += 1
        t = 'EMG' if emergency else 'PO'
        return f"{t}-{dt.strftime('%Y%m%d')}-{sku[-5:]}-{loc}-{po_ctr[0]:04d}"

    for sku_id, sku_info in SKUS.items():
        cv        = sku_info['cv']
        unit_cost = UNIT_COST_PKR[sku_id]

        for loc_id, loc_info in LOCATIONS.items():
            lt_avg = loc_info['lt_avg']
            lt_std = loc_info['lt_std']
            base_d = BASE_DEMAND[(sku_id, loc_id)]

            # ── Pre-generate promotion & disruption calendars ───────────────
            promo_dates  = generate_promo_dates(sku_id, loc_id)
            disrupt_dates = generate_disruption_dates(loc_id)

            # ── Pre-generate all gross demand values ─────────────────────────
            seas_arr  = np.array([demand_multiplier(dt, sku_id) for dt in ALL_DATES])
            promo_arr = np.array([1.28 if dt in promo_dates else 1.0 for dt in ALL_DATES])
            comb_arr  = seas_arr * promo_arr
            means     = base_d * comb_arr
            stds      = means * cv

            gross_arr = np.round(np.maximum(0, np.random.normal(means, stds))).astype(int)

            # Intermittent demand: Grape at small DCs (13 cartons/day base)
            if sku_id == 'FV-GR-200' and base_d <= 25:
                zero_mask = np.random.random(len(ALL_DATES)) < 0.12
                gross_arr[zero_mask] = 0

            # ── Inventory state ──────────────────────────────────────────────
            avg_base = base_d * np.mean(list(MONTHLY_FACTORS.values()))
            curr_rop = baseline_rop(avg_base, lt_avg)
            curr_oq  = baseline_oq(avg_base)
            init_stk = round_to_lot(avg_base * 14)   # 2-week opening stock

            opening_stock      = init_stk
            on_order           = 0
            pending_orders     = defaultdict(int)     # {arrival_date: qty}
            backorders         = 0
            last_order_date    = None
            consec_stockout    = 0
            prev_fulfilled     = 0

            for i, dt in enumerate(ALL_DATES):

                # 1. Receive deliveries arriving today
                receipts = pending_orders.pop(dt, 0)
                on_order = max(0, on_order - receipts)

                # 2. Customer returns (~0.8 % of yesterday's fulfilled)
                if i > 0:
                    returns = max(0, int(round(
                        prev_fulfilled * np.random.normal(RETURN_RATE, 0.002))))
                else:
                    returns = 0

                # 3. Available stock
                available = opening_stock + receipts + returns

                # 4. Demand fulfillment
                g_demand  = int(gross_arr[i])
                fulfilled = min(g_demand, available)
                lost_sales = g_demand - fulfilled
                stockout_flag = 1 if lost_sales > 0 else 0

                if stockout_flag:
                    consec_stockout += 1
                    exceptions_list.append({
                        'exception_id'            : f'EXC-SO-{len(exceptions_list)+1:05d}',
                        'date'                    : dt.isoformat(),
                        'sku_id'                  : sku_id,
                        'location_id'             : loc_id,
                        'exception_type'          : 'STOCKOUT',
                        'quantity_affected_cartons': lost_sales,
                        'value_PKR'               : round(lost_sales * unit_cost),
                        'root_cause'              : 'ROP has no safety-stock buffer',
                        'action_taken'            : 'Emergency order raised' if consec_stockout == 3 else 'Expedite checked',
                        'resolved_flag'           : 0,
                        'provenance_tag'          : 'SYNTHETIC',
                    })
                else:
                    consec_stockout = 0

                # 5. Damage / shrinkage (~0.08 % probability, ~0.1–0.5 % of issues)
                damage = 0
                if fulfilled > 0 and np.random.random() < DAMAGE_RATE * fulfilled:
                    damage_raw = max(1, int(round(
                        fulfilled * np.random.uniform(0.001, 0.005))))
                    # Cap so stock cannot go negative
                    damage = min(damage_raw, max(0, available - fulfilled))
                    exceptions_list.append({
                        'exception_id'            : f'EXC-DM-{len(exceptions_list)+1:05d}',
                        'date'                    : dt.isoformat(),
                        'sku_id'                  : sku_id,
                        'location_id'             : loc_id,
                        'exception_type'          : 'DAMAGE',
                        'quantity_affected_cartons': damage,
                        'value_PKR'               : round(damage * unit_cost),
                        'root_cause'              : 'Handling damage in DC',
                        'action_taken'            : 'Written off; stock adjusted',
                        'resolved_flag'           : 1,
                        'provenance_tag'          : 'SYNTHETIC',
                    })

                # 6. Quarterly cycle-count adjustment (1 Jan, Apr, Jul, Oct)
                cc_adj = 0
                is_cc  = (dt.day == 1 and dt.month in [1, 4, 7, 10])
                if is_cc:
                    cc_raw = int(round(
                        (available - fulfilled - damage) * np.random.normal(0, 0.015)))
                    # Bound: cannot take more than remaining stock
                    cc_adj = max(cc_raw, -(available - fulfilled - damage))
                    if abs(cc_adj) > 5:
                        exceptions_list.append({
                            'exception_id'            : f'EXC-CC-{len(exceptions_list)+1:05d}',
                            'date'                    : dt.isoformat(),
                            'sku_id'                  : sku_id,
                            'location_id'             : loc_id,
                            'exception_type'          : 'CYCLE_COUNT_VARIANCE',
                            'quantity_affected_cartons': abs(cc_adj),
                            'value_PKR'               : round(abs(cc_adj) * unit_cost),
                            'root_cause'              : 'Bin-count discrepancy at quarterly cycle',
                            'action_taken'            : 'Investigated; stock adjusted',
                            'resolved_flag'           : 1,
                            'provenance_tag'          : 'SYNTHETIC',
                        })

                # 7. Total adjustments and closing stock
                total_adj     = -damage + cc_adj
                closing_stock = max(0, available - fulfilled + total_adj)

                # 8. Backorders (50 % of lost sales become backorders)
                if lost_sales > 0:
                    backorders = int(lost_sales * 0.5)
                else:
                    backorders = max(0, backorders - receipts)

                # 9. Inventory position
                inv_pos = closing_stock + on_order - backorders

                # 10. Replenishment trigger  (continuous-review, baseline ROP)
                min_days_since_last = 3
                days_since = (dt - last_order_date).days if last_order_date else 999
                trigger = (inv_pos <= curr_rop) and (days_since >= min_days_since_last)
                emergency = trigger and (consec_stockout >= 3)

                if trigger:
                    # Lead time (with variability + disruption)
                    lt_draw = max(1, int(round(np.random.normal(lt_avg, lt_std))))
                    if dt in disrupt_dates:
                        lt_draw += int(np.random.randint(2, 6))
                        exc_id = f'EXC-DIS-{len(exceptions_list)+1:05d}'
                        exceptions_list.append({
                            'exception_id'            : exc_id,
                            'date'                    : dt.isoformat(),
                            'sku_id'                  : sku_id,
                            'location_id'             : loc_id,
                            'exception_type'          : 'SUPPLIER_DISRUPTION',
                            'quantity_affected_cartons': curr_oq,
                            'value_PKR'               : round(curr_oq * unit_cost),
                            'root_cause'              : 'Transport disruption on route',
                            'action_taken'            : 'Lead time extended; monitored',
                            'resolved_flag'           : 1,
                            'provenance_tag'          : 'SYNTHETIC',
                        })

                    promised_lt = int(round(lt_avg))
                    actual_arr  = dt + timedelta(days=lt_draw)
                    expected_arr = dt + timedelta(days=promised_lt)

                    oq = curr_oq
                    if emergency:
                        oq = round_to_lot(max(oq, avg_base * 7))

                    # Partial delivery
                    is_partial = np.random.random() < PARTIAL_DELIVERY_PROB
                    if is_partial:
                        pct    = np.random.uniform(0.70, 0.90)
                        qty_1  = round_to_lot(oq * pct)
                        qty_2  = max(0, oq - qty_1)
                        arr_2  = actual_arr + timedelta(days=int(np.random.randint(2, 4)))
                        if arr_2 <= END_DATE and qty_2 > 0:
                            pending_orders[arr_2] += qty_2
                            on_order += qty_2
                        qty_recv = qty_1
                    else:
                        qty_recv = oq

                    if actual_arr <= END_DATE:
                        pending_orders[actual_arr] += qty_recv
                        on_order += qty_recv
                        status = 'PARTIAL' if is_partial else 'RECEIVED'
                        arr_str = actual_arr.isoformat()
                    else:
                        # Order placed near end of period — still in transit
                        on_order += qty_recv
                        status  = 'IN_TRANSIT'
                        arr_str = None
                        lt_draw = None

                    approval_dt = dt + timedelta(days=int(np.random.randint(1, 3)))
                    on_time = (1 if (lt_draw is not None and lt_draw <= promised_lt) else 0)

                    orders_list.append({
                        'order_id'                  : new_po(dt, sku_id, loc_id, emergency),
                        'order_type'                : 'Emergency' if emergency else 'Standard',
                        'order_date'                : dt.isoformat(),
                        'approval_date'             : approval_dt.isoformat(),
                        'supplier_id'               : 'PLT-SHP',
                        'sku_id'                    : sku_id,
                        'location_id'               : loc_id,
                        'ordered_quantity_cartons'  : oq,
                        'ordered_quantity_shippers' : oq // PACKS_PER_SHIPPER,
                        'expected_receipt_date'     : expected_arr.isoformat(),
                        'actual_receipt_date'       : arr_str,
                        'actual_lead_time_days'     : lt_draw,
                        'promised_lead_time_days'   : promised_lt,
                        'receipt_status'            : status,
                        'partial_delivery_flag'     : int(is_partial),
                        'quantity_received_cartons' : qty_recv,
                        'on_time_flag'              : on_time,
                        'disruption_flag'           : int(dt in disrupt_dates),
                        'unit_cost_PKR'             : unit_cost,
                        'total_order_value_PKR'     : round(oq * unit_cost),
                        'provenance_tag'            : 'SYNTHETIC',
                    })
                    last_order_date = dt

                # 11. Derived KPIs
                dos       = closing_stock / max(1, avg_base)
                slow_flag = int(dos > SLOW_MOVER_DAYS)
                alloc     = min(closing_stock, int(round(avg_base * 2)))

                # 12. Demand record
                demand_rows.append({
                    'date'                     : dt.isoformat(),
                    'sku_id'                   : sku_id,
                    'sku_name'                 : sku_info['name'],
                    'location_id'              : loc_id,
                    'location_name'            : loc_info['name'],
                    'region'                   : loc_info['region'],
                    'day_of_week'              : dt.strftime('%A'),
                    'is_weekend'               : int(dt.weekday() >= 5),
                    'month'                    : dt.month,
                    'month_name'               : dt.strftime('%B'),
                    'week_of_year'             : dt.isocalendar()[1],
                    'year'                     : dt.year,
                    'is_ramadan'               : int(dt in RAMADAN_SET),
                    'is_pre_ramadan'           : int(dt in PRE_RAMADAN_SET),
                    'is_eid'                   : int(dt in EID_DAYS),
                    'is_pre_eid'               : int(dt in PRE_EID_DAYS),
                    'is_promotion'             : int(dt in promo_dates),
                    'promotion_type'           : 'TRADE_PROMO' if dt in promo_dates else '',
                    'seasonal_factor'          : float(seas_arr[i]),
                    'demand_index'             : float(comb_arr[i]),
                    'gross_demand_cartons'     : g_demand,
                    'gross_demand_shippers'    : round(g_demand / PACKS_PER_SHIPPER, 2),
                    'fulfilled_demand_cartons' : fulfilled,
                    'lost_sales_cartons'       : lost_sales,
                    'returns_cartons'          : returns,
                    'stockout_flag'            : stockout_flag,
                    'bom_id'                   : sku_info['bom_id'],
                    'provenance_tag'           : 'SYNTHETIC',
                })

                # 13. Inventory record (stock flow identity guaranteed by construction)
                inventory_rows.append({
                    'date'                        : dt.isoformat(),
                    'sku_id'                      : sku_id,
                    'location_id'                 : loc_id,
                    'opening_stock_cartons'       : opening_stock,
                    'receipts_cartons'            : receipts,
                    'returns_cartons'             : returns,
                    'issues_cartons'              : fulfilled,
                    'damage_cartons'              : damage,
                    'cycle_count_adj_cartons'     : cc_adj,
                    'total_adjustments_cartons'   : total_adj,
                    'closing_stock_cartons'       : closing_stock,
                    'closing_stock_shippers'      : round(closing_stock / PACKS_PER_SHIPPER, 2),
                    'on_order_cartons'            : on_order,
                    'backorders_cartons'          : backorders,
                    'allocated_stock_cartons'     : alloc,
                    'inventory_position_cartons'  : inv_pos,
                    'days_of_supply'              : round(dos, 2),
                    'slow_mover_flag'             : slow_flag,
                    'stockout_flag'               : stockout_flag,
                    'inventory_value_PKR'         : round(closing_stock * unit_cost),
                    'is_cycle_count_day'          : int(is_cc),
                    'provenance_tag'              : 'SYNTHETIC',
                })

                # 14. Advance state
                opening_stock  = closing_stock
                prev_fulfilled = fulfilled

    return (pd.DataFrame(demand_rows),
            pd.DataFrame(inventory_rows),
            pd.DataFrame(orders_list),
            pd.DataFrame(exceptions_list))


# =============================================================================
# COSTS & POLICY TABLE
# =============================================================================
def make_costs_policy(demand_df, orders_df):
    rows = []
    for sku_id in SKUS:
        uc = UNIT_COST_PKR[sku_id]
        H  = uc * ANNUAL_HOLDING_RATE
        for loc_id, loc_info in LOCATIONS.items():
            lt_avg = loc_info['lt_avg']
            lt_std = loc_info['lt_std']

            dmask = ((demand_df['sku_id'] == sku_id) &
                     (demand_df['location_id'] == loc_id))
            d = demand_df[dmask]
            avg_d = d['gross_demand_cartons'].mean()
            std_d = d['gross_demand_cartons'].std()
            cv    = std_d / avg_d if avg_d > 0 else 0

            omask = ((orders_df['sku_id'] == sku_id) &
                     (orders_df['location_id'] == loc_id) &
                     orders_df['actual_lead_time_days'].notna())
            o = orders_df[omask]
            avg_lt_act = o['actual_lead_time_days'].mean() if len(o) > 2 else lt_avg
            std_lt_act = o['actual_lead_time_days'].std()  if len(o) > 2 else lt_std

            annual_d = avg_d * 365
            fill_rate = (d['fulfilled_demand_cartons'].sum() /
                         max(1, d['gross_demand_cartons'].sum()))
            so_pct   = d['stockout_flag'].mean() * 100

            avg_base = BASE_DEMAND[(sku_id, loc_id)] * np.mean(list(MONTHLY_FACTORS.values()))
            curr_rop = baseline_rop(avg_base, lt_avg)
            curr_oq  = baseline_oq(avg_base)
            opt_rop  = optimal_rop(avg_d, avg_lt_act, std_d, std_lt_act, z=1.645)
            calc_eoq = eoq(annual_d, uc)

            rows.append({
                'sku_id'                        : sku_id,
                'location_id'                   : loc_id,
                'unit_value_PKR'                : uc,
                'ordering_cost_PKR'             : ORDERING_COST_PKR,
                'annual_holding_rate_pct'       : ANNUAL_HOLDING_RATE * 100,
                'holding_cost_per_unit_per_yr_PKR': round(H, 4),
                'shortage_cost_per_carton_PKR'  : SHORTAGE_COST_PKR,
                'MOQ_cartons'                   : MOQ_CARTONS,
                'lot_size_cartons'              : LOT_SIZE_CARTONS,
                'current_ROP_cartons'           : curr_rop,
                'current_order_qty_cartons'     : curr_oq,
                'current_review_policy'         : 'Continuous-review (s,Q)',
                'review_period_days'            : 1,
                'service_level_target_pct'      : 95.0,
                'avg_daily_demand_cartons'      : round(avg_d, 2),
                'std_daily_demand_cartons'      : round(std_d, 2),
                'cv_demand'                     : round(cv, 4),
                'annual_demand_cartons'         : round(annual_d),
                'avg_lead_time_actual_days'     : round(avg_lt_act, 2),
                'std_lead_time_actual_days'     : round(std_lt_act, 2),
                'promised_lead_time_days'       : lt_avg,
                'sigma_DLT_formula'             : 'sqrt(avg_LT*std_d^2 + avg_d^2*std_LT^2)',
                'calculated_ROP_optimal_95pct'  : opt_rop,
                'calculated_EOQ_cartons'        : calc_eoq,
                'simulated_fill_rate_pct'       : round(fill_rate * 100, 2),
                'simulated_stockout_days_pct'   : round(so_pct, 2),
                'recommended_action'            : (
                    'INCREASE ROP — add safety stock; review EOQ'
                    if fill_rate < 0.95 else 'Policy adequate; monitor LT variability'),
                'provenance_tag'                : 'DERIVED from SYNTHETIC demand simulation',
            })
    return pd.DataFrame(rows)


# =============================================================================
# SUPPLIERS & LEAD TIMES TABLE
# =============================================================================
def make_suppliers_lt(orders_df):
    rows = []
    for sku_id in SKUS:
        for loc_id, loc_info in LOCATIONS.items():
            lt_avg = loc_info['lt_avg']
            lt_std = loc_info['lt_std']

            mask = ((orders_df['sku_id'] == sku_id) &
                    (orders_df['location_id'] == loc_id) &
                    orders_df['actual_lead_time_days'].notna())
            o = orders_df[mask]
            n = len(o)
            if n > 2:
                h_avg = o['actual_lead_time_days'].mean()
                h_std = o['actual_lead_time_days'].std()
                on_time_pct = o['on_time_flag'].mean() * 100
                disrupt_cnt = int(o['disruption_flag'].sum())
                partial_cnt = int(o['partial_delivery_flag'].sum())
            else:
                h_avg, h_std = lt_avg, lt_std
                on_time_pct, disrupt_cnt, partial_cnt = 90.0, 0, 0

            variability_pct = round(h_std / h_avg * 100, 1) if h_avg > 0 else 0

            rows.append({
                'supplier_id'                   : 'PLT-SHP',
                'supplier_name'                 : 'Shekhupura Plant (Nestlé Internal)',
                'sku_id'                        : sku_id,
                'location_id'                   : loc_id,
                'route'                         : f'Shekhupura → {loc_info["name"]}',
                'historical_lead_time_avg_days' : round(h_avg, 2),
                'historical_lead_time_std_days' : round(h_std, 2),
                'promised_lead_time_days'       : lt_avg,
                'lead_time_variability_pct'     : variability_pct,
                'reliability_pct'               : round(on_time_pct, 1),
                'observations_total'            : n,
                'disruption_events'             : disrupt_cnt,
                'partial_deliveries'            : partial_cnt,
                'provenance_tag'                : 'DERIVED from SYNTHETIC replenishment history',
            })
    return pd.DataFrame(rows)


# =============================================================================
# VALIDATION
# =============================================================================
def validate(demand_df, inventory_df, orders_df, costs_df):
    checks = []

    def chk(label, ok, warn_on_fail, detail_ok, detail_fail):
        status = 'PASS' if ok else ('WARN' if warn_on_fail else 'FAIL')
        checks.append({'check': label,
                       'status': status,
                       'detail': detail_ok if ok else detail_fail})

    # V1 — Row count
    n = len(demand_df)
    chk('V1 — demand_daily rows ≥ 25,000', n >= 25_000, False,
        f'{n:,} rows ✓', f'Only {n:,} rows — increase SKUs or locations')

    # V2 — No negative closing stock
    neg = (inventory_df['closing_stock_cartons'] < 0).sum()
    chk('V2 — No negative closing stock', neg == 0, False,
        'All closing_stock_cartons ≥ 0 ✓', f'{neg} negative values')

    # V3 — Stock flow identity
    inv = inventory_df
    computed = (inv['opening_stock_cartons'] + inv['receipts_cartons'] +
                inv['returns_cartons'] - inv['issues_cartons'] +
                inv['total_adjustments_cartons'])
    discrepancy = (abs(computed - inv['closing_stock_cartons']) > 1).sum()
    chk('V3 — Stock flow identity: closing = opening + receipts + returns − issues + adj',
        discrepancy == 0, False,
        'Identity holds for all 26,304 rows ✓', f'{discrepancy} discrepancies')

    # V4 — fulfilled ≤ gross demand
    over = (demand_df['fulfilled_demand_cartons'] > demand_df['gross_demand_cartons']).sum()
    chk('V4 — fulfilled_demand ≤ gross_demand', over == 0, False,
        'No over-fulfillment ✓', f'{over} violations')

    # V5 — lost_sales = gross − fulfilled
    err5 = (abs((demand_df['gross_demand_cartons'] - demand_df['fulfilled_demand_cartons'])
                - demand_df['lost_sales_cartons']) > 0).sum()
    chk('V5 — lost_sales = gross_demand − fulfilled_demand', err5 == 0, False,
        'Identity holds ✓', f'{err5} discrepancies')

    # V6 — Fill rate per SKU in 90–99 %
    for sku in SKUS:
        d  = demand_df[demand_df['sku_id'] == sku]
        fr = d['fulfilled_demand_cartons'].sum() / max(1, d['gross_demand_cartons'].sum())
        chk(f'V6 — Fill rate {sku} in 90–99 %', 0.90 <= fr <= 0.99, True,
            f'{fr*100:.1f} % ✓', f'{fr*100:.1f} % — outside 90–99 % range')

    # V7 — Date range correct
    mn, mx = demand_df['date'].min(), demand_df['date'].max()
    chk('V7 — Date range 2024-01-01 → 2026-12-31',
        mn == START_DATE.isoformat() and mx == END_DATE.isoformat(), False,
        f'{mn} to {mx} ✓', f'Got {mn} to {mx}')

    # V8 — All 24 SKU-location pairs present
    pairs = demand_df.groupby(['sku_id', 'location_id']).ngroups
    chk('V8 — All 24 SKU-location pairs present', pairs == 24, False,
        f'{pairs} pairs ✓', f'Only {pairs} pairs found')

    # V9 — No duplicate grain rows
    dupes = demand_df.duplicated(['date', 'sku_id', 'location_id']).sum()
    chk('V9 — No duplicate date-SKU-location rows', dupes == 0, False,
        'No duplicates ✓', f'{dupes} duplicates')

    # V10 — Order count in reasonable range
    n_ord = len(orders_df)
    chk('V10 — Replenishment orders in range 400–1,500', 400 <= n_ord <= 1_500, True,
        f'{n_ord} orders ✓', f'{n_ord} orders — check trigger logic')

    return pd.DataFrame(checks)


# =============================================================================
# MAIN
# =============================================================================
if __name__ == '__main__':
    banner = '=' * 68
    print(f'\n{banner}')
    print('  DATA SYNTHESIS — Nestlé Fruita Vitals 200 ml')
    print('  IBA Karachi | MGT-353 | numpy seed = 42')
    print(f'{banner}\n  Running simulation …')

    demand_df, inv_df, orders_df, exc_df = run_simulation()

    print(f'  Simulation complete.')
    print(f'  demand_daily     : {len(demand_df):>7,} rows')
    print(f'  inventory_daily  : {len(inv_df):>7,} rows')
    print(f'  replen_orders    : {len(orders_df):>7,} rows')
    print(f'  exceptions       : {len(exc_df):>7,} rows\n')

    print('  Building policy and supplier tables …')
    costs_df    = make_costs_policy(demand_df, orders_df)
    sup_lt_df   = make_suppliers_lt(orders_df)

    print('  Validating …')
    val_df = validate(demand_df, inv_df, orders_df, costs_df)

    print(f'\n{banner}')
    print('  VALIDATION REPORT')
    print(f'{banner}')
    for _, row in val_df.iterrows():
        icon = {'PASS': '✓', 'WARN': '⚠', 'FAIL': '✗'}[row['status']]
        print(f'  {icon}  [{row["status"]}]  {row["check"]}')
        print(f'          {row["detail"]}')

    # ── Export ────────────────────────────────────────────────────────────────
    exports = {
        'demand_daily.csv'               : demand_df,
        'inventory_daily.csv'            : inv_df,
        'replenishment_orders.csv'       : orders_df,
        'costs_and_policy.csv'           : costs_df,
        'suppliers_and_lead_times.csv'   : sup_lt_df,
        'exceptions.csv'                 : exc_df,
        'synthesis_validation.csv'       : val_df,
    }
    for fname, df in exports.items():
        path = os.path.join(OUTPUT_DIR, fname)
        df.to_csv(path, index=False)

    print(f'\n{banner}')
    print('  FILES EXPORTED TO 01_data/')
    print(f'{banner}')
    for fname in exports:
        path = os.path.join(OUTPUT_DIR, fname)
        print(f'  {fname:<42}  {os.path.getsize(path)/1024:>7.1f} KB')

    # ── Summary KPIs ─────────────────────────────────────────────────────────
    total_demand   = demand_df['gross_demand_cartons'].sum()
    total_fulfilled= demand_df['fulfilled_demand_cartons'].sum()
    total_lost     = demand_df['lost_sales_cartons'].sum()
    overall_fr     = total_fulfilled / max(1, total_demand) * 100
    stockout_days  = demand_df['stockout_flag'].mean() * 100
    total_orders   = len(orders_df)
    total_exc      = len(exc_df)
    end_inv_val    = inv_df[inv_df['date'] == END_DATE.isoformat()]['inventory_value_PKR'].sum()

    print(f'\n{banner}')
    print('  DATASET SUMMARY')
    print(f'{banner}')
    print(f'  Rows in demand_daily      : {len(demand_df):>12,}')
    print(f'  Date range                : {demand_df["date"].min()} → {demand_df["date"].max()}')
    print(f'  SKU-location pairs        : {demand_df.groupby(["sku_id","location_id"]).ngroups:>12}')
    print(f'  Total gross demand        : {total_demand:>12,} cartons')
    print(f'  Total fulfilled demand    : {total_fulfilled:>12,} cartons')
    print(f'  Total lost sales          : {total_lost:>12,} cartons')
    print(f'  Overall fill rate         : {overall_fr:>12.2f} %')
    print(f'  Stockout days (% of rows) : {stockout_days:>12.2f} %')
    print(f'  Replenishment orders      : {total_orders:>12,}')
    print(f'  Exception events          : {total_exc:>12,}')
    print(f'  Closing inventory value   : PKR {end_inv_val/1e6:>8.2f} M (at {END_DATE})')
    print(f'{banner}')
    print('  DATA SYNTHESIS COMPLETE — READY FOR STEP 2 ANALYSIS')
    print(f'{banner}\n')

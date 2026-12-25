import os
import sqlite3
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'olist.db')
EXCEL_PATH = os.path.join(BASE_DIR, 'dashboard', 'olist_sql_reconciliation.xlsx')

print(f"Connecting to database: {DB_PATH}")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

wb = openpyxl.Workbook()
# Remove default sheet
wb.remove(wb.active)

# Color Palette & Styles
NAVY_HEADER = "1B365D"
LIGHT_BLUE = "D9E1F2"
ZEBRA_FILL = "F2F2F2"
GREEN_MATCH = "C6EFCE"
GREEN_TEXT = "006100"
RED_ALERT = "FFC7CE"
RED_TEXT = "9C0006"

font_title = Font(name="Calibri", size=16, bold=True, color="1B365D")
font_subtitle = Font(name="Calibri", size=11, italic=True, color="595959")
font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
font_bold = Font(name="Calibri", size=11, bold=True)
font_regular = Font(name="Calibri", size=11)
font_match = Font(name="Calibri", size=11, bold=True, color=GREEN_TEXT)
font_alert = Font(name="Calibri", size=11, bold=True, color=RED_TEXT)
PENDING_FILL = "FFF2CC"
PENDING_TEXT = "7F6000"
font_pending = Font(name="Calibri", size=11, bold=True, color=PENDING_TEXT)
fill_pending = PatternFill(start_color=PENDING_FILL, end_color=PENDING_FILL, fill_type="solid")
fill_input = PatternFill(start_color="EEF4FA", end_color="EEF4FA", fill_type="solid")

fill_header = PatternFill(start_color=NAVY_HEADER, end_color=NAVY_HEADER, fill_type="solid")
fill_zebra = PatternFill(start_color=ZEBRA_FILL, end_color=ZEBRA_FILL, fill_type="solid")
fill_match = PatternFill(start_color=GREEN_MATCH, end_color=GREEN_MATCH, fill_type="solid")
fill_alert = PatternFill(start_color=RED_ALERT, end_color=RED_ALERT, fill_type="solid")

thin_border = Border(
    left=Side(style='thin', color='D9D9D9'),
    right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'),
    bottom=Side(style='thin', color='D9D9D9')
)
top_double_bottom = Border(
    top=Side(style='thin', color='000000'),
    bottom=Side(style='double', color='000000')
)

# ==============================================================================
# SHEET 1: EXECUTIVE RECONCILIATION & JOIN TRAP PROOF
# ==============================================================================
ws1 = wb.create_sheet(title="Executive_Reconciliation")
ws1.views.sheetView[0].showGridLines = True

ws1["B2"] = "Olist E-Commerce Analysis: SQL Baseline & Join-Trap Audit Template"
ws1["B2"].font = font_title
ws1["B3"] = "Paste exported Power BI values into column D to run a live variance check (no pre-filled fake parity)"
ws1["B3"].font = font_subtitle

# Query metrics from fact_orders
cursor.execute("""
    SELECT 
        COUNT(*),
        COUNT(CASE WHEN order_status = 'delivered' THEN 1 END),
        ROUND(SUM(merchandise_revenue), 2),
        ROUND(SUM(freight_revenue), 2),
        ROUND(SUM(total_order_value), 2),
        ROUND(SUM(total_payment_value), 2),
        COUNT(DISTINCT customer_unique_id),
        COUNT(CASE WHEN is_late_delivery = 1 THEN 1 END),
        COUNT(CASE WHEN is_late_delivery = 0 THEN 1 END),
        ROUND(AVG(CASE WHEN is_late_delivery = 0 THEN review_score END), 2),
        ROUND(AVG(CASE WHEN is_late_delivery = 1 THEN review_score END), 2),
        ROUND(AVG(review_score), 2)
    FROM fact_orders;
""")
(total_orders, delivered_orders, merch_rev, freight_rev, total_order_val, total_payment_val,
 unique_customers, late_count, ontime_count, ontime_review, late_review, overall_review) = cursor.fetchone()

# Cartesian join trap query
cursor.execute("SELECT ROUND(SUM(i.price), 2), COUNT(*) FROM raw_order_items i JOIN raw_order_payments p ON i.order_id = p.order_id;")
trap_rev, trap_rows = cursor.fetchone()

headers1 = [
    "Metric Description", "SQL Fact Engine (Source of Truth)", "Power BI Measure (Paste Export)",
    "Cartesian Join Trap (Unaggregated)", "Variance (SQL vs BI)", "Audit Status"
]

row_start = 5
for col_idx, h in enumerate(headers1, start=2):
    cell = ws1.cell(row=row_start, column=col_idx, value=h)
    cell.font = font_header
    cell.fill = fill_header
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws1.row_dimensions[row_start].height = 28

metrics_data = [
    ("Total Order Count (All Statuses)", total_orders, None, total_orders, "#,##0"),
    ("Delivered Orders Count", delivered_orders, None, delivered_orders, "#,##0"),
    ("Merchandise Revenue (BRL)", merch_rev, None, trap_rev, "R$#,##0.00"),
    ("Freight Revenue (BRL)", freight_rev, None, freight_rev, "R$#,##0.00"),
    ("Total Gross Order Value (BRL)", total_order_val, None, trap_rev + freight_rev, "R$#,##0.00"),
    ("Total Customer Payments (BRL)", total_payment_val, None, total_payment_val, "R$#,##0.00"),
    ("Unique Customers (Human Individuals)", unique_customers, None, unique_customers, "#,##0"),
    ("On-Time Deliveries Count", ontime_count, None, ontime_count, "#,##0"),
    ("Late Deliveries Count", late_count, None, late_count, "#,##0"),
    ("Late Delivery Rate (%)", late_count / delivered_orders, None, late_count / delivered_orders, "0.00%"),
    ("Average Review Score (Overall)", overall_review, None, overall_review, "0.00"),
    ("Average Review Score (On-Time)", ontime_review, None, ontime_review, "0.00"),
    ("Average Review Score (Late Deliveries)", late_review, None, late_review, "0.00"),
    ("Satisfaction Gap (On-Time minus Late)", ontime_review - late_review, None, ontime_review - late_review, "0.00")
]

for idx, item in enumerate(metrics_data, start=row_start + 1):
    desc, sql_val, pbi_val, trap_val, fmt = item

    c_desc = ws1.cell(row=idx, column=2, value=desc)
    c_sql = ws1.cell(row=idx, column=3, value=sql_val)
    c_pbi = ws1.cell(row=idx, column=4, value=pbi_val)
    c_trap = ws1.cell(row=idx, column=5, value=trap_val)
    c_var = ws1.cell(row=idx, column=6, value=f'=IF(D{idx}="","",C{idx}-D{idx})')
    c_stat = ws1.cell(row=idx, column=7, value=f'=IF(D{idx}="","PENDING",IF(ABS(ROUND(C{idx}-D{idx},2))<=0.01,"MATCH","MISMATCH"))')

    c_desc.font = font_bold if "Revenue" in desc or "Gap" in desc else font_regular
    c_sql.font = font_regular
    c_pbi.font = font_regular
    c_pbi.fill = fill_input
    c_trap.font = font_regular
    c_var.font = font_regular
    c_stat.font = font_pending
    c_stat.fill = fill_pending
    
    c_sql.number_format = fmt
    c_pbi.number_format = fmt
    c_trap.number_format = fmt
    c_var.number_format = fmt
    
    c_sql.alignment = Alignment(horizontal="right")
    c_pbi.alignment = Alignment(horizontal="right")
    c_trap.alignment = Alignment(horizontal="right")
    c_var.alignment = Alignment(horizontal="right")
    c_stat.alignment = Alignment(horizontal="center")
    
    if idx % 2 == 1:
        c_desc.fill = fill_zebra
        c_sql.fill = fill_zebra
        c_trap.fill = fill_zebra
        c_var.fill = fill_zebra
        
    for col in range(2, 8):
        ws1.cell(row=idx, column=col).border = thin_border
    ws1.row_dimensions[idx].height = 20

# Join Trap Highlight Callout
trap_row = row_start + len(metrics_data) + 2
ws1.cell(row=trap_row, column=2, value="CRITICAL INTERVIEW DIFFERENTIATOR: JOIN TRAP ANALYSIS").font = font_bold
ws1.cell(row=trap_row+1, column=2, value=f"• Unaggregated Join of order_items & order_payments multiplies rows to {trap_rows:,} (vs 112,650 items).").font = font_regular
ws1.cell(row=trap_row+2, column=2, value=f"• Cartesian Trap Revenue: R${trap_rev:,.2f} vs True Revenue: R${merch_rev:,.2f}.").font = font_regular
ws1.cell(row=trap_row+3, column=2, value=f"• Artificial Revenue Inflation: +{((trap_rev - merch_rev)/merch_rev)*100:.2f}% (R${trap_rev - merch_rev:,.2f} phantom revenue).").font = font_alert

# ==============================================================================
# SHEET 2: MONTHLY MOM GROWTH & SLA PERFORMANCE
# ==============================================================================
ws2 = wb.create_sheet(title="Monthly_MoM_Reconciliation")
ws2.views.sheetView[0].showGridLines = True

ws2["B2"] = "Monthly Performance & MoM Growth Audit (2017-01 to 2018-08)"
ws2["B2"].font = font_title
ws2["B3"] = "SQL Window Function LAG() monthly baseline — ready to compare against Power BI DATEADD"
ws2["B3"].font = font_subtitle

headers2 = [
    "Purchase Month", "Total Orders", "Delivered Orders", "Merchandise Revenue (BRL)", 
    "Prior Month Revenue", "MoM Growth %", "Avg Delivery Days", "Late Deliveries", 
    "Late Delivery %", "Avg Review Score"
]

row_start2 = 5
for col_idx, h in enumerate(headers2, start=2):
    cell = ws2.cell(row=row_start2, column=col_idx, value=h)
    cell.font = font_header
    cell.fill = fill_header
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws2.row_dimensions[row_start2].height = 26

cursor.execute("""
WITH monthly_metrics AS (
    SELECT 
        purchase_year_month,
        COUNT(order_id) AS total_orders,
        COUNT(CASE WHEN order_status = 'delivered' THEN 1 END) AS delivered_orders,
        ROUND(SUM(merchandise_revenue), 2) AS total_revenue,
        ROUND(AVG(actual_delivery_days), 1) AS avg_delivery_days,
        SUM(is_late_delivery) AS late_orders_count,
        ROUND(100.0 * SUM(is_late_delivery) / COUNT(CASE WHEN is_late_delivery IS NOT NULL THEN 1 END), 2) AS late_delivery_rate_pct,
        ROUND(AVG(review_score), 2) AS avg_review_score
    FROM fact_orders
    WHERE purchase_year_month >= '2017-01' AND purchase_year_month <= '2018-08'
    GROUP BY purchase_year_month
),
monthly_growth AS (
    SELECT 
        purchase_year_month,
        total_orders,
        delivered_orders,
        total_revenue,
        LAG(total_revenue, 1) OVER (ORDER BY purchase_year_month) AS prev_month_revenue,
        ROUND(
            (total_revenue - LAG(total_revenue, 1) OVER (ORDER BY purchase_year_month)) 
            / LAG(total_revenue, 1) OVER (ORDER BY purchase_year_month), 
            4
        ) AS mom_growth,
        avg_delivery_days,
        late_orders_count,
        late_delivery_rate_pct / 100.0,
        avg_review_score
    FROM monthly_metrics
)
SELECT * FROM monthly_growth ORDER BY purchase_year_month;
""")
monthly_rows = cursor.fetchall()

for idx, r in enumerate(monthly_rows, start=row_start2 + 1):
    ws2.cell(row=idx, column=2, value=r[0]).alignment = Alignment(horizontal="center")
    ws2.cell(row=idx, column=3, value=r[1]).number_format = "#,##0"
    ws2.cell(row=idx, column=4, value=r[2]).number_format = "#,##0"
    ws2.cell(row=idx, column=5, value=r[3]).number_format = "R$#,##0.00"
    ws2.cell(row=idx, column=6, value=r[4]).number_format = "R$#,##0.00"
    
    c_growth = ws2.cell(row=idx, column=7, value=r[5])
    c_growth.number_format = "+0.00%;-0.00%;0.00%"
    
    ws2.cell(row=idx, column=8, value=r[6]).number_format = "0.0"
    ws2.cell(row=idx, column=9, value=r[7]).number_format = "#,##0"
    
    c_late = ws2.cell(row=idx, column=10, value=r[8])
    c_late.number_format = "0.00%"
    
    ws2.cell(row=idx, column=11, value=r[9]).number_format = "0.00"
    
    for c in range(2, 12):
        cell = ws2.cell(row=idx, column=c)
        cell.font = font_regular
        cell.border = thin_border
        if idx % 2 == 1:
            cell.fill = fill_zebra
    ws2.row_dimensions[idx].height = 19

# Auto-fit Column Widths across all sheets
for ws in [ws1, ws2]:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            val = str(cell.value or '')
            if '\n' in val:
                val = max(val.split('\n'), key=len)
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

ws1.column_dimensions["B"].width = 38
ws1.column_dimensions["C"].width = 28
ws1.column_dimensions["D"].width = 26
ws1.column_dimensions["E"].width = 28
ws1.column_dimensions["F"].width = 22
ws1.column_dimensions["G"].width = 16

print(f"Saving formatted Excel workbook to: {EXCEL_PATH}")
wb.save(EXCEL_PATH)
conn.close()
print("Excel reconciliation sheet successfully generated and formatted!")


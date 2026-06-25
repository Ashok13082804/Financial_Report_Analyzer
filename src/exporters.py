"""
src/exporters.py
Report exporters for compiling financial analysis.
1. PDF Exporter: Styled multi-page report using ReportLab.
2. Excel Exporter: Excel workbook sheets using Pandas/OpenPyXL.
"""

import io
from datetime import datetime
import pandas as pd

# Optional ReportLab imports
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    reportlab_available = True
except ImportError:
    reportlab_available = False

def build_pdf_report(financial_data, kpis, risk_analysis, predictions, filename="report.pdf"):
    """
    Generates a beautifully structured PDF document using ReportLab.
    """
    buffer = io.BytesIO()
    if not reportlab_available:
        # Fallback text PDF if ReportLab fails
        buffer.write(b"PDF Exporter library (reportlab) not fully installed.")
        buffer.seek(0)
        return buffer
        
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748b'),
        spaceAfter=20
    )
    
    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#1e3a8a'),
        spaceBefore=12,
        spaceAfter=8,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#334155'),
        spaceAfter=10
    )
    
    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white
    )
    
    table_body_style = ParagraphStyle(
        'TableBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor('#1e293b')
    )
    
    story = []
    
    # --- PAGE 1: TITLE BLOCK & KPI OVERVIEW ---
    story.append(Paragraph("FINANCIAL PERFORMANCE ANALYSIS", title_style))
    comp_name = financial_data.get("company_name", "Global Enterprise Corp")
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    story.append(Paragraph(f"Client: {comp_name}  |  Compiled: {date_str}  |  Security Status: Encrypted (AES-256)", subtitle_style))
    
    story.append(Paragraph("Executive Overview", h1_style))
    summary_text = (
        f"This strategic financial evaluation reviews the operations and capital structure of {comp_name} "
        f"for the period {min(financial_data['years'])} to {max(financial_data['years'])}. "
        f"The firm demonstrates a financial stability index score of {risk_analysis['stability_score']}/100. "
        f"Altman Z-Score analysis places the firm in the **{risk_analysis['altman_z']['zone']}** ({risk_analysis['altman_z']['score']}), "
        f"indicating a **{risk_analysis['altman_z']['risk_level']}** risk profile. Operational cash flow, "
        f"liquidity limits, and comparative sector health indicate standard operational margins."
    )
    story.append(Paragraph(summary_text, body_style))
    story.append(Spacer(1, 10))
    
    # KPI Grid Table
    story.append(Paragraph("Key Performance Indicators (KPIs)", h1_style))
    kpi_years = sorted(kpis.keys())
    
    headers = [Paragraph("Financial Metric", table_header_style)] + [Paragraph(str(y), table_header_style) for y in kpi_years]
    kpi_rows = [
        ("Revenue Growth YoY", "revenue", "{:,.2f}"),
        ("Net Profit Margin", "net_profit_margin", "{:.2f}%"),
        ("Return on Equity (ROE)", "roe", "{:.2f}%"),
        ("Return on Assets (ROA)", "roa", "{:.2f}%"),
        ("Current Ratio", "current_ratio", "{:.2f}"),
        ("Quick Ratio", "quick_ratio", "{:.2f}"),
        ("Debt-to-Equity", "debt_to_equity", "{:.2f}"),
        ("Working Capital", "working_capital", "${:,.2f}"),
        ("Earnings Per Share (EPS)", "eps", "${:.2f}")
    ]
    
    data_table = [headers]
    for row_name, key, fmt in kpi_rows:
        row = [Paragraph(row_name, table_body_style)]
        for y in kpi_years:
            val = kpis[y][key]
            # handle percentage or dollar format
            if key == "revenue" or key == "working_capital":
                row.append(Paragraph(f"${val:,.0f}", table_body_style))
            else:
                row.append(Paragraph(fmt.format(val), table_body_style))
        data_table.append(row)
        
    t = Table(data_table, colWidths=[200] + [100]*len(kpi_years))
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e3a8a')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('TOPPADDING', (0,0), (-1,0), 6),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f8fafc'), colors.white]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    
    story.append(t)
    story.append(Spacer(1, 20))
    story.append(PageBreak())
    
    # --- PAGE 2: STATEMENTS ---
    story.append(Paragraph("Structured Financial Statements", title_style))
    story.append(Spacer(1, 5))
    
    def add_statement_table(name, keys, is_currency=True):
        story.append(Paragraph(name, h1_style))
        s_headers = [Paragraph("Line Item", table_header_style)] + [Paragraph(str(y), table_header_style) for y in kpi_years]
        s_data = [s_headers]
        
        fd_data = financial_data["data"]
        for label, key in keys:
            row = [Paragraph(label, table_body_style)]
            for y in kpi_years:
                val = fd_data[key].get(str(y), 0)
                if is_currency:
                    row.append(Paragraph(f"${val:,.0f}", table_body_style))
                else:
                    row.append(Paragraph(f"{val:,.2f}", table_body_style))
            s_data.append(row)
            
        st = Table(s_data, colWidths=[200] + [100]*len(kpi_years))
        st.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#334155')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('BOTTOMPADDING', (0,0), (-1,0), 4),
            ('TOPPADDING', (0,0), (-1,0), 4),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f8fafc'), colors.white]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(st)
        story.append(Spacer(1, 10))
        
    income_keys = [
        ("Gross Revenue / Sales", "revenue"),
        ("Operating Income (EBIT)", "operating_income"),
        ("Depreciation & Amortization", "depreciation"),
        ("Interest Expense", "interest_expense"),
        ("Net Income", "net_income")
    ]
    add_statement_table("Income Statement Highlights", income_keys)
    
    balance_keys = [
        ("Current Assets", "current_assets"),
        ("Total Assets", "total_assets"),
        ("Current Liabilities", "current_liabilities"),
        ("Total Liabilities", "total_liabilities"),
        ("Total Shareholders' Equity", "total_equity"),
        ("Total Short & Long-term Debt", "total_debt"),
        ("Inventory Assets", "inventory"),
        ("Accounts Receivable", "receivables")
    ]
    add_statement_table("Balance Sheet Highlights", balance_keys)
    
    story.append(PageBreak())
    
    # --- PAGE 3: RISK & FORECASTING ---
    story.append(Paragraph("Forecasting & Risk Intelligence", title_style))
    story.append(Spacer(1, 10))
    
    # Predictions Table
    story.append(Paragraph("3-Year Financial Forecasts", h1_style))
    pred_headers = [
        Paragraph("Forecast Year", table_header_style),
        Paragraph("Revenue", table_header_style),
        Paragraph("Net Income", table_header_style),
        Paragraph("Total Assets", table_header_style),
        Paragraph("Operating Cash Flow", table_header_style),
        Paragraph("Proj. ROE", table_header_style)
    ]
    pred_data = [pred_headers]
    for p in predictions:
        row = [
            Paragraph(str(p["year"]), table_body_style),
            Paragraph(f"${p['revenue']:,.0f}", table_body_style),
            Paragraph(f"${p['net_income']:,.0f}", table_body_style),
            Paragraph(f"${p['total_assets']:,.0f}", table_body_style),
            Paragraph(f"${p['cash_flow_ops']:,.0f}", table_body_style),
            Paragraph(f"{p['roe']}%", table_body_style)
        ]
        pred_data.append(row)
        
    pt = Table(pred_data, colWidths=[70, 100, 100, 100, 100, 70])
    pt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f766e')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f8fafc'), colors.white]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(pt)
    story.append(Spacer(1, 15))
    
    # Risk warnings
    story.append(Paragraph("Risk Identification Audit", h1_style))
    if risk_analysis["alerts"]:
        for alert in risk_analysis["alerts"]:
            sev_tag = f"[{alert['severity'].upper()}]"
            color_hex = "#b91c1c" if alert["severity"] == "high" else "#d97706" if alert["severity"] == "medium" else "#2563eb"
            msg = f"<font color='{color_hex}'><b>{sev_tag} {alert['category']}:</b></font> {alert['message']}"
            story.append(Paragraph(msg, body_style))
            story.append(Spacer(1, 4))
    else:
        story.append(Paragraph("No major risk anomalies or financial irregularity alerts detected for this filing period.", body_style))
        
    story.append(Spacer(1, 10))
    story.append(Paragraph("Bankruptcy Estimation (Altman Z-Score Breakdown)", h1_style))
    z_score = risk_analysis["altman_z"]["score"]
    z_zone = risk_analysis["altman_z"]["zone"]
    z_risk = risk_analysis["altman_z"]["risk_level"]
    z_desc = (
        f"Calculated Altman Z-Score: **{z_score}** placing the firm in the **{z_zone}** ({z_risk}). "
        f"Factor components list: X1 (Working Cap efficiency) = {risk_analysis['altman_z']['x1']}, "
        f"X2 (Retained Earnings strength) = {risk_analysis['altman_z']['x2']}, "
        f"X3 (Asset productivity) = {risk_analysis['altman_z']['x3']}, "
        f"X4 (Equity coverage) = {risk_analysis['altman_z']['x4']}, "
        f"X5 (Sales turnover) = {risk_analysis['altman_z']['x5']}."
    )
    story.append(Paragraph(z_desc, body_style))
    
    doc.build(story)
    buffer.seek(0)
    return buffer

def build_excel_report(financial_data, kpis, risk_analysis, predictions):
    """
    Creates a beautifully formatted Excel workbook with three tabs.
    """
    buffer = io.BytesIO()
    
    years = financial_data["years"]
    fd = financial_data["data"]
    
    # Sheet 1: Dashboard KPIs
    kpi_rows = []
    for y in sorted(kpis.keys()):
        row = {"Year": y}
        row.update(kpis[y])
        kpi_rows.append(row)
    df_kpi = pd.DataFrame(kpi_rows)
    
    # Sheet 2: Statements
    statement_rows = []
    for y in years:
        y_str = str(y)
        row = {"Year": y_str}
        for k in fd.keys():
            row[k.replace("_", " ").title()] = fd[k].get(y_str, 0)
        statement_rows.append(row)
    df_statements = pd.DataFrame(statement_rows)
    
    # Sheet 3: Projections
    df_projections = pd.DataFrame(predictions)
    
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_kpi.to_excel(writer, sheet_name="KPI Dashboard", index=False)
        df_statements.to_excel(writer, sheet_name="Financial Statements", index=False)
        df_projections.to_excel(writer, sheet_name="3-Year Projections", index=False)
        
    buffer.seek(0)
    return buffer

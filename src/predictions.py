"""
src/predictions.py
Predictive intelligence, bankruptcy risk estimation (Altman Z-Score),
forecasting models, and risk anomaly detection engine.
"""

def estimate_altman_z_score(kpi_data, financial_data, year_str):
    """
    Calculates the Altman Z-Score for a specific year to estimate bankruptcy risk.
    Formula: Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 0.99*X5
    X1 = Working Capital / Total Assets
    X2 = Retained Earnings / Total Assets (approximated as 30% of Equity/Assets)
    X3 = Operating Income / Total Assets
    X4 = Book Value of Equity / Total Liabilities
    X5 = Revenue / Total Assets
    """
    fd = financial_data["data"]
    y_str = str(year_str)
    
    try:
        assets = fd["total_assets"].get(y_str, 1)
        liabilities = fd["total_liabilities"].get(y_str, 1)
        equity = fd["total_equity"].get(y_str, 1)
        op_inc = fd["operating_income"].get(y_str, 0)
        rev = fd["revenue"].get(y_str, 0)
        curr_assets = fd["current_assets"].get(y_str, 0)
        curr_liab = fd["current_liabilities"].get(y_str, 1)
        
        working_cap = curr_assets - curr_liab
        
        x1 = working_cap / assets
        x2 = (equity * 0.4) / assets # proxy for retained earnings
        x3 = op_inc / assets
        x4 = equity / liabilities if liabilities else 1
        x5 = rev / assets
        
        z = (1.2 * x1) + (1.4 * x2) + (3.3 * x3) + (0.6 * x4) + (0.99 * x5)
        
        # Determine status
        if z > 2.99:
            zone = "Safe Zone"
            risk = "Low Risk"
            color = "#10b981" # Green
        elif z >= 1.81:
            zone = "Gray Zone"
            risk = "Moderate Risk"
            color = "#f59e0b" # Orange
        else:
            zone = "Distress Zone"
            risk = "High Risk"
            color = "#ef4444" # Red
            
        return {
            "score": round(z, 2),
            "zone": zone,
            "risk_level": risk,
            "color": color,
            "x1": round(x1, 3),
            "x2": round(x2, 3),
            "x3": round(x3, 3),
            "x4": round(x4, 3),
            "x5": round(x5, 3)
        }
    except Exception:
        return {"score": 2.5, "zone": "Gray Zone", "risk_level": "Moderate Risk", "color": "#f59e0b"}

def forecast_financials(financial_data, years_to_project=3):
    """
    Projects statements and KPIs for future years using average historical growth rate.
    """
    years = financial_data["years"]
    fd = financial_data["data"]
    
    # Calculate average annual growth rates
    revs = [fd["revenue"][str(y)] for y in years if str(y) in fd["revenue"]]
    net_incs = [fd["net_income"][str(y)] for y in years if str(y) in fd["net_income"]]
    assets_list = [fd["total_assets"][str(y)] for y in years if str(y) in fd["total_assets"]]
    equity_list = [fd["total_equity"][str(y)] for y in years if str(y) in fd["total_equity"]]
    cash_ops = [fd["cash_flow_ops"][str(y)] for y in years if str(y) in fd["cash_flow_ops"]]
    
    def get_avg_growth(vals):
        if len(vals) < 2:
            return 0.10 # default 10% growth
        growths = []
        for i in range(1, len(vals)):
            prev = vals[i-1]
            if prev != 0:
                growths.append((vals[i] - prev) / abs(prev))
        return sum(growths) / len(growths) if growths else 0.10
        
    rev_growth = get_avg_growth(revs)
    # Clamp extreme growths for realistic projection
    rev_growth = max(-0.2, min(0.3, rev_growth))
    
    net_inc_ratio = (net_incs[-1] / revs[-1]) if net_incs and revs and revs[-1] else 0.10
    assets_ratio = (assets_list[-1] / revs[-1]) if assets_list and revs and revs[-1] else 1.0
    equity_ratio = (equity_list[-1] / assets_list[-1]) if equity_list and assets_list and assets_list[-1] else 0.5
    cash_ops_ratio = (cash_ops[-1] / revs[-1]) if cash_ops and revs and revs[-1] else 0.12
    
    projections = []
    last_year = years[-1]
    last_rev = revs[-1] if revs else 10000000.0
    
    for i in range(1, years_to_project + 1):
        proj_year = last_year + i
        proj_rev = last_rev * ((1 + rev_growth) ** i)
        proj_net = proj_rev * net_inc_ratio
        proj_assets = proj_rev * assets_ratio
        proj_equity = proj_assets * equity_ratio
        proj_liabilities = proj_assets - proj_equity
        proj_cash_ops = proj_rev * cash_ops_ratio
        
        # Calculate mock KPIs
        roe = (proj_net / proj_equity) if proj_equity else 0
        roa = (proj_net / proj_assets) if proj_assets else 0
        net_margin = proj_net / proj_rev if proj_rev else 0
        
        projections.append({
            "year": proj_year,
            "revenue": round(proj_rev, 2),
            "net_income": round(proj_net, 2),
            "total_assets": round(proj_assets, 2),
            "total_equity": round(proj_equity, 2),
            "total_liabilities": round(proj_liabilities, 2),
            "cash_flow_ops": round(proj_cash_ops, 2),
            "roe": round(roe * 100, 2),
            "roa": round(roa * 100, 2),
            "net_profit_margin": round(net_margin * 100, 2)
        })
        
    return projections

def run_risk_engine(kpis, financial_data):
    """
    Checks for financial anomalies, debt risk, liquidity warnings, and stability scores.
    """
    years = financial_data["years"]
    fd = financial_data["data"]
    
    alerts = []
    
    # 1. Compare last 2 years for drops or spikes
    if len(years) >= 2:
        y1, y2 = str(years[-2]), str(years[-1])
        
        # Revenue drop alert
        rev1 = fd["revenue"].get(y1, 0)
        rev2 = fd["revenue"].get(y2, 0)
        if rev1 > 0:
            rev_growth = (rev2 - rev1) / rev1
            if rev_growth < -0.05:
                alerts.append({
                    "severity": "high",
                    "category": "Revenue Drop",
                    "message": f"Revenue declined by {abs(round(rev_growth*100, 1))}% YoY from {y1} to {y2}."
                })
            elif rev_growth > 0.25:
                alerts.append({
                    "severity": "info",
                    "category": "High Growth",
                    "message": f"Rapid revenue expansion of {round(rev_growth*100, 1)}% YoY detected."
                })
                
        # Expense spike alert (using Operating Income/Revenue relation)
        op_inc1 = fd["operating_income"].get(y1, 0)
        op_inc2 = fd["operating_income"].get(y2, 0)
        exp1 = rev1 - op_inc1
        exp2 = rev2 - op_inc2
        if exp1 > 0:
            exp_growth = (exp2 - exp1) / exp1
            rev_growth = (rev2 - rev1) / rev1 if rev1 > 0 else 0
            if exp_growth > rev_growth + 0.05:
                alerts.append({
                    "severity": "medium",
                    "category": "Expense Spike",
                    "message": f"Operating expenses grew by {round(exp_growth*100, 1)}% YoY, outstripping revenue growth of {round(rev_growth*100, 1)}%."
                })

    # 2. Leverage and Liquidity Checks (current year)
    curr_y = str(years[-1])
    current_ratio = kpis[curr_y]["current_ratio"]
    debt_equity = kpis[curr_y]["debt_to_equity"]
    net_income = kpis[curr_y]["net_income"]
    cash_ops = fd["cash_flow_ops"].get(curr_y, 0)
    
    # Liquidity check
    if current_ratio < 1.0:
        alerts.append({
            "severity": "high",
            "category": "Liquidity Warning",
            "message": f"Working capital is negative (Current Ratio: {current_ratio}). Imminent liquidity crunch risk."
        })
    elif current_ratio < 1.5:
        alerts.append({
            "severity": "medium",
            "category": "Liquidity Alert",
            "message": f"Current Ratio is tight at {current_ratio}. Liquidity buffer is slim."
        })
        
    # Debt check
    if debt_equity > 2.0:
        alerts.append({
            "severity": "high",
            "category": "Debt Risk",
            "message": f"Debt-to-Equity is highly leveraged at {debt_equity}. High interest burden danger."
        })
    elif debt_equity > 1.2:
        alerts.append({
            "severity": "medium",
            "category": "Debt Monitor",
            "message": f"Moderately leveraged capital structure (Debt-to-Equity: {debt_equity})."
        })
        
    # Cash flow warning
    if cash_ops < 0:
        alerts.append({
            "severity": "high",
            "category": "Cash Flow Alert",
            "message": f"Operating Cash Flow is negative ({cash_ops}). Company is burning cash from core operations."
        })
    elif cash_ops < net_income * 0.5:
        alerts.append({
            "severity": "medium",
            "category": "Earnings Quality",
            "message": "Operating Cash Flow is significantly below Net Income. Potential earnings quality anomalies."
        })
        
    # 3. Calculate stability score out of 100
    # Current Ratio: up to 20 pts (2.0+ is full, linear down)
    # Debt to Equity: up to 20 pts (0.5 or less is full, linear down)
    # Net Profit Margin: up to 20 pts (15%+ is full)
    # Altman Z Score: up to 20 pts (3.0+ is full)
    # Operating Cash Flow positive: 20 pts
    
    stability_score = 0
    
    # Current Ratio points
    stability_score += min(20, max(0, int(current_ratio * 10)))
    
    # Debt Equity points
    if debt_equity <= 0.5:
        stability_score += 20
    else:
        stability_score += max(0, int(20 - (debt_equity - 0.5) * 10))
        
    # Net Margin points
    npm = kpis[curr_y]["net_profit_margin"]
    if npm > 15:
        stability_score += 20
    else:
        stability_score += max(0, int(npm * 1.33))
        
    # Altman Z-Score points
    z = estimate_altman_z_score(kpis, financial_data, curr_y)
    z_val = z["score"]
    if z_val > 3.0:
        stability_score += 20
    elif z_val >= 1.8:
        stability_score += 10 + int((z_val - 1.8) * 8.3)
    else:
        stability_score += max(0, int(z_val * 5.5))
        
    # Cash Flow point
    if cash_ops > 0:
        stability_score += 20
    else:
        stability_score += 5 # some base points
        
    # Limit stability score
    stability_score = min(100, max(10, stability_score))
    
    return {
        "stability_score": stability_score,
        "alerts": alerts,
        "altman_z": z
    }

"""
app.py
Main web server for the AI Financial Report Analysis Platform.
Handles uploads, analytics computations, RAG chat, and downloads.
"""

import os
import uuid
import json
from pathlib import Path
from functools import wraps
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_file, make_response, session, redirect, url_for

from src.parsers import extract_content
from src.analyzer import extract_financial_data, calculate_kpis
from src.predictions import run_risk_engine, forecast_financials, estimate_altman_z_score
from src.rag_engine import ask_assistant
from src.exporters import build_pdf_report, build_excel_report

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = "finsight_financial_secret_key"

USERS_FILE = Path("output/users.json")
LOGS_FILE = Path("output/security_logs.json")

def init_users_db():
    users = {}
    if USERS_FILE.exists():
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                users = json.load(f)
        except Exception:
            pass
            
    if "cfo@finsight.ai" not in users:
        users["cfo@finsight.ai"] = {
            "password": "password123",
            "mfa_secret": "123456",
            "role": "cfo",
            "name": "Alex Mercier"
        }
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, indent=2)

def log_security_event(username, event, status):
    logs = []
    if LOGS_FILE.exists():
        try:
            with open(LOGS_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except Exception:
            pass
            
    logs.insert(0, {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": username,
        "event": event,
        "status": status
    })
    
    logs = logs[:100]
    with open(LOGS_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2)

init_users_db()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

# Ensure directories exist
UPLOAD_FOLDER = Path("uploads")
UPLOAD_FOLDER.mkdir(exist_ok=True)
Path("output").mkdir(exist_ok=True)

# Path to active report cache
CACHE_FILE = Path("output/active_report.json")

# Core industry benchmarks for comparison
BENCHMARKS = {
    "Technology": {
        "revenue_growth": 20.0,
        "net_margin": 18.0,
        "roe": 15.0,
        "current_ratio": 2.2,
        "debt_equity": 0.4,
        "working_capital_factor": 0.25
    },
    "Retail": {
        "revenue_growth": 6.5,
        "net_margin": 4.5,
        "roe": 12.0,
        "current_ratio": 1.4,
        "debt_equity": 0.9,
        "working_capital_factor": 0.12
    },
    "Healthcare": {
        "revenue_growth": 10.0,
        "net_margin": 12.0,
        "roe": 14.0,
        "current_ratio": 1.8,
        "debt_equity": 0.6,
        "working_capital_factor": 0.18
    },
    "Energy": {
        "revenue_growth": 5.0,
        "net_margin": 8.0,
        "roe": 9.0,
        "current_ratio": 1.2,
        "debt_equity": 1.3,
        "working_capital_factor": 0.08
    },
    "Financial Services": {
        "revenue_growth": 8.0,
        "net_margin": 22.0,
        "roe": 11.0,
        "current_ratio": 1.5,
        "debt_equity": 2.5,
        "working_capital_factor": 0.05
    }
}

def get_demo_report():
    """
    Returns a default demo financial dataset for visual display on load.
    """
    years = [2023, 2024, 2025]
    data = {
        "revenue": {"2023": 8500000.0, "2024": 10800000.0, "2025": 14200000.0},
        "net_income": {"2023": 1350000.0, "2024": 1950000.0, "2025": 2840000.0},
        "operating_income": {"2023": 2100000.0, "2024": 2900000.0, "2025": 4100000.0},
        "total_assets": {"2023": 9500000.0, "2024": 12400000.0, "2025": 15800000.0},
        "total_equity": {"2023": 5200000.0, "2024": 6900000.0, "2025": 9200000.0},
        "total_liabilities": {"2023": 4300000.0, "2024": 5500000.0, "2025": 6600000.0},
        "current_assets": {"2023": 3800000.0, "2024": 5200000.0, "2025": 6800000.0},
        "current_liabilities": {"2023": 2100000.0, "2024": 2600000.0, "2025": 3000000.0},
        "total_debt": {"2023": 2000000.0, "2024": 2400000.0, "2025": 2500000.0},
        "cash_balance": {"2023": 1500000.0, "2024": 2200000.0, "2025": 3100000.0},
        "inventory": {"2023": 800000.0, "2024": 1100000.0, "2025": 1200000.0},
        "receivables": {"2023": 1100000.0, "2024": 1400000.0, "2025": 1800000.0},
        "depreciation": {"2023": 400000.0, "2024": 500000.0, "2025": 650000.0},
        "interest_expense": {"2023": 120000.0, "2024": 150000.0, "2025": 180000.0},
        "cash_flow_ops": {"2023": 1650000.0, "2024": 2350000.0, "2025": 3280000.0},
        "cash_flow_inv": {"2023": -760000.0, "2024": -980000.0, "2025": -1250000.0},
        "cash_flow_fin": {"2023": -390000.0, "2024": -670000.0, "2025": -1030000.0}
    }
    
    report = {
        "filename": "demo_apextech_2025.xlsx",
        "type": "excel",
        "company_name": "ApexTech SaaS Ltd",
        "years": years,
        "data": data,
        "text": "ApexTech SaaS Ltd annual financial filing context. Showing robust 24% revenue expansion and stable 18% margins due to subscription growth. Operating cash flow rose to $3.28M in 2025."
    }
    
    # Calculate derived stats
    kpis = calculate_kpis(report)
    risk_analysis = run_risk_engine(kpis, report)
    predictions = forecast_financials(report)
    
    report["kpis"] = kpis
    report["risk_analysis"] = risk_analysis
    report["predictions"] = predictions
    return report

def load_active_report():
    """
    Loads report from file cache. If not found, initializes and saves the demo report.
    """
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
            
    demo = get_demo_report()
    save_active_report(demo)
    return demo

def save_active_report(report):
    """
    Saves active report to the file cache.
    """
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.is_json:
            data = request.get_json() or {}
            username = data.get("username", "").strip()
            password = data.get("password", "").strip()
            mfa = data.get("mfa", "").strip()
        else:
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "").strip()
            mfa = request.form.get("mfa", "").strip()
            
        if USERS_FILE.exists():
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                users = json.load(f)
        else:
            users = {}
            
        user = users.get(username)
        if user and user["password"] == password:
            if mfa != user.get("mfa_secret", "123456"):
                log_security_event(username, "Login Attempt (MFA Invalid)", "FAILED")
                return jsonify({"error": "Invalid 2FA/MFA passcode. Use 123456."}), 401
                
            session["user"] = username
            session["role"] = user["role"]
            session["name"] = user["name"]
            log_security_event(username, "Successful User Login", "SUCCESS")
            return jsonify({"status": "success", "redirect": "/"})
            
        log_security_event(username, "Failed Login Attempt (Wrong Password)", "FAILED")
        return jsonify({"error": "Invalid credentials. Hint: cfo@finsight.ai / password123"}), 401
        
    return render_template("login.html")

@app.route("/register", methods=["POST"])
def register():
    if request.is_json:
        data = request.get_json() or {}
        username = data.get("username", "").strip().lower()
        password = data.get("password", "").strip()
        name = data.get("name", "").strip()
        role = data.get("role", "cfo").strip()
        mfa = data.get("mfa", "123456").strip()
    else:
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "").strip()
        name = request.form.get("name", "").strip()
        role = request.form.get("role", "cfo").strip()
        mfa = request.form.get("mfa", "123456").strip()
        
    if not username or not password or not name:
        return jsonify({"error": "All fields are required (Name, Email, Password)."}), 400
        
    if USERS_FILE.exists():
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                users = json.load(f)
        except Exception:
            users = {}
    else:
        users = {}
        
    if username in users:
        return jsonify({"error": "An account with this email already exists."}), 400
        
    users[username] = {
        "password": password,
        "mfa_secret": mfa if mfa else "123456",
        "role": role,
        "name": name
    }
    
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)
        
    log_security_event(username, "New User Registration", "SUCCESS")
    return jsonify({"status": "success", "message": "Account created successfully. You can now sign in!"})

@app.route("/logout")
def logout():
    username = session.get("user", "System")
    session.clear()
    log_security_event(username, "User Session Logout", "COMPLETED")
    return redirect(url_for("login"))

@app.route("/api/security-logs", methods=["GET"])
@login_required
def get_security_logs():
    logs = []
    if LOGS_FILE.exists():
        try:
            with open(LOGS_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except Exception:
            pass
    return jsonify(logs)

@app.route("/")
@login_required
def index():
    """
    Serves the Single Page Application template.
    """
    return render_template("index.html")

@app.route("/api/report", methods=["GET"])
@login_required
def get_report():
    """
    Fetches the current active report data.
    """
    report = load_active_report()
    # Remove large text dump to speed up API transfer
    report_copy = dict(report)
    if "text" in report_copy and len(report_copy["text"]) > 1000:
        report_copy["text_preview"] = report_copy["text"][:1000] + "..."
        # keep text in real copy, but remove from network payload unless needed
        del report_copy["text"]
    return jsonify(report_copy)

@app.route("/api/upload", methods=["POST"])
@login_required
def upload_file():
    """
    Receives and processes file upload (PDF, Excel, DOCX, CSV).
    """
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
        
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400
        
    # Save file
    file_id = str(uuid.uuid4())[:8]
    ext = Path(file.filename).suffix
    saved_path = UPLOAD_FOLDER / f"{file_id}_{file.filename}"
    file.save(saved_path)
    
    try:
        # 1. Parse file content
        parsed = extract_content(saved_path)
        
        # 2. Extract structured statements & company name
        extracted = extract_financial_data(parsed["text"], file.filename)
        extracted["filename"] = file.filename
        extracted["text"] = parsed["text"]
        extracted["type"] = parsed["type"]
        
        # 3. Calculations
        kpis = calculate_kpis(extracted)
        risk = run_risk_engine(kpis, extracted)
        forecasts = forecast_financials(extracted)
        
        extracted["kpis"] = kpis
        extracted["risk_analysis"] = risk
        extracted["predictions"] = forecasts
        
        # Cache active report
        save_active_report(extracted)
        
        # Remove original text from API response
        res_copy = dict(extracted)
        del res_copy["text"]
        
        return jsonify(res_copy)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to process report: {str(e)}"}), 500

@app.route("/api/chat", methods=["POST"])
@login_required
def chat():
    """
    Queries the financial assistant RAG engine.
    """
    data = request.get_json() or {}
    query = data.get("query", "").strip()
    if not query:
        return jsonify({"error": "Query is required"}), 400
        
    report = load_active_report()
    doc_text = report.get("text", "")
    
    # Format a short KPI summary block to help the local/LLM chatbot know the stats
    kpi_lines = []
    kpis = report.get("kpis", {})
    last_year = str(report.get("years", [2025])[-1])
    if last_year in kpis:
        kpi_lines.append(f"Company: {report.get('company_name')}")
        kpi_lines.append(f"Filing Year: {last_year}")
        kpi_lines.append(f"Revenue: ${kpis[last_year]['revenue']:,.2f}")
        kpi_lines.append(f"Net Income: ${kpis[last_year]['net_income']:,.2f}")
        kpi_lines.append(f"Net Margin: {kpis[last_year]['net_profit_margin']}%")
        kpi_lines.append(f"ROE: {kpis[last_year]['roe']}%")
        kpi_lines.append(f"Current Ratio: {kpis[last_year]['current_ratio']}")
        kpi_lines.append(f"Debt-to-Equity: {kpis[last_year]['debt_to_equity']}")
        kpi_lines.append(f"Altman Z-Score: {report['risk_analysis']['altman_z']['score']} ({report['risk_analysis']['altman_z']['zone']})")
        kpi_lines.append(f"Stability Score: {report['risk_analysis']['stability_score']}/100")
        
    kpi_summary = "\n".join(kpi_lines)
    
    res = ask_assistant(query, doc_text, kpi_summary)
    return jsonify(res)

@app.route("/api/benchmarks", methods=["GET"])
@login_required
def get_benchmarks():
    """
    Returns standard sector benchmark matrices.
    """
    return jsonify(BENCHMARKS)

@app.route("/api/export/pdf", methods=["GET"])
@login_required
def export_pdf():
    """
    Triggers report generation and downloads PDF report.
    """
    report = load_active_report()
    buf = build_pdf_report(
        report,
        report["kpis"],
        report["risk_analysis"],
        report["predictions"]
    )
    
    filename = f"Financial_Audit_{report['company_name'].replace(' ', '_')}.pdf"
    
    return send_file(
        buf,
        as_attachment=True,
        download_name=filename,
        mimetype="application/pdf"
    )

@app.route("/api/export/excel", methods=["GET"])
@login_required
def export_excel():
    """
    Triggers report generation and downloads Excel sheets workbook.
    """
    report = load_active_report()
    buf = build_excel_report(
        report,
        report["kpis"],
        report["risk_analysis"],
        report["predictions"]
    )
    
    filename = f"Financial_Model_{report['company_name'].replace(' ', '_')}.xlsx"
    
    return send_file(
        buf,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/api/export/presentation", methods=["GET"])
@login_required
def get_presentation():
    """
    Returns a printable board meeting summaries slide layout in HTML format.
    """
    report = load_active_report()
    return render_template("presentation.html", report=report)

@app.route("/api/reset", methods=["POST"])
@login_required
def reset_report():
    """
    Resets the session/cache back to the initial ApexTech SaaS demo filing.
    """
    demo = get_demo_report()
    save_active_report(demo)
    return jsonify(demo)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=True)

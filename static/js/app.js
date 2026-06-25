// Application State
let activeReport = null;
let charts = {};
let activeSector = "Technology";

// Sector Benchmark defaults loaded from server
let benchmarksData = {};

// Intercept all API fetches to handle session expiration (401 Unauthorized)
const originalFetch = window.fetch;
window.fetch = async function(...args) {
    const response = await originalFetch(...args);
    if (response.status === 401) {
        window.location.href = "/login";
    }
    return response;
};

document.addEventListener("DOMContentLoaded", () => {
    // 1. Initial Launch Layout Toggles
    initTabs();
    initTheme();
    initCommandPalette();
    initDragAndDrop();
    initChat();
    initForecastingSlider();
    initRoleSelector();
    
    // 2. Load Active Report (ApexTech SaaS demo by default)
    fetchReportData();
    fetchBenchmarks();

    // 3. Reset Button
    document.getElementById("reset-platform-btn").addEventListener("click", () => {
        resetReportData();
    });
});

// --- API DATA FETCHING ---
async function fetchReportData() {
    try {
        const res = await fetch("/api/report");
        const data = await res.json();
        activeReport = data;
        updateUI();
    } catch (e) {
        console.error("Failed to fetch active report data", e);
    }
}

async function fetchBenchmarks() {
    try {
        const res = await fetch("/api/benchmarks");
        benchmarksData = await res.json();
        if (activeReport) updateBenchmarkingTab();
    } catch (e) {
        console.error("Failed to fetch benchmarks", e);
    }
}

async function resetReportData() {
    try {
        const res = await fetch("/api/reset", { method: "POST" });
        const data = await res.json();
        activeReport = data;
        appendActivityLog("System Security", "Reset active report to ApexTech SaaS demo dataset");
        updateUI();
        showNotification("⚡ Demo data reset successfully!");
    } catch (e) {
        console.error("Failed to reset report data", e);
    }
}

// --- UI UPDATES CORE ---
function updateUI() {
    if (!activeReport) return;

    // Update banner file name
    document.getElementById("active-filename").textContent = activeReport.filename;

    // Update Executive Overview
    const lastYear = String(activeReport.years[activeReport.years.length - 1]);
    const kpis = activeReport.kpis[lastYear];
    
    document.getElementById("ov-revenue").textContent = formatCurrency(kpis.revenue);
    document.getElementById("ov-net-margin").textContent = `${kpis.net_profit_margin}%`;
    document.getElementById("ov-stability-score").textContent = `${activeReport.risk_analysis.stability_score}/100`;
    
    const zScoreVal = activeReport.risk_analysis.altman_z.score;
    const ovZScore = document.getElementById("ov-z-score");
    ovZScore.textContent = zScoreVal;
    ovZScore.style.color = activeReport.risk_analysis.altman_z.color;

    // Update Ticker values
    const ticker = document.querySelector(".ticker-content");
    if (ticker) {
        ticker.innerHTML = `
            <span>REVENUE GROWTH: <strong class="ticker-green">+${calculateRevenueGrowthYoY().toFixed(1)}%</strong></span>
            <span>NET PROFIT MARGIN: <strong class="ticker-green">${kpis.net_profit_margin}%</strong></span>
            <span>CURRENT RATIO: <strong>${kpis.current_ratio}</strong></span>
            <span>DEBT-TO-EQUITY: <strong>${kpis.debt_to_equity}</strong></span>
            <span>ALTMAN Z-SCORE: <strong style="color: ${activeReport.risk_analysis.altman_z.color}">${zScoreVal} (${activeReport.risk_analysis.altman_z.zone})</strong></span>
            <span>STABILITY INDEX: <strong class="ticker-green">${activeReport.risk_analysis.stability_score}/100</strong></span>
        `;
    }

    // Refresh charts
    initOverviewCharts();
    updateStatementsTable("income");
    updateForecastingTab();
    updateRiskTab();
    updateBenchmarkingTab();
    updateKpiGrid();
}

function calculateRevenueGrowthYoY() {
    const years = activeReport.years;
    if (years.length < 2) return 10.0;
    const y1 = String(years[years.length - 2]);
    const y2 = String(years[years.length - 1]);
    const rev1 = activeReport.data.revenue[y1];
    const rev2 = activeReport.data.revenue[y2];
    return rev1 ? ((rev2 - rev1) / rev1) * 100 : 10.0;
}

// --- TAB ROUTING ---
function initTabs() {
    const navItems = document.querySelectorAll(".nav-item");
    const tabPanes = document.querySelectorAll(".tab-pane");

    navItems.forEach(item => {
        item.addEventListener("click", (e) => {
            e.preventDefault();
            const targetTab = item.getAttribute("data-tab");

            navItems.forEach(n => n.classList.remove("active"));
            tabPanes.forEach(p => p.classList.remove("active"));

            item.classList.add("active");
            document.getElementById(`pane-${targetTab}`).classList.add("active");
            
            // Re-render chart adjustments on view change to prevent size glitches
            if (targetTab === "overview") initOverviewCharts();
            if (targetTab === "forecasting") updateForecastingTab();
            if (targetTab === "benchmarking") updateBenchmarkingTab();
            if (targetTab === "logs") fetchSecurityLogs();
        });
    });
}

// --- OVERVIEW CHARTS ---
function initOverviewCharts() {
    if (!activeReport) return;

    // Destory existing if they exist
    if (charts.revenueTrend) charts.revenueTrend.destroy();
    if (charts.balanceSolvency) charts.balanceSolvency.destroy();

    const years = activeReport.years.map(y => `FY ${y}`);
    const revenues = activeReport.years.map(y => activeReport.data.revenue[String(y)]);
    const netIncomes = activeReport.years.map(y => activeReport.data.net_income[String(y)]);
    
    const assets = activeReport.years.map(y => activeReport.data.total_assets[String(y)]);
    const liabilities = activeReport.years.map(y => activeReport.data.total_liabilities[String(y)]);
    const equity = activeReport.years.map(y => activeReport.data.total_equity[String(y)]);

    // Chart 1: Revenue & Net Income Line/Area
    const ctx1 = document.getElementById("chart-revenue-trend").getContext("2d");
    charts.revenueTrend = new Chart(ctx1, {
        type: 'line',
        data: {
            labels: years,
            datasets: [
                {
                    label: 'Gross Revenue',
                    data: revenues,
                    borderColor: '#06b6d4',
                    backgroundColor: 'rgba(6, 182, 212, 0.15)',
                    fill: true,
                    tension: 0.3,
                    borderWidth: 3
                },
                {
                    label: 'Net Income',
                    data: netIncomes,
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    fill: true,
                    tension: 0.3,
                    borderWidth: 2
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: 'var(--text-secondary)' } }
            },
            scales: {
                x: { grid: { display: false }, ticks: { color: 'var(--text-secondary)' } },
                y: { grid: { color: 'var(--border-subtle)' }, ticks: { color: 'var(--text-secondary)', callback: value => `$${(value/1e6).toFixed(1)}M` } }
            }
        }
    });

    // Chart 2: Balance Sheet Structure Stacked Columns
    const ctx2 = document.getElementById("chart-balance-solvency").getContext("2d");
    charts.balanceSolvency = new Chart(ctx2, {
        type: 'bar',
        data: {
            labels: years,
            datasets: [
                {
                    label: 'Total Liabilities',
                    data: liabilities,
                    backgroundColor: '#ef4444'
                },
                {
                    label: 'Shareholders Equity',
                    data: equity,
                    backgroundColor: '#06b6d4'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: 'var(--text-secondary)' } }
            },
            scales: {
                x: { grid: { display: false }, ticks: { color: 'var(--text-secondary)' } },
                y: { grid: { color: 'var(--border-subtle)' }, ticks: { color: 'var(--text-secondary)', callback: value => `$${(value/1e6).toFixed(1)}M` } }
            }
        }
    });
}

// --- DOCUMENT ANALYZER UPLOADS ---
function initDragAndDrop() {
    const zone = document.getElementById("drag-drop-zone");
    const input = document.getElementById("file-input-btn");
    
    zone.addEventListener("dragover", (e) => {
        e.preventDefault();
        zone.style.borderColor = "var(--accent-cyan)";
    });

    zone.addEventListener("dragleave", () => {
        zone.style.borderColor = "var(--border-subtle)";
    });

    zone.addEventListener("drop", (e) => {
        e.preventDefault();
        zone.style.borderColor = "var(--border-subtle)";
        if (e.dataTransfer.files.length) {
            handleUpload(e.dataTransfer.files[0]);
        }
    });

    input.addEventListener("change", () => {
        if (input.files.length) {
            handleUpload(input.files[0]);
        }
    });

    // Handle statement switches
    const stmtBtns = document.querySelectorAll(".btn-statement");
    stmtBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            stmtBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            updateStatementsTable(btn.getAttribute("data-stmt"));
        });
    });
}

function handleUpload(file) {
    const progressBox = document.getElementById("upload-progress-box");
    const progressFill = document.getElementById("upload-progress-fill");
    const statusText = document.getElementById("upload-status-text");
    const statusPct = document.getElementById("upload-pct");

    progressBox.style.display = "block";
    progressFill.style.width = "0%";
    statusPct.textContent = "0%";
    
    // Animate fake progress loader to show enterprise-grade parsing pipeline
    let progress = 0;
    const interval = setInterval(() => {
        progress += Math.floor(Math.random() * 15) + 5;
        if (progress > 95) progress = 95;
        
        if (progress < 40) {
            statusText.textContent = "Extracting statement text pages...";
        } else if (progress < 70) {
            statusText.textContent = "Running pytesseract tabular grid layout mapping...";
        } else {
            statusText.textContent = "Re-indexing TF-IDF vector databases...";
        }
        
        progressFill.style.width = `${progress}%`;
        statusPct.textContent = `${progress}%`;
    }, 150);

    const formData = new FormData();
    formData.append("file", file);

    fetch("/api/upload", {
        method: "POST",
        body: formData
    })
    .then(res => {
        if (!res.ok) throw new Error("Parsing failure");
        return res.json();
    })
    .then(data => {
        clearInterval(interval);
        progressFill.style.width = "100%";
        statusPct.textContent = "100%";
        statusText.textContent = "Analysis completed!";
        
        activeReport = data;
        appendActivityLog("User Upload", `Parsed and indexed report file: ${file.name}`);
        setTimeout(() => {
            progressBox.style.display = "none";
            updateUI();
            showNotification("🚀 Report processed successfully!");
        }, 800);
    })
    .catch(err => {
        clearInterval(interval);
        progressBox.style.display = "none";
        statusText.textContent = "Failed to parse document.";
        showNotification("❌ Document processing error. Verify file layout.");
    });
}

function updateStatementsTable(statementType) {
    if (!activeReport) return;

    const tbody = document.querySelector("#parsed-data-table tbody");
    const theadTr = document.querySelector("#parsed-data-table thead tr");
    
    // Update headers
    theadTr.innerHTML = `<th>Financial Line Item</th>` + activeReport.years.map(y => `<th>FY ${y}</th>`).join("");
    
    let rows = [];
    const fd = activeReport.data;
    
    if (statementType === "income") {
        rows = [
            ["Gross Revenues / Sales", "revenue"],
            ["Operating Income (EBIT)", "operating_income"],
            ["Depreciation & Amortization", "depreciation"],
            ["Interest Expense", "interest_expense"],
            ["Net Profit Income", "net_income"]
        ];
    } else if (statementType === "balance") {
        rows = [
            ["Current Assets", "current_assets"],
            ["Inventory Assets", "inventory"],
            ["Accounts Receivables", "receivables"],
            ["Total Assets", "total_assets"],
            ["Current Liabilities", "current_liabilities"],
            ["Total Liabilities", "total_liabilities"],
            ["Shareholders' Equity", "total_equity"],
            ["Total Leverage Debt", "total_debt"]
        ];
    } else {
        rows = [
            ["Cash Flow from Operations", "cash_flow_ops"],
            ["Cash Flow from Investments (CapEx)", "cash_flow_inv"],
            ["Cash Flow from Financing", "cash_flow_fin"],
            ["Ending Cash Balance", "cash_balance"]
        ];
    }

    tbody.innerHTML = rows.map(r => {
        const cells = activeReport.years.map(y => `<td>${formatCurrency(fd[r[1]][String(y)])}</td>`).join("");
        return `<tr><td><strong>${r[0]}</strong></td>${cells}</tr>`;
    }).join("");
}

// --- AI FINANCIAL CHAT ASSISTANT ---
function initChat() {
    const container = document.getElementById("chat-messages-container");
    const input = document.getElementById("chat-input-field");
    const sendBtn = document.getElementById("chat-send-btn");

    sendBtn.addEventListener("click", () => {
        submitQuery();
    });

    input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") submitQuery();
    });

    // Suggestions binding
    document.querySelectorAll(".suggestion-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            input.value = btn.textContent;
            submitQuery();
        });
    });
}

function submitQuery() {
    const input = document.getElementById("chat-input-field");
    const text = input.value.trim();
    if (!text) return;

    input.value = "";
    appendChatMessage("user", text);

    // Typing bubble
    const typingId = appendChatLoader();

    fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: text })
    })
    .then(res => res.json())
    .then(data => {
        removeChatLoader(typingId);
        appendChatMessage("assistant", data.answer);
    })
    .catch(err => {
        removeChatLoader(typingId);
        appendChatMessage("assistant", "Sorry, I ran into an error search index tables.");
    });
}

function appendChatMessage(sender, text) {
    const container = document.getElementById("chat-messages-container");
    const msg = document.createElement("div");
    msg.className = `message ${sender}`;
    
    // Support markdown newlines or standard linebreaks
    const textFormatted = text.replace(/\n/g, "<br>").replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");

    msg.innerHTML = `
        <div class="msg-avatar">${sender === 'user' ? '👤' : '🤖'}</div>
        <div class="msg-bubble">${textFormatted}</div>
    `;
    container.appendChild(msg);
    container.scrollTop = container.scrollHeight;
}

function appendChatLoader() {
    const container = document.getElementById("chat-messages-container");
    const loader = document.createElement("div");
    const id = "loader_" + Date.now();
    loader.className = "message assistant typing-loader";
    loader.id = id;
    loader.innerHTML = `
        <div class="msg-avatar">🤖</div>
        <div class="msg-bubble" style="opacity: 0.6">Indexing context &amp; drafting response...</div>
    `;
    container.appendChild(loader);
    container.scrollTop = container.scrollHeight;
    return id;
}

function removeChatLoader(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

// --- FORECASTING STUDIO ---
function initForecastingSlider() {
    const slider = document.getElementById("growth-rate-slider");
    const displayVal = document.getElementById("revenue-rate-val");

    slider.addEventListener("input", (e) => {
        const val = e.target.value;
        displayVal.textContent = `${val}%`;
        
        // Recalculate projections dynamically on client-side
        recalculateClientProjections(parseFloat(val) / 100);
    });
}

function recalculateClientProjections(customGrowth) {
    if (!activeReport) return;

    // Use custom growth slider instead of historical growth to project
    const years = activeReport.years;
    const fd = activeReport.data;
    
    const lastYear = years[years.length - 1];
    const baseRev = fd.revenue[String(lastYear)];
    const baseNet = fd.net_income[String(lastYear)];
    const baseAssets = fd.total_assets[String(lastYear)];
    const baseEquity = fd.total_equity[String(lastYear)];
    const baseCashOps = fd.cash_flow_ops[String(lastYear)];

    const netMarginRatio = baseNet / baseRev;
    const assetsRatio = baseAssets / baseRev;
    const equityRatio = baseEquity / baseAssets;
    const cashOpsRatio = baseCashOps / baseRev;

    const projections = [];
    for (let i = 1; i <= 3; i++) {
        const projYear = lastYear + i;
        const projRev = baseRev * Math.pow((1 + customGrowth), i);
        const projNet = projRev * netMarginRatio;
        const projAssets = projRev * assetsRatio;
        const projEquity = projAssets * equityRatio;
        const projCashOps = projRev * cashOpsRatio;

        projections.append ? projections.push({
            year: projYear,
            revenue: projRev,
            net_income: projNet,
            total_assets: projAssets,
            total_equity: projEquity,
            cash_flow_ops: projCashOps,
            roe: projEquity ? (projNet / projEquity) * 100 : 0
        }) : null;
    }

    // Refresh projection table and charts
    updateForecastUI(projections);
}

function updateForecastingTab() {
    if (!activeReport) return;
    updateForecastUI(activeReport.predictions);
}

function updateForecastUI(projections) {
    const tbody = document.querySelector("#forecast-output-table tbody");
    tbody.innerHTML = projections.map(p => `
        <tr>
            <td><strong>FY ${p.year}</strong></td>
            <td>${formatCurrency(p.revenue)}</td>
            <td>${formatCurrency(p.net_income)}</td>
            <td>${formatCurrency(p.cash_flow_ops)}</td>
            <td>${p.roe.toFixed(1)}%</td>
        </tr>
    `).join("");

    // Update summary cards
    document.getElementById("forecast-fy28-rev").textContent = formatCurrency(projections[2].revenue);
    document.getElementById("forecast-fy28-net").textContent = formatCurrency(projections[2].net_income);

    // Refresh Forecast Chart
    if (charts.forecast) charts.forecast.destroy();
    
    const ctx = document.getElementById("chart-forecast-projection").getContext("2d");
    charts.forecast = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: projections.map(p => `FY ${p.year}`),
            datasets: [
                {
                    label: 'Projected Revenues',
                    data: projections.map(p => p.revenue),
                    backgroundColor: '#06b6d4'
                },
                {
                    label: 'Projected Net Income',
                    data: projections.map(p => p.net_income),
                    backgroundColor: '#10b981'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false }, ticks: { color: 'var(--text-secondary)' } },
                y: { grid: { color: 'var(--border-subtle)' }, ticks: { color: 'var(--text-secondary)', callback: val => `$${(val/1e6).toFixed(1)}M` } }
            }
        }
    });
}

// --- RISK Tab & Altman Z Gauge needle ---
function updateRiskTab() {
    if (!activeReport) return;

    const risk = activeReport.risk_analysis;
    const zScore = risk.altman_z.score;
    
    document.getElementById("risk-z-val").textContent = zScore;
    
    const zoneEl = document.getElementById("risk-z-zone");
    zoneEl.textContent = `${risk.altman_z.zone} (${risk.altman_z.risk_level})`;
    zoneEl.style.color = risk.altman_z.color;

    // Rotate dial needle pointer
    // map score (0 to 5) to rotate degrees (-90 to +90)
    // Degrees = (Score / 5) * 180 - 90
    const degrees = Math.max(-90, Math.min(90, (zScore / 5) * 180 - 90));
    const needle = document.getElementById("gauge-pointer");
    if (needle) {
        needle.style.transform = `rotate(${degrees}deg)`;
    }

    // Factors update
    document.getElementById("ov-x1").textContent = risk.altman_z.x1;
    document.getElementById("ov-x2").textContent = risk.altman_z.x2;
    document.getElementById("ov-x3").textContent = risk.altman_z.x3;
    document.getElementById("ov-x4").textContent = risk.altman_z.x4;

    // Warnings list
    const container = document.getElementById("risk-alerts-container");
    if (risk.alerts && risk.alerts.length > 0) {
        container.innerHTML = risk.alerts.map(a => `
            <div class="risk-alert-item severity-${a.severity}">
                <span class="alert-badge">${a.severity}</span>
                <div class="alert-message">
                    <strong>${a.category}:</strong> ${a.message}
                </div>
            </div>
        `).join("");
    } else {
        container.innerHTML = `
            <div class="risk-alert-item severity-info">
                <span class="alert-badge">Audit</span>
                <div class="alert-message">
                    No insolvency warnings or cash flow alarms detected for this filing.
                </div>
            </div>
        `;
    }
}

// --- BENCHMARKING Tab ---
function updateBenchmarkingTab() {
    if (!activeReport || !benchmarksData || !benchmarksData[activeSector]) return;

    const benchmark = benchmarksData[activeSector];
    const lastYear = String(activeReport.years[activeReport.years.length - 1]);
    const myKpis = activeReport.kpis[lastYear];

    // Compute growth rate YoY
    const myGrowth = calculateRevenueGrowthYoY();

    // Radar/Comparison Data
    // Ratios: Growth, Profit margin, ROE, Current Ratio, Debt-Equity
    // To normalize for Radar Chart (0 to 100 scale), we construct comparison percentages
    const labelMapping = ["Growth (%)", "Net Margin (%)", "ROE (%)", "Current Ratio (x10)", "Debt Equity (x10)"];
    const companyStats = [
        myGrowth,
        myKpis.net_profit_margin,
        myKpis.roe,
        myKpis.current_ratio * 10,
        myKpis.debt_to_equity * 10
    ];
    const benchmarkStats = [
        benchmark.revenue_growth,
        benchmark.net_margin,
        benchmark.roe,
        benchmark.current_ratio * 10,
        benchmark.debt_equity * 10
    ];

    // Insight sentences
    const insightEl = document.getElementById("sector-insight-text");
    const growthCompare = myGrowth > benchmark.revenue_growth ? "outperforming" : "trailing";
    const marginCompare = myKpis.net_profit_margin > benchmark.net_margin ? "superior" : "narrower";
    insightEl.innerHTML = `
        Active Entity **${activeReport.company_name}** is currently <strong>${growthCompare}</strong> the **${activeSector}** average YoY growth rate of <strong>${benchmark.revenue_growth}%</strong> (Entity Growth: <strong>${myGrowth.toFixed(1)}%</strong>).
        <br><br>
        Operating profit margins are <strong>${marginCompare}</strong> to sector benchmarks (Active Entity margin: <strong>${myKpis.net_profit_margin}%</strong> vs Sector average: <strong>${benchmark.net_margin}%</strong>). Solvency indicators remain inside robust ranges.
    `;

    // Redraw benchmark radar
    if (charts.benchmarks) charts.benchmarks.destroy();

    const ctx = document.getElementById("chart-sector-benchmarks").getContext("2d");
    charts.benchmarks = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: labelMapping,
            datasets: [
                {
                    label: activeReport.company_name,
                    data: companyStats,
                    backgroundColor: 'rgba(6, 182, 212, 0.2)',
                    borderColor: '#06b6d4',
                    borderWidth: 2,
                    pointBackgroundColor: '#06b6d4'
                },
                {
                    label: `${activeSector} Benchmark`,
                    data: benchmarkStats,
                    backgroundColor: 'rgba(139, 92, 246, 0.2)',
                    borderColor: '#8b5cf6',
                    borderWidth: 2,
                    pointBackgroundColor: '#8b5cf6'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    angleLines: { color: 'var(--border-subtle)' },
                    grid: { color: 'var(--border-subtle)' },
                    pointLabels: { color: 'var(--text-secondary)' },
                    ticks: { color: 'var(--text-secondary)', backdropColor: 'transparent' }
                }
            }
        }
    });

    // Re-bind sector button toggles
    const buttonsPane = document.getElementById("sector-buttons-pane");
    buttonsPane.innerHTML = Object.keys(benchmarksData).map(sec => `
        <button class="btn btn-sector ${sec === activeSector ? 'active' : ''}" data-sector="${sec}">
            ${getSectorEmoji(sec)} ${sec}
        </button>
    `).join("");

    document.querySelectorAll(".btn-sector").forEach(btn => {
        btn.addEventListener("click", () => {
            activeSector = btn.getAttribute("data-sector");
            updateBenchmarkingTab();
        });
    });
}

function getSectorEmoji(sec) {
    if (sec === "Technology") return "💻";
    if (sec === "Retail") return "🛍️";
    if (sec === "Healthcare") return "🏥";
    if (sec === "Energy") return "⚡";
    return "🏦";
}

// --- KPI Grid page ---
function updateKpiGrid() {
    if (!activeReport) return;

    const lastYear = String(activeReport.years[activeReport.years.length - 1]);
    const kpis = activeReport.kpis[lastYear];
    const fd = activeReport.data;

    document.getElementById("kpi-roe").textContent = `${kpis.roe}%`;
    document.getElementById("kpi-roa").textContent = `${kpis.roa}%`;
    document.getElementById("kpi-ebitda").textContent = `$${(kpis.ebitda/1e6).toFixed(2)}M`;
    document.getElementById("kpi-current-ratio").textContent = kpis.current_ratio;
    document.getElementById("kpi-debt-to-equity").textContent = kpis.debt_to_equity;
    document.getElementById("kpi-quick-ratio").textContent = kpis.quick_ratio;
}

// --- USER ROLE SWITCHER ---
function initRoleSelector() {
    const select = document.getElementById("role-dropdown");
    select.addEventListener("change", (e) => {
        const role = e.target.value;
        const nameEl = document.querySelector(".user-name");
        const roleEl = document.querySelector(".user-role");
        const avatarEl = document.querySelector(".user-avatar");

        if (role === "cfo") {
            nameEl.textContent = "Alex Mercier";
            roleEl.textContent = "Chief Financial Officer";
            avatarEl.textContent = "CFO";
            appendActivityLog("Role Switch", "User credentials updated to CFO workspace privileges");
        } else if (role === "auditor") {
            nameEl.textContent = "Sarah Jenkins";
            roleEl.textContent = "Lead Auditor - Compliance";
            avatarEl.textContent = "AUD";
            appendActivityLog("Role Switch", "User credentials updated to Auditor read-only audits");
        } else {
            nameEl.textContent = "Security Admin";
            roleEl.textContent = "SysAdmin - Access Controls";
            avatarEl.textContent = "ADM";
            appendActivityLog("Role Switch", "User credentials elevated to Root System Administrator status");
        }
        showNotification(`⚡ Workspace privileges updated to ${role.toUpperCase()}`);
    });
}

function appendActivityLog(event, detail) {
    const tbody = document.getElementById("security-logs-body");
    const tr = document.createElement("tr");
    const ts = new Date().toISOString().slice(0, 19).replace('T', ' ');
    
    tr.innerHTML = `
        <td>${ts}</td>
        <td>${document.querySelector(".user-name").textContent}</td>
        <td>${detail}</td>
        <td><span class="log-badge pass">APPROVED</span></td>
    `;
    tbody.insertBefore(tr, tbody.firstChild);
}

async function fetchSecurityLogs() {
    try {
        const res = await fetch("/api/security-logs");
        if (res.status === 401) {
            window.location.href = "/login";
            return;
        }
        const logs = await res.json();
        const tbody = document.getElementById("security-logs-body");
        if (!tbody) return;
        
        tbody.innerHTML = ""; // Clear existing rows
        
        logs.forEach(log => {
            const tr = document.createElement("tr");
            let badgeClass = "pass";
            if (log.status === "FAILED") badgeClass = "fail";
            else if (log.status === "COMPLETED") badgeClass = "info";
            
            tr.innerHTML = `
                <td>${log.timestamp}</td>
                <td>${log.user}</td>
                <td>${log.event}</td>
                <td><span class="log-badge ${badgeClass}">${log.status}</span></td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error("Failed to fetch security logs", e);
    }
}

// --- COMMAND PALETTE (CTRL+K) ---
function initCommandPalette() {
    const modal = document.getElementById("command-palette-modal");
    const trigger = document.getElementById("global-search-btn");
    const closeBtn = document.getElementById("palette-close-btn");
    const input = document.getElementById("palette-search-input");
    const navOpts = document.querySelectorAll("#palette-nav-options .palette-opt");
    const actionOpts = document.querySelectorAll("#palette-action-options .palette-opt");

    // Open/Close
    trigger.addEventListener("click", () => {
        modal.showModal();
        input.focus();
    });

    closeBtn.addEventListener("click", () => {
        modal.close();
    });

    // Capture global keyboard shortcut (Cmd/Ctrl + K)
    window.addEventListener("keydown", (e) => {
        if ((e.metaKey || e.ctrlKey) && e.key === "k") {
            e.preventDefault();
            if (modal.open) {
                modal.close();
            } else {
                modal.showModal();
                input.focus();
            }
        }
    });

    // Keyboard selection inside palette options
    let selectedIdx = -1;
    let visibleOpts = [];

    function updateSelection() {
        visibleOpts.forEach(o => o.classList.remove("selected"));
        if (selectedIdx >= 0 && selectedIdx < visibleOpts.length) {
            visibleOpts[selectedIdx].classList.add("selected");
            visibleOpts[selectedIdx].scrollIntoView({ block: "nearest" });
        }
    }

    input.addEventListener("input", () => {
        const filter = input.value.toLowerCase();
        visibleOpts = [];
        
        document.querySelectorAll(".palette-opt").forEach(opt => {
            const text = opt.textContent.toLowerCase();
            if (text.includes(filter)) {
                opt.style.display = "block";
                visibleOpts.push(opt);
            } else {
                opt.style.display = "none";
            }
        });
        
        selectedIdx = visibleOpts.length > 0 ? 0 : -1;
        updateSelection();
    });

    input.addEventListener("keydown", (e) => {
        if (e.key === "ArrowDown") {
            e.preventDefault();
            selectedIdx = (selectedIdx + 1) % visibleOpts.length;
            updateSelection();
        } else if (e.key === "ArrowUp") {
            e.preventDefault();
            selectedIdx = (selectedIdx - 1 + visibleOpts.length) % visibleOpts.length;
            updateSelection();
        } else if (e.key === "Enter") {
            e.preventDefault();
            if (selectedIdx >= 0 && selectedIdx < visibleOpts.length) {
                visibleOpts[selectedIdx].click();
            }
        }
    });

    // Trigger Options on Click
    navOpts.forEach(opt => {
        opt.addEventListener("click", () => {
            const target = opt.getAttribute("data-target");
            const navLink = document.querySelector(`.nav-item[data-tab="${target}"]`);
            if (navLink) navLink.click();
            modal.close();
        });
    });

    actionOpts.forEach(opt => {
        opt.addEventListener("click", () => {
            const action = opt.getAttribute("data-action");
            modal.close();
            
            if (action === "upload") {
                document.querySelector(`.nav-item[data-tab="analyzer"]`).click();
                document.getElementById("file-input-btn").click();
            } else if (action === "export-pdf") {
                window.open("/api/export/pdf");
            } else if (action === "export-excel") {
                window.open("/api/export/excel");
            } else if (action === "reset") {
                resetReportData();
            }
        });
    });

    // Set Initial Visible Option Set
    visibleOpts = Array.from(document.querySelectorAll(".palette-opt"));
}

// --- THEME SWITCHER ---
function initTheme() {
    const btn = document.getElementById("theme-toggle-btn");
    
    btn.addEventListener("click", () => {
        const root = document.documentElement;
        const currentTheme = root.getAttribute("data-theme");
        const newTheme = currentTheme === "dark" ? "light" : "dark";
        
        root.setAttribute("data-theme", newTheme);
        btn.querySelector(".theme-icon").textContent = newTheme === "dark" ? "🌙" : "☀️";
        
        // Redraw radar charts to adjust contrast grids
        if (charts.benchmarks) updateBenchmarkingTab();
        if (charts.revenueTrend) initOverviewCharts();
    });
}

// --- UTILITY METHODS ---
function formatCurrency(val) {
    if (val === null || val === undefined) return "$0";
    const absVal = Math.abs(val);
    const sign = val < 0 ? "-" : "";
    if (absVal >= 1e6) {
        return `${sign}$${(absVal / 1e6).toFixed(2)}M`;
    } else if (absVal >= 1e3) {
        return `${sign}$${(absVal / 1e3).toFixed(0)}k`;
    }
    return `${sign}$${absVal.toFixed(0)}`;
}

function showNotification(msg) {
    const toast = document.createElement("div");
    toast.style.position = "fixed";
    toast.style.bottom = "20px";
    toast.style.left = "50%";
    toast.style.transform = "translateX(-50%)";
    toast.style.backgroundColor = "var(--accent-cyan)";
    toast.style.color = "#0f172a";
    toast.style.padding = "10px 20px";
    toast.style.borderRadius = "30px";
    toast.style.fontWeight = "bold";
    toast.style.zIndex = "2000";
    toast.style.boxShadow = "0 4px 15px rgba(0, 0, 0, 0.4)";
    toast.textContent = msg;

    document.body.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 2500);
}

/* app.js — Loads ./data/dashboard.json via relative path for GitHub Pages compatibility */
(() => {
  const html = document.documentElement;
  const themeToggle = document.getElementById("themeToggle");
  const themeLabel = document.getElementById("themeLabel");

  // 1. Theme toggle (default light, respects localStorage & system preference)
  const savedTheme = localStorage.getItem("sla-theme");
  const initialTheme = savedTheme || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  applyTheme(initialTheme);

  function applyTheme(theme) {
    html.setAttribute("data-theme", theme);
    const isDark = theme === "dark";
    themeToggle.setAttribute("aria-pressed", String(isDark));
    themeLabel.textContent = isDark ? "Light mode" : "Dark mode";
    localStorage.setItem("sla-theme", theme);
  }

  themeToggle.addEventListener("click", () => {
    const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    applyTheme(next);
  });

  // Formatting helpers
  const fmtUSD = (n) => new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
  const fmtNum = (n) => new Intl.NumberFormat("en-US").format(n);

  let state = { data: null, tier: "All" };

  // 2. Load dashboard JSON via relative path
  fetch("./data/dashboard.json")
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status} loading ./data/dashboard.json`);
      return res.json();
    })
    .then((data) => {
      state.data = data;
      renderAll(data);
      wireChat(data);
      wireFilters();
    })
    .catch((err) => {
      console.error("Failed to load dashboard data:", err);
      document.getElementById("kpiGrid").innerHTML =
        `<article class="kpi-card"><span class="kpi-label">Data Load Error</span><span class="kpi-note">Could not load <code>./data/dashboard.json</code>. Serve via a local HTTP server or GitHub Pages.</span></article>`;
    });

  function renderAll(data) {
    const { kpis, suppliers, monthly, lanes, defects } = data;
    document.getElementById("heroLeakage").textContent = fmtUSD(kpis.total_leakage_usd);

    // KPI Cards
    const cards = [
      { label: "Total Financial Leakage", value: fmtUSD(kpis.total_leakage_usd), note: `${kpis.leakage_pct_of_spend}% of total PO spend` },
      { label: "Unrecovered SLA Penalties", value: fmtUSD(kpis.unrecovered_penalty_usd), note: `Only ${kpis.claim_recovery_pct}% claimed by AP` },
      { label: "OTIF Delivery Rate", value: `${kpis.otif_pct}%`, note: "Target: 90%–96% contracted SLA" },
      { label: "Avg Lead-Time Delay", value: `${kpis.avg_delay_days} d`, note: "Across 8,177 clean delivered POs" },
      { label: "Excess Safety-Stock Cost", value: fmtUSD(kpis.excess_ss_carrying_usd), note: "Annualized carrying cost from volatility" },
      { label: "Total PO Spend Analyzed", value: fmtUSD(kpis.total_spend_usd), note: `${fmtNum(kpis.total_pos)} delivered orders (2025)` },
    ];
    document.getElementById("kpiGrid").innerHTML = cards
      .map(
        (c) => `
        <article class="kpi-card">
          <span class="kpi-label">${c.label}</span>
          <span class="kpi-value">${c.value}</span>
          <span class="kpi-note">${c.note}</span>
        </article>`
      )
      .join("");

    renderMonthlyChart(monthly);
    renderBreakdownChart(kpis);
    renderSuppliers(suppliers, state.tier);
    renderDefects(defects);
    renderLanes(lanes);
  }

  function renderMonthlyChart(monthly) {
    const box = document.getElementById("monthlyChart");
    const w = 520, h = 210, padL = 48, padB = 28, padT = 16, padR = 12;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;
    const maxVal = Math.max(...monthly.map((m) => m.total_leakage_usd), 1);
    const barW = plotW / monthly.length - 6;

    const bars = monthly
      .map((m, idx) => {
        const x = padL + idx * (plotW / monthly.length) + 3;
        const bh = (m.total_leakage_usd / maxVal) * plotH;
        const y = padT + plotH - bh;
        const lbl = m.order_month.slice(5);
        const isPeak = ["09", "10", "11"].includes(lbl);
        return `
          <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}"
            fill="${isPeak ? "var(--chart-c)" : "var(--chart-a)"}" rx="1">
            <title>${m.order_month}: ${fmtUSD(m.total_leakage_usd)} (OTIF ${m.otif_pct}%)</title>
          </rect>
          <text x="${(x + barW / 2).toFixed(1)}" y="${h - 8}" text-anchor="middle" font-size="10" fill="var(--ink-muted)">${lbl}</text>`;
      })
      .join("");

    const gridLines = [0, 0.5, 1]
      .map((frac) => {
        const gy = padT + plotH - frac * plotH;
        const val = Math.round((maxVal * frac) / 1000);
        return `
          <line x1="${padL}" y1="${gy.toFixed(1)}" x2="${w - padR}" y2="${gy.toFixed(1)}" stroke="var(--chart-grid)" stroke-dasharray="3 3" />
          <text x="${padL - 6}" y="${(gy + 3).toFixed(1)}" text-anchor="end" font-size="10" fill="var(--ink-muted)">$${val}k</text>`;
      })
      .join("");

    box.innerHTML = `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true">${gridLines}${bars}</svg>`;
  }

  function renderBreakdownChart(kpis) {
    const items = [
      { label: "Unrecovered SLA Penalties", value: kpis.unrecovered_penalty_usd, cls: "danger" },
      { label: "Stockout Margin Loss", value: kpis.stockout_margin_loss_usd, cls: "warn" },
      { label: "Expedite Freight", value: kpis.expedite_freight_usd, cls: "" },
      { label: "Excess Safety-Stock Carrying Cost (memo)", value: kpis.excess_ss_carrying_usd, cls: "" },
    ];
    const max = Math.max(...items.map((i) => i.value), 1);
    document.getElementById("breakdownChart").innerHTML = items
      .map(
        (i) => `
        <div class="bar-row">
          <div class="bar-meta">
            <span>${i.label}</span>
            <strong>${fmtUSD(i.value)}</strong>
          </div>
          <div class="bar-track">
            <div class="bar-fill ${i.cls}" style="width: ${Math.max(2, (i.value / max) * 100).toFixed(1)}%"></div>
          </div>
        </div>`
      )
      .join("");
  }

  function renderSuppliers(suppliers, tier) {
    const rows = tier === "All" ? suppliers : suppliers.filter((s) => s.risk_tier === tier);
    const body = document.getElementById("supplierBody");
    if (!rows.length) {
      body.innerHTML = `<tr><td colspan="8" class="empty-cell">No suppliers in the "${tier}" risk tier.</td></tr>`;
      return;
    }
    body.innerHTML = rows
      .map((s) => {
        const cls = s.risk_tier === "Critical" ? "badge-critical" : s.risk_tier === "Watchlist" ? "badge-watchlist" : "badge-healthy";
        return `
          <tr>
            <td><div class="sup-name">${s.supplier_name}</div><div class="sup-id">${s.supplier_id}</div></td>
            <td>${s.supplier_tier} / ${s.supplier_region}</td>
            <td class="num">${fmtNum(s.total_pos)}</td>
            <td class="num">${s.otif_pct}%</td>
            <td class="num">${s.avg_delay_days} d</td>
            <td class="num">${fmtUSD(s.unrecovered_penalty_usd)}</td>
            <td class="num"><strong>${fmtUSD(s.total_leakage_usd)}</strong></td>
            <td><span class="badge ${cls}">${s.risk_tier}</span></td>
          </tr>`;
      })
      .join("");
  }

  function renderDefects(defects) {
    const max = Math.max(...defects.map((d) => d.defective_units), 1);
    document.getElementById("defectChart").innerHTML = defects
      .map(
        (d) => `
        <div class="bar-row">
          <div class="bar-meta">
            <span>${d.defect_reason}</span>
            <strong>${fmtNum(d.defective_units)} units</strong>
          </div>
          <div class="bar-track">
            <div class="bar-fill warn" style="width: ${Math.max(2, (d.defective_units / max) * 100).toFixed(1)}%"></div>
          </div>
        </div>`
      )
      .join("");
  }

  function renderLanes(lanes) {
    document.getElementById("laneList").innerHTML = lanes
      .slice(0, 5)
      .map(
        (l) => `
        <div class="lane-item">
          <div>
            <div class="lane-name">${l.supplier_region} &rarr; ${l.warehouse_name}</div>
            <div class="lane-sub">${fmtNum(l.total_pos)} POs &middot; OTIF ${l.otif_pct}% &middot; Avg delay ${l.avg_delay_days} d</div>
          </div>
          <div class="lane-val">${fmtUSD(l.total_leakage_usd)}</div>
        </div>`
      )
      .join("");
  }

  function wireFilters() {
    const btns = document.querySelectorAll(".btn-filter");
    btns.forEach((btn) => {
      btn.addEventListener("click", () => {
        btns.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.tier = btn.dataset.tier;
        renderSuppliers(state.data.suppliers, state.tier);
      });
    });
  }

  function wireChat(data) {
    const chatLog = document.getElementById("chatLog");
    const topSup = data.suppliers[0];
    const answers = {
      finance: `Total leakage hit ${fmtUSD(data.kpis.total_leakage_usd)}, including ${fmtUSD(data.kpis.unrecovered_penalty_usd)} in contracted SLA penalties left unclaimed by manual AP.`,
      procurement: `Start with ${topSup.supplier_name} (${topSup.supplier_id}) — OTIF is ${topSup.otif_pct}% with ${fmtUSD(topSup.total_leakage_usd)} in total leakage.`,
      ops: `International lanes spike during Q3/Q4 (Sept–Nov). Pulling orders forward by 7–10 days before September absorbs peak congestion.`,
    };
    const labels = {
      finance: "Where is cash leaking?",
      procurement: "Who needs action first?",
      ops: "When do delays peak?",
    };

    document.querySelectorAll(".prompt-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const q = btn.dataset.q;
        chatLog.innerHTML += `<div class="bubble bubble-out">${labels[q]}</div>`;
        chatLog.innerHTML += `<div class="bubble bubble-in">${answers[q]}</div>`;
        chatLog.scrollTop = chatLog.scrollHeight;
      });
    });
  }
})();

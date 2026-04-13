/* FinSight - Shared JavaScript Utilities v4 */

const API = "http://127.0.0.1:5000/api";

function saveAuth(token, email) {
  localStorage.setItem("fs_token", token);
  localStorage.setItem("fs_email", email);
}
function getToken()     { return localStorage.getItem("fs_token"); }
function getUserEmail() { return localStorage.getItem("fs_email"); }

function logout() {
  localStorage.removeItem("fs_token");
  localStorage.removeItem("fs_email");
  window.location.href = "/client/pages/login.html";
}

async function requireAuth() {
  const token = getToken();
  if (!token) { logout(); return; }
  try {
    const res = await fetch(`${API}/auth/verify`, {
      headers: { "Authorization": `Bearer ${token}` }
    });
    if (!res.ok) logout();
  } catch {}
}

async function apiFetch(endpoint, method = "GET", body = null) {
  const opts = {
    method,
    headers: { "Content-Type": "application/json", "Authorization": `Bearer ${getToken()}` }
  };
  if (body) opts.body = JSON.stringify(body);
  const res  = await fetch(`${API}${endpoint}`, opts);
  const data = await res.json();
  return { ok: res.ok, data };
}

function showToast(message, type = "success") {
  let toast = document.getElementById("toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "toast";
    toast.className = "toast";
    document.body.appendChild(toast);
  }
  toast.textContent = message;
  toast.className = `toast ${type} show`;
  setTimeout(() => toast.classList.remove("show"), 3000);
}

function formatCurrency(amount) {
  return "₹" + Number(amount).toLocaleString("en-IN", {
    minimumFractionDigits: 0, maximumFractionDigits: 2
  });
}

function formatDate(dateStr) {
  const d = new Date(dateStr);
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

function initDarkMode() {
  if (localStorage.getItem("fs_dark") === "1") document.body.classList.add("dark");
  const btn = document.createElement("button");
  btn.className = "dark-toggle";
  btn.title = "Toggle Dark Mode";
  btn.textContent = document.body.classList.contains("dark") ? "☀️" : "🌙";
  btn.onclick = () => {
    document.body.classList.toggle("dark");
    const isDark = document.body.classList.contains("dark");
    localStorage.setItem("fs_dark", isDark ? "1" : "0");
    btn.textContent = isDark ? "☀️" : "🌙";
  };
  document.body.appendChild(btn);
}

function exportCSV(transactions) {
  if (!transactions || transactions.length === 0) { showToast("No data to export", "error"); return; }
  const rows = transactions.map(t =>
    [t.date, t.type, t.category, t.amount, (t.notes||"").replace(/,/g,"")].join(",")
  );
  const csv  = ["Date,Type,Category,Amount,Notes", ...rows].join("\n");
  const blob = new Blob([csv], { type: "text/csv" });
  const a    = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: `finsight_${new Date().toISOString().slice(0,10)}.csv` });
  a.click();
  showToast("✅ CSV exported!", "success");
}

function exportExcel(transactions) {
  if (!transactions || transactions.length === 0) { showToast("No data to export", "error"); return; }
  let rows = transactions.map(t =>
    `<tr style="background:${t.type==='income'?'#eafaf1':'#fdecea'}">
      <td>${t.date}</td><td>${t.type}</td><td>${t.category}</td><td>₹${t.amount}</td><td>${t.notes||""}</td>
    </tr>`).join("");
  const xls = `<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta charset="UTF-8"/></head>
    <body><table border="1"><tr style="background:#2ecc71;color:white;font-weight:bold">
    <th>Date</th><th>Type</th><th>Category</th><th>Amount</th><th>Notes</th></tr>${rows}</table></body></html>`;
  const a = Object.assign(document.createElement("a"), {
    href: URL.createObjectURL(new Blob([xls], { type: "application/vnd.ms-excel" })),
    download: `finsight_${new Date().toISOString().slice(0,10)}.xls`
  });
  a.click();
  showToast("✅ Excel exported!", "success");
}

async function loadNotificationBadge() {
  try {
    const { ok, data } = await apiFetch("/goals/notifications");
    if (ok && data.length > 0) {
      const badge = document.getElementById("notif-badge");
      if (badge) {
        badge.textContent = data.length;
        badge.style.display = "flex";
      }
    }
  } catch {}
}

function buildSidebar(activePage) {
  const links = [
    { href: "dashboard.html",       icon: "🏠", label: "Dashboard"     },
    { href: "add-income.html",      icon: "➕", label: "Add Income"    },
    { href: "add-expense.html",     icon: "➖", label: "Add Expense"   },
    { href: "history.html",         icon: "🗂️", label: "History"       },
    { href: "budget.html",          icon: "💰", label: "Budget"        },
    { href: "emi.html",             icon: "💳", label: "EMI Tracker"   },
    { href: "goals.html",           icon: "🎯", label: "Goals & Fund"  },
    { href: "reports.html",         icon: "📊", label: "Reports"       },
    { href: "ai-analysis.html",     icon: "🤖", label: "AI Analysis"   },
    { href: "notifications.html",   icon: "🔔", label: "Notifications", badge: true },
    { href: "profile.html",         icon: "⚙️", label: "Profile"       },
  ];

  const navHTML = links.map(l => `
    <a href="${l.href}" class="${l.href === activePage ? 'active' : ''}" style="position:relative">
      <span class="icon">${l.icon}</span> ${l.label}
      ${l.badge ? `<span id="notif-badge" style="display:none;position:absolute;right:12px;top:50%;
        transform:translateY(-50%);background:#e74c3c;color:white;border-radius:50%;
        width:18px;height:18px;font-size:10px;font-weight:700;align-items:center;justify-content:center">0</span>` : ""}
    </a>
  `).join("");

  const sidebar = document.getElementById("sidebar");
  if (sidebar) {
    sidebar.innerHTML = `
      <div class="sidebar-brand"><h2>💰 FinSight</h2><p>Personal Finance Manager</p></div>
      <nav>${navHTML}</nav>
      <div class="sidebar-footer">Logged in as<br><strong>${getUserEmail() || "User"}</strong></div>
    `;
  }

  const hamburger = document.getElementById("hamburger");
  if (hamburger) hamburger.addEventListener("click", () => sidebar.classList.toggle("open"));

  initDarkMode();
  loadNotifications();
  loadNotificationBadge();
}

// ─── Notification Bell ────────────────────────────────────────────────────────
async function loadNotifications() {
  const { ok, data } = await apiFetch("/goals/notifications");
  if (!ok) return;

  // Create bell button
  const bell = document.createElement("button");
  bell.className = "notif-bell";
  bell.title = "Notifications";
  bell.innerHTML = `🔔${data.length > 0 ? `<div class="notif-count">${data.length}</div>` : ""}`;

  // Create panel
  const panel = document.createElement("div");
  panel.className = "notif-panel";
  panel.id = "notif-panel";

  if (data.length === 0) {
    panel.innerHTML = `<div class="notif-panel-header">🔔 Notifications</div>
      <div style="padding:20px;text-align:center;color:#7f8c8d;font-size:13px">✅ No alerts right now!</div>`;
  } else {
    panel.innerHTML = `<div class="notif-panel-header">🔔 Notifications (${data.length})</div>` +
      data.map(n => `
        <div class="notif-item ${n.type}" onclick="window.location.href='${n.action}'">
          <div style="font-size:14px">${n.icon} <strong>${n.title}</strong></div>
          <div style="font-size:12px;color:#7f8c8d;margin-top:3px">${n.message}</div>
        </div>
      `).join("");
  }

  bell.onclick = () => panel.classList.toggle("open");
  document.addEventListener("click", (e) => {
    if (!bell.contains(e.target) && !panel.contains(e.target)) {
      panel.classList.remove("open");
    }
  });

  document.body.appendChild(bell);
  document.body.appendChild(panel);
}
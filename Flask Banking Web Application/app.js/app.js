let token = localStorage.getItem("token") || "";
let isRegister = false;
let allTransactions = [];
let categoryChart = null;
let statusChart = null;
const authSection = document.getElementById("auth-section");
const dashboardSection = document.getElementById("dashboard-section");
const authForm = document.getElementById("auth-form");
const toggleAuth = document.getElementById("toggle-auth");
const btnLogout = document.getElementById("btn-logout");
const userDisplay = document.getElementById("user-display");
const txModal = document.getElementById("tx-modal");
const txForm = document.getElementById("tx-form");
const filterStatus = document.getElementById("filter-status");
function showToast(msg) {
    const toast = document.getElementById("toast");
    toast.textContent = msg;
    toast.style.display = "block";
    clearTimeout(window.toastTimer);
    window.toastTimer = setTimeout(() => { toast.style.display = "none"; }, 3000);
}
function setAuthMode(registerMode) {
    isRegister = registerMode;
    document.getElementById("auth-title").textContent = isRegister ? "Create BankInsight Account" : "Sign In to BankInsight";
    document.getElementById("name-group").style.display = isRegister ? "block" : "none";
    document.getElementById("auth-submit").textContent = isRegister ? "Register" : "Login";
    document.getElementById("toggle-text").textContent = isRegister ? "Already have an account?" : "Don't have an account?";
    toggleAuth.textContent = isRegister ? "Login" : "Register";
}
toggleAuth.addEventListener("click", (e) => {
    e.preventDefault();
    setAuthMode(!isRegister);
});
authForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const accountVal = document.getElementById("tx-account").value.trim();
       const typeVal = document.getElementById("tx-type").value;
       const payload = {
           account_id: accountVal,
           account: accountVal,
           category: document.getElementById("tx-category").value,
           type: typeVal,
           amount: parseFloat(document.getElementById("tx-amount").value),`r`n           status: "COMPLETED",
           status: "COMPLETED"
       };
    if (isRegister) payload.name = document.getElementById("auth-name").value.trim();
    const endpoint = isRegister ? "/api/auth/register" : "/api/auth/login";
    const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) return showToast(data.error || "Authentication failed");
    if (isRegister) {
        showToast("Registered! Please log in.");
        setAuthMode(false);
        return;
    }
    token = data.token;
    localStorage.setItem("token", token);
    localStorage.setItem("userName", data.name || payload.email);
    showDashboard();
});
btnLogout.addEventListener("click", () => {
    token = "";
    localStorage.removeItem("token");
    localStorage.removeItem("userName");
    authSection.style.display = "flex";
    dashboardSection.style.display = "none";
    btnLogout.style.display = "none";
    userDisplay.style.display = "none";
});
document.getElementById("btn-new-tx").addEventListener("click", () => { txModal.style.display = "flex"; });
document.getElementById("btn-cancel-tx").addEventListener("click", () => { txModal.style.display = "none"; });
filterStatus.addEventListener("change", renderTable);
txForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const accountVal = document.getElementById("tx-account").value.trim();
       const typeVal = document.getElementById("tx-type").value;
       const payload = {
           account_id: accountVal,
           account: accountVal,
           category: document.getElementById("tx-category").value,
           type: typeVal,
           amount: parseFloat(document.getElementById("tx-amount").value),`r`n           status: "COMPLETED",
           status: "COMPLETED"
       };
    const res = await fetch("/api/transactions", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) return showToast(data.error || "Could not save transaction");
    txModal.style.display = "none";
    txForm.reset();
    showToast("Transaction saved");
    await loadDashboardData();
});
async function showDashboard() {
    authSection.style.display = "none";
    dashboardSection.style.display = "flex";
    btnLogout.style.display = "inline-block";
    userDisplay.textContent = localStorage.getItem("userName") || "";
    userDisplay.style.display = "inline-block";
    await loadDashboardData();
}
async function loadDashboardData() {
    const res = await fetch("/api/transactions", {
        headers: { "Authorization": `Bearer ${token}` }
    });
    if (res.status === 401) {
        btnLogout.click();
        return;
    }
    const data = await res.json();
    allTransactions = Array.isArray(data) ? data : (data.transactions || []);
    updateKPIs();
    renderTable();
    renderCharts();
}
function updateKPIs() {
    const count = allTransactions.length;
    const volume = allTransactions.reduce((sum, t) => sum + Number(t.amount || 0), 0);
    const flagged = allTransactions.filter(t => t.status === "FLAGGED").length;
    const avg = count ? volume / count : 0;
    document.getElementById("kpi-volume").textContent = `$${volume.toFixed(2)}`;
    document.getElementById("kpi-count").textContent = count;
    document.getElementById("kpi-flagged").textContent = flagged;
    document.getElementById("kpi-avg").textContent = `$${avg.toFixed(2)}`;
}
function renderTable() {
    const status = filterStatus.value;
    const rows = status === "ALL" ? allTransactions : allTransactions.filter(t => t.status === status);
    const tbody = document.getElementById("tx-table-body");
    if (!rows.length) {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;">No transactions yet.</td></tr>`;
        return;
    }
    tbody.innerHTML = rows.map(t => `
        <tr>
            <td>${t.created_at || t.date || "-"}</td>
            <td>${t.account_id || t.account || "-"}</td>
            <td>${t.category || "-"}</td>
            <td>${t.type || "-"}</td>
            <td>$${Number(t.amount || 0).toFixed(2)}</td>
            <td>${t.status || "COMPLETED"}</td>
        </tr>
    `).join("");
}
function renderCharts() {
    const byCategory = {};
    const byStatus = {};
    for (const t of allTransactions) {
        byCategory[t.category] = (byCategory[t.category] || 0) + Number(t.amount || 0);
        byStatus[t.status] = (byStatus[t.status] || 0) + 1;
    }
    if (categoryChart) categoryChart.destroy();
    categoryChart = new Chart(document.getElementById("categoryChart"), {
        type: "bar",
        data: {
            labels: Object.keys(byCategory),
            datasets: [{ label: "Volume ($)", data: Object.values(byCategory), backgroundColor: "#3b82f6" }]
        }
    });
    if (statusChart) statusChart.destroy();
    statusChart = new Chart(document.getElementById("statusChart"), {
        type: "doughnut",
        data: {
            labels: Object.keys(byStatus),
            datasets: [{ data: Object.values(byStatus), backgroundColor: ["#22c55e", "#eab308", "#ef4444"] }]
        }
    });
}
if (token) showDashboard();



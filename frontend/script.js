
// ================= GLOBAL VARIABLES =================

let allTasks = [];

const $ = (id) => document.getElementById(id);


// ================= API CONNECTION =================

async function fetchAPI(endpoint, options = {}) {
    const response = await fetch(endpoint, options);

    if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
    }

    return await response.json();
}


// ================= CONNECTION STATUS =================

function setConnectionStatus(online) {
    const status = $("connectionStatus");

    status.textContent = online
        ? "● System Online"
        : "● Connection Error";

    status.className = online
        ? "connection-status online"
        : "connection-status offline";
}


// ================= DASHBOARD =================

async function loadDashboard() {
    try {
        const data = await fetchAPI("/dashboard");

        $("totalTasks").textContent = data.total_tasks;
        $("completedTasks").textContent = data.completed_tasks;
        $("pendingTasks").textContent = data.pending_tasks;

        const percentage = Number(data.completion_percentage) || 0;

        $("productivity").textContent = percentage + "%";
        $("progressText").textContent = percentage + "%";

        $("progressFill").style.width =
            Math.min(100, Math.max(0, percentage)) + "%";

        $("totalTarget").textContent = data.total_target;
        $("totalCompleted").textContent = data.total_completed;

        $("targetInfo").textContent =
            `${data.total_completed} of ${data.total_target} work units achieved`;

        updateChart(data.total_tasks, data.completed_tasks);

        setConnectionStatus(true);

    } catch (error) {
        console.error("Dashboard error:", error);
        setConnectionStatus(false);

        $("targetInfo").textContent =
            "Unable to retrieve dashboard data.";
    }
}


// ================= DONUT CHART =================

function updateChart(total, completed) {
    total = Number(total) || 0;
    completed = Number(completed) || 0;

    const percentage = total > 0
        ? Math.min(100, Math.max(0, completed / total * 100))
        : 0;

    $("chartTotal").textContent = total;

    $("taskChart").style.background = total > 0
        ? `conic-gradient(
            #16a34a 0% ${percentage}%,
            #f59e0b ${percentage}% 100%
          )`
        : "#e2e8f0";
}


// ================= LOAD TASKS =================

async function loadTasks() {
    try {
        const data = await fetchAPI("/tasks");

        allTasks = Array.isArray(data)
            ? data
            : data.tasks;

        if (!Array.isArray(allTasks)) {
            throw new Error("Unexpected task response format");
        }

        updateStatusOptions();
        filterTasks();

    } catch (error) {
        console.error("Task loading error:", error);
        allTasks = [];
        showTableMessage("Unable to load tasks.");
        $("filterResult").textContent = "";
    }
}


// ================= TABLE MESSAGE =================

function showTableMessage(message) {
    const table = $("taskTable");
    table.replaceChildren();

    const row = document.createElement("tr");
    const cell = document.createElement("td");

    cell.colSpan = 5;
    cell.textContent = message;

    row.appendChild(cell);
    table.appendChild(row);
}


// ================= STATUS FILTER OPTIONS =================

function updateStatusOptions() {
    const select = $("statusFilter");
    const previous = select.value;

    const statuses = [...new Set(
        allTasks.map(task => task.status).filter(Boolean)
    )];

    select.replaceChildren();

    const defaultOption = document.createElement("option");
    defaultOption.value = "all";
    defaultOption.textContent = "All Statuses";
    select.appendChild(defaultOption);

    statuses.forEach(status => {
        const option = document.createElement("option");
        option.value = status;
        option.textContent = status;
        select.appendChild(option);
    });

    select.value = statuses.includes(previous)
        ? previous
        : "all";
}


// ================= DISPLAY TASKS =================

function renderTasks(tasks) {
    const table = $("taskTable");
    table.replaceChildren();

    if (tasks.length === 0) {
        showTableMessage("No matching tasks found.");
        return;
    }

    tasks.forEach(task => {
        const row = document.createElement("tr");

        const values = [
            task.title,
            task.assigned_to,
            task.target_value,
            task.completed_value
        ];

        values.forEach(value => {
            const cell = document.createElement("td");
            cell.textContent = value ?? "--";
            row.appendChild(cell);
        });

        const statusCell = document.createElement("td");
        const badge = document.createElement("span");

        const status = String(task.status || "Unknown");

        const statusClass = status
            .toLowerCase()
            .replace(/[^a-z0-9]+/g, "-");

        badge.className = `status-badge ${statusClass}`;
        badge.textContent = status;

        statusCell.appendChild(badge);
        row.appendChild(statusCell);

        table.appendChild(row);
    });
}


// ================= SEARCH AND FILTER =================

function filterTasks() {
    const search = $("taskSearch").value
        .toLowerCase()
        .trim();

    const selectedStatus = $("statusFilter").value;

    const filtered = allTasks.filter(task => {

        const title = String(task.title || "").toLowerCase();

        const employee = String(task.assigned_to || "")
            .toLowerCase();

        const matchesSearch =
            title.includes(search) ||
            employee.includes(search);

        const matchesStatus =
            selectedStatus === "all" ||
            task.status === selectedStatus;

        return matchesSearch && matchesStatus;
    });

    renderTasks(filtered);

    $("filterResult").textContent =
        `Showing ${filtered.length} of ${allTasks.length} tasks`;
}


// ================= NLP REMARK ANALYSIS =================

async function analyzeRemark() {
    const remark = $("remarkInput").value.trim();
    const result = $("nlpResult");

    if (!remark) {
        result.textContent = "Please enter an employee remark.";
        return;
    }

    result.textContent = "Analysing remark...";

    try {
        const data = await fetchAPI("/analyze-remark", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ remark: remark })
        });

        const analysis = data.analysis || data;

        result.replaceChildren();

        const heading = document.createElement("h3");
        heading.textContent = "Analysis Results";
        result.appendChild(heading);

        const fields = [
            ["Status", analysis.status],
            ["Reason", analysis.reason],
            ["Category", analysis.category]
        ];

        fields.forEach(([label, value]) => {
            const paragraph = document.createElement("p");
            const bold = document.createElement("strong");

            bold.textContent = label + ": ";

            paragraph.appendChild(bold);
            paragraph.appendChild(
                document.createTextNode(value ?? "Not available")
            );

            result.appendChild(paragraph);
        });

    } catch (error) {
        console.error("NLP error:", error);

        result.textContent =
            "Unable to analyse the remark. Please try again.";
    }
}


// ================= AI PRODUCTIVITY INSIGHTS =================

async function loadAIInsights() {
    const container = $("aiInsights");

    try {
        const data = await fetchAPI("/ai-insights");

        const insights = Array.isArray(data)
            ? data
            : data.insights;

        if (!Array.isArray(insights)) {
            throw new Error("Unexpected insights response");
        }

        container.replaceChildren();

        if (insights.length === 0) {
            container.textContent =
                "No productivity insights available.";
            return;
        }

        insights.forEach(item => {
            const card = document.createElement("div");

            const type = ["warning", "success", "info"]
                .includes(item.type)
                ? item.type
                : "info";

            card.className = `ai-insight ${type}`;

            const heading = document.createElement("strong");

            const symbols = {
                warning: "⚠",
                success: "✓",
                info: "ℹ"
            };

            heading.textContent =
                `${symbols[type]} ${item.task || "Productivity Insight"}`;

            const message = document.createElement("p");
            message.textContent = item.message || "";

            const employee = document.createElement("small");

            employee.textContent = item.assigned_to
                ? `Assigned to: ${item.assigned_to}`
                : "";

            card.appendChild(heading);
            card.appendChild(message);
            card.appendChild(employee);

            container.appendChild(card);
        });

    } catch (error) {
        console.error("AI insights error:", error);

        container.textContent =
            "Unable to retrieve AI insights.";
    }
}


// ================= CSV REPORT DOWNLOAD =================

function csvValue(value) {
    let text = String(value ?? "");

    // Prevent spreadsheet formula injection
    if (/^[\s]*[=+\-@]|^[\t\r\n]/.test(text)) {
        text = "'" + text;
    }

    return '"' + text.replace(/"/g, '""') + '"';
}

function downloadReport() {

    if (allTasks.length === 0) {
        alert("No task records available to download.");
        return;
    }

    const headers = [
        "Task Name",
        "Assigned Employee",
        "Target",
        "Completed",
        "Status"
    ];

    const rows = allTasks.map(task => [
        task.title,
        task.assigned_to,
        task.target_value,
        task.completed_value,
        task.status
    ]);

    const csv = [headers, ...rows]
        .map(row => row.map(csvValue).join(","))
        .join("\r\n");

    const blob = new Blob(["\uFEFF", csv], {
        type: "text/csv;charset=utf-8;"
    });

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = "GovPulse_Productivity_Report.csv";

    document.body.appendChild(link);
    link.click();
    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
}


// ================= SIDEBAR NAVIGATION =================

function setupNavigation() {
    const links = document.querySelectorAll(".nav-link");

    links.forEach(link => {
        link.addEventListener("click", () => {

            links.forEach(item =>
                item.classList.remove("active")
            );

            link.classList.add("active");
        });
    });
}


// ================= REFRESH DATA =================

async function refreshData() {
    const button = $("refreshButton");

    button.disabled = true;
    button.textContent = "Refreshing...";

    try {
        await Promise.all([
            loadDashboard(),
            loadTasks(),
            loadAIInsights()
        ]);
    } finally {
        button.disabled = false;
        button.textContent = "Refresh Data";
    }
}


// ================= INITIALIZE WEBSITE =================

document.addEventListener("DOMContentLoaded", () => {

    $("taskSearch").addEventListener("input", filterTasks);

    $("statusFilter").addEventListener("change", filterTasks);

    $("refreshButton").addEventListener("click", refreshData);

    $("downloadReport").addEventListener("click", downloadReport);

    setupNavigation();

    refreshData();
});

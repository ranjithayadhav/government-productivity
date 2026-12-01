async function loadDashboard() {

    try {

        const response = await fetch("/dashboard");

        const data = await response.json();


        // Update dashboard cards

        document.getElementById("totalTasks").textContent =
            data.total_tasks;

        document.getElementById("completedTasks").textContent =
            data.completed_tasks;

        document.getElementById("pendingTasks").textContent =
            data.pending_tasks;

        document.getElementById("productivity").textContent =
            data.completion_percentage + "%";


        // Update progress bar

        document.getElementById("progressText").textContent =
            data.completion_percentage + "%";

        document.getElementById("progressFill").style.width =
            data.completion_percentage + "%";


        document.getElementById("targetInfo").textContent =
            "Completed " +
            data.total_completed +
            " out of " +
            data.total_target +
            " work units";


    } catch (error) {

        console.error("Dashboard loading error:", error);

    }
}


async function loadTasks() {

    try {

        const response = await fetch("/tasks");

        const tasks = await response.json();

        const table = document.getElementById("taskTable");

        table.innerHTML = "";


        tasks.forEach(task => {

            const row = document.createElement("tr");

            let statusClass =
                task.status === "Completed"
                    ? "completed"
                    : "progress";


            row.innerHTML = `
                <td>${task.title}</td>

                <td>${task.assigned_to}</td>

                <td>${task.target_value}</td>

                <td>${task.completed_value}</td>

                <td>
                    <span class="status ${statusClass}">
                        ${task.status}
                    </span>
                </td>
            `;

            table.appendChild(row);

        });


    } catch (error) {

        console.error("Task loading error:", error);

    }
}


// Load data when page opens

loadDashboard();

loadTasks();
loadAIInsights();
async function analyzeRemark() {

    const remark = document.getElementById("remarkInput").value;

    if (remark.trim() === "") {
        alert("Please enter a remark.");
        return;
    }

    try {

        const response = await fetch("/analyze-remark", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                remark: remark
            })
        });

        const data = await response.json();

        const analysis = data.analysis;

        document.getElementById("nlpResult").innerHTML = `
            <div class="analysis-item">
                <strong>Status:</strong>
                <span>${analysis.status}</span>
            </div>

            <div class="analysis-item">
                <strong>Reason:</strong>
                <span>${analysis.reason}</span>
            </div>

            <div class="analysis-item">
                <strong>Category:</strong>
                <span>${analysis.category}</span>
            </div>
        `;

    } catch (error) {

        console.error("NLP Error:", error);

        document.getElementById("nlpResult").innerHTML =
            "<p>Unable to analyze the remark.</p>";
    }
}
async function loadAIInsights() {

    try {

        const response = await fetch("/ai-insights");

        const data = await response.json();

        const container = document.getElementById("aiInsights");

        container.innerHTML = "";

        data.insights.forEach(insight => {

            let icon = "🔎";

            if (insight.type === "warning") {
                icon = "⚠️";
            }

            if (insight.type === "success") {
                icon = "✅";
            }

            container.innerHTML += `
                <div class="insight">

                    <span class="insight-icon">
                        ${icon}
                    </span>

                    <div>

                        <strong>
                            ${insight.task}
                        </strong>

                        <p>
                            ${insight.message}
                        </p>

                        <small>
                            Assigned to: ${insight.assigned_to}
                        </small>

                    </div>

                </div>
            `;

        });

    } catch (error) {

        console.error("AI Insight Error:", error);

        document.getElementById("aiInsights").innerHTML =
            "<p>Unable to load AI insights.</p>";
    }
}
const $ = id => document.getElementById(id);
let token = null;
let session = 0;
let currentUser = null;
function showLogin(message = '') {
    session++;
    token = null;
    currentUser = null;
    $('managementControls').replaceChildren();
    $('dashboard').hidden = true;
    $('loginPanel').hidden = false;
    $('password').value = '';
    $('loginError').textContent = message;
    $('taskTable').replaceChildren();
    $('aiInsights').replaceChildren();
    $('mlPredictions').replaceChildren();
    $('kpiAnalysis').replaceChildren();
    $('smartRecommendations').replaceChildren();
    $('nlpResult').textContent = 'Enter a remark and click Analyze Remark.';
    $('remarkInput').value = '';
    for (const id of ['totalTasks','completedTasks','pendingTasks','productivity','progressText','targetInfo']) $(id).textContent = '—';
    $('progressFill').style.width = '0%';
}
async function api(path, options = {}) {
    const activeSession = session;
    const headers = new Headers(options.headers || {});
    if (token) headers.set('Authorization', `Bearer ${token}`);
    const response = await fetch(path, {...options, headers});
    const data = await response.json().catch(() => null);
    if (activeSession !== session) throw new Error('Session changed');
    if (response.status === 401 && path !== '/auth/login') showLogin('Session expired. Please sign in again.');
    if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : `Request failed (${response.status})`);
    return data;
}
$('loginForm').addEventListener('submit', async event => {
    event.preventDefault();
    const button = event.target.querySelector('button');
    button.disabled = true;
    $('loginError').textContent = '';
    try {
        const data = await api('/auth/login', {method:'POST', body:new URLSearchParams({username:$('email').value.trim(),password:$('password').value})});
        if (!data?.access_token) throw new Error('No access token received');
        token = data.access_token;
        const user = await api('/auth/me');
currentUser = user;

$('nlpPanel').hidden = user.role !== 'Employee';
const isAdmin = user.role === 'Central Administrator';
const isHead = user.role === 'Department Head';
$('aiInsights').closest('.panel').hidden = isAdmin;

$('mlPredictions').closest('.panel').hidden = isAdmin || isHead;
$('kpiAnalysis').closest('.panel').hidden = isAdmin;

$('smartRecommendations').closest('.panel').hidden = isAdmin || isHead;

$('taskTable').closest('.panel').hidden = isAdmin;
        $('userInfo').textContent = `${user.name} — ${user.role}`;
        $('password').value = '';
        $('loginPanel').hidden = true;
        $('dashboard').hidden = false;
        await refresh();
        
    } catch(error) { showLogin(error.message); }
    finally { button.disabled = false; }
});
$('logoutButton').addEventListener('click', () => showLogin());
$('refreshButton').addEventListener('click', refresh);
async function refresh() {

    if (!currentUser) return;

    const role = currentUser.role;

    const requests = [loadDashboard()];

    if (role === 'Department Head') {

        requests.push(
            loadTasks(),
            loadTeamAIInsights(),
            loadKPI()
        );

    } else if (role !== 'Central Administrator') {

        requests.push(
            loadTasks(),
            loadAIInsights(),
            loadPredictions(),
            loadKPI(),
            loadRecommendations()
        );
    }

    requests.push(loadManagement(currentUser));

    await Promise.allSettled(requests);
}
async function loadDashboard() {
    const d = await api('/dashboard');
    for (const [id,key] of Object.entries({totalTasks:'total_tasks',completedTasks:'completed_tasks',pendingTasks:'pending_tasks'})) $(id).textContent = d[key] ?? '—';
    const percent = Number(d.completion_percentage ?? 0);
    $('productivity').textContent = $('progressText').textContent = `${percent}%`;
    $('progressFill').style.width = `${Math.max(0,Math.min(100,percent))}%`;
    $('targetInfo').textContent = `Completed ${d.total_completed ?? 0} out of ${d.total_target ?? 0} work units`;
}
function element(tag, text, className) {
    const el = document.createElement(tag);
    el.textContent = text ?? '—';
    if (className) el.className = className;
    return el;
}
async function loadTasks() {
    const tasks = await api('/tasks');
    if (!Array.isArray(tasks)) throw new Error('Unexpected tasks response');
    const table = $('taskTable'); table.replaceChildren();
    if (!tasks.length) { const row = table.insertRow(); const cell = row.insertCell(); cell.colSpan = 5; cell.textContent = 'No assigned tasks.'; }
    for (const task of tasks) {
        const row = table.insertRow();
        for (const value of [task.title,task.assigned_to,task.target_value,task.completed_value]) row.insertCell().textContent = value ?? '—';
        row.insertCell().append(element('span',task.status,`status ${task.status === 'Completed' ? 'completed' : 'progress'}`));
    }
}
async function analyzeRemark() {
    const remark = $('remarkInput').value.trim();
    if (!remark) { $('nlpResult').textContent = 'Please enter a remark.'; return; }
    const current = session;
    try {
        const data = await api('/analyze-remark',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({remark})});
        const result = $('nlpResult'); result.replaceChildren();
        if (!data?.analysis || typeof data.analysis !== 'object') { result.textContent = String(data?.analysis ?? 'No analysis returned'); return; }
        for (const [key,value] of Object.entries(data.analysis)) {
            const item = element('div','','analysis-item');
            item.append(element('strong',key.replaceAll('_',' ')),element('span',typeof value === 'object' ? JSON.stringify(value) : String(value ?? '—'))); result.append(item);
        }
    } catch(error) { if (current === session) $('nlpResult').textContent = error.message; }
}
async function loadAIInsights() {
    const data = await api('/ai-insights');
    if (!Array.isArray(data?.insights)) throw new Error('Unexpected insights response');
    const container = $('aiInsights'); container.replaceChildren();
    if (!data.insights.length) container.textContent = 'No insights available.';
    for (const insight of data.insights) {
        const card = element('div','','insight');
        const details = element('div','');
        details.append(element('strong',insight.task),element('p',insight.message),element('small',`Assigned to: ${insight.assigned_to ?? '—'}`));
        card.append(element('span',insight.type === 'warning' ? '⚠️' : insight.type === 'success' ? '✅' : '🔎','insight-icon'),details); container.append(card);
    }
}
// ==========================================
// ML DELAY PREDICTIONS
// ==========================================

async function loadPredictions() {

    const data = await api('/ai/predictions');

    const container = $('mlPredictions');

    container.replaceChildren();

    if (!data.predictions?.length) {
        container.textContent = 'No predictions available.';
        return;
    }

    for (const prediction of data.predictions) {

        const card = element('div', '', 'prediction-card');

        const risk = prediction.risk_level;

        const riskClass = {
            High: 'risk-high',
            Medium: 'risk-medium',
            Low: 'risk-low'
        }[risk] || 'risk-neutral';

        const badge = element(
            'span',
            risk,
            `risk-badge ${riskClass}`
        );

        card.append(
            element('h3', prediction.title),
            element('p', `Employee: ${prediction.assigned_to}`),
            badge,
            element('p', prediction.prediction)
        );

        if (prediction.delay_probability != null) {

            card.append(
                element(
                    'strong',
                    `Delay probability: ${prediction.delay_probability}%`
                )
            );

            const bar = element('div', '', 'prediction-bar');

            const fill = element('div', '', riskClass);

            fill.style.width = `${
                Math.max(
                    0,
                    Math.min(100, prediction.delay_probability)
                )
            }%`;

            bar.append(fill);
            card.append(bar);
        }

        container.append(card);
    }
}


// ==========================================
// KPI PERFORMANCE
// ==========================================

async function loadKPI() {

    const data = await api('/ai/kpi');

    const container = $('kpiAnalysis');

    container.replaceChildren();

    const metrics = [
        ['Total tasks', data.total_tasks],
        ['Completed tasks', data.completed_tasks],
        ['Pending tasks', data.pending_tasks],
        ['Total target', data.total_target],
        ['Completed units', data.completed_units],
        ['Overall progress', `${data.overall_progress}%`],
        ['Task completion rate', `${data.completion_rate}%`]
    ];

    for (const [label, value] of metrics) {

        const row = element('div', '', 'kpi-row');

        row.append(
            element('span', label),
            element('strong', value)
        );

        container.append(row);
    }
}


// ==========================================
// SMART RECOMMENDATIONS
// ==========================================

async function loadRecommendations() {

    const data = await api('/ai/recommendations');

    const container = $('smartRecommendations');

    container.replaceChildren();

    const summary = element(
        'div',
        '',
        'recommendation-summary'
    );

    summary.append(
        element('strong', 'Bottleneck Summary'),
        element('p', `Remarks analyzed: ${data.total_remarks}`),
        element(
            'p',
            `Major bottleneck: ${data.major_bottleneck ?? 'None'}`
        )
    );

    for (const [category, count] of Object.entries(
        data.bottleneck_counts || {}
    )) {
        summary.append(
            element('p', `${category}: ${count}`)
        );
    }

    container.append(summary);

    for (const insight of data.insights || []) {

        const card = element(
            'div',
            '',
            'recommendation-card'
        );

        card.append(
            element('h3', insight.category),
            element('p', `Remark: ${insight.remark}`),
            element('p', `Status: ${insight.status}`),
            element('p', `Reason: ${insight.reason}`),
            element(
                'p',
                `Confidence: ${
                    insight.confidence == null
                    ? 'Not available'
                    : insight.confidence + '%'
                }`
            ),
            element('strong', 'Recommended action'),
            element('p', insight.recommendation)
        );

        container.append(card);
    }
}
async function loadTeamAIInsights() {

    const activeSession = session;

    const [kpi, predictionData, recommendationData] =
        await Promise.all([
            api('/ai/kpi'),
            api('/ai/predictions'),
            api('/ai/recommendations')
        ]);

    if (activeSession !== session) return;

    const predictions = predictionData.predictions || [];

    const highRisk = predictions.filter(p =>
        p.risk_level === 'High'
    ).length;

    const mediumRisk = predictions.filter(p =>
        p.risk_level === 'Medium'
    ).length;

    const lowRisk = predictions.filter(p =>
        p.risk_level === 'Low'
    ).length;

    const needsReview = predictions.filter(p =>
        p.risk_level === 'Needs review'
    ).length;

    const container = $('aiInsights');

    container.replaceChildren();

    const card = element('div', '', 'prediction-card');

    card.append(
        element('h3', 'Overall Team AI Analysis'),

        element('p', `Total Tasks: ${kpi.total_tasks ?? 0}`),

        element('p', `Completed Tasks: ${kpi.completed_tasks ?? 0}`),

        element('p', `Pending Tasks: ${kpi.pending_tasks ?? 0}`),

        element('p', `Overall Productivity: ${kpi.overall_progress ?? 0}%`),

        element('p', `High Risk Tasks: ${highRisk}`),

        element('p', `Medium Risk Tasks: ${mediumRisk}`),

        element('p', `Low Risk Tasks: ${lowRisk}`),

        element('p', `Tasks Requiring More Data: ${needsReview}`),

        element('p', `Major Bottleneck: ${
            recommendationData.major_bottleneck || 'Not available'
        }`),

        element('p', highRisk > 0
            ? 'Recommendation: Prioritize high-risk tasks and resolve team bottlenecks.'
            : 'Recommendation: Continue monitoring task progress and deadlines.'
        )
    );

    container.append(card);
}

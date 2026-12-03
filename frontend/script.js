const $ = id => document.getElementById(id);
let token = null;
let session = 0;
function showLogin(message = '') {
    session++;
    token = null;
    $('dashboard').hidden = true;
    $('loginPanel').hidden = false;
    $('password').value = '';
    $('loginError').textContent = message;
    $('taskTable').replaceChildren();
    $('aiInsights').replaceChildren();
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
    const current = session;
    $('dashboardError').textContent = '';
    const results = await Promise.allSettled([loadDashboard(),loadTasks(),loadAIInsights()]);
    if (current !== session) return;
    $('dashboardError').textContent = results.filter(r => r.status === 'rejected').map(r => r.reason.message).join(' | ');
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

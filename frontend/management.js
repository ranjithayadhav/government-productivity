// ==========================================
// GOVPULSE ROLE-BASED MANAGEMENT
// ==========================================

function managementField(name, label, type = 'text', options = {}) {
    const wrapper = document.createElement('label');
    wrapper.textContent = label;

    const input = document.createElement(
        type === 'select' ? 'select' :
        type === 'textarea' ? 'textarea' : 'input'
    );

    input.name = name;
    input.required = true;

    if (type === 'select') {
        for (const [value, text] of options.items || []) {
            const option = document.createElement('option');
            option.value = value;
            option.textContent = text;
            input.append(option);
        }
    } else if (type !== 'textarea') {
        input.type = type;
    }

    for (const [key, value] of Object.entries(options)) {
        if (key !== 'items') input[key] = value;
    }

    wrapper.append(input);
    return wrapper;
}


function managementForm(title, fields, buttonText, submit) {
    const panel = element('section', '', 'panel management-panel');
    const form = document.createElement('form');

    form.className = 'management-form';

    const button = element('button', buttonText);
    button.type = 'submit';

    const result = element('div', '', 'management-result');
    result.setAttribute('role', 'status');

    form.append(...fields, button);

    form.addEventListener('submit', async event => {
        event.preventDefault();

        button.disabled = true;
        result.textContent = 'Processing...';

        try {
            const values = Object.fromEntries(new FormData(form));
            const response = await submit(values);

            result.textContent =
                response.message || 'Operation successful';

            result.className = 'management-result success-result';

            if (response.analysis) {
                const a = response.analysis;

                result.append(
                    element('p', `Category: ${a.category}`),
                    element('p', `Reason: ${a.reason}`),
                    element('p', `Confidence: ${
                        a.confidence == null
                            ? 'Not available'
                            : a.confidence + '%'
                    }`)
                );
            }

                const savedResult = result.cloneNode(true);
                const activeSession = session;

                await refresh();

                if (activeSession === session) {

                    const panels = document.querySelectorAll(
                        '#managementControls .management-panel'
                    );

                    for (const panel of panels) {

                        if (panel.querySelector('h2')?.textContent === title) {

                            const newResult = panel.querySelector(
                                '.management-result'
                            );

                            if (newResult) {
                                newResult.replaceWith(savedResult);
                            }

                            break;
                        }
                    }
                }

        } catch (error) {
            result.textContent = error.message;
            result.className = 'management-result error-result';
        } finally {
            button.disabled = false;
        }
    });

    panel.append(element('h2', title), form, result);

    return panel;
}


function managementRequest(path, method, data) {
    return api(path, {
        method,
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
    });
}


function mlFields() {
    return [
        managementField('complexity', 'Task complexity (1–5)', 'number', {
            min: 1,
            max: 5,
            value: 3
        }),

        managementField(
            'documents_available',
            'Required documents available',
            'select',
            {
                items: [
                    [1, 'Yes'],
                    [0, 'No']
                ]
            }
        ),

        managementField(
            'approval_pending',
            'Approval pending',
            'select',
            {
                items: [
                    [0, 'No'],
                    [1, 'Yes']
                ]
            }
        )
    ];
}


function mlValues(values) {
    return {
        complexity: Number(values.complexity),
        documents_available: Number(values.documents_available),
        approval_pending: Number(values.approval_pending)
    };
}


async function loadManagement(user) {
    const activeSession = session;
    const container = $('managementControls');

    container.replaceChildren();

    try {
        if (user.role === 'Central Administrator') {
    await loadDepartmentProductivity();
    return;
}
        const [tasks, goals] = await Promise.all([
            api('/tasks'),
            api('/goals')
        ]);

        if (activeSession !== session) return;

        const taskOptions = tasks.map(task => [
            task.id,
            `${task.title} (ID: ${task.id})`
        ]);

        // ==================================
        // GOAL MONITORING — ALL ROLES
        // ==================================

        const goalPanel = element(
            'section', '', 'panel management-panel'
        );

        goalPanel.append(element('h2', 'Department Goals'));

        if (!goals.length) {
            goalPanel.append(element('p', 'No goals available.'));
        }

        for (const goal of goals) {
            const card = element('div', '', 'prediction-card');

            card.append(
                element('h3', goal.title),
                element('p', goal.description || ''),
                element(
                    'p',
                    `Progress: ${goal.current_value} / ${goal.target_value}`
                ),
                element(
                    'p',
                    `Completion: ${goal.completion_percentage ?? 0}%`
                ),
                element('p', `Status: ${goal.status}`),
                element('p', `Deadline: ${goal.deadline || 'Not set'}`)
            );

            goalPanel.append(card);
        }

        container.append(goalPanel);


        // ==================================
        // DEPARTMENT HEAD
        // ==================================

        if (user.role === 'Department Head') {

            container.append(
                managementForm(
                    'Create Department Goal',
                    [
                        managementField('title', 'Goal title'),
                        managementField('description', 'Description', 'textarea'),
                        managementField('target_value', 'Target units', 'number', {
                            min: 1
                        }),
                        managementField('start_date', 'Start date', 'date'),
                        managementField('deadline', 'Deadline', 'date')
                    ],
                    'Create Goal',
                    values => managementRequest('/goals', 'POST', {
                        ...values,
                        target_value: Number(values.target_value)
                    })
                )
            );
        }


        // ==================================
        // TEAM LEAD
        // ==================================

       if (user.role === 'Department Head') {

    const teams = await api('/teams');

    if (activeSession !== session) return;

    const employeeOptions = teams
        .filter(team => team.team_lead_id != null)
        .map(team => [
            team.team_lead_id,
            `${team.team_lead_name} - ${team.name}`
        ]);
            const goalOptions = goals
                .filter(goal => goal.status === 'Active')
                .map(goal => [goal.id, goal.title]);

            container.append(
                managementForm(
                    'Create Task for Team Lead',
                    [
                        managementField('title', 'Task title'),
                        managementField('description', 'Description', 'textarea'),

                        managementField('target_value', 'Target units', 'number', {
                            min: 1
                        }),

                        managementField('assigned_to', 'Assign Team Lead', 'select', {
                            items: employeeOptions
                        }),

                        managementField('goal_id', 'Department goal', 'select', {
                            items: goalOptions
                        }),

                        managementField('priority', 'Priority', 'select', {
                            items: [
                                ['Medium', 'Medium'],
                                ['High', 'High'],
                                ['Low', 'Low']
                            ]
                        }),

                        managementField('start_date', 'Start date', 'date'),
                        managementField('deadline', 'Deadline', 'date'),

                        ...mlFields()
                    ],
                    'Assign Task',
                    values => managementRequest('/tasks', 'POST', {
                        ...values,
                        target_value: Number(values.target_value),
                        assigned_to: Number(values.assigned_to),
                        goal_id: Number(values.goal_id),
                        ...mlValues(values)
                    })
                )
            );
        }

        if (user.role === 'Team Lead') {

            const employees = await api('/employees');

            if (activeSession !== session) return;

            const employeeOptions = employees.map(employee => [
                employee.id,
                employee.name
            ]);

            const receivedTasks = tasks.filter(task =>
                Number(task.assigned_to_id) === Number(user.id) &&
                task.status === 'Pending' &&
                Number(task.completed_value) === 0
            );

            const receivedTaskOptions = receivedTasks.map(task => [
                task.id,
                task.title
            ]);

            if (receivedTasks.length && employees.length) {

                container.append(
                    managementForm(
                        'Allocate Received Task',
                        [
                            managementField(
                                'task_id',
                                'Select received task',
                                'select',
                                {
                                    items: receivedTaskOptions
                                }
                            ),

                            managementField(
                                'assigned_to',
                                'Select employee',
                                'select',
                                {
                                    items: employeeOptions
                                }
                            )
                        ],

                        'Allocate Task',

                        values => managementRequest(
                            `/tasks/${values.task_id}/allocate`,
                            'PATCH',
                            {
                                assigned_to: Number(values.assigned_to)
                            }
                        )
                    )
                );

            } else {

                const panel = element(
                    'section', '', 'panel management-panel'
                );

                panel.append(
                    element('h2', 'Allocate Received Task'),
                    element(
                        'p',
                        receivedTasks.length
                            ? 'No employees available in your team.'
                            : 'No pending tasks received from Department Head.'
                    )
                );

                container.append(panel);
            }
            const mlPanel = managementForm(
    'Update Task ML Inputs',
    [
        managementField(
            'task_id',
            'Select task',
            'select',
            {
                items: tasks
    .filter(task =>
        Number(task.assigned_to_id) !== Number(user.id)
    )
    .map(task => [task.id, task.title])
            }
        ),

        ...mlFields()
    ],

    'Update ML Inputs',

    values => managementRequest(
        `/tasks/${values.task_id}/ml-inputs`,
        'PATCH',
        mlValues(values)
    )
);

const mlForm = mlPanel.querySelector('form');

const taskSelect = mlForm.querySelector(
    '[name="task_id"]'
);

const complexityInput = mlForm.querySelector(
    '[name="complexity"]'
);

const documentsInput = mlForm.querySelector(
    '[name="documents_available"]'
);

const approvalInput = mlForm.querySelector(
    '[name="approval_pending"]'
);

function populateMLInputs() {

    const selectedTask = tasks.find(
        task => String(task.id) === taskSelect.value
    );

    const submitButton = mlForm.querySelector(
        'button[type="submit"]'
    );

    submitButton.disabled = !selectedTask;

    complexityInput.value =
        selectedTask?.complexity ?? '';

    documentsInput.value =
        selectedTask?.documents_available ?? '';

    approvalInput.value =
        selectedTask?.approval_pending ?? '';
}

taskSelect.addEventListener(
    'change',
    populateMLInputs
);

populateMLInputs();

container.append(mlPanel);
        }


        // ==================================
        // EMPLOYEE
        // ==================================

        if (user.role === 'Employee') {

            container.append(
                managementForm(
                    'Update Task Progress',
                    [
                        managementField('task_id', 'Select task', 'select', {
                            items: taskOptions
                        }),

                        managementField(
                            'completed_value',
                            'Total completed units',
                            'number',
                            {min: 0}
                        )
                    ],
                    'Update Progress',
                    values => managementRequest(
                        `/tasks/${values.task_id}/progress`,
                        'PATCH',
                        {
                            completed_value: Number(values.completed_value)
                        }
                    )
                )
            );

            container.append(
                managementForm(
                    'Submit Task Remark',
                    [
                        managementField('task_id', 'Select task', 'select', {
                            items: taskOptions
                        }),

                        managementField('remark', 'Task remark', 'textarea', {
                            maxLength: 2000
                        })
                    ],
                    'Submit and Analyze Remark',
                    values => managementRequest(
                        `/tasks/${values.task_id}/remarks`,
                        'POST',
                        {remark: values.remark}
                    )
                )
            );
        }


        // ==================================
        // CENTRAL ADMINISTRATOR
        // ==================================

        if (user.role === 'Central Administrator') {

            const [departments, logs] = await Promise.all([
                api('/departments'),
                api('/activity-logs')
            ]);

            if (activeSession !== session) return;

            const departmentPanel = element(
                'section', '', 'panel management-panel'
            );

            departmentPanel.append(element('h2', 'Government Departments'));

            for (const department of departments) {
                departmentPanel.append(
                    element('p', `${department.id}. ${department.name}`)
                );
            }

            container.append(departmentPanel);

            const logPanel = element(
                'section', '', 'panel management-panel'
            );

            logPanel.append(element('h2', 'System Activity Logs'));

            for (const log of logs) {
                const card = element('div', '', 'prediction-card');

                card.append(
                    element('h3', log.action),
                    element('p', log.details || ''),
                    element('p', log.created_at || ''),
                    element(
                        'p',
                        `User: ${log.user_name ?? log.name ?? log.user_id ?? 'Unknown'}`
                    )
                );

                logPanel.append(card);
            }

            container.append(logPanel);
        }

    } catch (error) {
        if (activeSession === session) {
            container.append(
                element('p', error.message, 'error-result')
            );
        }
    }
}
async function loadDepartmentProductivity() {

    const activeSession = session;
    const container = $('managementControls');

    const departments = await api('/departments/productivity');

    if (activeSession !== session) return;

    const panel = element(
        'section', '', 'panel management-panel'
    );

    panel.append(
        element('h2', 'Department Performance Overview')
    );

    if (!departments.length) {
        panel.append(element('p', 'No departments available.'));
    }

    for (const department of departments) {

        const card = element('div', '', 'prediction-card');

        const productivity = Number(department.productivity || 0);

        card.append(
            element('h3', department.name),

            element('p', `Total Tasks: ${department.total_tasks}`),

            element('p', `Completed Tasks: ${department.completed_tasks}`),

            element('p', `Pending Tasks: ${department.pending_tasks}`),

            element('p', `Work Completed: ${department.total_completed} / ${department.total_target}`),

            element('strong', `Productivity: ${productivity}%`)
        );

        const bar = element('div', '', 'progress-bar');

        const fill = document.createElement('div');

        fill.style.width =
            `${Math.max(0, Math.min(100, productivity))}%`;

        fill.style.height = '100%';
        fill.style.background = '#2563eb';
        fill.style.borderRadius = '10px';

        bar.append(fill);
        card.append(bar);
        panel.append(card);
    }

    container.append(panel);
}
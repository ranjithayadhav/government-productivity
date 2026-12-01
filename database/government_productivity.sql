CREATE DATABASE government_productivity;

USE government_productivity;
CREATE TABLE departments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL
);
INSERT INTO departments (name)
VALUES
('Revenue Department'),
('Education Department'),
('Health Department');
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL,
    department_id INT,
    FOREIGN KEY (department_id) REFERENCES departments(id)
);
INSERT INTO users (name, role, department_id)
VALUES
('Ravi', 'Employee', 1),
('Priya', 'Employee', 1),
('Arjun', 'Team Lead', 1),
('Meena', 'Department Head', 1);
CREATE TABLE goals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    target_value INT,
    current_value INT DEFAULT 0,
    department_id INT,
    FOREIGN KEY (department_id) REFERENCES departments(id)
);
INSERT INTO goals
(title, description, target_value, current_value, department_id)
VALUES
(
    'Reduce Application Backlog',
    'Process pending government applications efficiently',
    500,
    360,
    1
);
CREATE TABLE tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    target_value INT,
    completed_value INT DEFAULT 0,
    status VARCHAR(50),
    assigned_to INT,
    goal_id INT,
    FOREIGN KEY (assigned_to) REFERENCES users(id),
    FOREIGN KEY (goal_id) REFERENCES goals(id)
);
INSERT INTO tasks
(title, description, target_value, completed_value, status, assigned_to, goal_id)
VALUES
(
    'Process Applications',
    'Process submitted government applications',
    100,
    72,
    'In Progress',
    1,
    1
),
(
    'Verify Documents',
    'Verify documents submitted with applications',
    80,
    70,
    'In Progress',
    2,
    1
),
(
    'Update Records',
    'Update application records in the system',
    50,
    50,
    'Completed',
    1,
    1
);
CREATE TABLE remarks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task_id INT,
    remark TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id)
);
INSERT INTO remarks (task_id, remark)
VALUES
(
    1,
    'Applications are delayed because required documents were not submitted.'
),
(
    2,
    'Document verification is progressing normally.'
),
(
    3,
    'All records were updated successfully.'
);
SHOW TABLES;
SELECT * FROM tasks;
SELECT * FROM remarks;


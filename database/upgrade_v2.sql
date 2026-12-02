USE government_productivity;

-- 1. Upgrade users table

ALTER TABLE users
ADD COLUMN email VARCHAR(150) UNIQUE,
ADD COLUMN password_hash VARCHAR(255),
ADD COLUMN is_active BOOLEAN DEFAULT TRUE,
ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;

-- 2. Create teams table

CREATE TABLE teams (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    department_id INT NOT NULL,
    team_lead_id INT,
    FOREIGN KEY (department_id)
        REFERENCES departments(id),
    FOREIGN KEY (team_lead_id)
        REFERENCES users(id)
);

-- 3. Connect users to teams

ALTER TABLE users
ADD COLUMN team_id INT,
ADD FOREIGN KEY (team_id)
    REFERENCES teams(id);

-- 4. Upgrade goals table

ALTER TABLE goals
ADD COLUMN created_by INT,
ADD COLUMN start_date DATE,
ADD COLUMN deadline DATE,
ADD COLUMN status VARCHAR(50) DEFAULT 'Active',
ADD FOREIGN KEY (created_by)
    REFERENCES users(id);

-- 5. Upgrade tasks table

ALTER TABLE tasks
ADD COLUMN assigned_by INT,
ADD COLUMN priority VARCHAR(20) DEFAULT 'Medium',
ADD COLUMN start_date DATE,
ADD COLUMN deadline DATE,
ADD COLUMN updated_at TIMESTAMP
    DEFAULT CURRENT_TIMESTAMP
    ON UPDATE CURRENT_TIMESTAMP,
ADD FOREIGN KEY (assigned_by)
    REFERENCES users(id);

-- 6. Upgrade remarks table

ALTER TABLE remarks
ADD COLUMN user_id INT,
ADD COLUMN sentiment VARCHAR(50),
ADD COLUMN category VARCHAR(100),
ADD FOREIGN KEY (user_id)
    REFERENCES users(id);

-- 7. Create activity logs

CREATE TABLE activity_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    action VARCHAR(255) NOT NULL,
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)
        REFERENCES users(id)
);

-- 8. Configure existing demo users

UPDATE users
SET email = 'ravi@example.com'
WHERE id = 1;

UPDATE users
SET email = 'priya@example.com'
WHERE id = 2;

UPDATE users
SET email = 'arjun@example.com'
WHERE id = 3;

UPDATE users
SET email = 'meena@example.com'
WHERE id = 4;

-- 9. Create central administrator

INSERT INTO users
(name, role, email, department_id)
VALUES
(
    'Central Administrator',
    'Central Administrator',
    'admin@example.com',
    NULL
);

-- 10. Create a demonstration team

INSERT INTO teams
(name, department_id, team_lead_id)
VALUES
('Application Processing Team', 1, 3);

SET @demo_team_id = LAST_INSERT_ID();

UPDATE users
SET team_id = @demo_team_id
WHERE id IN (1, 2, 3);

-- 11. Update existing goal

UPDATE goals
SET
    created_by = 4,
    start_date = CURDATE(),
    deadline = DATE_ADD(CURDATE(), INTERVAL 30 DAY)
WHERE id = 1;

-- 12. Update existing tasks

UPDATE tasks
SET
    assigned_by = 3,
    priority = 'High',
    start_date = CURDATE(),
    deadline = DATE_ADD(CURDATE(), INTERVAL 7 DAY)
WHERE id = 1;

UPDATE tasks
SET
    assigned_by = 3,
    priority = 'Medium',
    start_date = CURDATE(),
    deadline = DATE_ADD(CURDATE(), INTERVAL 10 DAY)
WHERE id = 2;

UPDATE tasks
SET
    assigned_by = 3,
    priority = 'Low',
    start_date = CURDATE(),
    deadline = DATE_ADD(CURDATE(), INTERVAL 5 DAY)
WHERE id = 3;

-- 13. Connect existing remarks to employees

UPDATE remarks r
JOIN tasks t ON r.task_id = t.id
SET r.user_id = t.assigned_to;

-- 14. Verify upgraded database

SHOW TABLES;

DESCRIBE users;
DESCRIBE tasks;
DESCRIBE goals;

SELECT id, name, role, email, team_id
FROM users;
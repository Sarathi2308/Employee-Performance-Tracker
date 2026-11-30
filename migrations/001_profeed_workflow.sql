-- Apply once to an existing Beacon database before deploying this API.
-- Back up the database first; this migrates multiple old roles to one role.

ALTER TABLE users
    ADD COLUMN role VARCHAR(30) NOT NULL DEFAULT 'EMPLOYEE' AFTER full_name,
    ADD COLUMN token_version INT NOT NULL DEFAULT 1,
    ADD COLUMN refresh_token_hash VARCHAR(64) NULL;

UPDATE users
SET role = CASE
    WHEN JSON_CONTAINS(roles, JSON_QUOTE('ADMIN')) THEN 'ADMIN'
    WHEN JSON_CONTAINS(roles, JSON_QUOTE('MANAGER')) THEN 'MANAGER'
    WHEN JSON_CONTAINS(roles, JSON_QUOTE('PROJECT_MANAGER')) THEN 'PROJECT_MANAGER'
    ELSE 'EMPLOYEE'
END;

ALTER TABLE users
    DROP COLUMN roles,
    ADD INDEX ix_users_role (role);

ALTER TABLE projects
    ADD COLUMN client_name VARCHAR(255) NULL AFTER name,
    ADD COLUMN priority VARCHAR(20) NOT NULL DEFAULT 'MEDIUM';

ALTER TABLE performance_reviews
    ADD COLUMN what_went_well TEXT NULL,
    ADD COLUMN improvement_areas TEXT NULL,
    ADD COLUMN delivery_flags JSON NULL,
    ADD COLUMN discussed BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN hr_validated BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN evidence_reviewed BOOLEAN NOT NULL DEFAULT FALSE;

UPDATE performance_reviews
SET delivery_flags = JSON_ARRAY()
WHERE delivery_flags IS NULL;

ALTER TABLE performance_reviews
    MODIFY COLUMN delivery_flags JSON NOT NULL;

CREATE TABLE goals (
    id INT NOT NULL AUTO_INCREMENT,
    employee_id INT NOT NULL,
    reviewer_id INT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NULL,
    period VARCHAR(50) NOT NULL,
    progress INT NOT NULL DEFAULT 0,
    status VARCHAR(30) NOT NULL DEFAULT 'SUBMITTED',
    reviewer_comment TEXT NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    INDEX ix_goals_employee_id (employee_id),
    INDEX ix_goals_period (period),
    INDEX ix_goals_status (status),
    CONSTRAINT fk_goals_employee FOREIGN KEY (employee_id) REFERENCES users (id),
    CONSTRAINT fk_goals_reviewer FOREIGN KEY (reviewer_id) REFERENCES users (id)
);

CREATE TABLE workspace_settings (
    id INT NOT NULL,
    review_cadence VARCHAR(50) NOT NULL DEFAULT 'QUARTERLY_AND_PROJECT_CLOSURE',
    default_feedback_visibility VARCHAR(30) NOT NULL DEFAULT 'MANAGER_AND_EMPLOYEE',
    require_evidence_review BOOLEAN NOT NULL DEFAULT TRUE,
    automatic_checkpoint_reminders BOOLEAN NOT NULL DEFAULT TRUE,
    hr_validation_required BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id)
);

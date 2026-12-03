USE government_productivity;

ALTER TABLE tasks
ADD COLUMN complexity TINYINT DEFAULT NULL,
ADD COLUMN documents_available TINYINT DEFAULT NULL,
ADD COLUMN approval_pending TINYINT DEFAULT NULL,

ADD CONSTRAINT chk_task_complexity
    CHECK (complexity BETWEEN 1 AND 5),

ADD CONSTRAINT chk_task_documents
    CHECK (documents_available IN (0, 1)),

ADD CONSTRAINT chk_task_approval
    CHECK (approval_pending IN (0, 1));
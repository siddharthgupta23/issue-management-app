ALTER TABLE issues
ALTER COLUMN id SET NOT NULL;
ALTER TABLE issues
ADD CONSTRAINT issues_pkey PRIMARY KEY (id);
ALTER TABLE users
ADD COLUMN id SERIAL;
ALTER TABLE users
ADD CONSTRAINT users_pkey PRIMARY KEY (id);
ALTER TABLE issues
DROP COLUMN id;

ALTER TABLE issues
ADD COLUMN id SERIAL PRIMARY KEY;


CREATE TABLE labels (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    color VARCHAR(7) DEFAULT '#808080',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE issue_labels (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    issue_id INT NOT NULL,
    label_id INT NOT NULL,

    CONSTRAINT fk_issue
        FOREIGN KEY (issue_id)
        REFERENCES issues(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_label
        FOREIGN KEY (label_id)
        REFERENCES labels(id)
        ON DELETE CASCADE,

    CONSTRAINT uq_issue_label UNIQUE (issue_id, label_id)
);

CREATE INDEX idx_label_issues ON issue_labels(label_id);


CREATE TABLE comments (
    id SERIAL PRIMARY KEY,

    body TEXT NOT NULL,

    issue_id INTEGER NOT NULL,
    author_id INTEGER NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_comments_issue
        FOREIGN KEY (issue_id)
        REFERENCES issues(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_comments_author
        FOREIGN KEY (author_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);

CREATE INDEX idx_comments_issue_id ON comments(issue_id);
CREATE INDEX idx_comments_author_id ON comments(author_id);
CREATE INDEX idx_issue_created ON comments(issue_id, created_at);

ALTER TABLE issues
ALTER COLUMN resolved_at TYPE TIMESTAMP USING to_timestamp(resolved_at);
SELECT COALESCE(NULLIF(users.username, ''), 'Unknown') AS username
FROM users
WHERE users.id = 2; 


CREATE TABLE issue_history (
    id SERIAL PRIMARY KEY,

    issue_id INT NOT NULL,
    action VARCHAR(50) NOT NULL,

    change_data JSON,

    changed_by_id INT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_issue_history_issue
        FOREIGN KEY (issue_id)
        REFERENCES issues(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_issue_history_user
        FOREIGN KEY (changed_by_id)
        REFERENCES users(id)
        ON DELETE SET NULL
);

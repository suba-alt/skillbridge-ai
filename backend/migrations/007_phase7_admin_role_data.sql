SET @users_is_admin_exists = (
    SELECT COUNT(*)
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'users'
      AND COLUMN_NAME = 'is_admin'
);

SET @users_is_admin_sql = IF(
    @users_is_admin_exists = 0,
    'ALTER TABLE users ADD COLUMN is_admin BOOLEAN NOT NULL DEFAULT FALSE',
    'SELECT 1'
);

PREPARE users_is_admin_stmt FROM @users_is_admin_sql;
EXECUTE users_is_admin_stmt;
DEALLOCATE PREPARE users_is_admin_stmt;

SET @role_skills_unique_exists = (
    SELECT COUNT(*)
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'role_skills'
      AND INDEX_NAME = 'uq_role_skills_role_skill'
);

SET @role_skills_unique_sql = IF(
    @role_skills_unique_exists = 0,
    'ALTER TABLE role_skills ADD UNIQUE KEY uq_role_skills_role_skill (role_id, skill_id)',
    'SELECT 1'
);

PREPARE role_skills_unique_stmt FROM @role_skills_unique_sql;
EXECUTE role_skills_unique_stmt;
DEALLOCATE PREPARE role_skills_unique_stmt;

INSERT IGNORE INTO job_roles (role_name, description)
VALUES
    ('Python Developer', 'Build backend applications and services using Python.'),
    ('Java Developer', 'Build enterprise applications and backend services using Java.'),
    ('JavaScript Developer', 'Build interactive frontend and web applications using JavaScript.');

INSERT IGNORE INTO role_skills (role_id, skill_id)
SELECT jr.id, s.id
FROM job_roles jr
JOIN skills s ON s.skill_name = 'Python'
WHERE jr.role_name = 'Python Developer';

INSERT IGNORE INTO role_skills (role_id, skill_id)
SELECT jr.id, s.id
FROM job_roles jr
JOIN skills s ON s.skill_name = 'java'
WHERE jr.role_name = 'Java Developer';

INSERT IGNORE INTO role_skills (role_id, skill_id)
SELECT jr.id, s.id
FROM job_roles jr
JOIN skills s ON s.skill_name = 'javascript'
WHERE jr.role_name = 'JavaScript Developer';

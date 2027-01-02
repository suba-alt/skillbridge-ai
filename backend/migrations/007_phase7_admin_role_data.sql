ALTER TABLE users
    ADD COLUMN is_admin BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE role_skills
    ADD UNIQUE KEY uq_role_skills_role_skill (role_id, skill_id);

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

-- Career intelligence catalogue expansion.
-- This migration is additive and safe to run after the existing migrations.
-- It seeds an extensible database catalogue; application code never assumes
-- this is the complete list of roles or skills.
--
-- Preflight policy:
-- * The diagnostics below must report PASS before applying this file.
-- * The conditional unique-key guards make reruns idempotent. If existing
--   duplicates prevent a required key, ALTER TABLE fails visibly; no INSERT
--   IGNORE is allowed to hide that integrity problem.
-- * Existing foreign keys are verified before catalogue writes. A deployment
--   with missing foreign keys must repair the base schema first; this file does
--   not rewrite user data or silently create relationships with orphan rows.

SELECT CASE
    WHEN EXISTS (SELECT 1 FROM skills GROUP BY skill_name HAVING COUNT(*) > 1)
    THEN 'FAIL: duplicate skills.skill_name records exist'
    ELSE 'PASS: skills.skill_name is duplicate-free'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM student_skills GROUP BY user_id, skill_id HAVING COUNT(*) > 1)
    THEN 'FAIL: duplicate student_skills user/skill records exist'
    ELSE 'PASS: student_skills user/skill pairs are duplicate-free'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM job_roles GROUP BY role_name HAVING COUNT(*) > 1)
    THEN 'FAIL: duplicate job_roles.role_name records exist'
    ELSE 'PASS: job_roles.role_name is duplicate-free'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM role_skills GROUP BY role_id, skill_id HAVING COUNT(*) > 1)
    THEN 'FAIL: duplicate role_skills role/skill records exist'
    ELSE 'PASS: role_skills role/skill pairs are duplicate-free'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM student_skills ss LEFT JOIN users u ON u.id = ss.user_id WHERE u.id IS NULL)
    THEN 'FAIL: orphan student_skills.user_id records exist'
    ELSE 'PASS: student_skills.user_id references are intact'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM student_skills ss LEFT JOIN skills s ON s.id = ss.skill_id WHERE s.id IS NULL)
    THEN 'FAIL: orphan student_skills.skill_id records exist'
    ELSE 'PASS: student_skills.skill_id references are intact'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM role_skills rs LEFT JOIN job_roles jr ON jr.id = rs.role_id WHERE jr.id IS NULL)
    THEN 'FAIL: orphan role_skills.role_id records exist'
    ELSE 'PASS: role_skills.role_id references are intact'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM role_skills rs LEFT JOIN skills s ON s.id = rs.skill_id WHERE s.id IS NULL)
    THEN 'FAIL: orphan role_skills.skill_id records exist'
    ELSE 'PASS: role_skills.skill_id references are intact'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM analysis_results ar LEFT JOIN users u ON u.id = ar.user_id WHERE u.id IS NULL)
    THEN 'FAIL: orphan analysis_results.user_id records exist'
    ELSE 'PASS: analysis_results.user_id references are intact'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM analysis_results ar LEFT JOIN job_roles jr ON jr.id = ar.role_id WHERE jr.id IS NULL)
    THEN 'FAIL: orphan analysis_results.role_id records exist'
    ELSE 'PASS: analysis_results.role_id references are intact'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM analysis_details ad LEFT JOIN analysis_results ar ON ar.id = ad.analysis_id WHERE ar.id IS NULL)
    THEN 'FAIL: orphan analysis_details.analysis_id records exist'
    ELSE 'PASS: analysis_details.analysis_id references are intact'
END AS migration_preflight;
SELECT CASE
    WHEN EXISTS (SELECT 1 FROM analysis_details ad LEFT JOIN skills s ON s.id = ad.skill_id WHERE s.id IS NULL)
    THEN 'FAIL: orphan analysis_details.skill_id records exist'
    ELSE 'PASS: analysis_details.skill_id references are intact'
END AS migration_preflight;
SELECT CASE
    WHEN (
        SELECT COUNT(*) FROM information_schema.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = DATABASE()
          AND (
            (TABLE_NAME = 'student_skills' AND COLUMN_NAME = 'user_id' AND REFERENCED_TABLE_NAME = 'users')
            OR (TABLE_NAME = 'student_skills' AND COLUMN_NAME = 'skill_id' AND REFERENCED_TABLE_NAME = 'skills')
            OR (TABLE_NAME = 'role_skills' AND COLUMN_NAME = 'role_id' AND REFERENCED_TABLE_NAME = 'job_roles')
            OR (TABLE_NAME = 'role_skills' AND COLUMN_NAME = 'skill_id' AND REFERENCED_TABLE_NAME = 'skills')
            OR (TABLE_NAME = 'analysis_results' AND COLUMN_NAME = 'user_id' AND REFERENCED_TABLE_NAME = 'users')
            OR (TABLE_NAME = 'analysis_results' AND COLUMN_NAME = 'role_id' AND REFERENCED_TABLE_NAME = 'job_roles')
            OR (TABLE_NAME = 'analysis_details' AND COLUMN_NAME = 'analysis_id' AND REFERENCED_TABLE_NAME = 'analysis_results')
            OR (TABLE_NAME = 'analysis_details' AND COLUMN_NAME = 'skill_id' AND REFERENCED_TABLE_NAME = 'skills')
          )
    ) = 8
    THEN 'PASS: required foreign-key relationships exist'
    ELSE 'FAIL: one or more required foreign-key relationships are missing'
END AS migration_preflight;

SET @skills_unique_exists = (
    SELECT COUNT(*) FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'skills'
      AND COLUMN_NAME = 'skill_name' AND NON_UNIQUE = 0
);
SET @skills_unique_sql = IF(
    @skills_unique_exists = 0,
    'ALTER TABLE skills ADD UNIQUE KEY uq_010_skills_skill_name (skill_name)',
    'SELECT 1'
);
PREPARE skills_unique_stmt FROM @skills_unique_sql;
EXECUTE skills_unique_stmt;
DEALLOCATE PREPARE skills_unique_stmt;

SET @job_roles_unique_exists = (
    SELECT COUNT(*) FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'job_roles'
      AND COLUMN_NAME = 'role_name' AND NON_UNIQUE = 0
);
SET @job_roles_unique_sql = IF(
    @job_roles_unique_exists = 0,
    'ALTER TABLE job_roles ADD UNIQUE KEY uq_010_job_roles_role_name (role_name)',
    'SELECT 1'
);
PREPARE job_roles_unique_stmt FROM @job_roles_unique_sql;
EXECUTE job_roles_unique_stmt;
DEALLOCATE PREPARE job_roles_unique_stmt;

SET @student_skills_unique_exists = (
    SELECT COUNT(*) FROM (
        SELECT INDEX_NAME
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'student_skills'
          AND NON_UNIQUE = 0 AND COLUMN_NAME IN ('user_id', 'skill_id')
        GROUP BY INDEX_NAME
        HAVING COUNT(DISTINCT COLUMN_NAME) = 2
    ) existing_indexes
);
SET @student_skills_unique_sql = IF(
    @student_skills_unique_exists = 0,
    'ALTER TABLE student_skills ADD UNIQUE KEY uq_010_student_skills_user_skill (user_id, skill_id)',
    'SELECT 1'
);
PREPARE student_skills_unique_stmt FROM @student_skills_unique_sql;
EXECUTE student_skills_unique_stmt;
DEALLOCATE PREPARE student_skills_unique_stmt;

SET @role_skills_unique_exists = (
    SELECT COUNT(*) FROM (
        SELECT INDEX_NAME
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'role_skills'
          AND NON_UNIQUE = 0 AND COLUMN_NAME IN ('role_id', 'skill_id')
        GROUP BY INDEX_NAME
        HAVING COUNT(DISTINCT COLUMN_NAME) = 2
    ) existing_indexes
);
SET @role_skills_unique_sql = IF(
    @role_skills_unique_exists = 0,
    'ALTER TABLE role_skills ADD UNIQUE KEY uq_010_role_skills_role_skill (role_id, skill_id)',
    'SELECT 1'
);
PREPARE role_skills_unique_stmt FROM @role_skills_unique_sql;
EXECUTE role_skills_unique_stmt;
DEALLOCATE PREPARE role_skills_unique_stmt;

SET @job_roles_domain_exists = (
    SELECT COUNT(*) FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'job_roles'
      AND COLUMN_NAME = 'domain'
);
SET @job_roles_domain_sql = IF(
    @job_roles_domain_exists = 0,
    'ALTER TABLE job_roles ADD COLUMN domain VARCHAR(80) NULL AFTER role_name',
    'SELECT 1'
);
PREPARE job_roles_domain_stmt FROM @job_roles_domain_sql;
EXECUTE job_roles_domain_stmt;
DEALLOCATE PREPARE job_roles_domain_stmt;

SET @role_skills_proficiency_exists = (
    SELECT COUNT(*) FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'role_skills'
      AND COLUMN_NAME = 'required_proficiency'
);
SET @role_skills_proficiency_sql = IF(
    @role_skills_proficiency_exists = 0,
    'ALTER TABLE role_skills ADD COLUMN required_proficiency VARCHAR(20) NOT NULL DEFAULT ''Beginner''',
    'SELECT 1'
);
PREPARE role_skills_proficiency_stmt FROM @role_skills_proficiency_sql;
EXECUTE role_skills_proficiency_stmt;
DEALLOCATE PREPARE role_skills_proficiency_stmt;

SET @role_skills_importance_exists = (
    SELECT COUNT(*) FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'role_skills'
      AND COLUMN_NAME = 'importance'
);
SET @role_skills_importance_sql = IF(
    @role_skills_importance_exists = 0,
    'ALTER TABLE role_skills ADD COLUMN importance TINYINT NOT NULL DEFAULT 3',
    'SELECT 1'
);
PREPARE role_skills_importance_stmt FROM @role_skills_importance_sql;
EXECUTE role_skills_importance_stmt;
DEALLOCATE PREPARE role_skills_importance_stmt;

INSERT INTO skills (skill_name, category) VALUES
    ('Python', 'Programming'), ('Java', 'Programming'), ('JavaScript', 'Programming'),
    ('C++', 'Programming'), ('HTML', 'Frontend'), ('CSS', 'Frontend'),
    ('React', 'Frontend'), ('TypeScript', 'Frontend'), ('Spring Boot', 'Backend'),
    ('REST API', 'Backend'), ('SQL', 'Database'), ('MySQL', 'Database'),
    ('Machine Learning', 'Artificial Intelligence'), ('Deep Learning', 'Artificial Intelligence'),
    ('Generative AI', 'Artificial Intelligence'), ('AI Agents', 'Artificial Intelligence'),
    ('NLP', 'Artificial Intelligence'), ('Computer Vision', 'Artificial Intelligence'),
    ('LangChain', 'Artificial Intelligence'), ('Docker', 'Cloud and DevOps'),
    ('Git', 'Tools'), ('GitHub', 'Tools'), ('Linux', 'Systems'),
    ('Networking', 'Cybersecurity'), ('Cybersecurity', 'Cybersecurity'),
    ('Ethical Hacking', 'Cybersecurity'), ('Cloud Computing', 'Cloud and DevOps'),
    ('AWS', 'Cloud and DevOps'), ('Kubernetes', 'Cloud and DevOps'),
    ('CI/CD', 'Cloud and DevOps'), ('Figma', 'Design'), ('UI Design', 'Design'),
    ('UX Research', 'Design'), ('Communication', 'Professional'),
    ('Leadership', 'Professional'), ('Problem Solving', 'Professional'),
    ('Data Analysis', 'Data'), ('Statistics', 'Data'), ('Power BI', 'Data')
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO job_roles (role_name, domain, description) VALUES
    ('Frontend Developer', 'Software Development', 'Build accessible, responsive user interfaces and web applications.'),
    ('Backend Developer', 'Software Development', 'Build secure APIs, services, and data-backed application systems.'),
    ('Full Stack Developer', 'Software Development', 'Develop complete web products across frontend, backend, and data layers.'),
    ('React Developer', 'Software Development', 'Create component-driven frontend applications using React and modern web tooling.'),
    ('Mobile App Developer', 'Software Development', 'Build and maintain mobile applications and their supporting services.'),
    ('AI Engineer', 'Artificial Intelligence', 'Productionize machine learning and generative AI capabilities in applications.'),
    ('Generative AI Engineer', 'Artificial Intelligence', 'Design reliable generative AI applications, evaluation, and integrations.'),
    ('AI Agent Developer', 'Artificial Intelligence', 'Build tool-using agent workflows with safe orchestration and evaluation.'),
    ('Machine Learning Engineer', 'Artificial Intelligence', 'Develop, deploy, and monitor machine learning systems.'),
    ('Deep Learning Engineer', 'Artificial Intelligence', 'Develop neural-network models and production deep learning pipelines.'),
    ('NLP Engineer', 'Artificial Intelligence', 'Build systems that process, understand, and generate natural language.'),
    ('Computer Vision Engineer', 'Artificial Intelligence', 'Develop image and video understanding systems.'),
    ('Data Analyst', 'Data', 'Turn structured data into reliable analysis, reports, and decisions.'),
    ('Data Scientist', 'Data', 'Use statistics and machine learning to answer complex business questions.'),
    ('Data Engineer', 'Data', 'Build dependable data pipelines, storage, and transformation systems.'),
    ('Business Intelligence Developer', 'Data', 'Create governed analytics models, dashboards, and reporting products.'),
    ('Cybersecurity Analyst', 'Cybersecurity', 'Monitor, investigate, and help protect systems from security threats.'),
    ('Security Engineer', 'Cybersecurity', 'Design and implement secure infrastructure, applications, and controls.'),
    ('Penetration Tester', 'Cybersecurity', 'Assess systems by safely identifying and documenting exploitable weaknesses.'),
    ('SOC Analyst', 'Cybersecurity', 'Detect, triage, and respond to security events in a security operations centre.'),
    ('Cloud Engineer', 'Cloud and DevOps', 'Design and operate secure, scalable cloud infrastructure.'),
    ('DevOps Engineer', 'Cloud and DevOps', 'Automate delivery, infrastructure, and operational feedback loops.'),
    ('Site Reliability Engineer', 'Cloud and DevOps', 'Improve service reliability, observability, and operational resilience.'),
    ('Platform Engineer', 'Cloud and DevOps', 'Build internal platforms that make software delivery safer and faster.'),
    ('UI Designer', 'UI/UX and Design', 'Design clear, consistent, and accessible digital interfaces.'),
    ('UX Designer', 'UI/UX and Design', 'Research user needs and design effective end-to-end experiences.'),
    ('Product Designer', 'UI/UX and Design', 'Connect user research, interaction design, and product outcomes.')
ON DUPLICATE KEY UPDATE id = id;

-- Enrich the existing three catalogue roles without replacing their records.
UPDATE job_roles SET domain = 'Software Development'
WHERE role_name IN ('Python Developer', 'Java Developer', 'JavaScript Developer')
  AND (domain IS NULL OR domain = '');

-- role_skills is the source of truth for requirements. Existing mappings are
-- preserved; INSERT IGNORE only adds missing catalogue relationships.
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('html', 'css', 'javascript', 'react')
WHERE jr.role_name = 'Frontend Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'rest api', 'sql', 'git', 'docker')
WHERE jr.role_name = 'Python Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('java', 'spring boot', 'rest api', 'sql', 'git')
WHERE jr.role_name = 'Java Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('javascript', 'html', 'css', 'react', 'git')
WHERE jr.role_name = 'JavaScript Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'rest api', 'sql', 'docker')
WHERE jr.role_name = 'Backend Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('html', 'css', 'javascript', 'react', 'python', 'rest api', 'sql', 'git')
WHERE jr.role_name = 'Full Stack Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('javascript', 'react', 'typescript', 'html', 'css')
WHERE jr.role_name = 'React Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'machine learning', 'sql', 'generative ai', 'ai agents', 'docker')
WHERE jr.role_name = 'AI Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 5 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'generative ai', 'ai agents', 'langchain', 'sql')
WHERE jr.role_name = 'Generative AI Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 5 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'ai agents', 'generative ai', 'langchain', 'rest api')
WHERE jr.role_name = 'AI Agent Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 5 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'machine learning', 'sql', 'statistics', 'docker')
WHERE jr.role_name = 'Machine Learning Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Advanced', 5 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'deep learning', 'machine learning', 'docker')
WHERE jr.role_name = 'Deep Learning Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'machine learning', 'nlp', 'deep learning')
WHERE jr.role_name = 'NLP Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'machine learning', 'computer vision', 'deep learning')
WHERE jr.role_name = 'Computer Vision Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('sql', 'data analysis', 'statistics', 'power bi')
WHERE jr.role_name = 'Data Analyst'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'sql', 'machine learning', 'statistics', 'data analysis')
WHERE jr.role_name = 'Data Scientist'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('python', 'sql', 'docker', 'cloud computing', 'git')
WHERE jr.role_name = 'Data Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('sql', 'data analysis', 'power bi', 'statistics')
WHERE jr.role_name = 'Business Intelligence Developer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('networking', 'linux', 'cybersecurity', 'python')
WHERE jr.role_name = 'Cybersecurity Analyst'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Advanced', 5 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('cybersecurity', 'linux', 'networking', 'python', 'docker')
WHERE jr.role_name = 'Security Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Advanced', 5 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('cybersecurity', 'ethical hacking', 'networking', 'linux')
WHERE jr.role_name = 'Penetration Tester'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('cybersecurity', 'networking', 'linux', 'python')
WHERE jr.role_name = 'SOC Analyst'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('cloud computing', 'aws', 'linux', 'docker', 'networking')
WHERE jr.role_name = 'Cloud Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('linux', 'docker', 'ci/cd', 'git', 'cloud computing')
WHERE jr.role_name = 'DevOps Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Advanced', 5 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('linux', 'cloud computing', 'docker', 'kubernetes', 'ci/cd')
WHERE jr.role_name = 'Site Reliability Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('cloud computing', 'docker', 'kubernetes', 'ci/cd', 'linux')
WHERE jr.role_name = 'Platform Engineer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('figma', 'ui design', 'html', 'css')
WHERE jr.role_name = 'UI Designer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('figma', 'ux research', 'ui design', 'communication')
WHERE jr.role_name = 'UX Designer'
ON DUPLICATE KEY UPDATE id = id;
INSERT INTO role_skills (role_id, skill_id, required_proficiency, importance)
SELECT jr.id, s.id, 'Intermediate', 4 FROM job_roles jr JOIN skills s
  ON LOWER(s.skill_name) IN ('figma', 'ux research', 'ui design', 'communication', 'leadership')
WHERE jr.role_name = 'Product Designer'
ON DUPLICATE KEY UPDATE id = id;

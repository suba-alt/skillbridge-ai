-- Dynamic skills integrity guards. This migration only adds constraints;
-- existing rows and relationships are not deleted or rewritten.

SET @skills_unique_exists = (
    SELECT COUNT(*) FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'skills'
      AND INDEX_NAME = 'uq_skills_skill_name'
);
SET @skills_unique_sql = IF(
    @skills_unique_exists = 0,
    'ALTER TABLE skills ADD UNIQUE KEY uq_skills_skill_name (skill_name)',
    'SELECT 1'
);
PREPARE skills_unique_stmt FROM @skills_unique_sql;
EXECUTE skills_unique_stmt;
DEALLOCATE PREPARE skills_unique_stmt;

SET @student_skills_unique_exists = (
    SELECT COUNT(*) FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'student_skills'
      AND INDEX_NAME = 'uq_student_skills_user_skill'
);
SET @student_skills_unique_sql = IF(
    @student_skills_unique_exists = 0,
    'ALTER TABLE student_skills ADD UNIQUE KEY uq_student_skills_user_skill (user_id, skill_id)',
    'SELECT 1'
);
PREPARE student_skills_unique_stmt FROM @student_skills_unique_sql;
EXECUTE student_skills_unique_stmt;
DEALLOCATE PREPARE student_skills_unique_stmt;

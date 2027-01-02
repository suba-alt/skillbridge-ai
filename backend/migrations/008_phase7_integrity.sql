SET @learning_activity_goal_id_exists = (
    SELECT COUNT(*)
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'learning_activity'
      AND COLUMN_NAME = 'goal_id'
);

SET @learning_activity_goal_id_sql = IF(
    @learning_activity_goal_id_exists = 0,
    'ALTER TABLE learning_activity ADD COLUMN goal_id BIGINT NULL AFTER skill_id',
    'SELECT 1'
);

PREPARE learning_activity_goal_id_stmt FROM @learning_activity_goal_id_sql;
EXECUTE learning_activity_goal_id_stmt;
DEALLOCATE PREPARE learning_activity_goal_id_stmt;

SET @learning_activity_goal_index_exists = (
    SELECT COUNT(*)
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'learning_activity'
      AND INDEX_NAME = 'idx_learning_activity_goal'
);

SET @learning_activity_goal_index_sql = IF(
    @learning_activity_goal_index_exists = 0,
    'ALTER TABLE learning_activity ADD INDEX idx_learning_activity_goal (goal_id)',
    'SELECT 1'
);

PREPARE learning_activity_goal_index_stmt FROM @learning_activity_goal_index_sql;
EXECUTE learning_activity_goal_index_stmt;
DEALLOCATE PREPARE learning_activity_goal_index_stmt;

SET @interview_answers_unique_exists = (
    SELECT COUNT(*)
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'interview_answers'
      AND INDEX_NAME = 'uq_interview_answers_session_question_user'
);

SET @interview_answers_unique_sql = IF(
    @interview_answers_unique_exists = 0,
    'ALTER TABLE interview_answers ADD UNIQUE KEY uq_interview_answers_session_question_user (session_id, question_id, user_id)',
    'SELECT 1'
);

PREPARE interview_answers_unique_stmt FROM @interview_answers_unique_sql;
EXECUTE interview_answers_unique_stmt;
DEALLOCATE PREPARE interview_answers_unique_stmt;

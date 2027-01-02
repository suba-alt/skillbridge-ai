ALTER TABLE learning_activity
    ADD COLUMN goal_id BIGINT NULL AFTER skill_id;

ALTER TABLE learning_activity
    ADD INDEX idx_learning_activity_goal (goal_id);

ALTER TABLE interview_answers
    ADD UNIQUE KEY uq_interview_answers_session_question_user
        (session_id, question_id, user_id);

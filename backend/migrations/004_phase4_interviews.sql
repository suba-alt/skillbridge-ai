CREATE TABLE IF NOT EXISTS interview_sessions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    role_id BIGINT NOT NULL,
    role_name VARCHAR(100) NOT NULL,
    difficulty VARCHAR(20) NOT NULL,
    category VARCHAR(30) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'In Progress',
    question_count INT NOT NULL DEFAULT 0,
    average_score DECIMAL(5,2) NULL,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP NULL,
    INDEX idx_interview_sessions_user_started (user_id, started_at)
);

CREATE TABLE IF NOT EXISTS interview_questions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    session_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    question_number INT NOT NULL,
    question_text TEXT NOT NULL,
    category VARCHAR(30) NOT NULL,
    difficulty VARCHAR(20) NOT NULL,
    model_answer TEXT NULL,
    INDEX idx_interview_questions_session_user (session_id, user_id)
);

CREATE TABLE IF NOT EXISTS interview_answers (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    session_id BIGINT NOT NULL,
    question_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    answer_text TEXT NOT NULL,
    evaluation_json JSON NULL,
    score DECIMAL(5,2) NULL,
    strengths_json JSON NULL,
    weaknesses_json JSON NULL,
    missing_concepts_json JSON NULL,
    submitted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_interview_answers_session_user (session_id, user_id),
    INDEX idx_interview_answers_question (question_id)
);

CREATE TABLE IF NOT EXISTS ai_roadmaps (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    role_id BIGINT NOT NULL,
    role_name VARCHAR(100) NOT NULL,
    duration_days INT NOT NULL,
    plan_json JSON NOT NULL,
    provider VARCHAR(40) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_ai_roadmaps_user_created (user_id, created_at)
);

CREATE TABLE IF NOT EXISTS ai_roadmap_milestones (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    roadmap_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    week_number INT NOT NULL,
    title VARCHAR(180) NOT NULL,
    objective TEXT NOT NULL,
    skills_json JSON NOT NULL,
    exercises_json JSON NOT NULL,
    project TEXT,
    milestone TEXT,
    estimated_hours INT NOT NULL,
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at TIMESTAMP NULL,
    INDEX idx_ai_milestones_roadmap_user (roadmap_id, user_id)
);

CREATE TABLE IF NOT EXISTS ai_chat_messages (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    provider VARCHAR(40) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_ai_chat_user_created (user_id, created_at)
);

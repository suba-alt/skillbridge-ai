CREATE TABLE IF NOT EXISTS user_profiles (
    user_id BIGINT PRIMARY KEY,
    career_interests VARCHAR(500) NULL,
    target_role_id BIGINT NULL,
    learning_preferences VARCHAR(500) NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS achievements (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    code VARCHAR(80) NOT NULL,
    name VARCHAR(120) NOT NULL,
    category VARCHAR(30) NOT NULL,
    description VARCHAR(500) NOT NULL,
    unlock_condition VARCHAR(500) NOT NULL,
    UNIQUE KEY uq_achievements_code (code)
);

CREATE TABLE IF NOT EXISTS user_achievements (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    achievement_id BIGINT NOT NULL,
    earned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_achievement (user_id, achievement_id),
    INDEX idx_user_achievements_user_earned (user_id, earned_at)
);

CREATE TABLE IF NOT EXISTS weekly_goals (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    week_start DATE NOT NULL,
    target_hours DECIMAL(5,2) NOT NULL,
    completed_hours DECIMAL(5,2) NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_weekly_goals_user_week (user_id, week_start),
    INDEX idx_weekly_goals_user_updated (user_id, updated_at)
);

CREATE TABLE IF NOT EXISTS weekly_goal_skills (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    goal_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    skill_id BIGINT NOT NULL,
    UNIQUE KEY uq_weekly_goal_skill (goal_id, skill_id),
    INDEX idx_weekly_goal_skills_user (user_id)
);

CREATE TABLE IF NOT EXISTS learning_activity (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    skill_id BIGINT NULL,
    activity_type VARCHAR(40) NOT NULL,
    activity_date DATE NOT NULL,
    duration_hours DECIMAL(5,2) NOT NULL DEFAULT 0,
    source_type VARCHAR(40) NOT NULL,
    source_id BIGINT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_learning_activity_event (user_id, activity_type, activity_date, source_type, source_id),
    INDEX idx_learning_activity_user_date (user_id, activity_date)
);

CREATE TABLE IF NOT EXISTS learning_streak_summary (
    user_id BIGINT PRIMARY KEY,
    current_streak INT NOT NULL DEFAULT 0,
    longest_streak INT NOT NULL DEFAULT 0,
    last_activity_date DATE NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

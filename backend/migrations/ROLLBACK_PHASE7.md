# Phase 7 migration rollback notes

Run rollback statements only after confirming the referenced columns and indexes exist.
No production data should be deleted.

```sql
ALTER TABLE interview_answers
    DROP INDEX uq_interview_answers_session_question_user;

ALTER TABLE learning_activity
    DROP INDEX idx_learning_activity_goal,
    DROP COLUMN goal_id;

ALTER TABLE role_skills
    DROP INDEX uq_role_skills_role_skill;

ALTER TABLE users
    DROP COLUMN is_admin;
```

The role and role-skill seed rows may be retained because they are additive
catalog data. Delete them only through an explicit reviewed production change.

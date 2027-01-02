from datetime import date, datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
import mysql.connector

from database import get_connection


product_bp = Blueprint("product", __name__)

ACHIEVEMENTS = [
    ("first_skill", "First Skill Added", "Skill", "Added your first skill.", "Add at least one skill."),
    ("five_skills", "Five Skills Added", "Skill", "Built a five-skill profile.", "Add at least five skills."),
    ("first_analysis", "First Career Analysis", "Career", "Completed your first career analysis.", "Complete one career analysis."),
    ("first_goal", "First Learning Goal", "Learning", "Completed your first learning goal.", "Complete one learning goal."),
    ("roadmap_complete", "Learning Roadmap Completed", "Learning", "Completed every milestone in a roadmap.", "Complete all milestones in a roadmap."),
    ("first_interview", "First Interview Completed", "Interview", "Finished your first interview practice.", "Finish one interview session."),
    ("interview_champion", "Interview Practice Champion", "Interview", "Completed five interview sessions.", "Finish five interview sessions."),
    ("seven_day_streak", "Seven-Day Learning Streak", "Consistency", "Maintained seven consecutive active learning days.", "Record activity on seven consecutive days."),
    ("career_explorer", "Career Explorer", "Career", "Compared at least two career paths.", "Complete a career comparison.")
]


def ensure_achievements(cursor):
    cursor.executemany(
        """
        INSERT IGNORE INTO achievements
            (code, name, category, description, unlock_condition)
        VALUES (%s, %s, %s, %s, %s)
        """,
        ACHIEVEMENTS
    )


def notify(cursor, user_id, notification_type, title, message, source_type, source_id, link=None):
    cursor.execute(
        """
        INSERT IGNORE INTO notifications
            (user_id, type, title, message, source_type, source_id, link)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (user_id, notification_type, title, message, source_type, source_id, link)
    )


def notification_exists(cursor, user_id, notification_type, source_type, source_id):
    cursor.execute(
        """
        SELECT id
        FROM notifications
        WHERE user_id = %s
          AND type = %s
          AND source_type = %s
          AND source_id = %s
        LIMIT 1
        """,
        (user_id, notification_type, source_type, source_id)
    )
    return cursor.fetchone() is not None


def award(cursor, user_id, code):
    cursor.execute(
        """
        INSERT IGNORE INTO user_achievements (user_id, achievement_id)
        SELECT %s, id FROM achievements WHERE code = %s
        """,
        (user_id, code)
    )


def award_roadmap_complete(cursor, user_id):
    cursor.execute(
        """
        SELECT ar.id
        FROM ai_roadmaps ar
        WHERE ar.user_id = %s
          AND NOT EXISTS (
              SELECT 1
              FROM ai_roadmap_milestones arm
              WHERE arm.roadmap_id = ar.id
                AND arm.user_id = %s
                AND arm.completed = FALSE
          )
          AND EXISTS (
              SELECT 1
              FROM ai_roadmap_milestones arm
              WHERE arm.roadmap_id = ar.id
                AND arm.user_id = %s
          )
        LIMIT 1
        """,
        (user_id, user_id, user_id)
    )
    if cursor.fetchone():
        award(cursor, user_id, "roadmap_complete")


def calculate_streak(activity_dates, today=None):
    dates = sorted(set(activity_dates))
    if not dates:
        return {
            "current_streak": 0,
            "longest_streak": 0,
            "active_days": [],
            "last_activity_date": None
        }

    longest = current = 1
    previous = dates[0]
    for activity_date in dates[1:]:
        if (activity_date - previous).days == 1:
            current += 1
        else:
            longest = max(longest, current)
            current = 1
        previous = activity_date
    longest = max(longest, current)

    today = today or datetime.now(timezone.utc).date()
    date_set = set(dates)
    current_streak = 0
    cursor_date = today if today in date_set else today - timedelta(days=1)
    if dates[-1] == today or dates[-1] == today - timedelta(days=1):
        while cursor_date in date_set:
            current_streak += 1
            cursor_date -= timedelta(days=1)

    return {
        "current_streak": current_streak,
        "longest_streak": longest,
        "active_days": [item.isoformat() for item in dates],
        "last_activity_date": dates[-1].isoformat()
    }


@product_bp.route("/product/profile", methods=["GET", "PUT"])
@jwt_required()
def profile():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        if request.method == "PUT":
            data = request.get_json(silent=True) or {}
            career_interests = data.get("career_interests")
            target_role_id = data.get("target_role_id")
            learning_preferences = data.get("learning_preferences")
            if career_interests is not None and (not isinstance(career_interests, str) or len(career_interests) > 500):
                return jsonify({"message": "career_interests must be 500 characters or fewer"}), 400
            if learning_preferences is not None and (not isinstance(learning_preferences, str) or len(learning_preferences) > 500):
                return jsonify({"message": "learning_preferences must be 500 characters or fewer"}), 400
            if target_role_id is not None:
                if isinstance(target_role_id, bool) or not isinstance(target_role_id, int) or target_role_id <= 0:
                    return jsonify({"message": "Valid target_role_id is required"}), 400
                cursor.execute("SELECT id FROM job_roles WHERE id = %s", (target_role_id,))
                if cursor.fetchone() is None:
                    return jsonify({"message": "Target career role not found"}), 404
            cursor.execute(
                """
                INSERT INTO user_profiles
                    (user_id, career_interests, target_role_id, learning_preferences)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    career_interests = COALESCE(VALUES(career_interests), career_interests),
                    target_role_id = COALESCE(VALUES(target_role_id), target_role_id),
                    learning_preferences = COALESCE(VALUES(learning_preferences), learning_preferences)
                """,
                (user_id, career_interests, target_role_id, learning_preferences)
            )
            conn.commit()

        cursor.execute(
            """
            SELECT u.id, u.name, u.email, u.created_at,
                   up.career_interests, up.target_role_id, up.learning_preferences
            FROM users u
            LEFT JOIN user_profiles up ON up.user_id = u.id
            WHERE u.id = %s
            """,
            (user_id,)
        )
        profile_data = cursor.fetchone()
        return jsonify(profile_data), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to load or update profile"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@product_bp.route("/product/achievements", methods=["GET"])
@jwt_required()
def achievements():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        ensure_achievements(cursor)
        conn.commit()

        cursor.execute("SELECT COUNT(*) AS count FROM student_skills WHERE user_id = %s", (user_id,))
        skill_count = cursor.fetchone()["count"]
        cursor.execute("SELECT COUNT(*) AS count FROM analysis_results WHERE user_id = %s", (user_id,))
        analysis_count = cursor.fetchone()["count"]
        cursor.execute("SELECT COUNT(*) AS count FROM learning_progress WHERE user_id = %s AND status = 'Completed'", (user_id,))
        completed_goals = cursor.fetchone()["count"]
        cursor.execute("SELECT COUNT(*) AS count FROM interview_sessions WHERE user_id = %s AND status = 'Completed'", (user_id,))
        interview_count = cursor.fetchone()["count"]
        cursor.execute("SELECT COUNT(*) AS count FROM ai_roadmap_milestones WHERE user_id = %s AND completed = TRUE", (user_id,))
        completed_milestones = cursor.fetchone()["count"]
        cursor.execute("SELECT COUNT(*) AS count FROM ai_roadmaps WHERE user_id = %s", (user_id,))
        roadmap_count = cursor.fetchone()["count"]
        cursor.execute("SELECT COUNT(*) AS count FROM learning_activity WHERE user_id = %s AND activity_type = 'CareerComparison'", (user_id,))
        comparison_count = cursor.fetchone()["count"]

        if skill_count >= 1:
            award(cursor, user_id, "first_skill")
        if skill_count >= 5:
            award(cursor, user_id, "five_skills")
        if analysis_count >= 1:
            award(cursor, user_id, "first_analysis")
        if completed_goals >= 1:
            award(cursor, user_id, "first_goal")
        if roadmap_count and completed_milestones:
            award_roadmap_complete(cursor, user_id)
        if interview_count >= 1:
            award(cursor, user_id, "first_interview")
        if interview_count >= 5:
            award(cursor, user_id, "interview_champion")
        cursor.execute("SELECT current_streak FROM learning_streak_summary WHERE user_id = %s", (user_id,))
        streak = cursor.fetchone()
        if streak and streak["current_streak"] >= 7:
            award(cursor, user_id, "seven_day_streak")
        if comparison_count >= 1:
            award(cursor, user_id, "career_explorer")

        cursor.execute(
            """
            SELECT ua.achievement_id, a.code, a.name
            FROM user_achievements ua
            JOIN achievements a ON a.id = ua.achievement_id
            WHERE ua.user_id = %s
            """,
            (user_id,)
        )
        for item in cursor.fetchall():
            if notification_exists(
                cursor,
                user_id,
                "achievement",
                "achievement",
                item["achievement_id"]
            ):
                continue
            notify(
                cursor,
                user_id,
                "achievement",
                "Achievement unlocked",
                f"You earned the {item['name']} badge.",
                "achievement",
                item["achievement_id"],
                "/achievements"
            )
        conn.commit()

        cursor.execute(
            """
            SELECT a.id, a.code, a.name, a.category, a.description,
                   a.unlock_condition, ua.earned_at
            FROM achievements a
            LEFT JOIN user_achievements ua
              ON ua.achievement_id = a.id AND ua.user_id = %s
            ORDER BY a.category, a.name
            """,
            (user_id,)
        )
        return jsonify({"achievements": cursor.fetchall()}), 200
    except mysql.connector.Error:
        return jsonify({"message": "Unable to load achievements"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@product_bp.route("/product/weekly-goals", methods=["GET", "POST"])
@jwt_required()
def weekly_goals():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            target_hours = data.get("target_hours")
            skill_ids = data.get("skill_ids", [])
            if (
                isinstance(target_hours, bool)
                or not isinstance(target_hours, (int, float))
                or target_hours <= 0
                or target_hours > 168
            ):
                return jsonify({"message": "target_hours must be between 0 and 168"}), 400
            if not isinstance(skill_ids, list) or any(
                isinstance(skill_id, bool) or not isinstance(skill_id, int) or skill_id <= 0
                for skill_id in skill_ids
            ):
                return jsonify({"message": "skill_ids must contain valid skill IDs"}), 400
            unique_skill_ids = set(skill_ids)
            if unique_skill_ids:
                placeholders = ",".join(["%s"] * len(unique_skill_ids))
                cursor.execute(
                    f"SELECT skill_id FROM student_skills WHERE user_id = %s AND skill_id IN ({placeholders})",
                    (user_id, *unique_skill_ids)
                )
                owned_skill_ids = {row["skill_id"] for row in cursor.fetchall()}
                if owned_skill_ids != unique_skill_ids:
                    return jsonify({
                        "message": "Weekly goals may only include skills saved to your profile"
                    }), 403
            today = datetime.now(timezone.utc).date()
            week_start = today - timedelta(days=today.weekday())
            cursor.execute(
                """
                INSERT INTO weekly_goals (user_id, week_start, target_hours)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE target_hours = VALUES(target_hours),
                                        updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, week_start, target_hours)
            )
            cursor.execute(
                "SELECT id FROM weekly_goals WHERE user_id = %s AND week_start = %s",
                (user_id, week_start)
            )
            goal_id = cursor.fetchone()["id"]
            cursor.execute("DELETE FROM weekly_goal_skills WHERE goal_id = %s AND user_id = %s", (goal_id, user_id))
            cursor.executemany(
                "INSERT INTO weekly_goal_skills (goal_id, user_id, skill_id) VALUES (%s, %s, %s)",
                [(goal_id, user_id, skill_id) for skill_id in set(skill_ids)]
            )
            conn.commit()

        cursor.execute(
            """
            SELECT id, week_start, target_hours, completed_hours, status
            FROM weekly_goals
            WHERE user_id = %s
            ORDER BY week_start DESC
            LIMIT 12
            """,
            (user_id,)
        )
        goals = cursor.fetchall()
        for goal in goals:
            cursor.execute(
                """
                SELECT s.id AS skill_id, s.skill_name
                FROM weekly_goal_skills wgs
                JOIN skills s ON s.id = wgs.skill_id
                WHERE wgs.goal_id = %s AND wgs.user_id = %s
                """,
                (goal["id"], user_id)
            )
            goal["skills"] = cursor.fetchall()
            cursor.execute(
                """
                SELECT COALESCE(SUM(duration_hours), 0) AS completed_hours
                FROM learning_activity
                WHERE user_id = %s
                  AND goal_id = %s
                  AND activity_date >= %s
                  AND activity_date < DATE_ADD(%s, INTERVAL 7 DAY)
                """,
                (user_id, goal["id"], goal["week_start"], goal["week_start"])
            )
            goal["completed_hours"] = cursor.fetchone()["completed_hours"]
            goal["completion_percentage"] = (
                round((float(goal["completed_hours"]) / float(goal["target_hours"])) * 100, 2)
                if goal["target_hours"] else 0
            )
        return jsonify({"goals": goals}), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to manage weekly goals"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@product_bp.route("/product/activity", methods=["POST"])
@jwt_required()
def record_activity():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    activity_type = data.get("activity_type")
    skill_id = data.get("skill_id")
    duration_hours = data.get("duration_hours")
    source_type = data.get("source_type")
    source_id = data.get("source_id")
    goal_id = data.get("goal_id")
    if activity_type not in {"Learning", "Practice", "Review"}:
        return jsonify({"message": "Invalid learning activity type"}), 400
    if skill_id is not None and (isinstance(skill_id, bool) or not isinstance(skill_id, int) or skill_id <= 0):
        return jsonify({"message": "Valid skill_id is required"}), 400
    if (
        isinstance(duration_hours, bool)
        or not isinstance(duration_hours, (int, float))
        or duration_hours <= 0
        or duration_hours > 24
    ):
        return jsonify({"message": "duration_hours must be between 0 and 24"}), 400
    if not isinstance(source_type, str) or len(source_type) > 40:
        return jsonify({"message": "Valid source_type is required"}), 400
    if goal_id is not None:
        if isinstance(goal_id, bool) or not isinstance(goal_id, int) or goal_id <= 0:
            return jsonify({"message": "Valid goal_id is required"}), 400

    if source_id is not None and (
        isinstance(source_id, bool)
        or not isinstance(source_id, int)
        or source_id <= 0
    ):
        return jsonify({"message": "Valid source_id is required"}), 400

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        if goal_id is not None:
            cursor.execute(
                """
                SELECT id FROM weekly_goals
                WHERE id = %s AND user_id = %s
                """,
                (goal_id, user_id)
            )
            if cursor.fetchone() is None:
                return jsonify({"message": "Weekly goal not found"}), 404
            if skill_id is not None:
                cursor.execute(
                    """
                    SELECT id FROM weekly_goal_skills
                    WHERE goal_id = %s AND user_id = %s AND skill_id = %s
                    """,
                    (goal_id, user_id, skill_id)
                )
                if cursor.fetchone() is None:
                    return jsonify({
                        "message": "Skill is not part of the selected weekly goal"
                    }), 400
        if skill_id is not None:
            cursor.execute(
                "SELECT id FROM student_skills WHERE user_id = %s AND skill_id = %s",
                (user_id, skill_id)
            )
            if cursor.fetchone() is None:
                return jsonify({
                    "message": "Learning activity may only reference skills saved to your profile"
                }), 403
        cursor.execute(
            """
            INSERT IGNORE INTO learning_activity
                (user_id, skill_id, goal_id, activity_type, activity_date,
                 duration_hours, source_type, source_id)
            VALUES (%s, %s, %s, %s, CURRENT_DATE, %s, %s, %s)
            """,
            (
                user_id,
                skill_id,
                goal_id,
                activity_type,
                duration_hours,
                source_type,
                source_id if source_id is not None else 0
            )
        )
        conn.commit()
        return jsonify({
            "message": "Learning activity recorded",
            "duplicate": cursor.rowcount == 0
        }), 201
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to record learning activity"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@product_bp.route("/product/weekly-goals/<int:goal_id>", methods=["DELETE"])
@jwt_required()
def delete_weekly_goal(goal_id):
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM weekly_goal_skills WHERE goal_id = %s AND user_id = %s", (goal_id, user_id))
        cursor.execute("DELETE FROM weekly_goals WHERE id = %s AND user_id = %s", (goal_id, user_id))
        if cursor.rowcount == 0:
            return jsonify({"message": "Weekly goal not found"}), 404
        conn.commit()
        return jsonify({"message": "Weekly goal deleted"}), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to delete weekly goal"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@product_bp.route("/product/streak", methods=["GET"])
@jwt_required()
def streak():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT activity_date
            FROM learning_activity
            WHERE user_id = %s
            ORDER BY activity_date DESC
            """,
            (user_id,)
        )
        dates = sorted({
            item["activity_date"] for item in cursor.fetchall()
        })
        if not dates:
            return jsonify({
                "current_streak": 0,
                "longest_streak": 0,
                "active_days": [],
                "last_activity_date": None
            }), 200

        streak_result = calculate_streak(dates)
        longest = streak_result["longest_streak"]
        current_streak = streak_result["current_streak"]

        cursor.execute(
            """
            INSERT INTO learning_streak_summary
                (user_id, current_streak, longest_streak, last_activity_date)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                current_streak = VALUES(current_streak),
                longest_streak = VALUES(longest_streak),
                last_activity_date = VALUES(last_activity_date)
            """,
            (user_id, current_streak, longest, dates[-1])
        )
        conn.commit()
        return jsonify({
            "current_streak": current_streak,
            "longest_streak": longest,
            "active_days": streak_result["active_days"],
            "last_activity_date": streak_result["last_activity_date"]
        }), 200
    except mysql.connector.Error:
        return jsonify({"message": "Unable to calculate learning streak"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@product_bp.route("/product/notifications", methods=["GET"])
@jwt_required()
def notifications():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, type, title, message, link, is_read, created_at
            FROM notifications
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 50
            """,
            (user_id,)
        )
        items = cursor.fetchall()
        return jsonify({"notifications": items}), 200
    except mysql.connector.Error:
        return jsonify({"message": "Unable to load notifications"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@product_bp.route("/product/notifications/<int:notification_id>/read", methods=["PUT"])
@jwt_required()
def mark_notification_read(notification_id):
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE notifications
            SET is_read = TRUE
            WHERE id = %s AND user_id = %s
            """,
            (notification_id, user_id)
        )
        if cursor.rowcount == 0:
            return jsonify({"message": "Notification not found"}), 404
        conn.commit()
        return jsonify({"message": "Notification marked as read"}), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to update notification"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

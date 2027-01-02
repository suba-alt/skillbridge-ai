from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
import mysql.connector

from database import get_connection
from services.readiness import calculate_readiness


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT s.id AS skill_id,
                   s.skill_name,
                   s.category,
                   ss.proficiency_level,
                   ss.added_at
            FROM student_skills ss
            JOIN skills s ON s.id = ss.skill_id
            WHERE ss.user_id = %s
            ORDER BY ss.added_at DESC
            """,
            (user_id,)
        )
        student_skills = cursor.fetchall()

        cursor.execute(
            """
            SELECT lp.skill_id,
                   s.skill_name,
                   lp.status,
                   lp.resource_url,
                   lp.target_date,
                   lp.completed_at,
                   lp.updated_at
            FROM learning_progress lp
            JOIN skills s ON s.id = lp.skill_id
            WHERE lp.user_id = %s
            ORDER BY lp.updated_at DESC
            """,
            (user_id,)
        )
        progress = cursor.fetchall()

        cursor.execute(
            """
            SELECT ar.id AS analysis_id,
                   ar.role_id,
                   ar.total_required,
                   ar.matched_skills,
                   ar.match_percentage,
                   ar.created_at,
                   jr.role_name
            FROM analysis_results ar
            JOIN job_roles jr ON jr.id = ar.role_id
            WHERE ar.user_id = %s
            ORDER BY ar.created_at DESC, ar.id DESC
            LIMIT 1
            """,
            (user_id,)
        )
        latest_analysis = cursor.fetchone()

        cursor.execute(
            """
            SELECT up.target_role_id, jr.role_name
            FROM user_profiles up
            LEFT JOIN job_roles jr ON jr.id = up.target_role_id
            WHERE up.user_id = %s
            """,
            (user_id,)
        )
        profile = cursor.fetchone()

        required_skills = []
        matched_skills = []
        missing_skills = []
        additional_skills = []
        selected_role = None

        selected_role_id = (
            latest_analysis["role_id"] if latest_analysis
            else profile["target_role_id"] if profile else None
        )
        selected_role_name = (
            latest_analysis["role_name"] if latest_analysis
            else profile["role_name"] if profile else None
        )

        if selected_role_id:
            selected_role = {
                "role_id": selected_role_id,
                "role_name": selected_role_name,
                "analysis_id": latest_analysis["analysis_id"] if latest_analysis else None,
                "analyzed_at": latest_analysis["created_at"] if latest_analysis else None,
                "source": "analysis" if latest_analysis else "profile"
            }

            cursor.execute(
                """
                SELECT s.id AS skill_id,
                       s.skill_name,
                       s.category,
                       COALESCE(rs.required_proficiency, 'Beginner') AS required_proficiency,
                       COALESCE(rs.importance, 3) AS importance
                FROM role_skills rs
                JOIN skills s ON s.id = rs.skill_id
                WHERE rs.role_id = %s
                ORDER BY s.skill_name
                """,
                (selected_role_id,)
            )
            required_skills = cursor.fetchall()

            readiness_result = calculate_readiness(required_skills, student_skills)
            matched_skills = readiness_result["matched_skills"]
            missing_skills = readiness_result["missing_skills"]
            required_ids = {int(skill["skill_id"]) for skill in required_skills}
            additional_skills = [
                skill for skill in student_skills
                if int(skill["skill_id"]) not in required_ids
            ]

        total_required = len(required_skills)
        readiness_percentage = calculate_readiness(
            required_skills, student_skills
        )["match_percentage"]

        if not selected_role:
            readiness_status = "No role selected"
        elif not total_required:
            readiness_status = "No required skills"
        elif readiness_percentage >= 80:
            readiness_status = "Role ready"
        elif readiness_percentage >= 50:
            readiness_status = "Building momentum"
        else:
            readiness_status = "Foundation building"

        next_actions = []
        for skill in missing_skills:
            next_actions.append({
                "type": "Learn missing skill",
                "skill_id": skill["skill_id"],
                "title": f"Learn {skill['skill_name']}",
                "description": "Rule-based recommendation from the selected role's missing requirements.",
                "source": "rule-based"
            })

        pending_progress = [
            item for item in progress
            if item["status"] != "Completed"
        ]
        if pending_progress:
            item = pending_progress[0]
            next_actions.append({
                "type": "Complete learning goal",
                "skill_id": item["skill_id"],
                "title": f"Complete {item['skill_name']}",
                "description": "Continue the most recently updated pending learning goal.",
                "source": "rule-based"
            })

        activity = []
        for skill in student_skills:
            activity.append({
                "type": "skill_added",
                "title": f"Added {skill['skill_name']}",
                "timestamp": skill["added_at"]
            })

        for item in progress:
            if item["status"] == "Completed" and item["completed_at"]:
                activity.append({
                    "type": "learning_goal_completed",
                    "title": f"Completed {item['skill_name']}",
                    "timestamp": item["completed_at"]
                })
            elif item["updated_at"]:
                activity.append({
                    "type": "learning_progress_updated",
                    "title": f"Updated {item['skill_name']} progress",
                    "timestamp": item["updated_at"]
                })

        if latest_analysis:
            activity.append({
                "type": "career_analysis_performed",
                "title": f"Analyzed {latest_analysis['role_name']}",
                "timestamp": latest_analysis["created_at"]
            })

        activity = [
            item for item in activity
            if item["timestamp"] is not None
        ]
        activity.sort(key=lambda item: item["timestamp"], reverse=True)

        completed_goals = sum(
            item["status"] == "Completed" for item in progress
        )
        learning_progress = (
            round((completed_goals / len(progress)) * 100, 2)
            if progress else 0
        )

        return jsonify({
            "selected_role": selected_role,
            "readiness": {
                "percentage": readiness_percentage,
                "status": readiness_status,
                "total_required": total_required,
                "matched_count": len(matched_skills),
                "missing_count": len(missing_skills)
            },
            "metrics": {
                "total_skills": len(student_skills),
                "matched_skills": len(matched_skills),
                "missing_skills": len(missing_skills),
                "learning_progress": learning_progress,
                "completed_goals": completed_goals,
                "total_goals": len(progress)
            },
            "skill_gap": {
                "required": required_skills,
                "matched": matched_skills,
                "missing": missing_skills,
                "additional": additional_skills
            },
            "student_skills": student_skills,
            "progress": progress,
            "next_actions": next_actions,
            "activity": activity[:8]
        }), 200

    except mysql.connector.Error:
        return jsonify({
            "status": "error",
            "message": "Unable to load dashboard"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

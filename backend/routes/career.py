from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
import mysql.connector

from database import get_connection
from services.career_intelligence import build_role_recommendations
from services.readiness import calculate_readiness


career_bp = Blueprint("career", __name__)


@career_bp.route("/career/recommendations", methods=["GET"])
@jwt_required()
def career_recommendations():
    """Rank all catalogue roles against the authenticated user's skills."""
    user_id = int(get_jwt_identity())
    search = request.args.get("search", "")
    domain = request.args.get("domain", "")
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT s.id AS skill_id, s.skill_name, s.category,
                   ss.proficiency_level
            FROM student_skills ss
            JOIN skills s ON s.id = ss.skill_id
            WHERE ss.user_id = %s
            """,
            (user_id,)
        )
        student_skills = cursor.fetchall()
        recommendations = build_role_recommendations(
            cursor, student_skills, search=search, domain=domain
        )
        return jsonify({
            "source": "database-rule-based",
            "count": len(recommendations),
            "recommendations": recommendations
        }), 200
    except mysql.connector.Error:
        return jsonify({"message": "Unable to calculate career recommendations"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_comparison(user_id, role_ids):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        placeholders = ",".join(["%s"] * len(role_ids))
        cursor.execute(
            f"""
            SELECT s.id AS skill_id, s.skill_name, s.category,
                   COALESCE(rs.required_proficiency, 'Beginner') AS required_proficiency,
                   COALESCE(rs.importance, 3) AS importance
            FROM role_skills rs
            JOIN skills s ON s.id = rs.skill_id
            WHERE rs.role_id IN ({placeholders})
            ORDER BY s.skill_name
            """,
            tuple(role_ids)
        )
        role_requirements = cursor.fetchall()

        cursor.execute(
            """
            SELECT s.id AS skill_id, s.skill_name, s.category,
                   ss.proficiency_level
            FROM student_skills ss
            JOIN skills s ON s.id = ss.skill_id
            WHERE ss.user_id = %s
            """,
            (user_id,)
        )
        student_skills = cursor.fetchall()

        cursor.execute(
            f"""
            SELECT id, role_name, description
            FROM job_roles
            WHERE id IN ({placeholders})
            """,
            tuple(role_ids)
        )
        roles = cursor.fetchall()

        cursor.execute(
            f"""
            SELECT role_id, skill_id
            FROM role_skills
            WHERE role_id IN ({placeholders})
            """,
            tuple(role_ids)
        )
        role_skill_rows = cursor.fetchall()

        student_by_id = {
            int(item["skill_id"]): item for item in student_skills
        }
        requirements_by_role = {role_id: [] for role_id in role_ids}
        for row in role_skill_rows:
            requirements_by_role[int(row["role_id"])].append(int(row["skill_id"]))

        comparisons = []
        for role in roles:
            role_id = int(role["id"])
            required_ids = requirements_by_role[role_id]
            required = [
                item for item in role_requirements
                if int(item["skill_id"]) in required_ids
            ]
            matched = [
                {
                    **item,
                    "proficiency_level": student_by_id[int(item["skill_id"])]["proficiency_level"]
                }
                for item in required
                if int(item["skill_id"]) in student_by_id
            ]
            missing = [
                item for item in required
                if int(item["skill_id"]) not in student_by_id
            ]
            required_id_set = {int(item["skill_id"]) for item in required}
            additional = [
                item for item in student_skills
                if int(item["skill_id"]) not in required_id_set
            ]
            readiness_result = calculate_readiness(required, student_skills)
            total = readiness_result["total_required"]
            readiness = readiness_result["match_percentage"]
            comparisons.append({
                **role,
                "required_skills": required,
                "matched_skills": matched,
                "missing_skills": missing,
                "additional_skills": additional,
                "readiness_percentage": readiness,
                "required_count": total,
                "matched_count": len(matched),
                "missing_count": len(missing),
                "additional_count": len(additional),
                "recommended_priorities": [
                    item["skill_name"] for item in missing
                ]
            })
        comparisons.sort(key=lambda item: item["readiness_percentage"], reverse=True)
        return comparisons
    finally:
        cursor.close()
        conn.close()


@career_bp.route("/career/compare", methods=["POST"])
@jwt_required()
def compare_careers():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    role_ids = data.get("role_ids")
    if (
        not isinstance(role_ids, list)
        or not 2 <= len(role_ids) <= 3
        or any(isinstance(role_id, bool) or not isinstance(role_id, int) or role_id <= 0 for role_id in role_ids)
        or len(set(role_ids)) != len(role_ids)
    ):
        return jsonify({"message": "Select 2 to 3 unique valid role IDs"}), 400

    try:
        comparisons = get_comparison(user_id, role_ids)
        if len(comparisons) != len(set(role_ids)):
            return jsonify({"message": "One or more career roles were not found"}), 404
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT IGNORE INTO learning_activity
                    (user_id, activity_type, activity_date, duration_hours,
                     source_type, source_id)
                VALUES (%s, 'CareerComparison', CURRENT_DATE, 0,
                        'career_comparison', %s)
                """,
                (user_id, role_ids[0])
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()
        return jsonify({
            "calculation": "Matched required skills / total required skills × 100",
            "comparisons": comparisons,
            "recommended_role": comparisons[0] if comparisons else None
        }), 200
    except mysql.connector.Error:
        return jsonify({"message": "Unable to compare career paths"}), 500


from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import get_connection
from services.skill_matcher import calculate_skill_match
from services.recommendation import get_learning_recommendations

analysis_bp = Blueprint("analysis", __name__)


# ANALYZE SKILLS
@analysis_bp.route("", methods=["POST"])
@jwt_required()
def analyze_skills():
    """
    Analyze student's skills against a job role
    ---
    tags:
      - Skill Analysis
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - role_id
          properties:
            role_id:
              type: integer
              example: 1
    responses:
      200:
        description: Skill analysis completed successfully
      400:
        description: Invalid role ID
      401:
        description: Missing or invalid JWT token
      404:
        description: Job role not found
    """
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    try:
        role_id = int(data.get("role_id"))
    except (TypeError, ValueError):
        return jsonify({
            "message": "Valid role_id is required"
        }), 400

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, role_name
            FROM job_roles
            WHERE id = %s
            """,
            (role_id,)
        )

        role = cursor.fetchone()

        if not role:
            return jsonify({
                "message": "Job role not found"
            }), 404

        cursor.execute(
            """
            SELECT s.id AS skill_id, s.skill_name, s.category,
                   COALESCE(rs.required_proficiency, 'Beginner') AS required_proficiency,
                   COALESCE(rs.importance, 3) AS importance
            FROM role_skills rs
            JOIN skills s ON s.id = rs.skill_id
            WHERE rs.role_id = %s
            """,
            (role_id,)
        )

        required_skills = cursor.fetchall()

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

        result = calculate_skill_match(
            required_skills,
            student_skills
        )
        student_by_id = {
            int(item["skill_id"]): item for item in student_skills
        }
        result["matched_skills"] = [
            {
                **item,
                "proficiency_level": student_by_id[int(item["skill_id"])]
                .get("proficiency_level", "Beginner")
            }
            for item in result["matched_skills"]
        ]
        required_skill_ids = {int(item["skill_id"]) for item in required_skills}
        unmatched_skills = [
            item for item in student_skills
            if int(item["skill_id"]) not in required_skill_ids
        ]

        cursor.execute(
            """
            INSERT INTO analysis_results
            (
                user_id,
                role_id,
                total_required,
                matched_skills,
                match_percentage
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user_id,
                role_id,
                result["total_required"],
                len(result["matched_skills"]),
                result["match_percentage"]
            )
        )

        analysis_id = cursor.lastrowid

        for skill in required_skills:
            is_matched = any(
                item["skill_id"] == skill["skill_id"]
                for item in result["matched_skills"]
            )

            cursor.execute(
                """
                INSERT INTO analysis_details
                    (analysis_id, skill_id, is_matched)
                VALUES (%s, %s, %s)
                """,
                (
                    analysis_id,
                    skill["skill_id"],
                    is_matched
                )
            )

        conn.commit()

        recommendations = get_learning_recommendations(
            result["missing_skills"]
        )

        return jsonify({
            "message": "Skill analysis completed",
            "analysis_id": analysis_id,
            "job_role": role["role_name"],
            "match_percentage": result["match_percentage"],
            "total_required": result["total_required"],
            "matched_count": len(result["matched_skills"]),
            "missing_count": len(result["missing_skills"]),
            "matched_skills": result["matched_skills"],
            "missing_skills": result["missing_skills"],
            "unmatched_skills": unmatched_skills,
            "unmatched_skills_note": (
                "These saved skills are preserved in your profile but are not part "
                "of this role's configured requirements."
                if unmatched_skills else None
            ),
            "recommendations": recommendations
        }), 200

    except Exception:
        if conn:
            conn.rollback()
        raise

    finally:
        if conn:
            conn.close()


# GET ANALYSIS BY ID
@analysis_bp.route("/<int:analysis_id>", methods=["GET"])
@jwt_required()
def get_analysis(analysis_id):
    """
    Get a previous skill analysis
    ---
    tags:
      - Skill Analysis
    security:
      - Bearer: []
    parameters:
      - name: analysis_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Analysis details retrieved
      401:
        description: Missing or invalid JWT token
      404:
        description: Analysis not found
    """
    user_id = int(get_jwt_identity())
    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT ar.*, jr.role_name
            FROM analysis_results ar
            JOIN job_roles jr ON jr.id = ar.role_id
            WHERE ar.id = %s AND ar.user_id = %s
            """,
            (analysis_id, user_id)
        )

        result = cursor.fetchone()

        if not result:
            return jsonify({
                "message": "Analysis not found"
            }), 404

        cursor.execute(
            """
            SELECT s.id AS skill_id,
                   s.skill_name,
                   ad.is_matched
            FROM analysis_details ad
            JOIN skills s ON s.id = ad.skill_id
            WHERE ad.analysis_id = %s
            """,
            (analysis_id,)
        )

        result["details"] = cursor.fetchall()

        return jsonify(result), 200

    finally:
        if conn:
            conn.close()


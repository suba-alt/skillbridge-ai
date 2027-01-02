from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import get_connection
import mysql.connector


skills_bp = Blueprint("skills", __name__)

MAX_SKILL_NAME_LENGTH = 100


def normalize_skill_name(value):
    """Trim and collapse whitespace so equivalent names resolve identically."""
    if not isinstance(value, str):
        return None
    normalized = " ".join(value.split())
    return normalized or None


def require_admin(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT is_admin FROM users WHERE id = %s",
            (user_id,)
        )
        row = cursor.fetchone()
        return bool(row and row[0])
    finally:
        cursor.close()
        conn.close()


@skills_bp.route("/student/skills/<int:skill_id>", methods=["DELETE"])
@jwt_required()
def delete_student_skill(skill_id):
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM student_skills
            WHERE user_id = %s AND skill_id = %s
            """,
            (user_id, skill_id)
        )
        if cursor.rowcount == 0:
            return jsonify({
                "status": "error",
                "message": "Student skill not found"
            }), 404
        conn.commit()
        return jsonify({
            "status": "success",
            "message": "Student skill deleted"
        }), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to delete student skill"
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# HELPER: VALIDATE STUDENT SKILLS
# ==========================================

def validate_skills(data):
    if not isinstance(data, dict):
        return None, "Request body must be valid JSON"

    skills = data.get("skills")

    if not isinstance(skills, list) or not skills:
        return None, "Please provide at least one skill"

    allowed_levels = ["Beginner", "Intermediate", "Advanced"]
    validated = []
    seen = set()

    for item in skills:
        if not isinstance(item, dict):
            return None, "Each skill must be an object"

        skill_id = item.get("skill_id")
        level = item.get("proficiency_level", "Beginner")

        if (
            isinstance(skill_id, bool)
            or not isinstance(skill_id, int)
            or skill_id <= 0
        ):
            return None, "Valid positive skill_id is required"

        if skill_id in seen:
            return None, "Duplicate skill IDs are not allowed"

        if level not in allowed_levels:
            return None, "Invalid proficiency level"

        seen.add(skill_id)
        validated.append((skill_id, level))

    return validated, None


def validate_skill_name(value):
    skill_name = normalize_skill_name(value)
    if not skill_name:
        return None, "Skill name is required"
    if len(skill_name) > MAX_SKILL_NAME_LENGTH:
        return None, f"Skill name must be {MAX_SKILL_NAME_LENGTH} characters or fewer"
    return skill_name, None


def get_or_create_skill(cursor, skill_name):
    """Resolve a catalogue skill, creating it only when it does not exist.

    The unique key on skills.skill_name is the concurrency guard. If another
    request wins the insert race, the caller's transaction is rolled back and
    the existing row is selected by the route before retrying the association.
    """
    cursor.execute(
        "SELECT id, skill_name, category FROM skills WHERE LOWER(skill_name) = LOWER(%s) LIMIT 1",
        (skill_name,)
    )
    existing = cursor.fetchone()
    if existing:
        return existing, False

    cursor.execute(
        "INSERT INTO skills (skill_name, category) VALUES (%s, %s)",
        (skill_name, "User added")
    )
    skill_id = cursor.lastrowid
    return {"id": skill_id, "skill_name": skill_name, "category": "User added"}, True


# ==========================================
# 1. GET ALL PLATFORM SKILLS
# GET /api/skills
# ==========================================

@skills_bp.route("/skills", methods=["GET"])
def get_skills():
    """
    Get all available platform skills
    ---
    tags:
      - Skills
    responses:
      200:
        description: Skills retrieved successfully
    """

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, skill_name, category
            FROM skills
            ORDER BY skill_name
        """)

        skills = cursor.fetchall()

        return jsonify({
            "status": "success",
            "total_skills": len(skills),
            "skills": skills
        }), 200

    except mysql.connector.Error:
        return jsonify({
            "status": "error",
            "message": "Unable to retrieve skills"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# 2. POST NEW PLATFORM SKILL
# POST /api/skills
# ==========================================

@skills_bp.route("/skills", methods=["POST"])
@jwt_required()
def add_skill():
    """
    Add a new platform skill
    ---
    tags:
      - Skills
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - skill_name
          properties:
            skill_name:
              type: string
              example: Python
            category:
              type: string
              example: Programming
    responses:
      201:
        description: Skill added successfully
      400:
        description: Invalid input
      409:
        description: Skill already exists
    """

    data = request.get_json(silent=True)

    if not require_admin(int(get_jwt_identity())):
        return jsonify({
            "status": "error",
            "message": "Administrator access required"
        }), 403

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Valid JSON is required"
        }), 400

    skill_name = data.get("skill_name")
    category = data.get("category")

    if not isinstance(skill_name, str) or not skill_name.strip():
        return jsonify({
            "status": "error",
            "message": "Skill name is required"
        }), 400

    if category is not None and not isinstance(category, str):
        return jsonify({
            "status": "error",
            "message": "Category must be a string"
        }), 400

    skill_name = skill_name.strip()
    category = category.strip() if category else None

    if len(skill_name) > 100:
        return jsonify({
            "status": "error",
            "message": "Skill name is too long"
        }), 400

    if category and len(category) > 100:
        return jsonify({
            "status": "error",
            "message": "Category is too long"
        }), 400

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id FROM skills
            WHERE LOWER(skill_name) = LOWER(%s)
        """, (skill_name,))

        if cursor.fetchone():
            return jsonify({
                "status": "error",
                "message": "Skill already exists"
            }), 409

        cursor.execute("""
            INSERT INTO skills (skill_name, category)
            VALUES (%s, %s)
        """, (skill_name, category))

        skill_id = cursor.lastrowid
        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Skill added successfully",
            "skill": {
                "id": skill_id,
                "skill_name": skill_name,
                "category": category
            }
        }), 201

    except mysql.connector.Error:
        if conn:
            conn.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to add skill"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# 3. GET LOGGED-IN STUDENT SKILLS
# GET /api/student/skills
# ==========================================

@skills_bp.route("/student/skills", methods=["GET"])
@jwt_required()
def get_student_skills():
    """
    Get logged-in student's skills
    ---
    tags:
      - Skills
    security:
      - Bearer: []
    responses:
      200:
        description: Student skills retrieved successfully
      401:
        description: Authentication required
    """

    user_id = int(get_jwt_identity())

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                s.id AS skill_id,
                s.skill_name,
                s.category,
                ss.proficiency_level,
                ss.added_at
            FROM student_skills ss
            JOIN skills s ON s.id = ss.skill_id
            WHERE ss.user_id = %s
            ORDER BY s.skill_name
        """, (user_id,))

        skills = cursor.fetchall()

        return jsonify({
            "status": "success",
            "total_skills": len(skills),
            "skills": skills
        }), 200

    except mysql.connector.Error:
        return jsonify({
            "status": "error",
            "message": "Unable to retrieve student skills"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# 4. POST ADD STUDENT SKILLS
# POST /api/student/skills
# ==========================================

@skills_bp.route("/student/skills", methods=["POST"])
@jwt_required()
def add_student_skills():
    """
    Add skills to logged-in student
    ---
    tags:
      - Skills
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - skills
          properties:
            skills:
              type: array
              items:
                type: object
                properties:
                  skill_id:
                    type: integer
                    example: 1
                  proficiency_level:
                    type: string
                    enum:
                      - Beginner
                      - Intermediate
                      - Advanced
                    example: Intermediate
    responses:
      201:
        description: Student skills added successfully
      400:
        description: Invalid skill data
      401:
        description: Authentication required
    """

    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)

    # New single-skill contract used by My Skills. It can resolve an existing
    # catalogue skill or create a new one for this authenticated user.
    if isinstance(data, dict) and "skill_name" in data:
        skill_name, error = validate_skill_name(data.get("skill_name"))
        level = data.get("proficiency_level", "Beginner")
        if error:
            return jsonify({"status": "error", "message": error}), 400
        if level not in ["Beginner", "Intermediate", "Advanced"]:
            return jsonify({"status": "error", "message": "Invalid proficiency level"}), 400

        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            skill, created = get_or_create_skill(cursor, skill_name)
            skill_id = int(skill["id"])

            cursor.execute(
                "SELECT id FROM student_skills WHERE user_id = %s AND skill_id = %s",
                (user_id, skill_id)
            )
            association = cursor.fetchone()
            if association:
                conn.commit()
                return jsonify({
                    "status": "success",
                    "message": "Skill is already in your profile",
                    "already_added": True,
                    "created_skill": False,
                    "skill": {
                        "skill_id": skill_id,
                        "skill_name": skill["skill_name"],
                        "category": skill.get("category"),
                        "proficiency_level": level
                    }
                }), 200

            cursor.execute(
                """
                INSERT INTO student_skills (user_id, skill_id, proficiency_level)
                VALUES (%s, %s, %s)
                """,
                (user_id, skill_id, level)
            )
            conn.commit()
            return jsonify({
                "status": "success",
                "message": "Skill added to your profile",
                "already_added": False,
                "created_skill": created,
                "skill": {
                    "skill_id": skill_id,
                    "skill_name": skill["skill_name"],
                    "category": skill.get("category"),
                    "proficiency_level": level
                }
            }), 201
        except mysql.connector.IntegrityError:
            if conn:
                conn.rollback()
            # A concurrent request may have inserted the same catalogue row.
            # Re-run the operation against the committed row, without exposing
            # a global catalogue mutation endpoint to ordinary users.
            try:
                cursor.close()
                conn.close()
                conn = get_connection()
                cursor = conn.cursor(dictionary=True)
                cursor.execute(
                    "SELECT id, skill_name, category FROM skills WHERE LOWER(skill_name) = LOWER(%s) LIMIT 1",
                    (skill_name,)
                )
                skill = cursor.fetchone()
                if not skill:
                    raise
                cursor.execute(
                    "INSERT IGNORE INTO student_skills (user_id, skill_id, proficiency_level) VALUES (%s, %s, %s)",
                    (user_id, skill["id"], level)
                )
                conn.commit()
                return jsonify({
                    "status": "success",
                    "message": "Skill added to your profile",
                    "already_added": cursor.rowcount == 0,
                    "created_skill": False,
                    "skill": {
                        "skill_id": skill["id"],
                        "skill_name": skill["skill_name"],
                        "category": skill.get("category"),
                        "proficiency_level": level
                    }
                }), 200 if cursor.rowcount == 0 else 201
            except mysql.connector.Error:
                if conn:
                    conn.rollback()
                return jsonify({"status": "error", "message": "Unable to add skill"}), 500
        except mysql.connector.Error:
            if conn:
                conn.rollback()
            return jsonify({"status": "error", "message": "Unable to add skill"}), 500
        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()

    validated, error = validate_skills(data)

    if error:
        return jsonify({
            "status": "error",
            "message": error
        }), 400

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        for skill_id, level in validated:
            cursor.execute("""
                SELECT id FROM skills WHERE id = %s
            """, (skill_id,))

            if cursor.fetchone() is None:
                return jsonify({
                    "status": "error",
                    "message": f"Skill ID {skill_id} does not exist"
                }), 400

            cursor.execute("""
                SELECT id FROM student_skills
                WHERE user_id = %s AND skill_id = %s
            """, (user_id, skill_id))

            if cursor.fetchone():
                return jsonify({
                    "status": "error",
                    "message": f"Skill ID {skill_id} already added to student"
                }), 409

        for skill_id, level in validated:
            cursor.execute("""
                INSERT INTO student_skills
                    (user_id, skill_id, proficiency_level)
                VALUES (%s, %s, %s)
            """, (user_id, skill_id, level))

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Student skills added successfully",
            "total_added": len(validated)
        }), 201

    except mysql.connector.Error:
        if conn:
            conn.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to add student skills"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# 5. PUT UPDATE STUDENT SKILLS
# PUT /api/student/skills
# ==========================================

@skills_bp.route("/student/skills", methods=["PUT"])
@jwt_required()
def update_student_skills():
    """
    Update existing student skill proficiency
    ---
    tags:
      - Skills
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - skills
          properties:
            skills:
              type: array
              items:
                type: object
                properties:
                  skill_id:
                    type: integer
                    example: 1
                  proficiency_level:
                    type: string
                    enum:
                      - Beginner
                      - Intermediate
                      - Advanced
                    example: Advanced
    responses:
      200:
        description: Student skills updated successfully
      400:
        description: Invalid skill data
      404:
        description: Student skill not found
      401:
        description: Authentication required
    """

    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)

    validated, error = validate_skills(data)

    if error:
        return jsonify({
            "status": "error",
            "message": error
        }), 400

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        for skill_id, level in validated:
            cursor.execute("""
                UPDATE student_skills
                SET proficiency_level = %s
                WHERE user_id = %s AND skill_id = %s
            """, (level, user_id, skill_id))

            if cursor.rowcount == 0:
                cursor.execute("""
                    SELECT id FROM student_skills
                    WHERE user_id = %s AND skill_id = %s
                """, (user_id, skill_id))

                if cursor.fetchone() is None:
                    conn.rollback()
                    return jsonify({
                        "status": "error",
                        "message": f"Student does not have skill ID {skill_id}"
                    }), 404

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Student skills updated successfully",
            "total_updated": len(validated)
        }), 200

    except mysql.connector.Error:
        if conn:
            conn.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to update student skills"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

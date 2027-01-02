from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import get_connection
from validation import clean_string
import mysql.connector

job_roles_bp = Blueprint("job_roles", __name__)


def _missing_catalogue_column(error):
    """Identify only the expected pre-migration schema mismatch."""
    return (
        getattr(error, "errno", None) == 1054
        or "unknown column" in str(error).lower()
    )


def _fetch_role_rows(cursor, role_id=None):
    """Read roles with migration-010 metadata, with a legacy-schema fallback."""
    role_filter = "WHERE jr.id = %s" if role_id is not None else ""
    params = (role_id,) if role_id is not None else ()
    query = f"""
        SELECT jr.*, s.id AS required_skill_id, s.skill_name AS required_skill_name,
               s.category AS required_skill_category,
               rs.required_proficiency, rs.importance
        FROM job_roles jr
        LEFT JOIN role_skills rs ON rs.role_id = jr.id
        LEFT JOIN skills s ON s.id = rs.skill_id
        {role_filter}
        ORDER BY jr.role_name, s.skill_name
    """
    try:
        cursor.execute(query, params)
    except mysql.connector.Error as error:
        if not _missing_catalogue_column(error):
            raise
        legacy_query = f"""
            SELECT jr.*, s.id AS required_skill_id, s.skill_name AS required_skill_name,
                   s.category AS required_skill_category
            FROM job_roles jr
            LEFT JOIN role_skills rs ON rs.role_id = jr.id
            LEFT JOIN skills s ON s.id = rs.skill_id
            {role_filter}
            ORDER BY jr.role_name, s.skill_name
        """
        cursor.execute(legacy_query, params)
    return cursor.fetchall()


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

# GET ALL JOB ROLES
@job_roles_bp.route("/", methods=["GET"])
def get_job_roles():
    """
    Get all job roles
    ---
    tags:
      - Job Roles
    responses:
      200:
        description: List of job roles
    """
    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        rows = _fetch_role_rows(cursor)
        roles_by_id = {}
        for row in rows:
            role_id = row["id"]
            role = roles_by_id.setdefault(role_id, {
                key: value for key, value in row.items()
                if not key.startswith("required_skill_")
                and key not in {"required_proficiency", "importance"}
            })
            role.setdefault("required_skills", [])
            if row["required_skill_id"] is not None:
                role["required_skills"].append({
                    "skill_id": row["required_skill_id"],
                    "skill_name": row["required_skill_name"],
                    "category": row["required_skill_category"],
                    "required_proficiency": row.get("required_proficiency", "Beginner"),
                    "importance": row.get("importance", 3)
                })
        search = request.args.get("search", "").strip().lower()
        domain = request.args.get("domain", "").strip().lower()
        roles = [
            role for role in roles_by_id.values()
            if (not search or search in role["role_name"].lower())
            and (not domain or (role.get("domain") or "").lower() == domain)
        ]

        cursor.close()

        return jsonify({
            "success": True,
            "count": len(roles),
            "job_roles": roles
        }), 200

    except Exception:
        return jsonify({
            "success": False,
            "message": "Unable to fetch job roles"
        }), 500

    finally:
        if conn:
            conn.close()

# GET JOB ROLE BY ID
@job_roles_bp.route("/<int:role_id>", methods=["GET"])
def get_job_role(role_id):
    """
    Get a job role by ID
    ---
    tags:
      - Job Roles
    parameters:
      - name: role_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Job role found
      404:
        description: Job role not found
    """
    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        rows = _fetch_role_rows(cursor, role_id)
        role = None
        if rows:
            role = {
                key: value for key, value in rows[0].items()
                if not key.startswith("required_skill_")
                and key not in {"required_proficiency", "importance"}
            }
            role["required_skills"] = [
                {
                    "skill_id": row["required_skill_id"],
                    "skill_name": row["required_skill_name"],
                    "category": row["required_skill_category"],
                    "required_proficiency": row.get("required_proficiency", "Beginner"),
                    "importance": row.get("importance", 3)
                }
                for row in rows if row["required_skill_id"] is not None
            ]
        cursor.close()

        if not role:
            return jsonify({
                "success": False,
                "message": "Job role not found"
            }), 404

        return jsonify({
            "success": True,
            "job_role": role
        }), 200

    except Exception:
        return jsonify({
            "success": False,
            "message": "Unable to fetch job role"
        }), 500

    finally:
        if conn:
            conn.close()

# ADD JOB ROLE
@job_roles_bp.route("/", methods=["POST"])
@jwt_required()
def add_job_role():
    """
    Add a new job role
    ---
    tags:
      - Job Roles
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - role_name
          properties:
            role_name:
              type: string
              example: Python Developer
            description:
              type: string
              example: Develop applications using Python
    responses:
      201:
        description: Job role created
      400:
        description: Missing role name
    """

    conn = None
    if not require_admin(int(get_jwt_identity())):
        return jsonify({
            "success": False,
            "message": "Administrator access required"
        }), 403

    try:
        data = request.get_json(silent=True) or {}

        role_name = clean_string(data.get("role_name"), 100)
        description = clean_string(data.get("description"), 5000)

        if not role_name:
            return jsonify({
                "success": False,
                "message": "role_name is required"
            }), 400

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO job_roles (role_name, description)
            VALUES (%s, %s)
            """,
            (role_name, description)
        )

        conn.commit()
        role_id = cursor.lastrowid
        cursor.close()

        return jsonify({
            "success": True,
            "message": "Job role added successfully",
            "role_id": role_id
        }), 201

    except mysql.connector.Error as err:
        if conn:
            conn.rollback()

        if err.errno == mysql.connector.errorcode.ER_BAD_NULL_ERROR:
            return jsonify({
                "success": False,
                "message": "role_name is required"
            }), 400
        elif err.errno == mysql.connector.errorcode.ER_DUP_ENTRY:
            return jsonify({
                "success": False,
                "message": "Job role already exists"
            }), 409
        else:
            return jsonify({
                "success": False,
                "message": "Unable to add job role"
            }), 500

    finally:
        if conn:
            conn.close()

# UPDATE JOB ROLE
@job_roles_bp.route("/<int:role_id>", methods=["PUT"])
@jwt_required()
def update_job_role(role_id):
    """
    Update a job role
    ---
    tags:
      - Job Roles
    parameters:
      - name: role_id
        in: path
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - role_name
          properties:
            role_name:
              type: string
              example: Python Developer
            description:
              type: string
              example: Updated job role description
    responses:
      200:
        description: Job role updated
      404:
        description: Job role not found
    """

    conn = None
    if not require_admin(int(get_jwt_identity())):
        return jsonify({
            "success": False,
            "message": "Administrator access required"
        }), 403

    try:
        data = request.get_json(silent=True) or {}

        role_name = clean_string(data.get("role_name"), 100)
        description = clean_string(data.get("description"), 5000)

        if not role_name:
            return jsonify({
                "success": False,
                "message": "role_name is required"
            }), 400

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE job_roles
            SET role_name = %s, description = %s
            WHERE id = %s
            """,
            (role_name, description, role_id)
        )

        conn.commit()
        updated = cursor.rowcount
        cursor.close()

        if updated == 0:
            return jsonify({
                "success": False,
                "message": "Job role not found or unchanged"
            }), 404

        return jsonify({
            "success": True,
            "message": "Job role updated successfully"
        }), 200

    except mysql.connector.Error as err:
        if conn:
            conn.rollback()

        if err.errno == mysql.connector.errorcode.ER_BAD_NULL_ERROR:
            return jsonify({
                "success": False,
                "message": "role_name is required"
            }), 400
        elif err.errno == mysql.connector.errorcode.ER_DUP_ENTRY:
            return jsonify({
                "success": False,
                "message": "Job role already exists"
            }), 409
        else:
            return jsonify({
                "success": False,
                "message": "Unable to update job role"
            }), 500

    finally:
        if conn:
            conn.close()

# DELETE JOB ROLE
@job_roles_bp.route("/<int:role_id>", methods=["DELETE"])
@jwt_required()
def delete_job_role(role_id):
    """
    Delete a job role
    ---
    tags:
      - Job Roles
    parameters:
      - name: role_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Job role deleted
      404:
        description: Job role not found
    """

    conn = None
    if not require_admin(int(get_jwt_identity())):
        return jsonify({
            "success": False,
            "message": "Administrator access required"
        }), 403

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "DELETE FROM job_roles WHERE id = %s",
            (role_id,)
        )

        conn.commit()
        deleted = cursor.rowcount
        cursor.close()

        if deleted == 0:
            return jsonify({
                "success": False,
                "message": "Job role not found"
            }), 404

        return jsonify({
            "success": True,
            "message": "Job role deleted successfully"
        }), 200

    except mysql.connector.Error as err:
        if conn:
            conn.rollback()

        if err.errno == mysql.connector.errorcode.ER_ROW_IS_REFERENCED_2:
            return jsonify({
                "success": False,
                "message": "Job role cannot be deleted because it is in use"
            }), 409

        return jsonify({
            "success": False,
            "message": "Unable to delete job role"
        }), 500

    finally:
        if conn:
            conn.close()

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import get_connection
from validation import positive_integer, valid_http_url, valid_iso_date
import mysql.connector

progress_bp = Blueprint("progress", __name__)

VALID_STATUSES = [
    "Not Started",
    "In Progress",
    "Completed"
]


# GET LEARNING PROGRESS
@progress_bp.route("", methods=["GET"])
@jwt_required()
def get_progress():
    """
    Get student's learning progress
    ---
    tags:
      - Learning Progress
    security:
      - Bearer: []
    responses:
      200:
        description: Learning progress retrieved successfully
      401:
        description: Missing or invalid JWT token
    """
    user_id = int(get_jwt_identity())
    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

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

        return jsonify(progress), 200

    finally:
        if conn:
            conn.close()


# UPDATE LEARNING PROGRESS
@progress_bp.route("", methods=["PUT"])
@jwt_required()
def update_progress():
    """
    Add or update learning progress
    ---
    tags:
      - Learning Progress
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - skill_id
            - status
          properties:
            skill_id:
              type: integer
              example: 1
            status:
              type: string
              enum:
                - Not Started
                - In Progress
                - Completed
              example: In Progress
            resource_url:
              type: string
              example: https://www.python.org/
            target_date:
              type: string
              format: date
              example: "2027-01-15"
    responses:
      200:
        description: Learning progress updated
      400:
        description: Invalid skill ID or status
      401:
        description: Missing or invalid JWT token
    """
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    skill_id = positive_integer(data.get("skill_id"))
    status = data.get("status")
    resource_url = data.get("resource_url")
    target_date = data.get("target_date")

    if skill_id is None or status not in VALID_STATUSES:
        return jsonify({
            "message": "Valid skill_id and status required"
        }), 400

    if not valid_http_url(resource_url):
        return jsonify({
            "message": "resource_url must be a valid HTTP or HTTPS URL"
        }), 400

    if not valid_iso_date(target_date):
        return jsonify({
            "message": "target_date must use YYYY-MM-DD format"
        }), 400

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM skills WHERE id = %s", (skill_id,))
        if cursor.fetchone() is None:
            conn.close()
            return jsonify({
                "message": "Skill not found"
            }), 404

        cursor.execute(
            """
            INSERT INTO learning_progress
                (
                    user_id,
                    skill_id,
                    status,
                    resource_url,
                    target_date,
                    completed_at
                )
            VALUES (
                %s, %s, %s, %s, %s,
                CASE
                    WHEN %s = 'Completed'
                    THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END
            )
            ON DUPLICATE KEY UPDATE
                status = VALUES(status),
                resource_url = VALUES(resource_url),
                target_date = VALUES(target_date),
                completed_at =
                    CASE
                        WHEN VALUES(status) = 'Completed'
                        THEN CURRENT_TIMESTAMP
                        ELSE NULL
                    END,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                user_id,
                skill_id,
                status,
                resource_url,
                target_date,
                status
            )
        )

        conn.commit()

        return jsonify({
            "message": "Learning progress updated",
            "skill_id": skill_id,
            "status": status
        }), 200

    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({
            "message": "Unable to update learning progress"
        }), 500

    finally:
        if conn:
            conn.close()


from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token
import mysql.connector
from database import get_connection
from extensions import bcrypt
from validation import clean_string, valid_email
from extensions import limiter

# Blueprint prefix is configured in app.py
auth_bp = Blueprint("auth", __name__)



# REGISTER
@auth_bp.route("/register", methods=["POST"])
@limiter.limit("10 per hour")
def register():
    """
    Register a new user
    ---
    tags:
      - Authentication
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - name
            - email
            - password
          properties:
            name:
              type: string
              example: Rahul
            email:
              type: string
              example: rahul@gmail.com
            password:
              type: string
              example: password123
    responses:
      201:
        description: Registration successful
      400:
        description: Invalid or missing fields
      409:
        description: Email already registered
    """
    data = request.get_json(silent=True) or {}

    name = clean_string(data.get("name"), 100)
    email = data.get("email")
    password = data.get("password")
    password_confirmation = data.get("password_confirmation")

    if not name:
        return jsonify({
            "message": "Name is required and must be 100 characters or fewer"
        }), 400

    if not valid_email(email):
        return jsonify({
            "message": "Valid email is required"
        }), 400

    email = email.strip().lower()

    if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
        return jsonify({
            "message": "Password must contain 8 to 128 characters"
        }), 400

    if password_confirmation is not None and password_confirmation != password:
        return jsonify({
            "message": "Password confirmation does not match"
        }), 400

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({
                "message": "Email already registered"
            }), 409

        password_hash = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            """,
            (name, email, password_hash)
        )

        conn.commit()
        user_id = cursor.lastrowid

        return jsonify({
            "message": "Registration successful",
            "user_id": user_id
        }), 201

    except mysql.connector.Error as err:
        if conn:
            conn.rollback()
        if err.errno == mysql.connector.errorcode.ER_DUP_ENTRY:
            return jsonify({
                "message": "Email already registered"
            }), 409
        current_app.logger.exception("Registration database error")
        return jsonify({
            "message": "Database error occurred"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# LOGIN
@auth_bp.route("/login", methods=["POST"])
@limiter.limit("20 per hour")
def login():
    """
    Login user and generate JWT token
    ---
    tags:
      - Authentication
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - email
            - password
          properties:
            email:
              type: string
              example: rahul@gmail.com
            password:
              type: string
              example: password123
    responses:
      200:
        description: Login successful
      400:
        description: Missing email or password
      401:
        description: Invalid credentials
    """
    data = request.get_json(silent=True) or {}

    email = data.get("email")
    password = data.get("password")

    if not valid_email(email) or not isinstance(password, str) or not password:
        return jsonify({
            "message": "Valid email and password required"
        }), 400

    email = email.strip().lower()

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()

        if not user or not bcrypt.check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({
                "message": "Invalid email or password"
            }), 401

        token = create_access_token(
            identity=str(user["id"])
        )

        return jsonify({
            "message": "Login successful",
            "access_token": token,
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"]
            }
        }), 200

    except mysql.connector.Error:
        current_app.logger.exception("Login database error")
        return jsonify({
            "message": "Database error occurred"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

from flask import Flask, jsonify
from flask_cors import CORS
import os
from flasgger import Swagger

from config import Config
from database import get_connection
from extensions import bcrypt, jwt, limiter

# Import Blueprints
from routes.auth import auth_bp
from routes.skills import skills_bp
from routes.job_roles import job_roles_bp
from routes.analysis import analysis_bp
from routes.progress import progress_bp
from routes.dashboard import dashboard_bp
from routes.ai import ai_bp
from routes.career import career_bp
from routes.interviews import interviews_bp
from routes.product import product_bp


# ==========================================
# CREATE FLASK APPLICATION
# ==========================================

app = Flask(__name__)

configured_cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]
is_production = os.getenv("APP_ENV", "development").lower() == "production"
if is_production:
    configured_cors_origins = [
        origin for origin in configured_cors_origins
        if origin not in {"http://localhost:5173", "http://127.0.0.1:5173"}
    ]
else:
    configured_cors_origins.append("http://localhost:5173")
configured_cors_origins.append("https://skillbridge-ai-1-sirx.onrender.com")
allowed_cors_origins = list(dict.fromkeys(configured_cors_origins))

# Load configuration
app.config.from_object(Config)

# Initialize extensions
CORS(
    app,
    resources={r"/api/*": {
        "origins": [
            *allowed_cors_origins
        ]
    }},
    supports_credentials=False
)
bcrypt.init_app(app)
jwt.init_app(app)
limiter.init_app(app)


# ==========================================
# SWAGGER CONFIGURATION
# ==========================================

swagger_template = {
    "swagger": "2.0",

    "info": {
        "title": "SkillBridge AI API",
        "description": (
            "API documentation for SkillBridge AI - "
            "Student Skill Assessment and Career Recommendation System"
        ),
        "version": "1.0.0"
    },

    "tags": [
        {
            "name": "Authentication",
            "description": "User registration and login"
        },
        {
            "name": "Skills",
            "description": "Manage student skills and proficiency"
        },
        {
            "name": "Job Roles",
            "description": "Manage available job roles"
        },
        {
            "name": "Learning Progress",
            "description": "Track and update student learning progress"
        }
    ],

    "securityDefinitions": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "Enter: Bearer YOUR_JWT_ACCESS_TOKEN"
        }
    }
}


swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec",
            "route": "/apispec.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/apidocs/"
}

Swagger(
    app,
    config=swagger_config,
    template=swagger_template
)


# ==========================================
# REGISTER BLUEPRINTS
# ==========================================

# 1. Authentication
app.register_blueprint(
    auth_bp,
    url_prefix="/api/auth"
)

# 2. Skills
app.register_blueprint(
    skills_bp,
    url_prefix="/api"
)

# 3. Job Roles
app.register_blueprint(
    job_roles_bp,
    url_prefix="/api/job-roles"
)

# 4. Skill Gap Analysis
app.register_blueprint(
    analysis_bp,
    url_prefix="/api/analysis"
)

# 5. Learning Progress
app.register_blueprint(
    progress_bp,
    url_prefix="/api/progress"
)

app.register_blueprint(
    dashboard_bp,
    url_prefix="/api"
)

app.register_blueprint(
    ai_bp,
    url_prefix="/api"
)

app.register_blueprint(
    career_bp,
    url_prefix="/api"
)

app.register_blueprint(
    interviews_bp,
    url_prefix="/api"
)

app.register_blueprint(
    product_bp,
    url_prefix="/api"
)


# ==========================================
# GENERAL ROUTES
# These routes are not documented in Swagger
# ==========================================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "success",
        "message": "Welcome to SkillBridge AI Backend",
        "version": "1.0.0",
        "swagger": "/apidocs/"
    }), 200


# ==========================================
# BACKEND HEALTH CHECK
# ==========================================

@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({
        "status": "success",
        "message": "SkillBridge AI backend is running"
    }), 200


# ==========================================
# DATABASE HEALTH CHECK
# ==========================================

@app.route("/api/health/db", methods=["GET"])
def database_health():

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT DATABASE()")
        database_name = cursor.fetchone()[0]

        return jsonify({
            "status": "success",
            "message": "Database connected successfully",
            "database": database_name
        }), 200

    except Exception:

        app.logger.exception("Database connection failed")

        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conn and conn.is_connected():
            conn.close()


# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(400)
def bad_request(error):
    return jsonify({
        "status": "error",
        "message": "Bad request"
    }), 400


@app.errorhandler(401)
def unauthorized(error):
    return jsonify({
        "status": "error",
        "message": "Authentication required"
    }), 401


@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "status": "error",
        "message": "API endpoint not found"
    }), 404


@app.errorhandler(422)
def invalid_token(error):
    return jsonify({
        "status": "error",
        "message": "Invalid or expired access token"
    }), 422


@app.errorhandler(500)
def internal_server_error(error):
    return jsonify({
        "status": "error",
        "message": "Internal server error"
    }), 500


# ==========================================
# JWT ERROR HANDLERS
# ==========================================

@jwt.unauthorized_loader
def missing_token_callback(reason):
    return jsonify({
        "status": "error",
        "message": "Authentication required"
    }), 401


@jwt.invalid_token_loader
def invalid_token_callback(reason):
    return jsonify({
        "status": "error",
        "message": "Invalid access token"
    }), 422


@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({
        "status": "error",
        "message": "Access token has expired"
    }), 422


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )

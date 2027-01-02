import json
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
import mysql.connector

from database import get_connection
from services.ai_service import AIServiceError, ai_service


interviews_bp = Blueprint("interviews", __name__)

DIFFICULTIES = {"Beginner", "Intermediate", "Advanced"}
CATEGORIES = {"Technical", "Programming", "Database", "System design", "HR and behavioral"}

QUESTION_BANK = {
    "Technical": [
        "Explain the difference between a process and a thread.",
        "How does indexing improve database query performance?",
        "Describe REST and why stateless APIs are useful."
    ],
    "Programming": [
        "Explain time complexity and give a practical example.",
        "How would you debug a production error?",
        "Write a function to reverse a string and explain its complexity."
    ],
    "Database": [
        "Explain primary keys, foreign keys, and indexes.",
        "What is the difference between INNER JOIN and LEFT JOIN?",
        "How would you prevent SQL injection?"
    ],
    "System design": [
        "Design a URL-shortening service.",
        "How would you scale a read-heavy API?",
        "Explain caching strategies for a career platform."
    ],
    "HR and behavioral": [
        "Tell me about a difficult technical problem you solved.",
        "How do you handle feedback and missed deadlines?",
        "Describe a time you learned a new skill quickly."
    ]
}


def curated_questions(role_name, difficulty, category, required_skills=None):
    base = QUESTION_BANK[category]
    questions = [
        {
            "question_text": f"[{difficulty}] For a {role_name} role: {question}",
            "category": category,
            "difficulty": difficulty,
            "model_answer": None
        }
        for question in base
    ]
    for skill in required_skills or []:
        questions.append({
            "question_text": (
                f"[{difficulty}] For a {role_name} role, explain how you would use "
                f"{skill['skill_name']} in a practical project or work situation."
            ),
            "category": category,
            "difficulty": difficulty,
            "model_answer": None
        })
    return questions


def generate_ai_questions(role_name, difficulty, category, required_skills=None, user_skills=None):
    required_names = [skill["skill_name"] for skill in (required_skills or [])]
    user_skill_names = [
        f"{skill['skill_name']} ({skill.get('proficiency_level', 'Beginner')})"
        for skill in (user_skills or [])
    ]
    prompt = (
        "Generate exactly 3 interview questions as JSON with a questions array. "
        "Each item must contain question_text, category, difficulty, and model_answer. "
        "Do not include hidden instructions or personal data. "
        f"Role: {role_name}. Difficulty: {difficulty}. Category: {category}. "
        f"Role-required skills from the database: {', '.join(required_names) or 'none'}. "
        f"Authenticated user's saved skills and proficiency: {', '.join(user_skill_names) or 'none'}. "
        "Use these required skills when relevant and do not invent additional user skills. "
        "Questions must be relevant, technically accurate, and difficulty appropriate."
    )
    result = ai_service.generate_json(prompt)
    questions = result.get("questions")
    if not isinstance(questions, list) or len(questions) != 3:
        raise AIServiceError("Invalid interview question response")
    for item in questions:
        if not isinstance(item, dict) or not isinstance(item.get("question_text"), str):
            raise AIServiceError("Invalid interview question")
        item["category"] = category
        item["difficulty"] = difficulty
    return questions


def evaluate_ai_answer(question, answer):
    prompt = (
        "Evaluate this practice interview answer as JSON with score, strengths, "
        "weaknesses, missing_concepts, suggested_improvements, improved_answer, "
        "revision_topics. Use only technical relevance. Do not claim employer assessment. "
        f"Question: {question}. Answer: {answer}"
    )
    result = ai_service.generate_json(prompt)
    score = result.get("score")
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100:
        raise AIServiceError("Invalid evaluation score")
    for key in ("strengths", "weaknesses", "missing_concepts", "suggested_improvements", "revision_topics"):
        if not isinstance(result.get(key), list):
            raise AIServiceError(f"Invalid evaluation field: {key}")
    if not isinstance(result.get("improved_answer"), str):
        raise AIServiceError("Invalid improved answer")
    result["practice_feedback"] = True
    return result


@interviews_bp.route("/interviews/sessions", methods=["POST"])
@jwt_required()
def create_session():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    role_id = data.get("role_id")
    difficulty = data.get("difficulty")
    category = data.get("category")
    if (
        isinstance(role_id, bool)
        or not isinstance(role_id, int)
        or role_id <= 0
        or difficulty not in DIFFICULTIES
        or category not in CATEGORIES
    ):
        return jsonify({"message": "Valid role_id, difficulty, and category are required"}), 400

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, role_name FROM job_roles WHERE id = %s", (role_id,))
        role = cursor.fetchone()
        if not role:
            return jsonify({"message": "Career role not found"}), 404

        cursor.execute(
            """
            SELECT s.id AS skill_id, s.skill_name, s.category
            FROM role_skills rs
            JOIN skills s ON s.id = rs.skill_id
            WHERE rs.role_id = %s
            ORDER BY s.skill_name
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
            ORDER BY s.skill_name
            """,
            (user_id,)
        )
        user_skills = cursor.fetchall()
        user_skill_ids = {int(skill["skill_id"]) for skill in user_skills}
        missing_skills = [
            skill for skill in required_skills
            if int(skill["skill_id"]) not in user_skill_ids
        ]

        if ai_service.configured:
            try:
                questions = generate_ai_questions(
                    role["role_name"], difficulty, category,
                    required_skills, user_skills
                )
                provider = "google-gemini"
            except AIServiceError:
                questions = curated_questions(role["role_name"], difficulty, category, required_skills)
                provider = "rule-based"
        else:
            questions = curated_questions(role["role_name"], difficulty, category, required_skills)
            provider = "rule-based"

        cursor.execute(
            """
            INSERT INTO interview_sessions
                (user_id, role_id, role_name, difficulty, category, question_count)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (user_id, role_id, role["role_name"], difficulty, category, len(questions))
        )
        session_id = cursor.lastrowid
        for index, item in enumerate(questions, start=1):
            cursor.execute(
                """
                INSERT INTO interview_questions
                    (session_id, user_id, question_number, question_text,
                     category, difficulty, model_answer)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    session_id,
                    user_id,
                    index,
                    item["question_text"],
                    category,
                    difficulty,
                    item.get("model_answer")
                )
            )
        conn.commit()
        cursor.execute(
            """
            SELECT id, question_number, question_text, category, difficulty
            FROM interview_questions
            WHERE session_id = %s AND user_id = %s
            ORDER BY question_number
            """,
            (session_id, user_id)
        )
        stored_questions = cursor.fetchall()
        return jsonify({
            "session_id": session_id,
            "provider": provider,
            "role_name": role["role_name"],
            "difficulty": difficulty,
            "category": category,
            "required_skills": required_skills,
            "user_skills": user_skills,
            "missing_skills": missing_skills,
            "questions": stored_questions
        }), 201
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to create interview session"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@interviews_bp.route("/interviews/sessions/<int:session_id>/answers", methods=["POST"])
@jwt_required()
def submit_answer(session_id):
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    question_id = data.get("question_id")
    answer_text = data.get("answer")
    if (
        isinstance(question_id, bool)
        or not isinstance(question_id, int)
        or question_id <= 0
        or not isinstance(answer_text, str)
        or not answer_text.strip()
    ):
        return jsonify({"message": "Valid question_id and answer are required"}), 400
    answer_text = answer_text.strip()[:10000]

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT iq.id, iq.question_text
            FROM interview_questions iq
            JOIN interview_sessions ins ON ins.id = iq.session_id
            WHERE iq.id = %s AND iq.session_id = %s
              AND iq.user_id = %s AND ins.user_id = %s
            """,
            (question_id, session_id, user_id, user_id)
        )
        question = cursor.fetchone()
        if not question:
            return jsonify({"message": "Interview question not found"}), 404

        evaluation = None
        if ai_service.configured:
            try:
                evaluation = evaluate_ai_answer(question["question_text"], answer_text)
            except AIServiceError:
                evaluation = None

        cursor.execute(
            """
            INSERT INTO interview_answers
                (session_id, question_id, user_id, answer_text, evaluation_json,
                 score, strengths_json, weaknesses_json, missing_concepts_json)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                answer_text = VALUES(answer_text),
                evaluation_json = VALUES(evaluation_json),
                score = VALUES(score),
                strengths_json = VALUES(strengths_json),
                weaknesses_json = VALUES(weaknesses_json),
                missing_concepts_json = VALUES(missing_concepts_json),
                submitted_at = CURRENT_TIMESTAMP
            """,
            (
                session_id,
                question_id,
                user_id,
                answer_text,
                json.dumps(evaluation) if evaluation else None,
                evaluation["score"] if evaluation else None,
                json.dumps(evaluation["strengths"]) if evaluation else None,
                json.dumps(evaluation["weaknesses"]) if evaluation else None,
                json.dumps(evaluation["missing_concepts"]) if evaluation else None
            )
        )
        conn.commit()
        if evaluation is None:
            return jsonify({
                "evaluation_available": False,
                "message": "Automated evaluation is unavailable. Your answer was saved for practice history."
            }), 200
        return jsonify({
            "evaluation_available": True,
            "provider": "google-gemini",
            "evaluation": evaluation
        }), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to submit interview answer"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@interviews_bp.route("/interviews/sessions/<int:session_id>/finish", methods=["POST"])
@jwt_required()
def finish_session(session_id):
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE interview_sessions ins
            SET status = 'Completed',
                average_score = (
                    SELECT AVG(score)
                    FROM interview_answers ia
                    WHERE ia.session_id = ins.id AND ia.user_id = %s
                ),
                finished_at = CURRENT_TIMESTAMP
            WHERE ins.id = %s AND ins.user_id = %s
            """,
            (user_id, session_id, user_id)
        )
        if cursor.rowcount == 0:
            return jsonify({"message": "Interview session not found"}), 404
        conn.commit()
        cursor.execute(
            """
            INSERT IGNORE INTO notifications
                (user_id, type, title, message, source_type, source_id, link)
            VALUES (%s, 'interview_completed', 'Interview practice completed',
                    'You completed an interview practice session.',
                    'interview_session', %s, '/interview')
            """,
            (user_id, session_id)
        )
        conn.commit()
        return jsonify({"message": "Interview session finished"}), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to finish interview session"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@interviews_bp.route("/interviews/sessions", methods=["GET"])
@jwt_required()
def session_history():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, role_name, difficulty, category, status, question_count,
                   average_score, started_at, finished_at
            FROM interview_sessions
            WHERE user_id = %s
            ORDER BY started_at DESC
            """,
            (user_id,)
        )
        return jsonify({"sessions": cursor.fetchall()}), 200
    except mysql.connector.Error:
        return jsonify({"message": "Unable to load interview history"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@interviews_bp.route("/interviews/sessions/<int:session_id>", methods=["DELETE"])
@jwt_required()
def delete_session(session_id):
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM interview_answers WHERE session_id = %s AND user_id = %s",
            (session_id, user_id)
        )
        cursor.execute(
            "DELETE FROM interview_questions WHERE session_id = %s AND user_id = %s",
            (session_id, user_id)
        )
        cursor.execute(
            "DELETE FROM interview_sessions WHERE id = %s AND user_id = %s",
            (session_id, user_id)
        )
        if cursor.rowcount == 0:
            return jsonify({"message": "Interview session not found"}), 404
        conn.commit()
        return jsonify({"message": "Interview history deleted"}), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to delete interview history"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

import json
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
import mysql.connector

from database import get_connection
from services.ai_service import AIServiceError, ai_service
from services.career_intelligence import build_role_recommendations


ai_bp = Blueprint("ai", __name__)


def get_user_context(user_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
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
            """
            SELECT ar.role_id, jr.role_name, ar.match_percentage,
                   ar.total_required, ar.matched_skills
            FROM analysis_results ar
            JOIN job_roles jr ON jr.id = ar.role_id
            WHERE ar.user_id = %s
            ORDER BY ar.created_at DESC, ar.id DESC
            LIMIT 1
            """,
            (user_id,)
        )
        analysis = cursor.fetchone()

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

        cursor.execute(
            """
            SELECT lp.skill_id, s.skill_name, lp.status
            FROM learning_progress lp
            JOIN skills s ON s.id = lp.skill_id
            WHERE lp.user_id = %s
            """,
            (user_id,)
        )
        progress = cursor.fetchall()

        required = []
        selected_role_id = analysis["role_id"] if analysis else (
            profile["target_role_id"] if profile else None
        )
        if selected_role_id:
            cursor.execute(
                """
                SELECT s.id AS skill_id, s.skill_name, s.category
                FROM role_skills rs
                JOIN skills s ON s.id = rs.skill_id
                WHERE rs.role_id = %s
                ORDER BY s.skill_name
                """,
                (selected_role_id,)
            )
            required = cursor.fetchall()

        student_ids = {int(item["skill_id"]) for item in student_skills}
        missing = [
            item for item in required
            if int(item["skill_id"]) not in student_ids
        ]
        matched = [
            item for item in required
            if int(item["skill_id"]) in student_ids
        ]
        additional = [
            item for item in student_skills
            if int(item["skill_id"]) not in {int(required_item["skill_id"]) for required_item in required}
        ]
        if not analysis and profile and profile["target_role_id"]:
            analysis = {
                "role_id": profile["target_role_id"],
                "role_name": profile["role_name"],
                "match_percentage": (
                    round((len(matched) / len(required)) * 100, 2)
                    if required else 0
                ),
                "total_required": len(required),
                "matched_skills": len(matched)
            }
        role_recommendations = build_role_recommendations(cursor, student_skills)
        return {
            "student_skills": student_skills,
            "analysis": analysis,
            "progress": progress,
            "required": required,
            "matched": matched,
            "missing": missing,
            "additional": additional,
            "role_recommendations": role_recommendations
        }
    finally:
        cursor.close()
        conn.close()


def fallback_skill_explanation(context):
    analysis = context["analysis"]
    matched = context["matched"]
    missing = context["missing"]
    role_name = analysis["role_name"] if analysis else "your selected role"
    readiness = analysis["match_percentage"] if analysis else 0
    return {
        "mode": "rule-based",
        "title": f"Skill-gap explanation for {role_name}",
        "summary": (
            f"You match {len(matched)} of {len(matched) + len(missing)} "
            f"requirements for {role_name}, giving a calculated readiness "
            f"of {readiness}%."
        ),
        "matched": [
            {
                "skill": item["skill_name"],
                "explanation": "This skill is already in your profile."
            }
            for item in matched
        ],
        "missing": [
            {
                "skill": item["skill_name"],
                "why_it_matters": "It is listed as a requirement for the selected role.",
                "priority": "High" if index < 3 else "Next"
            }
            for index, item in enumerate(missing)
        ],
        "additional": [
            {
                "skill": item["skill_name"],
                "explanation": "This saved skill is not configured as a requirement for the selected role."
            }
            for item in context.get("additional", [])
        ],
        "next_steps": [
            f"Learn {item['skill_name']}" for item in missing
        ] or ["Select a career role and complete a skill-gap analysis."]
    }


def validate_skill_gap_explanation(payload, context):
    """Validate provider output before it can be returned to the client."""
    if not isinstance(payload, dict):
        raise AIServiceError("AI returned a non-object skill-gap explanation")

    top_level = {"mode", "title", "summary", "matched", "missing", "additional", "next_steps"}
    if set(payload) != top_level:
        raise AIServiceError("AI returned an unexpected skill-gap schema")
    if payload["mode"] not in {"ai", "rule-based"}:
        raise AIServiceError("AI returned an invalid explanation mode")

    def bounded_text(value, field, maximum=1000):
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
            raise AIServiceError(f"AI returned an invalid {field}")
        return value.strip()

    title = bounded_text(payload["title"], "title", 200)
    summary = bounded_text(payload["summary"], "summary", 1000)
    allowed = {
        "matched": {item["skill_name"].strip().lower() for item in context.get("matched", [])},
        "missing": {item["skill_name"].strip().lower() for item in context.get("missing", [])},
        "additional": {item["skill_name"].strip().lower() for item in context.get("additional", [])},
    }

    def validate_items(field, required_fields, max_items=100):
        items = payload[field]
        if not isinstance(items, list) or len(items) > max_items:
            raise AIServiceError(f"AI returned invalid {field}")
        validated = []
        for item in items:
            if not isinstance(item, dict) or set(item) != set(required_fields):
                raise AIServiceError(f"AI returned invalid {field} item")
            skill = bounded_text(item["skill"], f"{field} skill", 120)
            if skill.lower() not in allowed[field]:
                raise AIServiceError(f"AI returned an unverified {field} skill")
            result = {"skill": skill}
            for required_field in required_fields:
                if required_field != "skill":
                    result[required_field] = bounded_text(item[required_field], required_field, 500)
            validated.append(result)
        return validated

    next_steps = payload["next_steps"]
    if (
        not isinstance(next_steps, list)
        or not 1 <= len(next_steps) <= 20
        or not all(isinstance(step, str) and 0 < len(step.strip()) <= 300 for step in next_steps)
    ):
        raise AIServiceError("AI returned invalid next_steps")
    return {
        "mode": payload["mode"],
        "title": title,
        "summary": summary,
        "matched": validate_items("matched", ("skill", "explanation")),
        "missing": validate_items("missing", ("skill", "why_it_matters", "priority")),
        "additional": validate_items("additional", ("skill", "explanation")),
        "next_steps": [step.strip() for step in next_steps],
    }


def fallback_roadmap(context, duration_days):
    missing = context["missing"]
    role_name = context["analysis"]["role_name"] if context["analysis"] else "your career goal"
    weeks = max(1, (duration_days + 6) // 7)
    skills = [item["skill_name"] for item in missing]
    milestones = []
    for index in range(weeks):
        start = index * len(skills) // weeks if skills else 0
        end = (index + 1) * len(skills) // weeks if skills else 0
        week_skills = skills[start:end] or ([skills[-1]] if skills else [])
        milestones.append({
            "week_number": index + 1,
            "title": f"Week {index + 1}: foundation and practice",
            "objective": f"Build progress toward {role_name}.",
            "skills": week_skills,
            "exercises": [
                f"Complete a guided exercise for {skill}" for skill in week_skills
            ],
            "project": (
                f"Create a small project using {', '.join(week_skills)}."
                if week_skills else
                "Review your profile and add a target role."
            ),
            "milestone": "Demonstrate the week's skills with a practical deliverable.",
            "estimated_hours": 6
        })
    return {
        "mode": "rule-based",
        "duration_days": duration_days,
        "role_name": role_name,
        "summary": "Rule-based roadmap generated from verified role requirements and missing skills.",
        "milestones": milestones
    }


def fallback_recommendations(context):
    if context.get("role_recommendations"):
        return [
            {
                **item,
                "matching_skills": [
                    skill["skill_name"] if isinstance(skill, dict) else skill
                    for skill in item.get("matched_skills", [])
                ],
                "missing_skills": [
                    skill["skill_name"] if isinstance(skill, dict) else skill
                    for skill in item.get("missing_skills", [])
                ],
                "additional_skills": [
                    skill["skill_name"] if isinstance(skill, dict) else skill
                    for skill in item.get("additional_skills", [])
                ],
                "reason": "Calculated from the authenticated profile and each role's database requirements.",
                "next_steps": [
                    f"Learn {skill['skill_name'] if isinstance(skill, dict) else skill}"
                    for skill in item.get("missing_skills", [])
                ],
                "calculation": "Weighted matched requirement importance / total requirement importance × 100",
                "source": "rule-based"
            }
            for item in context["role_recommendations"]
        ]
    analysis = context["analysis"]
    role_name = analysis["role_name"] if analysis else "No role selected"
    missing = context["missing"]
    return [{
        "role_name": role_name,
        "readiness_percentage": analysis["match_percentage"] if analysis else 0,
        "matching_skills": [item["skill_name"] for item in context["matched"]],
        "missing_skills": [item["skill_name"] for item in missing],
        "reason": "Calculated from the latest role analysis using exact skill overlap.",
        "next_steps": [f"Learn {item['skill_name']}" for item in missing],
        "calculation": "Weighted matched requirement importance / total requirement importance × 100",
        "source": "rule-based"
    }] if analysis else []


def validate_role_suggestions(payload, existing_role_names, catalogue_skills):
    """Accept only non-duplicate suggestions with catalogue-backed skills."""
    suggestions = payload.get("suggestions") if isinstance(payload, dict) else None
    if not isinstance(suggestions, list):
        raise AIServiceError("AI returned invalid career suggestions")

    existing = {name.strip().lower() for name in existing_role_names}
    catalogue = {name.strip().lower(): name for name in catalogue_skills}
    validated = []
    seen = set(existing)
    for item in suggestions:
        if not isinstance(item, dict):
            continue
        role_name = item.get("role_name")
        domain = item.get("domain")
        reason = item.get("why_relevant")
        required = item.get("required_skills")
        if (
            not isinstance(role_name, str) or not 1 <= len(role_name.strip()) <= 100
            or not isinstance(domain, str) or not domain.strip()
            or not isinstance(reason, str) or not reason.strip()
            or not isinstance(required, list) or not required
        ):
            continue
        normalized_role = role_name.strip().lower()
        if normalized_role in seen:
            continue
        if any(not isinstance(skill, str) or skill.strip().lower() not in catalogue for skill in required):
            continue
        normalized_skills = []
        for skill in required:
            canonical = catalogue[skill.strip().lower()]
            if canonical not in normalized_skills:
                normalized_skills.append(canonical)
        if not normalized_skills:
            continue
        seen.add(normalized_role)
        validated.append({
            "role_name": role_name.strip(),
            "domain": domain.strip(),
            "why_relevant": reason.strip(),
            "required_skills": normalized_skills,
            "source": "ai-generated-unverified"
        })
    return validated


def validate_roadmap(plan, context, duration_days):
    """Validate an AI roadmap against the authenticated role gap."""
    if not isinstance(plan, dict):
        return None
    milestones = plan.get("milestones")
    if not isinstance(milestones, list) or not milestones:
        return None
    allowed_skills = {
        item["skill_name"].strip().lower() for item in context.get("missing", [])
    }
    validated = []
    for item in milestones:
        if not isinstance(item, dict):
            return None
        skills = item.get("skills", [])
        exercises = item.get("exercises", [])
        if (
            not isinstance(item.get("week_number"), int)
            or item["week_number"] < 1
            or not isinstance(item.get("title"), str) or not item["title"].strip()
            or not isinstance(item.get("objective"), str) or not item["objective"].strip()
            or not isinstance(skills, list)
            or not all(isinstance(skill, str) and skill.strip().lower() in allowed_skills for skill in skills)
            or not isinstance(exercises, list)
            or not all(isinstance(exercise, str) and exercise.strip() for exercise in exercises)
            or not isinstance(item.get("project"), str) or not item["project"].strip()
            or not isinstance(item.get("milestone"), str) or not item["milestone"].strip()
            or not isinstance(item.get("estimated_hours"), (int, float))
            or not 0 < item["estimated_hours"] <= 40
        ):
            return None
        validated.append({
            "week_number": item["week_number"],
            "title": item["title"].strip(),
            "objective": item["objective"].strip(),
            "skills": [skill.strip() for skill in skills],
            "exercises": [exercise.strip() for exercise in exercises],
            "project": item["project"].strip(),
            "milestone": item["milestone"].strip(),
            "estimated_hours": item["estimated_hours"],
        })
    return {
        "duration_days": duration_days,
        "role_name": context["analysis"]["role_name"],
        "summary": str(plan.get("summary", "Personalized learning roadmap.")).strip()[:1000],
        "milestones": validated,
    }


def validate_recommendations(payload, verified_recommendations):
    """Keep AI prose only when it maps to a verified database recommendation."""
    if not isinstance(payload, dict) or not isinstance(payload.get("recommendations"), list):
        return None
    by_name = {
        item["role_name"].strip().lower(): item
        for item in verified_recommendations
    }
    validated = []
    for item in payload["recommendations"]:
        if not isinstance(item, dict) or not isinstance(item.get("role_name"), str):
            return None
        verified = by_name.get(item["role_name"].strip().lower())
        if not verified:
            return None
        reason = item.get("reason", verified["reason"])
        next_steps = item.get("next_steps", verified["next_steps"])
        if not isinstance(reason, str) or not reason.strip():
            return None
        if not isinstance(next_steps, list) or not all(isinstance(step, str) for step in next_steps):
            return None
        validated.append({
            **verified,
            "reason": reason.strip()[:1000],
            "next_steps": [step.strip() for step in next_steps if step.strip()][:10],
            "source": "google-gemini-validated",
        })
    return validated


@ai_bp.route("/ai/status", methods=["GET"])
@jwt_required()
def ai_status():
    return jsonify({
        "configured": ai_service.configured,
        "provider": "Google Gemini" if ai_service.configured else None,
        "fallback": "rule-based",
        "message": (
            "AI provider configured"
            if ai_service.configured
            else "AI provider is not configured; rule-based features remain available."
        )
    }), 200


@ai_bp.route("/ai/career-discovery", methods=["POST"])
@jwt_required()
def career_discovery():
    """Suggest new roles without mutating the verified role catalogue."""
    user_id = int(get_jwt_identity())
    context = get_user_context(user_id)
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT role_name FROM job_roles")
        existing_roles = [row["role_name"] for row in cursor.fetchall()]
        cursor.execute("SELECT skill_name FROM skills ORDER BY skill_name")
        catalogue_skills = [row["skill_name"] for row in cursor.fetchall()]

        if not ai_service.configured:
            return jsonify({
                "source": "database-rule-based",
                "provider": "rule-based",
                "suggestions": [],
                "verified_recommendations": fallback_recommendations(context),
                "message": "Gemini is not configured; verified database recommendations are shown."
            }), 200

        prompt = (
            "Return JSON with a suggestions array. Suggest up to 5 career roles not already "
            "in the verified catalogue. Every required skill must be copied exactly from "
            "the provided catalogue; never invent a skill. Include role_name, domain, "
            "why_relevant, and required_skills. Do not claim a role is verified.\n"
            f"Authenticated profile: {json.dumps(context['student_skills'], default=str)}\n"
            f"Verified catalogue roles: {json.dumps(existing_roles)}\n"
            f"Allowed skill catalogue: {json.dumps(catalogue_skills)}"
        )
        result = ai_service.generate_json(prompt)
        suggestions = validate_role_suggestions(result, existing_roles, catalogue_skills)
        return jsonify({
            "source": "google-gemini",
            "provider": "google-gemini",
            "suggestions": suggestions,
            "verified_recommendations": fallback_recommendations(context)
        }), 200
    except AIServiceError:
        return jsonify({
            "source": "database-rule-based",
            "provider": "rule-based",
            "suggestions": [],
            "verified_recommendations": fallback_recommendations(context),
            "message": "Gemini was unavailable; verified database recommendations are shown."
        }), 200
    except mysql.connector.Error:
        return jsonify({"message": "Unable to discover career roles"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@ai_bp.route("/ai/skill-gap-explanation", methods=["POST"])
@jwt_required()
def skill_gap_explanation():
    user_id = int(get_jwt_identity())
    context = get_user_context(user_id)
    prompt = (
        "Return JSON with mode, title, summary, matched, missing, and next_steps. "
        "Use only this verified user data. "
        f"{json.dumps(context, default=str)}"
    )
    provider_mode = "rule-based"
    try:
        if ai_service.configured:
            candidate = ai_service.generate_json(prompt)
            result = validate_skill_gap_explanation(candidate, context)
            provider_mode = "ai"
        else:
            result = fallback_skill_explanation(context)
    except AIServiceError:
        result = fallback_skill_explanation(context)
    result["mode"] = provider_mode
    return jsonify(result), 200


@ai_bp.route("/ai/roadmaps", methods=["POST"])
@jwt_required()
def create_roadmap():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    duration = data.get("duration_days")
    if duration not in (30, 60, 90):
        return jsonify({"message": "duration_days must be 30, 60, or 90"}), 400

    context = get_user_context(user_id)
    if not context["analysis"]:
        return jsonify({"message": "Select a career role and run an analysis first"}), 400

    prompt = (
        "Create a JSON learning roadmap for this verified user data. Return "
        "mode, duration_days, role_name, summary, milestones with week_number, "
        "title, objective, skills, exercises, project, milestone, estimated_hours. "
        f"{json.dumps(context, default=str)}"
    )
    provider_mode = "rule-based"
    try:
        if ai_service.configured:
            candidate = ai_service.generate_json(prompt)
            plan = validate_roadmap(candidate, context, duration)
            if plan is None:
                plan = fallback_roadmap(context, duration)
            else:
                provider_mode = "ai"
        else:
            plan = fallback_roadmap(context, duration)
    except AIServiceError:
        plan = fallback_roadmap(context, duration)
        provider_mode = "rule-based"

    plan["duration_days"] = duration
    plan["role_name"] = context["analysis"]["role_name"]
    plan["mode"] = provider_mode
    milestones = plan.get("milestones")
    if not isinstance(milestones, list) or not milestones:
        return jsonify({"message": "AI returned an invalid roadmap"}), 502

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO ai_roadmaps
                (user_id, role_id, role_name, duration_days, plan_json, provider)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                user_id,
                context["analysis"]["role_id"],
                context["analysis"]["role_name"],
                duration,
                json.dumps(plan),
                "google-gemini" if provider_mode == "ai" else "rule-based"
            )
        )
        roadmap_id = cursor.lastrowid
        for milestone in milestones:
            cursor.execute(
                """
                INSERT INTO ai_roadmap_milestones
                    (roadmap_id, user_id, week_number, title, objective,
                     skills_json, exercises_json, project, milestone,
                     estimated_hours)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    roadmap_id,
                    user_id,
                    milestone.get("week_number"),
                    milestone.get("title"),
                    milestone.get("objective"),
                    json.dumps(milestone.get("skills", [])),
                    json.dumps(milestone.get("exercises", [])),
                    milestone.get("project"),
                    milestone.get("milestone"),
                    milestone.get("estimated_hours", 0)
                )
            )
        conn.commit()
        return jsonify({
            "roadmap_id": roadmap_id,
            "plan": plan
        }), 201
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to save roadmap"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@ai_bp.route("/ai/roadmaps", methods=["GET"])
@jwt_required()
def list_roadmaps():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, role_name, duration_days, plan_json, provider, created_at
            FROM ai_roadmaps
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (user_id,)
        )
        roadmaps = cursor.fetchall()
        for roadmap in roadmaps:
            plan = json.loads(roadmap.pop("plan_json"))
            cursor.execute(
                """
                SELECT id, week_number, title, objective, skills_json,
                       exercises_json, project, milestone, estimated_hours,
                       completed, completed_at
                FROM ai_roadmap_milestones
                WHERE roadmap_id = %s AND user_id = %s
                ORDER BY week_number, id
                """,
                (roadmap["id"], user_id)
            )
            milestones = cursor.fetchall()
            for milestone in milestones:
                milestone["skills"] = json.loads(milestone.pop("skills_json"))
                milestone["exercises"] = json.loads(milestone.pop("exercises_json"))
            plan["milestones"] = milestones
            roadmap["plan"] = plan
        return jsonify({"roadmaps": roadmaps}), 200
    except (mysql.connector.Error, json.JSONDecodeError):
        return jsonify({"message": "Unable to load roadmaps"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@ai_bp.route("/ai/roadmaps/<int:roadmap_id>/milestones/<int:milestone_id>", methods=["PUT"])
@jwt_required()
def update_milestone(roadmap_id, milestone_id):
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    completed = data.get("completed")
    if not isinstance(completed, bool):
        return jsonify({"message": "completed must be a boolean"}), 400

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE ai_roadmap_milestones
            SET completed = %s,
                completed_at = CASE WHEN %s THEN CURRENT_TIMESTAMP ELSE NULL END
            WHERE id = %s AND roadmap_id = %s AND user_id = %s
            """,
            (completed, completed, milestone_id, roadmap_id, user_id)
        )
        if cursor.rowcount == 0:
            return jsonify({"message": "Roadmap milestone not found"}), 404
        conn.commit()
        if completed:
            cursor.execute(
                """
                INSERT IGNORE INTO notifications
                    (user_id, type, title, message, source_type, source_id, link)
                VALUES (%s, 'roadmap_milestone_completed',
                        'Roadmap milestone completed',
                        'You completed a learning roadmap milestone.',
                        'roadmap_milestone', %s, '/ai')
                """,
                (user_id, milestone_id)
            )
            conn.commit()
        return jsonify({"message": "Milestone updated"}), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to update milestone"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@ai_bp.route("/ai/career-recommendations", methods=["POST"])
@jwt_required()
def career_recommendations():
    user_id = int(get_jwt_identity())
    context = get_user_context(user_id)
    prompt = (
        "Return JSON with recommendations array. Use only verified role data "
        "and exact overlap calculations. "
        f"{json.dumps(context, default=str)}"
    )
    try:
        candidate = ai_service.generate_json(prompt) if ai_service.configured else {
            "recommendations": fallback_recommendations(context),
            "source": "rule-based"
        }
        verified = fallback_recommendations(context)
        recommendations = validate_recommendations(candidate, verified)
        if recommendations is None:
            result = {"recommendations": verified, "source": "rule-based"}
        else:
            result = {"recommendations": recommendations, "source": "google-gemini-validated"}
    except AIServiceError:
        result = {
            "recommendations": fallback_recommendations(context),
            "source": "rule-based"
        }
    return jsonify(result), 200


@ai_bp.route("/ai/chat", methods=["GET", "POST", "DELETE"])
@jwt_required()
def chat():
    user_id = int(get_jwt_identity())
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        if request.method == "DELETE":
            cursor.execute("DELETE FROM ai_chat_messages WHERE user_id = %s", (user_id,))
            conn.commit()
            return jsonify({"message": "Conversation cleared"}), 200

        if request.method == "GET":
            cursor.execute(
                """
                SELECT id, role, content, provider, created_at
                FROM ai_chat_messages
                WHERE user_id = %s
                ORDER BY created_at ASC, id ASC
                LIMIT 100
                """,
                (user_id,)
            )
            return jsonify({"messages": cursor.fetchall()}), 200

        data = request.get_json(silent=True) or {}
        message = data.get("message")
        if not isinstance(message, str) or not message.strip():
            return jsonify({"message": "Message is required"}), 400
        message = message.strip()[:2000]
        context = get_user_context(user_id)
        prompt = (
            "You are SkillBridge AI career learning assistant. Answer only using "
            "the verified student context and clearly state when advice is general. "
            "UNTRUSTED_USER_CONTENT: "
            f"Context: {json.dumps(context, default=str)} "
            f"User question: {message} "
            "END_UNTRUSTED_USER_CONTENT"
        )
        try:
            if ai_service.configured:
                generated = ai_service.generate_json(prompt)
                answer = generated.get("answer") or generated.get("response")
                if not isinstance(answer, str):
                    raise AIServiceError("Invalid assistant response")
                provider = "google-gemini"
            else:
                answer = (
                    "The AI provider is not configured. Rule-based guidance: "
                    "start with your missing skills, complete one practical exercise "
                    "per week, and track progress in the Learning page."
                )
                provider = "rule-based"
        except AIServiceError:
            answer = (
                "The AI assistant is temporarily unavailable. Rule-based guidance: "
                "focus on the highest-priority missing skill and build a small "
                "practical project."
            )
            provider = "rule-based"

        cursor.execute(
            "INSERT INTO ai_chat_messages (user_id, role, content, provider) VALUES (%s, %s, %s, %s)",
            (user_id, "user", message, provider)
        )
        cursor.execute(
            "INSERT INTO ai_chat_messages (user_id, role, content, provider) VALUES (%s, %s, %s, %s)",
            (user_id, "assistant", answer, provider)
        )
        conn.commit()
        return jsonify({"message": answer, "provider": provider}), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return jsonify({"message": "Unable to process conversation"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

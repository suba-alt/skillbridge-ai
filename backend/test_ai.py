import unittest
from unittest.mock import MagicMock, patch

from app import app
from services.ai_service import AIServiceError
from routes.ai import (
    validate_role_suggestions,
    validate_roadmap,
    validate_recommendations,
    validate_skill_gap_explanation,
)


class AIPhase3TestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def auth_headers(self):
        from flask_jwt_extended import create_access_token
        with app.app_context():
            token = create_access_token(identity="1")
        return {"Authorization": f"Bearer {token}"}

    def explanation_context(self):
        return {
            "matched": [{"skill_name": "Python"}],
            "missing": [{"skill_name": "SQL"}],
            "additional": [{"skill_name": "Communication"}],
        }

    def valid_explanation(self):
        return {
            "mode": "ai",
            "title": "Skill gap",
            "summary": "Python is matched and SQL is the next gap.",
            "matched": [{"skill": "Python", "explanation": "Already in the profile."}],
            "missing": [{
                "skill": "SQL",
                "why_it_matters": "It is required for the target role.",
                "priority": "High",
            }],
            "additional": [{
                "skill": "Communication",
                "explanation": "Useful beyond the selected role requirements.",
            }],
            "next_steps": ["Practice SQL query design."],
        }

    def test_skill_gap_explanation_accepts_valid_schema(self):
        result = validate_skill_gap_explanation(
            self.valid_explanation(), self.explanation_context()
        )
        self.assertEqual(result["missing"][0]["skill"], "SQL")

    def test_skill_gap_explanation_rejects_missing_fields(self):
        payload = self.valid_explanation()
        del payload["summary"]
        with self.assertRaises(AIServiceError):
            validate_skill_gap_explanation(payload, self.explanation_context())

    def test_skill_gap_explanation_rejects_invalid_types(self):
        payload = self.valid_explanation()
        payload["next_steps"] = "not a list"
        with self.assertRaises(AIServiceError):
            validate_skill_gap_explanation(payload, self.explanation_context())

    def test_skill_gap_explanation_rejects_unexpected_fields(self):
        payload = self.valid_explanation()
        payload["untrusted_field"] = "ignore me"
        with self.assertRaises(AIServiceError):
            validate_skill_gap_explanation(payload, self.explanation_context())

    def test_skill_gap_explanation_rejects_malformed_provider_payload(self):
        with self.assertRaises(AIServiceError):
            validate_skill_gap_explanation("{not-json}", self.explanation_context())

    def test_role_discovery_rejects_duplicate_and_unknown_requirements(self):
        payload = {
            "suggestions": [
                {
                    "role_name": "Python Developer",
                    "domain": "Software Development",
                    "why_relevant": "Already verified",
                    "required_skills": ["Python"]
                },
                {
                    "role_name": "New AI Role",
                    "domain": "Artificial Intelligence",
                    "why_relevant": "Profile overlap",
                    "required_skills": ["Invented Skill"]
                },
                {
                    "role_name": "Verified New Role",
                    "domain": "Artificial Intelligence",
                    "why_relevant": "Profile overlap",
                    "required_skills": ["Python"]
                }
            ]
        }
        suggestions = validate_role_suggestions(
            payload,
            ["Python Developer"],
            ["Python"]
        )
        self.assertEqual([item["role_name"] for item in suggestions], ["Verified New Role"])
        self.assertEqual(suggestions[0]["source"], "ai-generated-unverified")

    def test_roadmap_validation_rejects_unknown_skills_and_malformed_tasks(self):
        context = {
            "analysis": {"role_name": "Python Developer"},
            "missing": [{"skill_name": "Python"}],
        }
        invalid = {
            "summary": "bad",
            "milestones": [{
                "week_number": 1,
                "title": "Learn",
                "objective": "Practice",
                "skills": ["Invented Skill"],
                "exercises": ["Practice"],
                "project": "Project",
                "milestone": "Done",
                "estimated_hours": 6,
            }],
        }
        self.assertIsNone(validate_roadmap(invalid, context, 30))

    def test_recommendation_validation_requires_verified_roles(self):
        verified = [{
            "role_name": "Python Developer",
            "readiness_percentage": 50,
            "reason": "Database match",
            "next_steps": ["Learn Python"],
        }]
        self.assertIsNone(validate_recommendations({
            "recommendations": [{"role_name": "Invented Role"}]
        }, verified))

    def test_ai_status_requires_authentication(self):
        response = self.client.get("/api/ai/status")
        self.assertIn(response.status_code, (401, 422))

    @patch("routes.ai.ai_service.api_key", None)
    def test_ai_status_reports_rule_based_fallback(self):
        response = self.client.get(
            "/api/ai/status",
            headers=self.auth_headers()
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["configured"])
        self.assertEqual(response.get_json()["fallback"], "rule-based")

    @patch("routes.ai.ai_service.api_key", None)
    @patch("routes.ai.get_user_context")
    def test_skill_gap_explanation_uses_verified_context(
        self,
        get_user_context
    ):
        get_user_context.return_value = {
            "student_skills": [],
            "analysis": {
                "role_name": "Python Developer",
                "match_percentage": 0
            },
            "progress": [],
            "required": [{"skill_id": 1, "skill_name": "Python"}],
            "matched": [],
            "missing": [{"skill_id": 1, "skill_name": "Python"}]
        }

        response = self.client.post(
            "/api/ai/skill-gap-explanation",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["mode"], "rule-based")
        self.assertEqual(payload["missing"][0]["skill"], "Python")

    @patch("routes.ai.ai_service.api_key", "test-key")
    @patch("routes.ai.ai_service.generate_json")
    @patch("routes.ai.get_user_context")
    def test_provider_failure_forces_rule_based_attribution(
        self,
        get_user_context,
        generate_json
    ):
        generate_json.side_effect = AIServiceError("provider unavailable")
        get_user_context.return_value = {
            "student_skills": [],
            "analysis": {
                "role_id": 1,
                "role_name": "Python Developer",
                "match_percentage": 0
            },
            "progress": [],
            "required": [{"skill_id": 1, "skill_name": "Python"}],
            "matched": [],
            "missing": [{"skill_id": 1, "skill_name": "Python"}]
        }

        response = self.client.post(
            "/api/ai/skill-gap-explanation",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["mode"], "rule-based")

    @patch("routes.ai.ai_service.api_key", "test-key")
    @patch("routes.ai.ai_service.generate_json", return_value={"summary": "missing required fields"})
    @patch("routes.ai.get_user_context")
    def test_invalid_skill_gap_provider_output_uses_fallback(
        self,
        get_user_context,
        generate_json,
    ):
        get_user_context.return_value = {
            "student_skills": [],
            "analysis": {"role_name": "Python Developer", "match_percentage": 0},
            "progress": [],
            "required": [{"skill_id": 1, "skill_name": "Python"}],
            "matched": [],
            "missing": [{"skill_id": 1, "skill_name": "Python"}],
            "additional": [],
        }
        response = self.client.post(
            "/api/ai/skill-gap-explanation",
            headers=self.auth_headers(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["mode"], "rule-based")
        self.assertIn("Python", response.get_json()["missing"][0]["skill"])

    @patch("routes.ai.ai_service.api_key", "test-key")
    @patch("routes.ai.ai_service.generate_json")
    @patch("routes.ai.get_user_context")
    def test_ai_service_error_uses_rule_based_fallback(
        self,
        get_user_context,
        generate_json
    ):
        generate_json.side_effect = AIServiceError("provider unavailable")
        get_user_context.return_value = {
            "student_skills": [],
            "analysis": {
                "role_name": "Python Developer",
                "match_percentage": 0
            },
            "progress": [],
            "required": [{"skill_id": 1, "skill_name": "Python"}],
            "matched": [],
            "missing": [{"skill_id": 1, "skill_name": "Python"}]
        }

        response = self.client.post(
            "/api/ai/skill-gap-explanation",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["mode"], "rule-based")

    @patch("routes.ai.get_user_context")
    def test_career_recommendations_require_selected_role(
        self,
        get_user_context
    ):
        get_user_context.return_value = {
            "student_skills": [],
            "analysis": None,
            "progress": [],
            "required": [],
            "matched": [],
            "missing": []
        }

        response = self.client.post(
            "/api/ai/career-recommendations",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["recommendations"], [])

    @patch("routes.ai.get_connection")
    @patch("routes.ai.ai_service.api_key", "test-key")
    @patch("routes.ai.ai_service.generate_json")
    @patch("routes.ai.get_user_context")
    def test_ai_provider_mode_is_used_for_final_attribution(
        self,
        get_user_context,
        generate_json,
        get_connection
    ):
        connection = MagicMock()
        connection.cursor.return_value.lastrowid = 10
        get_connection.return_value = connection
        generate_json.return_value = {
            "mode": "ai",
            "duration_days": 30,
            "role_name": "Python Developer",
            "summary": "AI roadmap",
            "milestones": [{
                "week_number": 1,
                "title": "Week 1",
                "objective": "Learn",
                "skills": ["Python"],
                "exercises": ["Practice"],
                "project": "Project",
                "milestone": "Milestone",
                "estimated_hours": 6
            }]
        }
        get_user_context.return_value = {
            "student_skills": [],
            "analysis": {
                "role_id": 1,
                "role_name": "Python Developer",
                "match_percentage": 0
            },
            "progress": [],
            "required": [{"skill_id": 1, "skill_name": "Python"}],
            "matched": [],
            "missing": [{"skill_id": 1, "skill_name": "Python"}]
        }

        response = self.client.post(
            "/api/ai/roadmaps",
            headers=self.auth_headers(),
            json={"duration_days": 30}
        )

        self.assertEqual(response.status_code, 201)

    @patch("routes.ai.get_connection")
    @patch("routes.ai.ai_service.api_key", None)
    @patch("routes.ai.get_user_context")
    def test_rule_based_provider_mode_is_used_for_final_attribution(
        self,
        get_user_context,
        get_connection
    ):
        connection = MagicMock()
        connection.cursor.return_value.lastrowid = 11
        get_connection.return_value = connection
        get_user_context.return_value = {
            "student_skills": [],
            "analysis": {
                "role_id": 1,
                "role_name": "Python Developer",
                "match_percentage": 0
            },
            "progress": [],
            "required": [{"skill_id": 1, "skill_name": "Python"}],
            "matched": [],
            "missing": [{"skill_id": 1, "skill_name": "Python"}]
        }

        response = self.client.post(
            "/api/ai/roadmaps",
            headers=self.auth_headers(),
            json={"duration_days": 30}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["plan"]["mode"], "rule-based")


if __name__ == "__main__":
    unittest.main()

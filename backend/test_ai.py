import unittest
from unittest.mock import patch

from app import app
from services.ai_service import AIServiceError


class AIPhase3TestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def auth_headers(self):
        from flask_jwt_extended import create_access_token
        with app.app_context():
            token = create_access_token(identity="1")
        return {"Authorization": f"Bearer {token}"}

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


if __name__ == "__main__":
    unittest.main()

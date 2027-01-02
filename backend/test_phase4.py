import unittest
from unittest.mock import patch

from app import app


class Phase4TestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def auth_headers(self):
        from flask_jwt_extended import create_access_token
        with app.app_context():
            token = create_access_token(identity="1")
        return {"Authorization": f"Bearer {token}"}

    def test_career_comparison_requires_authentication(self):
        response = self.client.post("/api/career/compare", json={"role_ids": [1, 2]})
        self.assertIn(response.status_code, (401, 422))

    def test_career_recommendations_requires_authentication(self):
        response = self.client.get("/api/career/recommendations")
        self.assertIn(response.status_code, (401, 422))

    def test_career_comparison_validates_role_count(self):
        response = self.client.post(
            "/api/career/compare",
            headers=self.auth_headers(),
            json={"role_ids": [1]}
        )
        self.assertEqual(response.status_code, 400)

    def test_career_comparison_rejects_duplicate_roles(self):
        response = self.client.post(
            "/api/career/compare",
            headers=self.auth_headers(),
            json={"role_ids": [1, 1]}
        )
        self.assertEqual(response.status_code, 400)

    def test_interview_session_requires_authentication(self):
        response = self.client.post("/api/interviews/sessions", json={
            "role_id": 1,
            "difficulty": "Beginner",
            "category": "Technical"
        })
        self.assertIn(response.status_code, (401, 422))

    def test_interview_session_validates_input(self):
        response = self.client.post(
            "/api/interviews/sessions",
            headers=self.auth_headers(),
            json={
                "role_id": 0,
                "difficulty": "Expert",
                "category": "Unknown"
            }
        )
        self.assertEqual(response.status_code, 400)

    def test_interview_history_requires_authentication(self):
        response = self.client.get("/api/interviews/sessions")
        self.assertIn(response.status_code, (401, 422))

    @patch("routes.career.get_comparison")
    def test_career_comparison_returns_deterministic_readiness(
        self,
        get_comparison
    ):
        get_comparison.return_value = [{
            "id": 1,
            "role_name": "Python Developer",
            "description": "Backend role",
            "required_skills": [
                {"skill_id": 1, "skill_name": "Python"}
            ],
            "matched_skills": [
                {"skill_id": 1, "skill_name": "Python", "proficiency_level": "Advanced"}
            ],
            "missing_skills": [],
            "readiness_percentage": 100,
            "required_count": 1,
            "matched_count": 1,
            "missing_count": 0,
            "recommended_priorities": []
        }, {
            "id": 2,
            "role_name": "Data Analyst",
            "description": "Analytics role",
            "required_skills": [
                {"skill_id": 2, "skill_name": "SQL"}
            ],
            "matched_skills": [],
            "missing_skills": [
                {"skill_id": 2, "skill_name": "SQL"}
            ],
            "readiness_percentage": 0,
            "required_count": 1,
            "matched_count": 0,
            "missing_count": 1,
            "recommended_priorities": ["SQL"]
        }]

        response = self.client.post(
            "/api/career/compare",
            headers=self.auth_headers(),
            json={"role_ids": [1, 2]}
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["comparisons"][0]["readiness_percentage"], 100)
        self.assertEqual(payload["calculation"], "Matched required skills / total required skills × 100")


if __name__ == "__main__":
    unittest.main()

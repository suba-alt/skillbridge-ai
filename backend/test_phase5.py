import unittest
from unittest.mock import patch

from app import app


class Phase5TestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def auth_headers(self):
        from flask_jwt_extended import create_access_token
        with app.app_context():
            token = create_access_token(identity="1")
        return {"Authorization": f"Bearer {token}"}

    def test_profile_requires_authentication(self):
        response = self.client.get("/api/product/profile")
        self.assertIn(response.status_code, (401, 422))

    def test_achievements_require_authentication(self):
        response = self.client.get("/api/product/achievements")
        self.assertIn(response.status_code, (401, 422))

    def test_weekly_goals_require_authentication(self):
        response = self.client.get("/api/product/weekly-goals")
        self.assertIn(response.status_code, (401, 422))

    def test_streak_requires_authentication(self):
        response = self.client.get("/api/product/streak")
        self.assertIn(response.status_code, (401, 422))

    def test_profile_update_validates_career_interests(self):
        response = self.client.put(
            "/api/product/profile",
            headers=self.auth_headers(),
            json={"career_interests": "x" * 501}
        )
        self.assertEqual(response.status_code, 400)

    def test_weekly_goal_validates_target_hours(self):
        response = self.client.post(
            "/api/product/weekly-goals",
            headers=self.auth_headers(),
            json={"target_hours": 0, "skill_ids": []}
        )
        self.assertEqual(response.status_code, 400)

    def test_activity_validates_duration(self):
        response = self.client.post(
            "/api/product/activity",
            headers=self.auth_headers(),
            json={
                "activity_type": "Learning",
                "duration_hours": 25,
                "source_type": "manual"
            }
        )
        self.assertEqual(response.status_code, 400)

    def test_notifications_require_authentication(self):
        response = self.client.get("/api/product/notifications")
        self.assertIn(response.status_code, (401, 422))

    def test_cors_allows_live_frontend_origin(self):
        response = self.client.options(
            "/api/health",
            headers={
                "Origin": "https://skillbridge-ai-1-sirx.onrender.com",
                "Access-Control-Request-Method": "GET"
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "https://skillbridge-ai-1-sirx.onrender.com"
        )


if __name__ == "__main__":
    unittest.main()

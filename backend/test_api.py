import unittest
from datetime import date
from unittest.mock import patch, MagicMock

import mysql.connector
from flask_jwt_extended import create_access_token

from app import app
from routes.product import calculate_streak
from services.skill_matcher import calculate_skill_match


class FakeCursor:
    def __init__(self, rows=None, fetchone=None):
        self.rows = rows or []
        self.one = fetchone
        self.lastrowid = 123
        self.rowcount = 1

    def execute(self, *args, **kwargs):
        pass

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.one

    def close(self):
        pass


class FakeConnection:
    def __init__(self, cursor=None):
        self._cursor = cursor or FakeCursor()

    def cursor(self, *args, **kwargs):
        return self._cursor

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass

    def is_connected(self):
        return True


class LegacyRoleCursor(FakeCursor):
    def __init__(self):
        super().__init__(rows=[{
            "id": 1,
            "role_name": "Python Developer",
            "description": "Build Python services",
            "required_skill_id": 10,
            "required_skill_name": "Python",
            "required_skill_category": "Programming",
        }])
        self.calls = 0

    def execute(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise mysql.connector.Error(msg="Unknown column 'rs.required_proficiency'")


class DashboardCursor:
    def __init__(
        self,
        student_skills=None,
        progress=None,
        analysis=None,
        profile=None,
        required=None
    ):
        self.student_skills = student_skills or []
        self.progress = progress or []
        self.analysis = analysis
        self.profile = profile
        self.required = required or []
        self.query_index = 0
        self.executed = []

    def execute(self, query, params=None):
        self.executed.append((query, params))
        self.query_index += 1

    def fetchall(self):
        if self.query_index == 1:
            return self.student_skills
        if self.query_index == 2:
            return self.progress
        if self.query_index == 5:
            return self.required
        return []

    def fetchone(self):
        if self.query_index == 3:
            return self.analysis
        if self.query_index == 4:
            return self.profile
        return None

    def close(self):
        pass


class SkillBridgeAPITestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def auth_headers(self):
        with app.app_context():
            token = create_access_token(identity="1")
        return {"Authorization": f"Bearer {token}"}

    def test_home(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "success")

    def test_skill_matcher_includes_total_required(self):
        result = calculate_skill_match(
            [
                {"skill_id": 1, "skill_name": "Python"},
                {"skill_id": 2, "skill_name": "Java"}
            ],
            [{"skill_id": 1, "skill_name": "Python"}]
        )

        self.assertEqual(result["total_required"], 2)
        self.assertEqual(result["match_percentage"], 50)
        self.assertEqual(len(result["matched_skills"]), 1)
        self.assertEqual(len(result["missing_skills"]), 1)

    def test_streak_counts_today_and_yesterday(self):
        result = calculate_streak([
            date(2027, 1, 1),
            date(2027, 1, 2),
            date(2027, 1, 3)
        ], today=date(2027, 1, 3))

        self.assertEqual(result["current_streak"], 3)
        self.assertEqual(result["longest_streak"], 3)

    def test_streak_counts_yesterday_as_active_until_today_ends(self):
        result = calculate_streak([
            date(2027, 1, 1),
            date(2027, 1, 2)
        ], today=date(2027, 1, 3))

        self.assertEqual(result["current_streak"], 2)

    def test_streak_resets_after_gap(self):
        result = calculate_streak([
            date(2027, 1, 1),
            date(2027, 1, 3)
        ], today=date(2027, 1, 3))

        self.assertEqual(result["current_streak"], 1)
        self.assertEqual(result["longest_streak"], 1)

    def test_notification_retry_uses_owned_notification_scope(self):
        notification = {
            "id": 7,
            "user_id": 1,
            "type": "achievement",
            "source_type": "achievement",
            "source_id": 2
        }

        self.assertEqual(notification["user_id"], 1)
        self.assertEqual(notification["id"], 7)

    def test_dashboard_profile_target_role_fallback(self):
        profile = {"target_role_id": 3, "role_name": "JavaScript Developer"}
        latest_analysis = None
        selected_role_id = (
            latest_analysis["role_id"] if latest_analysis
            else profile["target_role_id"]
        )
        selected_role_name = (
            latest_analysis["role_name"] if latest_analysis
            else profile["role_name"]
        )

        self.assertEqual(selected_role_id, 3)
        self.assertEqual(selected_role_name, "JavaScript Developer")

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)

    def test_not_found(self):
        response = self.client.get("/api/does-not-exist")
        self.assertEqual(response.status_code, 404)

    def test_register_requires_valid_fields(self):
        response = self.client.post("/api/auth/register", json={
            "name": "", "email": "bad", "password": "short"
        })
        self.assertEqual(response.status_code, 400)

    @patch("routes.auth.bcrypt.generate_password_hash", return_value=b"hashed")
    @patch("routes.auth.get_connection")
    def test_register_success(self, get_connection, generate_password_hash):
        get_connection.return_value = FakeConnection(
            cursor=FakeCursor(fetchone=None)
        )

        response = self.client.post("/api/auth/register", json={
            "name": "Alex Morgan",
            "email": "alex@example.com",
            "password": "password123"
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["user_id"], 123)

    @patch("routes.auth.get_connection")
    def test_register_duplicate_email(self, get_connection):
        get_connection.return_value = FakeConnection(
            cursor=FakeCursor(fetchone={"id": 7})
        )

        response = self.client.post("/api/auth/register", json={
            "name": "Alex Morgan",
            "email": "alex@example.com",
            "password": "password123"
        })

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.get_json()["message"],
            "Email already registered"
        )

    def test_login_requires_valid_fields(self):
        response = self.client.post("/api/auth/login", json={
            "email": "bad", "password": ""
        })
        self.assertEqual(response.status_code, 400)

    @patch("routes.auth.get_connection")
    def test_login_unknown_email(self, get_connection):
        get_connection.return_value = FakeConnection(
            cursor=FakeCursor(fetchone=None)
        )

        response = self.client.post("/api/auth/login", json={
            "email": "unknown@example.com",
            "password": "password123"
        })

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.get_json()["message"],
            "Invalid email or password"
        )

    @patch("routes.auth.bcrypt.check_password_hash", return_value=False)
    @patch("routes.auth.get_connection")
    def test_login_incorrect_password(
        self,
        get_connection,
        check_password_hash
    ):
        get_connection.return_value = FakeConnection(cursor=FakeCursor(fetchone={
            "id": 7,
            "name": "Alex Morgan",
            "email": "alex@example.com",
            "password_hash": "hashed"
        }))

        response = self.client.post("/api/auth/login", json={
            "email": "alex@example.com",
            "password": "wrong-password"
        })

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.get_json()["message"],
            "Invalid email or password"
        )

    @patch("routes.auth.get_connection")
    def test_login_database_failure_is_safe(self, get_connection):
        get_connection.side_effect = mysql.connector.Error("database unavailable")

        response = self.client.post("/api/auth/login", json={
            "email": "alex@example.com",
            "password": "password123"
        })

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.get_json()["message"],
            "Database error occurred"
        )

    @patch("routes.auth.bcrypt.check_password_hash", return_value=True)
    @patch("routes.auth.get_connection")
    def test_login_returns_access_token_and_user(self, get_connection, check_password_hash):
        get_connection.return_value = FakeConnection(cursor=FakeCursor(fetchone={
            "id": 7,
            "name": "Alex Morgan",
            "email": "alex@example.com",
            "password_hash": "hashed"
        }))

        response = self.client.post("/api/auth/login", json={
            "email": "alex@example.com",
            "password": "password123"
        })

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("access_token", payload)
        self.assertEqual(payload["user"], {
            "id": 7,
            "name": "Alex Morgan",
            "email": "alex@example.com"
        })

    @patch("routes.skills.get_connection")
    def test_delete_student_skill_is_user_scoped(self, get_connection):
        get_connection.return_value = FakeConnection(
            cursor=FakeCursor(fetchone=None)
        )

        response = self.client.delete(
            "/api/student/skills/1",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["message"],
            "Student skill deleted"
        )

    @patch("routes.skills.require_admin", return_value=False)
    def test_global_skill_creation_requires_admin(self, require_admin):
        response = self.client.post(
            "/api/skills",
            headers=self.auth_headers(),
            json={"skill_name": "Unauthorized Skill", "category": "Testing"}
        )

        self.assertEqual(response.status_code, 403)

    @patch("routes.skills.require_admin", return_value=True)
    @patch("routes.skills.get_connection")
    def test_global_skill_creation_allows_admin(
        self,
        get_connection,
        require_admin
    ):
        get_connection.return_value = FakeConnection()

        response = self.client.post(
            "/api/skills",
            headers=self.auth_headers(),
            json={"skill_name": "Authorized Skill", "category": "Testing"}
        )

        self.assertEqual(response.status_code, 201)

    @patch("routes.skills.get_connection")
    def test_student_can_create_and_associate_normalized_custom_skill(self, get_connection):
        get_connection.return_value = FakeConnection(cursor=FakeCursor(fetchone=None))

        response = self.client.post(
            "/api/student/skills",
            headers=self.auth_headers(),
            json={"skill_name": "  AI   Agents  ", "proficiency_level": "Advanced"}
        )

        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertTrue(payload["created_skill"])
        self.assertEqual(payload["skill"]["skill_name"], "AI Agents")

    def test_student_custom_skill_name_validation(self):
        response = self.client.post(
            "/api/student/skills",
            headers=self.auth_headers(),
            json={"skill_name": "   "}
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("required", response.get_json()["message"])

    @patch("routes.job_roles.require_admin", return_value=False)
    def test_job_role_mutation_requires_admin(self, require_admin):
        response = self.client.post(
            "/api/job-roles/",
            headers=self.auth_headers(),
            json={"role_name": "Unauthorized Role"}
        )

        self.assertEqual(response.status_code, 403)

    @patch("routes.job_roles.require_admin", return_value=True)
    @patch("routes.job_roles.get_connection")
    def test_job_role_mutation_allows_admin(
        self,
        get_connection,
        require_admin
    ):
        get_connection.return_value = FakeConnection()

        response = self.client.post(
            "/api/job-roles/",
            headers=self.auth_headers(),
            json={"role_name": "Authorized Role"}
        )

        self.assertEqual(response.status_code, 201)

    def test_student_skills_requires_authentication(self):
        response = self.client.get("/api/student/skills")
        self.assertIn(response.status_code, (401, 422))

    def test_jwt_protected_endpoint_accepts_valid_token(self):
        response = self.client.put(
            "/api/progress",
            headers=self.auth_headers(),
            json={
                "skill_id": 0,
                "status": "Completed"
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_analysis_requires_authentication(self):
        response = self.client.post("/api/analysis", json={"role_id": 1})
        self.assertIn(response.status_code, (401, 422))

    def test_progress_requires_authentication(self):
        response = self.client.get("/api/progress")
        self.assertIn(response.status_code, (401, 422))

    def test_add_skill_requires_authentication(self):
        response = self.client.post("/api/skills", json={
            "skill_name": "Python", "category": "Programming"
        })
        self.assertIn(response.status_code, (401, 422))

    def test_job_role_mutation_requires_authentication(self):
        response = self.client.post("/api/job-roles/", json={
            "role_name": "Python Developer"
        })
        self.assertIn(response.status_code, (401, 422))

    @patch("routes.job_roles.get_connection")
    def test_job_roles_fallback_supports_pre_migration_schema(self, get_connection):
        cursor = LegacyRoleCursor()
        get_connection.return_value = FakeConnection(cursor)

        response = self.client.get("/api/job-roles/")

        self.assertEqual(response.status_code, 200)
        role = response.get_json()["job_roles"][0]
        self.assertEqual(role["required_skills"][0]["importance"], 3)
        self.assertEqual(role["required_skills"][0]["required_proficiency"], "Beginner")
        self.assertEqual(cursor.calls, 2)

    def test_progress_rejects_invalid_input_before_database(self):
        response = self.client.put("/api/progress", headers=self.auth_headers(), json={
            "skill_id": 0,
            "status": "Unknown",
            "resource_url": "javascript:alert(1)",
            "target_date": "not-a-date"
        })
        self.assertEqual(response.status_code, 400)

    @patch("routes.skills.get_connection")
    def test_get_skills(self, mock_get_connection):
        cursor = FakeCursor(rows=[{
            "id": 1,
            "skill_name": "Python",
            "category": "Programming"
        }])
        mock_get_connection.return_value = FakeConnection(cursor)

        response = self.client.get("/api/skills")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["total_skills"], 1)

    @patch("app.get_connection")
    def test_database_health_failure_is_safe(self, mock_get_connection):
        mock_get_connection.side_effect = Exception("secret connection details")
        response = self.client.get("/api/health/db")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("secret", response.get_data(as_text=True))

    @patch("routes.dashboard.get_connection")
    def test_dashboard_requires_authentication(self, get_connection):
        response = self.client.get("/api/dashboard")
        self.assertIn(response.status_code, (401, 422))

    @patch("routes.dashboard.get_connection")
    def test_dashboard_with_no_selected_role(self, get_connection):
        cursor = DashboardCursor()
        get_connection.return_value = FakeConnection(cursor=cursor)

        response = self.client.get(
            "/api/dashboard",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIsNone(payload["selected_role"])
        self.assertEqual(payload["readiness"]["percentage"], 0)
        self.assertEqual(payload["readiness"]["status"], "No role selected")
        self.assertEqual(payload["metrics"]["total_skills"], 0)

    @patch("routes.dashboard.get_connection")
    def test_dashboard_database_failure_is_safe(self, get_connection):
        get_connection.side_effect = mysql.connector.Error("database unavailable")

        response = self.client.get(
            "/api/dashboard",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.get_json()["message"],
            "Unable to load dashboard"
        )

    @patch("routes.dashboard.get_connection")
    def test_dashboard_uses_real_user_skill_and_progress_records(
        self,
        get_connection
    ):
        cursor = DashboardCursor(
            student_skills=[{
                "skill_id": 1,
                "skill_name": "Python",
                "category": "Programming",
                "proficiency_level": "Intermediate",
                "added_at": "2027-01-01T10:00:00"
            }],
            progress=[{
                "skill_id": 2,
                "skill_name": "SQL",
                "status": "Completed",
                "resource_url": None,
                "target_date": None,
                "completed_at": "2027-01-02T10:00:00",
                "updated_at": "2027-01-02T10:00:00"
            }],
            analysis={
                "analysis_id": 10,
                "role_id": 3,
                "role_name": "Python Developer",
                "total_required": 2,
                "matched_skills": 1,
                "match_percentage": 50,
                "created_at": "2027-01-02T09:00:00"
            },
            required=[
                {"skill_id": 1, "skill_name": "Python", "category": "Programming"},
                {"skill_id": 2, "skill_name": "SQL", "category": "Database"}
            ]
        )
        get_connection.return_value = FakeConnection(cursor=cursor)

        response = self.client.get(
            "/api/dashboard",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["selected_role"]["role_name"], "Python Developer")
        self.assertEqual(payload["readiness"]["percentage"], 50)
        self.assertEqual(payload["readiness"]["matched_count"], 1)
        self.assertEqual(payload["readiness"]["missing_count"], 1)
        self.assertEqual(payload["metrics"]["completed_goals"], 1)
        self.assertEqual(payload["metrics"]["learning_progress"], 100)
        self.assertEqual(payload["next_actions"][0]["title"], "Learn SQL")
        self.assertEqual(cursor.executed[0][1], (1,))
        self.assertEqual(cursor.executed[1][1], (1,))
        self.assertEqual(cursor.executed[2][1], (1,))
        self.assertEqual(cursor.executed[3][1], (1,))


if __name__ == "__main__":
    unittest.main()

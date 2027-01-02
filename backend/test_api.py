import unittest
from unittest.mock import patch, MagicMock

import mysql.connector
from flask_jwt_extended import create_access_token

from app import app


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


if __name__ == "__main__":
    unittest.main()

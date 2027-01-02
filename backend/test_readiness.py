import unittest

from services.readiness import calculate_readiness


class ReadinessTestCase(unittest.TestCase):
    def setUp(self):
        self.required = [
            {"skill_id": 1, "skill_name": "Python", "importance": 5},
            {"skill_id": 2, "skill_name": "SQL", "importance": 3},
        ]
        self.student = [{"skill_id": 1, "skill_name": "Python", "proficiency_level": "Advanced"}]

    def test_weighted_readiness_is_deterministic(self):
        first = calculate_readiness(self.required, self.student)
        second = calculate_readiness(self.required, self.student)
        self.assertEqual(first, second)
        self.assertEqual(first["match_percentage"], 62.5)

    def test_zero_requirements_are_zero(self):
        result = calculate_readiness([], self.student)
        self.assertEqual(result["match_percentage"], 0)
        self.assertEqual(result["total_required"], 0)


if __name__ == "__main__":
    unittest.main()

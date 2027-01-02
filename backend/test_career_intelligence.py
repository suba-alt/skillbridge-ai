import unittest

from services.career_intelligence import build_role_recommendations


class CatalogueCursor:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, query):
        return None

    def fetchall(self):
        return self.rows


class CareerIntelligenceTestCase(unittest.TestCase):
    def catalogue(self):
        return [
            {
                "role_id": 1, "role_name": "AI Engineer", "domain": "Artificial Intelligence",
                "description": "AI systems", "skill_id": 1, "skill_name": "Python",
                "category": "Programming", "required_proficiency": "Intermediate", "importance": 4
            },
            {
                "role_id": 1, "role_name": "AI Engineer", "domain": "Artificial Intelligence",
                "description": "AI systems", "skill_id": 2, "skill_name": "Machine Learning",
                "category": "Artificial Intelligence", "required_proficiency": "Intermediate", "importance": 5
            },
            {
                "role_id": 2, "role_name": "Frontend Developer", "domain": "Software Development",
                "description": "Web interfaces", "skill_id": 3, "skill_name": "React",
                "category": "Frontend", "required_proficiency": "Intermediate", "importance": 5
            },
            {
                "role_id": 2, "role_name": "Frontend Developer", "domain": "Software Development",
                "description": "Web interfaces", "skill_id": 4, "skill_name": "CSS",
                "category": "Frontend", "required_proficiency": "Beginner", "importance": 3
            }
        ]

    def test_profiles_rank_different_database_roles(self):
        cursor = CatalogueCursor(self.catalogue())
        ai_profile = [{"skill_id": 1, "skill_name": "Python", "proficiency_level": "Advanced"}]
        web_profile = [{"skill_id": 3, "skill_name": "React", "proficiency_level": "Advanced"}]

        ai_results = build_role_recommendations(cursor, ai_profile)
        web_results = build_role_recommendations(cursor, web_profile)

        self.assertEqual(ai_results[0]["role_name"], "AI Engineer")
        self.assertEqual(web_results[0]["role_name"], "Frontend Developer")
        self.assertEqual(ai_results[0]["missing_skills"][0]["skill_name"], "Machine Learning")

    def test_search_and_domain_filter_use_catalogue_metadata(self):
        cursor = CatalogueCursor(self.catalogue())
        results = build_role_recommendations(
            cursor,
            [{"skill_id": 3, "skill_name": "React", "proficiency_level": "Intermediate"}],
            search="front",
            domain="Software Development"
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["role_name"], "Frontend Developer")


if __name__ == "__main__":
    unittest.main()

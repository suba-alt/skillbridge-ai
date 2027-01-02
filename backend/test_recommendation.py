import unittest

from services.recommendation import get_learning_recommendations, is_valid_resource_url


class RecommendationTestCase(unittest.TestCase):
    def test_known_skill_returns_metadata_and_valid_url(self):
        results = get_learning_recommendations([{
            "skill_name": "Python",
            "required_proficiency": "Intermediate"
        }])
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["provider"], "Python.org")
        self.assertEqual(results[0]["difficulty"], "Intermediate")
        self.assertTrue(is_valid_resource_url(results[0]["url"]))
        self.assertEqual(results[0]["source"], "rule-based-verified-resource")

    def test_unknown_skill_is_not_fabricated(self):
        results = get_learning_recommendations([{"skill_name": "Uncatalogued Skill"}])
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["provider"], "Web search")
        self.assertIn("Search verified resources", results[0]["title"])
        self.assertTrue(is_valid_resource_url(results[0]["url"]))


if __name__ == "__main__":
    unittest.main()

import os
import sys
import unittest

# Disable external Gemini calls for fast local testing
os.environ["GEMINI_API_KEY"] = ""

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
if os.path.abspath("backend") not in sys.path:
    sys.path.insert(0, os.path.abspath("backend"))

from services.learning_resources import get_learning_sources_for_skill, clear_resource_cache
from services.skill_taxonomy import build_recommended_skills_response
from services.skill_gap import identify_skill_gaps


class TestMultiLearningResources(unittest.TestCase):

    def setUp(self):
        clear_resource_cache()

    def test_01_html_multiple_resources_and_priority(self):
        """Verify HTML returns multiple relevant resources with MDN prioritized and fallbacks."""
        sources = get_learning_sources_for_skill("HTML")
        self.assertGreaterEqual(len(sources), 3, "Expected at least 3 learning sources for HTML")

        # Official/authoritative MDN documentation prioritized at top
        self.assertIn("developer.mozilla.org", sources[0]["url"])
        self.assertEqual(sources[0]["platform"], "MDN Web Docs")

        # Fallback and community platforms included
        platforms = [s["platform"] for s in sources]
        self.assertIn("W3Schools", platforms)
        self.assertIn("freeCodeCamp", platforms)
        self.assertIn("GeeksforGeeks", platforms)

        # Unique URLs (no duplicates)
        urls = [s["url"].lower().rstrip('/') for s in sources]
        self.assertEqual(len(urls), len(set(urls)), "Duplicate URLs detected for HTML!")

    def test_02_css_multiple_resources_and_priority(self):
        """Verify CSS returns multiple relevant resources with MDN prioritized and fallbacks."""
        sources = get_learning_sources_for_skill("CSS")
        self.assertGreaterEqual(len(sources), 3, "Expected at least 3 learning sources for CSS")

        self.assertIn("developer.mozilla.org", sources[0]["url"])
        self.assertEqual(sources[0]["platform"], "MDN Web Docs")

        platforms = [s["platform"] for s in sources]
        self.assertIn("W3Schools", platforms)
        self.assertIn("freeCodeCamp", platforms)
        self.assertIn("GeeksforGeeks", platforms)

        urls = [s["url"].lower().rstrip('/') for s in sources]
        self.assertEqual(len(urls), len(set(urls)), "Duplicate URLs detected for CSS!")

    def test_03_javascript_multiple_resources_and_priority(self):
        """Verify JavaScript returns multiple relevant resources with MDN prioritized and fallbacks."""
        sources = get_learning_sources_for_skill("JavaScript")
        self.assertGreaterEqual(len(sources), 3, "Expected at least 3 learning sources for JavaScript")

        # MDN Web Docs prioritized
        self.assertIn("developer.mozilla.org", sources[0]["url"])
        self.assertEqual(sources[0]["platform"], "MDN Web Docs")

        platforms = [s["platform"] for s in sources]
        self.assertIn("W3Schools", platforms)
        self.assertIn("freeCodeCamp", platforms)
        self.assertIn("GeeksforGeeks", platforms)

        urls = [s["url"].lower().rstrip('/') for s in sources]
        self.assertEqual(len(urls), len(set(urls)), "Duplicate URLs detected for JavaScript!")

    def test_04_python_multiple_resources_and_priority(self):
        """Verify Python returns multiple relevant resources with python.org prioritized."""
        sources = get_learning_sources_for_skill("Python")
        self.assertGreaterEqual(len(sources), 3, "Expected at least 3 learning sources for Python")

        # Official Python docs prioritized at index 0
        self.assertIn("python.org", sources[0]["url"])
        self.assertEqual(sources[0]["platform"], "Python Software Foundation")

        platforms = [s["platform"] for s in sources]
        self.assertIn("GeeksforGeeks", platforms)
        self.assertIn("W3Schools", platforms)
        self.assertIn("freeCodeCamp", platforms)

        urls = [s["url"].lower().rstrip('/') for s in sources]
        self.assertEqual(len(urls), len(set(urls)), "Duplicate URLs detected for Python!")

    def test_05_sql_multiple_resources_and_priority(self):
        """Verify SQL returns multiple relevant resources including W3Schools, Oracle docs, and GeeksforGeeks."""
        sources = get_learning_sources_for_skill("SQL")
        self.assertGreaterEqual(len(sources), 3, "Expected at least 3 learning sources for SQL")

        # First source is W3Schools SQL tutorial (canonical SQL tutorial standard)
        self.assertIn("w3schools.com/sql", sources[0]["url"])

        platforms = [s["platform"] for s in sources]
        self.assertIn("Oracle", platforms)
        self.assertIn("GeeksforGeeks", platforms)
        self.assertIn("freeCodeCamp", platforms)

        urls = [s["url"].lower().rstrip('/') for s in sources]
        self.assertEqual(len(urls), len(set(urls)), "Duplicate URLs detected for SQL!")

    def test_06_react_multiple_resources_and_priority(self):
        """Verify React returns multiple relevant resources with react.dev prioritized."""
        sources = get_learning_sources_for_skill("React")
        self.assertGreaterEqual(len(sources), 3, "Expected at least 3 learning sources for React")

        # Official react.dev docs prioritized at index 0
        self.assertIn("react.dev", sources[0]["url"])
        self.assertEqual(sources[0]["platform"], "React.dev")

        platforms = [s["platform"] for s in sources]
        self.assertIn("freeCodeCamp", platforms)
        self.assertIn("W3Schools", platforms)
        self.assertIn("GeeksforGeeks", platforms)

        urls = [s["url"].lower().rstrip('/') for s in sources]
        self.assertEqual(len(urls), len(set(urls)), "Duplicate URLs detected for React!")

    def test_07_machine_learning_multiple_resources_and_priority(self):
        """Verify Machine Learning returns multiple verified resources with Google / Scikit-learn prioritized."""
        sources = get_learning_sources_for_skill("Machine Learning")
        self.assertGreaterEqual(len(sources), 3, "Expected at least 3 learning sources for Machine Learning")

        self.assertIn("developers.google.com/machine-learning", sources[0]["url"])
        self.assertEqual(sources[0]["platform"], "Google Developers")

        platforms = [s["platform"] for s in sources]
        self.assertIn("scikit-learn", platforms)
        self.assertIn("GeeksforGeeks", platforms)
        self.assertIn("DeepLearning.AI", platforms)

        urls = [s["url"].lower().rstrip('/') for s in sources]
        self.assertEqual(len(urls), len(set(urls)), "Duplicate URLs detected for Machine Learning!")

    def test_08_data_structures_and_algorithms_multiple_resources(self):
        """Verify Data Structures and Algorithms returns multiple resources with DSA and cppreference."""
        for skill_term in ["Data Structures", "Algorithms", "Data Structures and Algorithms"]:
            sources = get_learning_sources_for_skill(skill_term)
            self.assertGreaterEqual(len(sources), 3, f"Expected at least 3 learning sources for {skill_term}")

            platforms = [s["platform"] for s in sources]
            self.assertIn("cppreference", platforms)
            self.assertIn("GeeksforGeeks", platforms)
            self.assertIn("freeCodeCamp", platforms)

    def test_09_unknown_skill_returns_empty_list(self):
        """Verify unknown skill MUST NOT receive fabricated or unrelated learning sources."""
        unknown_skill = "Autonomous Drone Fleet Telemetry Protocol"
        sources = get_learning_sources_for_skill(unknown_skill)
        self.assertEqual(sources, [], "Unknown skill must receive 0 learning sources!")

        another_unknown = "SuperQuantumNeuralComputationMatrix99"
        self.assertEqual(get_learning_sources_for_skill(another_unknown), [])

    def test_10_soft_skills_forbidden_from_learning_sources(self):
        """Verify soft skills (Communication, Teamwork, Leadership) receive 0 learning sources."""
        for soft in ["Communication", "Teamwork", "Leadership", "Adaptability", "Time Management"]:
            sources = get_learning_sources_for_skill(soft)
            self.assertEqual(sources, [], f"Soft skill {soft} must have 0 learning sources")

    def test_11_operational_without_verified_catalog_returns_empty(self):
        """Verify operational skills without verified catalog links (e.g. Data Entry) return []."""
        sources = get_learning_sources_for_skill("Data Entry & Documentation")
        self.assertEqual(sources, [], "Data Entry & Documentation must not have fabricated sources")

    def test_12_caching_and_repeated_lookups(self):
        """Verify repeated calls utilize cache without re-loading catalog or generating duplicates."""
        res1 = get_learning_sources_for_skill("Python")
        res2 = get_learning_sources_for_skill("Python")
        self.assertEqual(res1, res2)
        self.assertIs(res1, res2, "Cached instance should be returned")

    def test_13_recommended_skills_response_integration(self):
        """Verify build_recommended_skills_response embeds multiple resources per missing skill."""
        student_skills = []
        required_skills = ["Python", "JavaScript", "Communication"]
        context = {"domain": "Web Development", "title": "Full Stack Intern"}

        gap = identify_skill_gaps(student_skills, required_skills, context=context)
        rec_items = build_recommended_skills_response(gap["missing_skills"], context=context)
        rec_map = {item["skill"]: item for item in rec_items}

        # Python: multiple learning sources
        self.assertGreaterEqual(len(rec_map["Python"]["learning_sources"]), 3)
        self.assertIn("python.org", rec_map["Python"]["learning_sources"][0]["url"])

        # JavaScript: multiple learning sources
        self.assertGreaterEqual(len(rec_map["JavaScript"]["learning_sources"]), 3)
        self.assertIn("developer.mozilla.org", rec_map["JavaScript"]["learning_sources"][0]["url"])

        # Communication: 0 learning sources
        self.assertEqual(rec_map["Communication"]["learning_sources"], [])


if __name__ == "__main__":
    unittest.main()

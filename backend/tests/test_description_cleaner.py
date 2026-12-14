import unittest
from services.internship_ingestion.description_cleaner import clean_html_description, strip_html_to_plain_text

class TestDescriptionCleaner(unittest.TestCase):
    def test_raw_html_with_lists(self):
        raw = "<h2>Role Overview</h2><p>We are hiring an intern.</p><ul><li>Write clean Python code</li><li>Collaborate with team</li></ul>"
        cleaned = clean_html_description(raw)
        self.assertNotIn("<h2>", cleaned)
        self.assertNotIn("</h2>", cleaned)
        self.assertNotIn("<p>", cleaned)
        self.assertNotIn("<ul>", cleaned)
        self.assertNotIn("<li>", cleaned)
        self.assertIn("Role Overview", cleaned)
        self.assertIn("We are hiring an intern.", cleaned)
        self.assertIn("• Write clean Python code", cleaned)
        self.assertIn("• Collaborate with team", cleaned)

    def test_escaped_html_and_entities(self):
        raw = "&lt;p&gt;About the role &amp;amp; team:&lt;/p&gt;&lt;ul&gt;&lt;li&gt;Meta (Facebook &amp;#038; Instagram)&lt;/li&gt;&lt;/ul&gt;"
        cleaned = clean_html_description(raw)
        self.assertNotIn("&lt;", cleaned)
        self.assertNotIn("&gt;", cleaned)
        self.assertNotIn("&#038;", cleaned)
        self.assertIn("About the role & team:", cleaned)
        self.assertIn("Meta (Facebook & Instagram)", cleaned)

    def test_clariness_actual_sample(self):
        raw = (
            "<h2>Clariness is looking for a Working Student - Online Marketing Coordination - based remotely within Germany.</h2>"
            "<p> <strong>- Part-time: limited -</strong> </p>"
            "<p> <strong>About the role:</strong> </p>"
            "<p> As a Working Student - Online Marketing Coordination, you will support our team. </p>"
            "<h2>As a Working Student - Online Marketing Coordination , you would be responsible for:</h2>"
            "<ul>"
            "<li>Support the planning, coordination and execution of digital marketing campaigns across multiple online channels. </li>"
            "<li>Assist in creating and optimizing digital content.</li>"
            "</ul>"
            "<p>Meta (Facebook &#038; Instagram) and Reddit</p>"
        )
        cleaned = clean_html_description(raw)
        self.assertNotIn("<h", cleaned)
        self.assertNotIn("<p>", cleaned)
        self.assertNotIn("<ul>", cleaned)
        self.assertNotIn("<li>", cleaned)
        self.assertNotIn("&#038;", cleaned)
        self.assertIn("Clariness is looking for a Working Student", cleaned)
        self.assertIn("• Support the planning", cleaned)
        self.assertIn("• Assist in creating", cleaned)
        self.assertIn("Meta (Facebook & Instagram) and Reddit", cleaned)

    def test_plain_text_untouched(self):
        plain = "Develop machine learning models and assist in fine-tuning neural networks.\n\nRequired: Python and PyTorch."
        cleaned = clean_html_description(plain)
        self.assertEqual(cleaned, plain)

    def test_strip_html_to_plain_text(self):
        raw = "<p>First paragraph.</p><p>Second paragraph with <strong>bold</strong> text.</p>"
        snippet = strip_html_to_plain_text(raw)
        self.assertEqual(snippet, "First paragraph. Second paragraph with bold text.")

if __name__ == "__main__":
    unittest.main()

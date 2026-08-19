"""
Automated Unit Tests for AI Resume Analyzer
"""
import io
import unittest
from analyzer.parser import clean_text, extract_contact_info, parse_resume_sections, extract_text_from_file
from analyzer.nlp_engine import NLPEngine
from analyzer.ai_engine import GeminiAIEngine
from app import app


SAMPLE_RESUME = """John Doe
Email: john.doe@example.com | Phone: 555-123-4567 | LinkedIn: linkedin.com/in/johndoe | GitHub: github.com/johndoe

SUMMARY
Experienced Software Engineer with 4 years in Python, React, and Cloud infrastructure.

SKILLS
Python, JavaScript, React, Docker, AWS, PostgreSQL, Redis, CI/CD, Git

EXPERIENCE
Software Engineer | Acme Corp | 2021 - Present
• Spearheaded the migration of monolithic services to AWS microservices, improving throughput by 35%.
• Architected REST APIs with FastAPI, reducing response time by 40%.
• Mentored 3 junior developers and established automated CI/CD pipelines.

EDUCATION
Bachelor of Science in Computer Science | Stanford University
"""

SAMPLE_JD = """
Looking for a Senior Python Developer with AWS, Docker, React, and PostgreSQL experience.
Must have strong problem solving skills and microservices background.
"""


class TestAIResumeAnalyzer(unittest.TestCase):
    def setUp(self):
        self.nlp = NLPEngine()
        self.ai = GeminiAIEngine()
        self.app = app.test_client()

    def test_clean_text(self):
        dirty = "Hello   world!\r\n\r\n\nTest   line."
        cleaned = clean_text(dirty)
        self.assertIn("Hello world!", cleaned)
        self.assertIn("Test line.", cleaned)

    def test_extract_contact_info(self):
        contact = extract_contact_info(SAMPLE_RESUME)
        self.assertEqual(contact["email"], "john.doe@example.com")
        self.assertEqual(contact["linkedin"], "linkedin.com/in/johndoe")
        self.assertEqual(contact["github"], "github.com/johndoe")
        self.assertIsNotNone(contact["phone"])

    def test_parse_sections(self):
        sections = parse_resume_sections(SAMPLE_RESUME)
        self.assertIn("summary", sections)
        self.assertIn("skills", sections)
        self.assertIn("experience", sections)
        self.assertIn("education", sections)

    def test_nlp_skill_extraction(self):
        skills = self.nlp.extract_skills(SAMPLE_RESUME)
        flat_skills = [s.lower() for cat in skills.values() for s in cat]
        self.assertIn("python", flat_skills)
        self.assertIn("react", flat_skills)
        self.assertIn("docker", flat_skills)
        self.assertIn("aws", flat_skills)

    def test_nlp_match_score(self):
        match_data = self.nlp.compute_match_score(SAMPLE_RESUME, SAMPLE_JD)
        self.assertIsNotNone(match_data["match_percentage"])
        self.assertGreater(match_data["match_percentage"], 50)
        self.assertIn("Python", match_data["matched_skills"])

    def test_heuristics(self):
        sections = parse_resume_sections(SAMPLE_RESUME)
        heuristics = self.nlp.analyze_heuristics(SAMPLE_RESUME, sections)
        self.assertGreater(heuristics["overall_heuristic_score"], 50)
        self.assertGreaterEqual(heuristics["metric_count"], 2)

    def test_ai_fallback_analysis(self):
        # Even without an API key, the fallback analysis should return valid complete structured JSON
        sections = parse_resume_sections(SAMPLE_RESUME)
        heuristics = self.nlp.analyze_heuristics(SAMPLE_RESUME, sections)
        match_data = self.nlp.compute_match_score(SAMPLE_RESUME, SAMPLE_JD)
        nlp_context = {"heuristics": heuristics, "match": match_data}

        result = self.ai.analyze_resume(SAMPLE_RESUME, SAMPLE_JD, nlp_context)
        self.assertIn("overall_score", result)
        self.assertIn("sub_scores", result)
        self.assertIn("strengths", result)
        self.assertIn("weaknesses", result)
        self.assertIn("bullet_improvements", result)
        self.assertGreater(len(result["bullet_improvements"]), 0)

    def test_flask_endpoints(self):
        # Test index page
        res = self.app.get("/")
        self.assertEqual(res.status_code, 200)

        # Test sample data endpoint
        res = self.app.get("/api/sample-data")
        self.assertEqual(res.status_code, 200)
        self.assertIn("software_engineer", res.get_json()["samples"])

        # Test analyze endpoint with text
        res = self.app.post("/api/analyze", data={
            "resume_text": SAMPLE_RESUME,
            "job_description": SAMPLE_JD
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("ai_analysis", data)
        self.assertIn("heuristics", data)

        # Test bullet rewrite endpoint
        res = self.app.post("/api/rewrite-bullet", json={
            "bullet": "Worked on backend APIs and fixed system bugs.",
            "role": "Senior Engineer"
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("star_version", data["result"])

        # Test interview prep endpoint
        res = self.app.post("/api/interview-prep", json={
            "resume_text": SAMPLE_RESUME,
            "job_description": SAMPLE_JD
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("behavioral_questions", data["prep"])

        # Test cover letter generator endpoint
        res = self.app.post("/api/generate-cover-letter", json={
            "resume_text": SAMPLE_RESUME,
            "job_description": SAMPLE_JD,
            "company_name": "Acme Corp"
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("cover_letter", data["result"])


if __name__ == "__main__":
    unittest.main()

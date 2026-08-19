"""
Test PDF & DOCX File Uploads & Text Extraction
"""
import io
import unittest
from docx import Document
from pypdf import PdfWriter
from analyzer.parser import extract_text_from_file


class TestFileUploads(unittest.TestCase):
    def test_docx_parsing(self):
        doc = Document()
        doc.add_heading("Alex Morgan", level=1)
        doc.add_paragraph("Email: alex@example.com | Phone: 555-019-2834")
        doc.add_heading("Experience", level=2)
        doc.add_paragraph("Developed scalable Python backend microservices on AWS.")
        
        bio = io.BytesIO()
        doc.save(bio)
        bio.seek(0)
        bio.filename = "resume.docx"

        text, file_type = extract_text_from_file(bio)
        self.assertEqual(file_type, "DOCX")
        self.assertIn("Alex Morgan", text)
        self.assertIn("alex@example.com", text)
        self.assertIn("scalable Python backend", text)

    def test_txt_parsing(self):
        bio = io.BytesIO(b"Candidate Name\nEmail: candidate@test.com\nPython Developer with 5 years experience.")
        bio.filename = "resume.txt"

        text, file_type = extract_text_from_file(bio)
        self.assertEqual(file_type, "TXT")
        self.assertIn("Candidate Name", text)
        self.assertIn("candidate@test.com", text)


if __name__ == "__main__":
    unittest.main()

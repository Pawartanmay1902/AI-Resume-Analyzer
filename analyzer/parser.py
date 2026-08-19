"""
Resume Document Parser and Text Extractor
Supports PDF, DOCX, and TXT files with regex-based contact and section parsing.
"""
import io
import re
from typing import Dict, Any, Tuple, Optional
from pypdf import PdfReader
from docx import Document


def clean_text(text: str) -> str:
    """Cleans and standardizes extracted resume text."""
    if not text:
        return ""
    # Normalize line breaks and tabs
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Replace weird unicode characters
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", " ", text)
    # Replace multiple spaces with a single space while keeping single newlines
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # Remove excessive blank lines
    cleaned_lines = []
    prev_blank = False
    for line in lines:
        if line:
            cleaned_lines.append(line)
            prev_blank = False
        elif not prev_blank:
            cleaned_lines.append("")
            prev_blank = True
    return "\n".join(cleaned_lines).strip()


def extract_text_from_pdf(file_stream) -> str:
    """Extracts plain text from a PDF file stream."""
    try:
        reader = PdfReader(file_stream)
        text_parts = []
        for page_idx, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return clean_text("\n\n".join(text_parts))
    except Exception as e:
        raise ValueError(f"Failed to parse PDF document: {str(e)}")


def extract_text_from_docx(file_stream) -> str:
    """Extracts plain text from a DOCX file stream."""
    try:
        doc = Document(file_stream)
        text_parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text.strip())
        # Also extract table text
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    text_parts.append(" | ".join(row_text))
        return clean_text("\n".join(text_parts))
    except Exception as e:
        raise ValueError(f"Failed to parse DOCX document: {str(e)}")


def extract_text_from_file(file_storage) -> Tuple[str, str]:
    """
    Extracts text from an uploaded file (Werkzeug FileStorage or path).
    Returns (extracted_text, detected_file_type).
    """
    filename = getattr(file_storage, "filename", "") or str(file_storage)
    ext = filename.lower().split(".")[-1] if "." in filename else ""

    stream = file_storage
    if hasattr(file_storage, "read"):
        content_bytes = file_storage.read()
        stream = io.BytesIO(content_bytes)

    if ext == "pdf":
        return extract_text_from_pdf(stream), "PDF"
    elif ext in ["docx", "doc"]:
        return extract_text_from_docx(stream), "DOCX"
    elif ext in ["txt", "md", "rtf"]:
        if isinstance(stream, io.BytesIO):
            return clean_text(stream.getvalue().decode("utf-8", errors="ignore")), "TXT"
        with open(file_storage, "r", encoding="utf-8", errors="ignore") as f:
            return clean_text(f.read()), "TXT"
    else:
        # Attempt fallback as text
        if isinstance(stream, io.BytesIO):
            try:
                return clean_text(stream.getvalue().decode("utf-8", errors="ignore")), "TXT"
            except Exception:
                pass
        raise ValueError(f"Unsupported file format '.{ext}'. Please upload a PDF, DOCX, or TXT file.")


def extract_contact_info(text: str) -> Dict[str, Any]:
    """Extracts contact details such as email, phone, links, and suspected name."""
    email_pattern = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,7}"
    phone_pattern = r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}"
    linkedin_pattern = r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-]+"
    github_pattern = r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+"

    emails = [m.group(0) for m in re.finditer(email_pattern, text)]
    phones = [m.group(0).strip() for m in re.finditer(phone_pattern, text)]
    linkedins = [m.group(0) for m in re.finditer(linkedin_pattern, text, re.IGNORECASE)]
    githubs = [m.group(0) for m in re.finditer(github_pattern, text, re.IGNORECASE)]

    # Suspected name: typically top non-empty line with 2-4 capitalized words
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    suspected_name = "Candidate"
    for line in lines[:5]:
        if len(line) < 40 and not any(char.isdigit() for char in line) and "@" not in line and "http" not in line:
            words = line.split()
            if 1 < len(words) <= 4:
                suspected_name = line
                break

    clean_phones = []
    for ph in phones:
        digits = re.sub(r"\D", "", ph)
        if len(digits) >= 10:
            clean_phones.append(ph)

    return {
        "name": suspected_name,
        "email": emails[0] if emails else None,
        "phone": clean_phones[0] if clean_phones else (phones[0] if phones else None),
        "linkedin": linkedins[0] if linkedins else None,
        "github": githubs[0] if githubs else None,
        "all_emails": list(set(emails)),
        "all_phones": list(set(clean_phones or phones))
    }


def parse_resume_sections(text: str) -> Dict[str, str]:
    """
    Identifies and chunks standard resume sections.
    Returns a dictionary of section names to extracted content.
    """
    section_keywords = {
        "summary": ["professional summary", "summary", "objective", "profile", "about me", "executive summary"],
        "experience": ["work experience", "experience", "employment history", "professional experience", "work history", "career history"],
        "education": ["education", "academic background", "qualifications", "educational background"],
        "skills": ["skills", "technical skills", "core competencies", "skills & tools", "key skills", "technologies", "tech stack"],
        "projects": ["projects", "personal projects", "academic projects", "key projects", "notable projects"],
        "certifications": ["certifications", "licenses", "certificates", "courses", "awards", "honors"]
    }

    lines = text.split("\n")
    current_section = "header"
    sections: Dict[str, list] = {
        "header": [],
        "summary": [],
        "experience": [],
        "education": [],
        "skills": [],
        "projects": [],
        "certifications": [],
        "other": []
    }

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        normalized_line = re.sub(r"[^a-zA-Z\s]", "", stripped).strip().lower()

        # Check if this line is a section header (short line matching header keyword)
        matched_section = None
        if len(stripped) <= 35:
            for sec_name, keywords in section_keywords.items():
                if normalized_line in keywords:
                    matched_section = sec_name
                    break

        if matched_section:
            current_section = matched_section
        else:
            sections[current_section].append(stripped)

    return {k: "\n".join(v).strip() for k, v in sections.items() if v}

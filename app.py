"""
AI Resume Analyzer & ATS Optimizer - Flask Web Application
"""
import os
import json
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from analyzer.parser import extract_text_from_file, extract_contact_info, parse_resume_sections, clean_text
from analyzer.nlp_engine import NLPEngine
from analyzer.ai_engine import GeminiAIEngine

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max upload size

nlp_engine = NLPEngine()
ai_engine = GeminiAIEngine()


SAMPLE_DATA = {
    "software_engineer": {
        "title": "Senior Full-Stack Software Engineer",
        "resume": """ALEX MORGAN
Email: alex.morgan@example.com | Phone: (555) 019-2834 | LinkedIn: linkedin.com/in/alexmorgan | GitHub: github.com/alexmorgan
San Francisco, CA

PROFESSIONAL SUMMARY
Dynamic Full-Stack Software Engineer with 5+ years of experience designing and scaling web applications, microservices, and distributed cloud architectures. Specialized in Python, TypeScript, React, and AWS.

TECHNICAL SKILLS
• Languages: Python, JavaScript, TypeScript, SQL, Go, HTML5, CSS3
• Frameworks & Libraries: React, Next.js, Node.js, Express, Flask, FastAPI, Tailwind CSS
• Cloud & DevOps: AWS (EC2, S3, Lambda, RDS), Docker, Kubernetes, CI/CD, GitHub Actions, Terraform
• Databases: PostgreSQL, MongoDB, Redis, Elasticsearch
• Methodologies: Agile/Scrum, TDD, Microservices, System Design, REST APIs, GraphQL

PROFESSIONAL EXPERIENCE
Senior Software Engineer | TechNova Solutions | 2022 – Present
• Spearheaded the migration of a monolithic web app to modern microservices on AWS, reducing API response times by 38% and lowering infrastructure costs by $45k annually.
• Built and maintained 15+ REST and GraphQL APIs using FastAPI and Node.js, supporting 500k+ daily active users with 99.98% uptime.
• Led a team of 5 engineers in designing an automated CI/CD pipeline with GitHub Actions and Docker, reducing deployment cycles from 4 hours to 15 minutes.
• Mentored 4 junior developers and conducted 80+ comprehensive code reviews to ensure code quality and adherence to best practices.

Software Engineer | Apex Digital Labs | 2020 – 2022
• Developed high-performance frontend interfaces using React, Redux, and TypeScript, improving Core Web Vitals and user engagement by 25%.
• Implemented caching strategies with Redis and PostgreSQL query optimization, slashing page load times by 45%.
• Integrated Stripe payment gateways and third-party SaaS APIs, handling over $2M in secure transactions.

EDUCATION
Bachelor of Science in Computer Science
University of California, Berkeley | 2016 – 2020

PROJECTS
• CloudScale (github.com/alexmorgan/cloudscale): Open-source serverless metrics aggregator deployed with AWS Lambda, Docker, and React dashboard. Over 450 GitHub stars.
• TaskFlow: Real-time collaborative project management tool built with FastAPI, WebSockets, and Redis.""",
        "job_description": """Position: Senior Full-Stack Engineer
Company: CloudPulse Technologies

About the Role:
We are seeking an experienced Senior Full-Stack Engineer to architect, build, and scale our core cloud platform. You will work across the entire stack—from high-throughput backend microservices to responsive, accessible web applications.

Responsibilities:
• Architect resilient, distributed microservices using Python (FastAPI/Django) and Node.js.
• Build modern, high-performance web frontends using React, TypeScript, and Next.js.
• Manage and deploy cloud infrastructure on AWS (Lambda, ECS, S3, RDS) using Docker and Terraform.
• Optimize database schemas and queries in PostgreSQL and Redis for low-latency data access.
• Collaborate with product managers, UX designers, and engineering peers in an Agile environment.
• Champion automated testing (TDD), code reviews, and CI/CD best practices.

Requirements:
• 4+ years of professional full-stack software development experience.
• Strong proficiency in Python, TypeScript, React, and modern SQL/NoSQL databases.
• Hands-on experience with cloud infrastructure (AWS/GCP), Docker containers, and CI/CD pipelines.
• Solid grasp of system design, distributed systems, and API design (REST/GraphQL).
• Excellent communication skills and a collaborative mindset."""
    },
    "data_scientist": {
        "title": "Machine Learning & Data Scientist",
        "resume": """JORDAN LEE
Email: jordan.lee@example.com | Phone: +1 415-555-0182 | LinkedIn: linkedin.com/in/jordanlee-ai | GitHub: github.com/jordanlee-ml

SUMMARY
Data Scientist with 4 years of experience building machine learning models, predictive pipelines, and generative AI solutions. Proficient in Python, PyTorch, Scikit-Learn, and SQL.

SKILLS
• Languages: Python, R, SQL, Bash
• ML/AI: PyTorch, TensorFlow, Scikit-learn, HuggingFace, Pandas, NumPy, NLP, LLMs, Computer Vision
• Data & Cloud: Snowflake, BigQuery, AWS S3, Docker, MLflow, Airflow
• Analytics: Tableau, Power BI, Statistical Modeling, A/B Testing

EXPERIENCE
Data Scientist | DataSphere Analytics | 2022 – Present
• Engineered customer churn prediction models using XGBoost and PyTorch, increasing retention by 18% and saving $320k in annual recurring revenue.
• Built automated ETL pipelines using Apache Airflow and Snowflake, processing 10M+ daily records.
• Deployed real-time inference microservices with FastAPI and Docker on AWS ECS.

Junior Data Analyst | Insight Corp | 2020 – 2022
• Performed A/B testing analysis and designed interactive Tableau dashboards for executive leadership.
• Cleaned and analyzed multi-terabyte datasets using Python and PostgreSQL.

EDUCATION
Master of Science in Data Science | University of Washington
Bachelor of Science in Mathematics | UCLA""",
        "job_description": """Position: Machine Learning / AI Engineer
Company: DeepMind Analytics

We are looking for an ML Engineer to build production-grade machine learning pipelines and LLM applications.

Key Qualifications:
• 3+ years experience with Python, PyTorch, TensorFlow, and Scikit-Learn.
• Strong experience in NLP, Hugging Face transformers, and LLM fine-tuning/RAG architectures.
• Experience deploying ML models to production using FastAPI, Docker, and AWS.
• Proficiency in SQL, data pipelines (Airflow/dbt), and MLOps tools like MLflow."""
    }
}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/favicon.ico")
def favicon():
    return ("", 204)


@app.route("/api/sample-data", methods=["GET"])
def get_sample_data():
    """Returns sample resumes and job descriptions for rapid testing."""
    return jsonify({
        "status": "success",
        "samples": SAMPLE_DATA
    })


@app.route("/api/analyze", methods=["POST"])
def analyze_resume():
    """
    Main analysis endpoint.
    Accepts uploaded resume file OR plain text, with optional job description.
    """
    try:
        resume_text = ""
        file_type = "TXT"

        # Check for dynamic API key passed in request header or form
        client_api_key = request.headers.get("X-Gemini-Key") or request.form.get("api_key")
        if client_api_key and client_api_key.strip():
            ai_engine.update_api_key(client_api_key.strip())

        # 1. Extract resume text from file or direct input
        if "resume_file" in request.files and request.files["resume_file"].filename != "":
            file = request.files["resume_file"]
            resume_text, file_type = extract_text_from_file(file)
        elif "resume_text" in request.form and request.form["resume_text"].strip():
            resume_text = clean_text(request.form["resume_text"])
            file_type = "Direct Text"
        else:
            return jsonify({
                "status": "error",
                "message": "No resume file or text was provided. Please upload a PDF/DOCX or paste text."
            }), 400

        if len(resume_text.strip()) < 50:
            return jsonify({
                "status": "error",
                "message": "Extracted text is too short. Please provide a complete resume."
            }), 400

        job_description = clean_text(request.form.get("job_description", ""))

        # 2. Extract sections & contact info
        contact_info = extract_contact_info(resume_text)
        sections = parse_resume_sections(resume_text)

        # 3. Run Local NLP Engine
        skills_by_category = nlp_engine.extract_skills(resume_text)
        heuristics = nlp_engine.analyze_heuristics(resume_text, sections)
        match_data = nlp_engine.compute_match_score(resume_text, job_description)

        nlp_context = {
            "contact": contact_info,
            "skills": skills_by_category,
            "heuristics": heuristics,
            "match": match_data
        }

        # 4. Run AI Engine (Gemini LLM or high-fidelity fallback)
        ai_analysis = ai_engine.analyze_resume(
            resume_text=resume_text,
            job_description=job_description if job_description else None,
            nlp_context=nlp_context
        )

        return jsonify({
            "status": "success",
            "file_type": file_type,
            "resume_text": resume_text,
            "contact_info": contact_info,
            "sections": {k: len(v.split("\n")) for k, v in sections.items()},
            "skills": skills_by_category,
            "heuristics": heuristics,
            "match": match_data,
            "ai_analysis": ai_analysis,
            "has_gemini_key": ai_engine.is_available
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Analysis error: {str(e)}"
        }), 500


@app.route("/api/rewrite-bullet", methods=["POST"])
def rewrite_bullet():
    """Rewrites a single resume bullet point interactively."""
    try:
        data = request.get_json() or {}
        bullet = data.get("bullet", "").strip()
        role = data.get("role", "").strip()
        client_key = request.headers.get("X-Gemini-Key") or data.get("api_key")

        if client_key:
            ai_engine.update_api_key(client_key.strip())

        if not bullet:
            return jsonify({"status": "error", "message": "Bullet text is required."}), 400

        result = ai_engine.rewrite_bullet(bullet, role)
        return jsonify({"status": "success", "result": result})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/interview-prep", methods=["POST"])
def interview_prep():
    """Generates customized interview questions and STAR answer tips."""
    try:
        data = request.get_json() or {}
        resume_text = data.get("resume_text", "").strip()
        job_description = data.get("job_description", "").strip()
        client_key = request.headers.get("X-Gemini-Key") or data.get("api_key")

        if client_key:
            ai_engine.update_api_key(client_key.strip())

        if not resume_text:
            return jsonify({"status": "error", "message": "Resume text is required."}), 400

        prep = ai_engine.generate_interview_prep(resume_text, job_description)
        return jsonify({"status": "success", "prep": prep})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/generate-cover-letter", methods=["POST"])
def generate_cover_letter():
    """Generates a tailored cover letter based on resume and job description."""
    try:
        data = request.get_json() or {}
        resume_text = data.get("resume_text", "").strip()
        job_description = data.get("job_description", "").strip()
        company_name = data.get("company_name", "").strip()
        tone = data.get("tone", "Professional & Impactful").strip()
        client_key = request.headers.get("X-Gemini-Key") or data.get("api_key")

        if client_key:
            ai_engine.update_api_key(client_key.strip())

        if not resume_text or not job_description:
            return jsonify({
                "status": "error",
                "message": "Both Resume text and Job Description are required for cover letter generation."
            }), 400

        result = ai_engine.generate_cover_letter(resume_text, job_description, company_name, tone)
        return jsonify({"status": "success", "result": result})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/save-key", methods=["POST"])
def save_api_key():
    """Saves and validates Gemini API key."""
    try:
        data = request.get_json() or {}
        key = data.get("api_key", "").strip()
        if not key:
            return jsonify({"status": "error", "message": "API key cannot be empty."}), 400

        valid = ai_engine.update_api_key(key)
        return jsonify({
            "status": "success" if valid else "warning",
            "message": "Gemini API key configured successfully." if valid else "Key updated, ready for requests."
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f">> AI Resume Analyzer is running at http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=True)

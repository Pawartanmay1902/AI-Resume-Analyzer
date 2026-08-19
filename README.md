# 🚀 AI Resume Analyzer & ATS Optimizer

An intelligent, full-stack AI application that parses, benchmarks, and optimizes resumes for modern **Applicant Tracking Systems (ATS)** and hiring managers using **Google Gemini AI** and **Scikit-Learn NLP**.

---

## ✨ Features

- **Multi-Format Parsing**: Instant text and section extraction for `.pdf`, `.docx`, `.doc`, and `.txt` files.
- **Dual-Layer Analysis Engine**:
  - **Local NLP Engine**: Real-time TF-IDF keyword extraction, cosine similarity against Job Descriptions, hard & soft skill ontology mapping, word count & readability metrics, action verbs, and quantifiable impact checks.
  - **Google Gemini AI**: Executive recruiter synopsis, holistic ATS Score (0-100), sub-scores, candidate strengths vs. critical weaknesses, and personalized advice.
- **STAR Bullet Point Optimizer**: Automatically transforms passive, duty-focused bullet points into metric-rich STAR (Situation, Task, Action, Result) accomplishments with quantifiable outcomes.
- **Interactive Bullet Rewriter**: Type or paste any single resume line to instantly generate 3 high-impact versions: (1) Metric-driven STAR, (2) Leadership & Scale, (3) Keyword-dense ATS.
- **Skill Gap & Learning Roadmap**: Radar chart visualization comparing identified skills across 6 technical domains against the target Job Description, with recommended courses/certifications.
- **AI Interview Preparation**: Custom behavioral, technical, and project-probing questions tailored to the candidate's actual projects with answering tips.
- **AI Cover Letter Generator**: Generates customized, high-converting cover letters linking the resume's top achievements directly to the job description with selectable tone presets.
- **Export & Share**: 1-click export to Markdown (`.md`), printable PDF view, and one-click copy buttons.
- **Modern UI / UX**: Responsive glassmorphism dashboard built with Tailwind CSS, Lucide icons, Chart.js, animated radial gauges, and Dark/Light mode support.

---

## 🛠️ Project Structure

```
AI Resume Analyzer/
│
├── app.py                     # Flask web server & REST API routes
├── requirements.txt           # Python dependencies
├── .env.example               # Gemini API Key configuration
├── README.md                  # Documentation
│
├── analyzer/
│   ├── __init__.py            # Package entrypoint
│   ├── parser.py              # PDF/DOCX/TXT text extraction & section segmenter
│   ├── nlp_engine.py          # TF-IDF, skill taxonomy, and ATS heuristics
│   └── ai_engine.py           # Google Gemini AI integration with local fallback
│
├── static/
│   ├── css/
│   │   └── style.css          # Glassmorphic styles, gauge dials, dark mode
│   └── js/
│       └── app.js             # Client SPA state, Chart.js, dropzone, export
│
├── templates/
│   └── index.html             # Responsive web dashboard
│
└── tests/
    ├── test_analyzer.py       # Automated unit tests
    └── test_file_uploads.py   # File extraction tests
```

---

## 🚀 Quick Start Guide

### 1. Clone or Open the Project
Ensure you are in the project folder:
```bash
cd "AI Resume Analyzer"
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. (Optional) Configure Google Gemini API Key
To enable full generative AI analysis:
1. Get a free API key at [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Copy `.env.example` to `.env`:
   ```bash
   copy .env.example .env
   ```
3. Set your key in `.env`:
   ```ini
   GEMINI_API_KEY=AIzaSy...
   ```
*(Note: You can also enter or update your API key at any time directly through the interactive **API Key** button in the web UI! If no API key is provided, the application automatically uses the built-in local NLP & Heuristic Engine.)*

### 4. Run the Application
```bash
python app.py
```

Open your browser and navigate to:
👉 **[http://localhost:5000](http://localhost:5000)**

---

## 🧪 Running Tests

Run the complete automated test suite:
```bash
python -m unittest discover tests
```

---

## 🔒 Privacy & Security

- Uploaded files are processed strictly in-memory and are never stored on disk.
- API keys entered in the UI are stored locally in your browser's `localStorage` session and transmitted securely via request headers.

"""
Local NLP Engine for Resume Analysis, Keyword Matching, and ATS Heuristics.
Uses Scikit-Learn TF-IDF, skill extraction dictionaries, and heuristic scoring.
"""
import re
from typing import Dict, List, Any, Set, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


SKILL_CATEGORIES = {
    "Programming Languages": [
        "python", "javascript", "typescript", "java", "c++", "c#", "c", "golang", "go",
        "rust", "ruby", "php", "swift", "kotlin", "scala", "r", "dart", "matlab", "perl",
        "bash", "shell", "powershell", "html", "css", "sql", "nosql"
    ],
    "Frameworks & Libraries": [
        "react", "react.js", "react native", "next.js", "vue", "vue.js", "angular",
        "node.js", "express", "express.js", "django", "flask", "fastapi", "spring", "spring boot",
        ".net", "asp.net", "laravel", "rails", "ruby on rails", "pytorch", "tensorflow",
        "keras", "scikit-learn", "pandas", "numpy", "opencv", "tailwind css", "bootstrap",
        "graphql", "rest api", "grpc", "redux", "flutter"
    ],
    "Cloud & DevOps": [
        "aws", "amazon web services", "azure", "google cloud", "gcp", "docker", "kubernetes",
        "terraform", "ansible", "jenkins", "gitlab ci", "github actions", "circleci",
        "linux", "nginx", "apache", "prometheus", "grafana", "serverless", "lambda"
    ],
    "Databases & Storage": [
        "postgresql", "postgres", "mysql", "mongodb", "redis", "sqlite", "elasticsearch",
        "cassandra", "dynamodb", "mariadb", "oracle", "snowflake", "bigquery", "firebase"
    ],
    "Tools & Platforms": [
        "git", "github", "gitlab", "jira", "confluence", "postman", "figma", "vs code",
        "docker desktop", "tableau", "power bi", "dbt", "airflow", "kafka", "rabbitmq"
    ],
    "Soft Skills & Concepts": [
        "agile", "scrum", "leadership", "mentorship", "teamwork", "problem solving",
        "communication", "project management", "system design", "microservices",
        "ci/cd", "unit testing", "tdd", "integration testing", "code review", "debugging",
        "cross-functional collaboration", "stakeholder management", "critical thinking"
    ]
}

ACTION_VERBS = {
    "led", "spearheaded", "developed", "architected", "engineered", "built", "designed",
    "implemented", "optimized", "accelerated", "scaled", "automated", "streamlined",
    "created", "deployed", "transformed", "increased", "decreased", "reduced", "delivered",
    "orchestrated", "mentored", "directed", "formulated", "established", "maximized"
}


class NLPEngine:
    def __init__(self):
        self.all_skills_flat = {}
        for category, skills in SKILL_CATEGORIES.items():
            for skill in skills:
                self.all_skills_flat[skill.lower()] = category

    def extract_skills(self, text: str) -> Dict[str, List[str]]:
        """Extracts identified skills from text grouped by category."""
        text_lower = " " + text.lower() + " "
        # Replace non-alphanumeric except common skill chars (+, #, ., -) with space
        cleaned_text = re.sub(r"[^\w+#.-]", " ", text_lower)

        found_by_cat: Dict[str, Set[str]] = {cat: set() for cat in SKILL_CATEGORIES}

        for skill, category in self.all_skills_flat.items():
            # Match skill with word boundaries or space boundaries
            pattern = r"(?:^|[\s,;./()\\[\]])" + re.escape(skill) + r"(?:$|[\s,;./()\\[\]])"
            if re.search(pattern, cleaned_text, re.IGNORECASE):
                found_by_cat[category].add(skill.title())

        return {cat: sorted(list(skills)) for cat, skills in found_by_cat.items() if skills}

    def compute_match_score(self, resume_text: str, jd_text: str) -> Dict[str, Any]:
        """
        Computes TF-IDF similarity, skill overlap, and missing keywords between resume and job description.
        """
        if not jd_text or not jd_text.strip():
            return {
                "match_percentage": None,
                "matched_skills": [],
                "missing_skills": [],
                "top_missing_keywords": [],
                "similarity_score": None
            }

        # 1. Cosine similarity via TF-IDF
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=1000)
        try:
            tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
            similarity = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
        except Exception:
            similarity = 0.5

        # 2. Skills match
        resume_skills_dict = self.extract_skills(resume_text)
        jd_skills_dict = self.extract_skills(jd_text)

        resume_skills_set = {s.lower() for skills in resume_skills_dict.values() for s in skills}
        jd_skills_set = {s.lower() for skills in jd_skills_dict.values() for s in skills}

        matched_skills = sorted([s.title() for s in (resume_skills_set & jd_skills_set)])
        missing_skills = sorted([s.title() for s in (jd_skills_set - resume_skills_set)])

        skill_match_ratio = len(matched_skills) / max(len(jd_skills_set), 1)

        # 3. Missing TF-IDF keywords
        feature_names = vectorizer.get_feature_names_out()
        jd_vector = tfidf_matrix[1].toarray()[0]
        resume_vector = tfidf_matrix[0].toarray()[0]

        # Words high in JD but 0 or low in Resume
        keyword_scores = []
        for i, word in enumerate(feature_names):
            if jd_vector[i] > 0.05 and resume_vector[i] == 0:
                keyword_scores.append((word, jd_vector[i]))

        keyword_scores.sort(key=lambda x: x[1], reverse=True)
        top_missing_keywords = [word for word, score in keyword_scores[:12]]

        # Weighted final match percentage (40% cosine similarity + 60% skill match ratio)
        if len(jd_skills_set) > 0:
            match_percentage = round((similarity * 0.35 + skill_match_ratio * 0.65) * 100)
        else:
            match_percentage = round(similarity * 100)

        match_percentage = max(10, min(98, match_percentage))

        return {
            "match_percentage": match_percentage,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "top_missing_keywords": top_missing_keywords,
            "similarity_score": round(similarity * 100, 1)
        }

    def analyze_heuristics(self, resume_text: str, sections: Dict[str, str]) -> Dict[str, Any]:
        """
        Evaluates resume structure, metrics, word count, action verbs, and ATS friendliness.
        """
        words = resume_text.split()
        word_count = len(words)

        # Word count scoring (ideal 450 - 900 words for standard 1-2 pages)
        if 400 <= word_count <= 1000:
            word_count_score = 95
            word_count_feedback = f"Great length ({word_count} words). Concise and comprehensive."
        elif word_count < 400:
            word_count_score = max(40, round((word_count / 400) * 80))
            word_count_feedback = f"Slightly short ({word_count} words). Consider adding more quantified accomplishments."
        else:
            word_count_score = max(50, 95 - round(((word_count - 1000) / 300) * 15))
            word_count_feedback = f"Long resume ({word_count} words). Consider trimming to 1-2 focused pages."

        # Action verbs detection
        words_lower = [w.strip(".,;:()[]{}").lower() for w in words]
        found_action_verbs = list(set([w for w in words_lower if w in ACTION_VERBS]))
        action_verb_score = min(100, len(found_action_verbs) * 10)

        # Quantifiable metrics detection (numbers with %, $, +, x, etc.)
        metric_matches = re.findall(r"\b\d+(?:\.\d+)?%|\$\d+(?:,\d+)*(?:\.\d+)?|\b\d+x\b|\b\d+\+|\b\d{2,}\b", resume_text)
        metric_count = len(metric_matches)
        if metric_count >= 6:
            metric_score = 95
            metric_feedback = f"Excellent use of quantifiable metrics ({metric_count} instances detected)."
        elif metric_count >= 3:
            metric_score = 75
            metric_feedback = f"Good use of numbers ({metric_count} instances), but adding more % and dollar impacts will boost ATS score."
        else:
            metric_score = 45
            metric_feedback = "Few quantifiable achievements found. Add metrics (e.g., 'Improved latency by 35%', 'Managed $50k budget')."

        # Section completeness check
        required_sections = ["experience", "education", "skills"]
        optional_sections = ["summary", "projects", "certifications"]

        present_required = [s for s in required_sections if s in sections]
        present_optional = [s for s in optional_sections if s in sections]

        section_score = round((len(present_required) / len(required_sections)) * 70 + (len(present_optional) / len(optional_sections)) * 30)

        # Readability & formatting check
        bullet_lines = [l for l in resume_text.split("\n") if l.strip().startswith(("•", "-", "*", "–", "—", ">")) or re.match(r"^\d+\.", l.strip())]
        bullet_score = min(100, max(50, len(bullet_lines) * 6)) if bullet_lines else 40

        # Heuristic ATS composite score
        overall_heuristic_score = round(
            word_count_score * 0.20 +
            action_verb_score * 0.25 +
            metric_score * 0.25 +
            section_score * 0.15 +
            bullet_score * 0.15
        )

        return {
            "overall_heuristic_score": overall_heuristic_score,
            "word_count": word_count,
            "word_count_score": word_count_score,
            "word_count_feedback": word_count_feedback,
            "action_verb_score": action_verb_score,
            "found_action_verbs": found_action_verbs,
            "metric_score": metric_score,
            "metric_count": metric_count,
            "metric_feedback": metric_feedback,
            "section_score": section_score,
            "present_sections": list(sections.keys()),
            "bullet_score": bullet_score,
            "bullet_count": len(bullet_lines)
        }

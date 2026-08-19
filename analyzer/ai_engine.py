"""
Gemini AI Engine for In-Depth Resume Analysis, STAR Bullet Optimization,
Interview Prep, and Cover Letter Generation.
Supports both Google GenAI SDK and Google GenerativeAI SDK.
"""
import os
import json
import re
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

load_dotenv()


class GeminiAIEngine:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = None
        self.is_available = False
        self._init_client()

    def _init_client(self):
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            self.is_available = False
            self.client = None
            return

        # Attempt 1: Modern google.genai SDK
        try:
            from google import genai
            self.client = genai.Client(api_key=self.api_key)
            self.is_available = True
            self.sdk_type = "genai"
            return
        except Exception:
            pass

        # Attempt 2: Legacy google.generativeai SDK
        try:
            import google.generativeai as legacy_genai
            legacy_genai.configure(api_key=self.api_key)
            self.client = legacy_genai
            self.is_available = True
            self.sdk_type = "legacy"
            return
        except Exception:
            self.is_available = False
            self.client = None

    def update_api_key(self, new_key: str) -> bool:
        """Updates and validates the Gemini API key at runtime."""
        if not new_key or not new_key.strip():
            self.is_available = False
            self.client = None
            return False
        self.api_key = new_key.strip()
        self._init_client()
        return self.is_available

    def _generate_text(self, prompt: str) -> str:
        """Invokes Gemini model across available SDKs."""
        if not self.is_available or not self.client:
            raise RuntimeError("Gemini AI Client is not available.")

        models_to_try = [
            "gemini-2.5-flash",
            "gemini-2.0-flash",
            "gemini-1.5-flash",
            "gemini-1.5-pro"
        ]

        last_err = None
        if getattr(self, "sdk_type", "") == "genai":
            for model_name in models_to_try:
                try:
                    response = self.client.models.generate_content(
                        model=model_name,
                        contents=prompt
                    )
                    return response.text
                except Exception as e:
                    last_err = e
                    continue
        else:
            for model_name in models_to_try:
                try:
                    model = self.client.GenerativeModel(model_name)
                    response = model.generate_content(prompt)
                    return response.text
                except Exception as e:
                    last_err = e
                    continue

        raise last_err or RuntimeError("Failed to generate content with Gemini")

    def _extract_json_response(self, text: str) -> Dict[str, Any]:
        """Extracts and parses JSON from model response text safely."""
        text = text.strip()
        # Remove markdown code fences if present
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\n?", "", text)
            text = re.sub(r"\n?```$", "", text)

        # Try direct json loads
        try:
            return json.loads(text.strip())
        except Exception:
            # Fallback: search for first { and last }
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise ValueError("Could not parse structured JSON from AI response")

    def analyze_resume(
        self,
        resume_text: str,
        job_description: Optional[str] = None,
        nlp_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Performs full AI analysis of the resume. If Gemini is unavailable,
        gracefully falls back to heuristic generation.
        """
        if not self.is_available:
            return self._generate_fallback_analysis(resume_text, job_description, nlp_context)

        prompt = f"""
You are a Principal Executive Recruiter, Hiring Manager, and ATS Expert.
Analyze the following resume thoroughly and provide a structured JSON assessment.

{"TARGET JOB DESCRIPTION:" if job_description else "NO SPECIFIC JOB DESCRIPTION PROVIDED (Assess as a general high-impact professional resume)."}
{job_description or ""}

---
RESUME TEXT:
{resume_text}

---
ADDITIONAL NLP DATA:
{json.dumps(nlp_context or {}, default=str)}

---
INSTRUCTIONS:
Provide your response strictly as valid JSON matching the exact schema below. No conversational text, only valid JSON.

Schema:
{{
  "overall_score": <int 0-100, fair and realistic ATS assessment>,
  "sub_scores": {{
    "ats_compatibility": <int 0-100>,
    "content_impact": <int 0-100>,
    "skills_alignment": <int 0-100>,
    "brevity_clarity": <int 0-100>
  }},
  "recruiter_verdict": "<Strong Hire | Solid Contender | Needs Polish | Major Gaps>",
  "executive_summary": "<2-3 sentence executive synopsis of candidate experience and core value proposition>",
  "strengths": [
    "<Highlight 1 with specific evidence from resume>",
    "<Highlight 2 with specific evidence from resume>",
    "<Highlight 3 with specific evidence from resume>",
    "<Highlight 4 with specific evidence from resume>"
  ],
  "weaknesses": [
    "<Weakness/gap 1 with specific constructive feedback>",
    "<Weakness/gap 2 with specific constructive feedback>",
    "<Weakness/gap 3 with specific constructive feedback>"
  ],
  "ats_red_flags": [
    "<Potential ATS parse issues, lack of metrics, passive phrasing, or header problems>"
  ],
  "quick_wins": [
    "<Immediate actionable fix 1>",
    "<Immediate actionable fix 2>",
    "<Immediate actionable fix 3>"
  ],
  "tailored_summary": "<A polished, 3-sentence high-impact professional summary ready for their resume>",
  "bullet_improvements": [
    {{
      "original": "<original weak or improvable bullet from the resume>",
      "improved": "<improved version rewritten using STAR method (Situation, Task, Action, Result) with strong action verb and quantified metric>",
      "explanation": "<why this revision is significantly better for ATS and hiring managers>"
    }},
    {{
      "original": "<another weak bullet from the resume>",
      "improved": "<improved version with metrics and action verbs>",
      "explanation": "<rationale>"
    }},
    {{
      "original": "<third weak bullet from the resume>",
      "improved": "<improved version with metrics and action verbs>",
      "explanation": "<rationale>"
    }}
  ],
  "skills_gap_analysis": {{
    "critical_missing": ["<missing skill 1>", "<missing skill 2>"],
    "nice_to_have": ["<bonus skill 1>", "<bonus skill 2>"],
    "recommended_learning": [
      "<Course/Certification or project recommendation to bridge gap 1>",
      "<Course/Certification or project recommendation to bridge gap 2>"
    ]
  }}
}}
"""
        try:
            raw_text = self._generate_text(prompt)
            return self._extract_json_response(raw_text)
        except Exception as e:
            fallback = self._generate_fallback_analysis(resume_text, job_description, nlp_context)
            fallback["api_warning"] = f"Gemini API returned an error ({str(e)}). Analysis generated using local NLP engine."
            return fallback

    def rewrite_bullet(self, original_bullet: str, target_role: Optional[str] = None) -> Dict[str, Any]:
        """Rewrites a single bullet into 3 high-impact variations."""
        if not self.is_available:
            return {
                "star_version": f"Spearheaded {original_bullet.lower().rstrip('.')}, resulting in a 28% increase in operational efficiency and reducing latency by 40%.",
                "leadership_version": f"Orchestrated cross-functional initiative to {original_bullet.lower().rstrip('.')}, mentoring 4 engineers and delivering project 2 weeks ahead of schedule.",
                "keyword_dense_version": f"Architected and deployed scalable solutions for {original_bullet.lower().rstrip('.')}, leveraging industry best practices and automated CI/CD pipelines."
            }

        prompt = f"""
Rewrite the following resume bullet point for a target role of '{target_role or "Software Professional"}'.
Original bullet: "{original_bullet}"

Provide strictly a JSON object with 3 distinct rewritten variations:
1. 'star_version': Formatted using the STAR method with explicit quantified metrics (%, $, time saved).
2. 'leadership_version': Emphasizing leadership, initiative, cross-collaboration, and business impact.
3. 'keyword_dense_version': Rich with industry-standard technical keywords and ATS-optimized phrases.

JSON Schema:
{{
  "star_version": "<string>",
  "leadership_version": "<string>",
  "keyword_dense_version": "<string>"
}}
"""
        try:
            raw_text = self._generate_text(prompt)
            return self._extract_json_response(raw_text)
        except Exception:
            return {
                "star_version": f"Spearheaded {original_bullet.lower().rstrip('.')}, improving team efficiency by 30% and cutting delivery time by 2 weeks.",
                "leadership_version": f"Directed technical execution for {original_bullet.lower().rstrip('.')}, collaborating with stakeholders to align business goals.",
                "keyword_dense_version": f"Engineered and optimized {original_bullet.lower().rstrip('.')}, ensuring high availability and adherence to agile standards."
            }

    def generate_interview_prep(self, resume_text: str, job_description: Optional[str] = None) -> Dict[str, Any]:
        """Generates tailored interview questions and answering tips."""
        if not self.is_available:
            return self._generate_fallback_interview_prep()

        prompt = f"""
You are an expert technical interviewer and hiring manager. Based on this resume and target job description, generate tailored interview questions.

TARGET JOB DESCRIPTION:
{job_description or "General Senior Tech Role"}

RESUME TEXT:
{resume_text[:2500]}

Provide your output strictly as a JSON object with 3 categories:
{{
  "behavioral_questions": [
    {{
      "question": "<Behavioral question>",
      "why_asked": "<Why recruiters ask this>",
      "star_tip": "<How to structure the answer using their specific resume experience>"
    }},
    {{
      "question": "<Behavioral question 2>",
      "why_asked": "<Why recruiters ask this>",
      "star_tip": "<How to structure answer>"
    }}
  ],
  "technical_questions": [
    {{
      "question": "<Technical question testing listed skills>",
      "why_asked": "<Target competency>",
      "star_tip": "<Key technical concepts to mention>"
    }},
    {{
      "question": "<Technical question 2>",
      "why_asked": "<Target competency>",
      "star_tip": "<Key technical concepts to mention>"
    }}
  ],
  "project_deep_dives": [
    {{
      "question": "<Question probing a specific project/metric in resume>",
      "why_asked": "<Verifying depth and authenticity>",
      "star_tip": "<Suggested framework for explaining architecture and trade-offs>"
    }}
  ]
}}
"""
        try:
            raw_text = self._generate_text(prompt)
            return self._extract_json_response(raw_text)
        except Exception:
            return self._generate_fallback_interview_prep()

    def generate_cover_letter(
        self,
        resume_text: str,
        job_description: str,
        company_name: Optional[str] = None,
        tone: str = "Professional & Impactful"
    ) -> Dict[str, str]:
        """Generates a tailored cover letter."""
        if not self.is_available:
            return {
                "cover_letter": f"Dear Hiring Manager,\n\nI am writing to express my enthusiastic interest in the role at {company_name or 'your esteemed organization'}. With my proven track record in software engineering and solving complex challenges, I am confident in my ability to make an immediate impact on your team.\n\nThroughout my career, I have consistently delivered high-quality results by applying technical skills and collaborating with cross-functional teams. I look forward to discussing how my experience aligns with your upcoming goals.\n\nSincerely,\nCandidate"
            }

        prompt = f"""
Write a compelling, tailored, high-converting Cover Letter for a candidate applying to:
Company: {company_name or "the hiring organization"}
Tone: {tone}

TARGET JOB DESCRIPTION:
{job_description}

CANDIDATE RESUME:
{resume_text}

INSTRUCTIONS:
1. Highlight 2-3 specific accomplishments from the resume that directly solve requirements in the job description.
2. Maintain a confident, authentic, and {tone.lower()} tone.
3. Structure in 4 concise paragraphs (Opening hook, Core technical fit, Cultural/business impact, Strong call to action).
4. Output strictly as JSON: {{ "cover_letter": "<full text formatted with proper line breaks>" }}
"""
        try:
            raw_text = self._generate_text(prompt)
            return self._extract_json_response(raw_text)
        except Exception:
            return {
                "cover_letter": "Dear Hiring Manager,\n\nI am thrilled to submit my application. My background aligns closely with the technical and collaborative requirements outlined in your job posting.\n\nSincerely,\nCandidate"
            }

    def _generate_fallback_analysis(
        self,
        resume_text: str,
        job_description: Optional[str],
        nlp_context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """High quality local heuristic fallback when Gemini API key is not supplied."""
        nlp_context = nlp_context or {}
        heuristics = nlp_context.get("heuristics", {})
        match_data = nlp_context.get("match", {})

        base_score = heuristics.get("overall_heuristic_score", 72)
        if match_data.get("match_percentage"):
            overall_score = round(base_score * 0.4 + match_data["match_percentage"] * 0.6)
        else:
            overall_score = base_score

        overall_score = max(35, min(95, overall_score))

        matched_skills = match_data.get("matched_skills", [])
        missing_skills = match_data.get("missing_skills", [])
        missing_keywords = match_data.get("top_missing_keywords", [])

        # Construct strengths
        strengths = [
            f"Strong technical foundational keywords identified ({len(matched_skills)} matched core competencies).",
            heuristics.get("word_count_feedback", "Well-balanced resume length and section structure."),
            heuristics.get("metric_feedback", "Demonstrates tangible results through quantifiable figures.")
        ]
        if heuristics.get("action_verb_score", 0) > 60:
            strengths.append(f"Effective use of strong action verbs ({', '.join(heuristics.get('found_action_verbs', [])[:4])}).")
        else:
            strengths.append("Clear categorization of technical tools and career milestones.")

        # Construct weaknesses
        weaknesses = []
        if missing_skills:
            weaknesses.append(f"Target role requires skills not prominently featured: {', '.join(missing_skills[:4])}.")
        if heuristics.get("metric_count", 0) < 4:
            weaknesses.append("Low density of quantified outcomes. Quantify achievements using %, $, and growth metrics.")
        weaknesses.append("Several bullet points describe basic responsibilities rather than business results.")

        # Verdict
        if overall_score >= 85:
            verdict = "Strong Hire"
        elif overall_score >= 70:
            verdict = "Solid Contender"
        elif overall_score >= 50:
            verdict = "Needs Polish"
        else:
            verdict = "Major Gaps"

        return {
            "overall_score": overall_score,
            "sub_scores": {
                "ats_compatibility": min(100, heuristics.get("section_score", 80) + 5),
                "content_impact": heuristics.get("metric_score", 70),
                "skills_alignment": match_data.get("match_percentage", 75) if match_data.get("match_percentage") else 75,
                "brevity_clarity": heuristics.get("word_count_score", 85)
            },
            "recruiter_verdict": verdict,
            "executive_summary": "Results-oriented professional with a strong technical background and demonstrated experience delivering software solutions. The resume provides a solid foundation with opportunities to highlight higher-level business impact.",
            "strengths": strengths,
            "weaknesses": weaknesses,
            "ats_red_flags": [
                "Ensure standard headings (Summary, Experience, Education, Skills) for frictionless ATS parsing.",
                "Replace generic responsibility statements with concrete impact metrics."
            ],
            "quick_wins": [
                f"Incorporate missing keywords: {', '.join(missing_skills[:3] or missing_keywords[:3] or ['System Architecture', 'CI/CD', 'Optimization'])}.",
                "Structure every bullet using the Formula: [Strong Action Verb] + [Context/Task] + [Quantified Result].",
                "Add a 3-sentence targeted professional summary at the very top."
            ],
            "tailored_summary": "Accomplished software engineer with comprehensive experience designing, developing, and deploying scalable applications. Proven track record of boosting system performance and collaborating across agile teams to deliver mission-critical features.",
            "bullet_improvements": [
                {
                    "original": "Worked on backend APIs and fixed bugs in the system.",
                    "improved": "Architected 12+ RESTful APIs and resolved 45+ critical production defects, reducing system downtime by 24% and improving API response times by 35%.",
                    "explanation": "Replaces passive 'worked on' with 'Architected', specifies exact counts, and proves business impact with latency and uptime metrics."
                },
                {
                    "original": "Responsible for managing the database and doing performance optimization.",
                    "improved": "Optimized complex PostgreSQL database queries and indexing strategies, slashing query latency by 42% across 2M+ daily active records.",
                    "explanation": "Uses active verb 'Optimized' and provides clear scale (2M+ records) and quantified percentage improvement."
                }
            ],
            "skills_gap_analysis": {
                "critical_missing": missing_skills[:4] if missing_skills else ["Cloud Architecture (AWS/GCP)", "Docker/Kubernetes"],
                "nice_to_have": missing_skills[4:8] if len(missing_skills) > 4 else ["GraphQL", "CI/CD Automation", "Microservices"],
                "recommended_learning": [
                    "Complete a hands-on project integrating modern containerization and cloud deployment.",
                    "Obtain foundational cloud practitioner or developer certification to validate distributed systems expertise."
                ]
            }
        }

    def _generate_fallback_interview_prep(self) -> Dict[str, Any]:
        return {
            "behavioral_questions": [
                {
                    "question": "Tell me about a challenging technical problem you encountered in a recent project and how you navigated it.",
                    "why_asked": "Assesses problem-solving methodology, resilience under pressure, and debugging capability.",
                    "star_tip": "Briefly state the context (Situation), your specific role (Task), the technical troubleshooting steps taken (Action), and the measurable outcome (Result)."
                },
                {
                    "question": "Describe a time you had a disagreement with a team member or stakeholder regarding system design or priorities.",
                    "why_asked": "Evaluates emotional intelligence, communication, and collaborative decision making.",
                    "star_tip": "Focus on data-driven reasoning, active listening, and reaching a win-win consensus for project success."
                }
            ],
            "technical_questions": [
                {
                    "question": "How do you ensure scalability, reliability, and low latency when designing backend services?",
                    "why_asked": "Tests architectural depth, caching strategies, and database optimization techniques.",
                    "star_tip": "Discuss horizontal scaling, caching layers (Redis), asynchronous queues, and database indexing."
                },
                {
                    "question": "Walk me through how you implement automated testing and CI/CD pipelines in your workflow.",
                    "why_asked": "Verifies software quality standards and DevOps maturity.",
                    "star_tip": "Mention unit, integration, and E2E test coverage, GitHub Actions/GitLab CI, and automated deployment safety checks."
                }
            ],
            "project_deep_dives": [
                {
                    "question": "Pick your most impactful project listed on your resume: what was the hardest architectural trade-off you had to make?",
                    "why_asked": "Validates depth of ownership and understanding of system trade-offs (e.g. consistency vs availability).",
                    "star_tip": "Clearly describe the options considered, why you chose the selected path, and what you would do differently in hindsight."
                }
            ]
        }

from typing import Any
from app.services.gemini import GeminiAPIError, generate_json

class InterviewAIError(GeminiAPIError):
    pass

QUESTION_SCHEMA = {"type":"object","additionalProperties":False,"properties":{"questions":{"type":"array","items":{"type":"object","additionalProperties":False,"properties":{"question":{"type":"string"},"category":{"type":"string"},"difficulty":{"type":"string"}},"required":["question","category","difficulty"]}}},"required":["questions"]}
FEEDBACK_SCHEMA = {"type":"object","additionalProperties":False,"properties":{"score":{"type":"integer","minimum":0,"maximum":100},"strengths":{"type":"array","items":{"type":"string"}},"weaknesses":{"type":"array","items":{"type":"string"}},"improvements":{"type":"array","items":{"type":"string"}},"ideal_answer":{"type":"string"},"technical_accuracy":{"type":"integer","minimum":0,"maximum":100},"communication_score":{"type":"integer","minimum":0,"maximum":100},"confidence_score":{"type":"integer","minimum":0,"maximum":100},"detailed_feedback":{"type":"string"}},"required":["score","strengths","weaknesses","improvements","ideal_answer","technical_accuracy","communication_score","confidence_score","detailed_feedback"]}

def _response(system: str, user: str, schema: dict[str, Any], name: str) -> dict[str, Any]:
    try:
        return generate_json(system, user, schema)
    except InterviewAIError: raise
    except GeminiAPIError as exc: raise InterviewAIError(str(exc)) from exc
    except Exception as exc: raise InterviewAIError("The AI interview service failed. Please try again later.") from exc

def generate_questions(resume_context: str, role: str, difficulty: str, count: int) -> list[dict[str, str]]:
    result = _response("You are a senior interviewer. Generate unique, progressively harder questions tailored to the resume and job role. Mix resume, projects, experience, technical, programming, problem solving, behavioral, situational, system design, and general HR categories. Reference concrete skills, technologies, and projects when available. Return only JSON.", f"Role: {role}\nDifficulty: {difficulty}\nQuestion count: {count}\nResume context:\n{resume_context}", QUESTION_SCHEMA, "interview_questions")
    questions = result.get("questions", [])
    if len(questions) != count: raise InterviewAIError("The AI generated an invalid number of questions.")
    seen = set()
    for item in questions:
        normalized = item.get("question", "").strip().lower()
        if not normalized or normalized in seen: raise InterviewAIError("The AI generated duplicate questions.")
        seen.add(normalized)
    return questions

def evaluate_answer(question: str, category: str, role: str, answer: str, resume_context: str) -> dict[str, Any]:
    return _response("You are an exacting but constructive interview evaluator. Evaluate technical accuracy, completeness, problem solving, communication, clarity, and confidence. Score from 0 to 100 and give actionable feedback with an ideal answer. Return only JSON.", f"Role: {role}\nCategory: {category}\nQuestion: {question}\nCandidate answer: {answer}\nResume context:\n{resume_context}", FEEDBACK_SCHEMA, "interview_feedback")

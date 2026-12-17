from typing import Any

from app.models.interview import InterviewSession
from app.services.gemini import generate_json


INSIGHT_SCHEMA = {"type":"object","additionalProperties":False,"properties":{"summary":{"type":"string"},"strengths":{"type":"array","items":{"type":"string"}},"weaknesses":{"type":"array","items":{"type":"string"}},"recommendations":{"type":"array","items":{"type":"object","additionalProperties":False,"properties":{"recommendation":{"type":"string"},"priority":{"type":"string"},"category":{"type":"string"}},"required":["recommendation","priority","category"]}},"roles":{"type":"array","items":{"type":"string"}},"industries":{"type":"array","items":{"type":"string"}},"salary_range":{"type":"string"},"certifications":{"type":"array","items":{"type":"string"}},"technologies":{"type":"array","items":{"type":"string"}},"projects":{"type":"array","items":{"type":"string"}},"learning_plan":{"type":"array","items":{"type":"object","additionalProperties":False,"properties":{"title":{"type":"string"},"description":{"type":"string"},"estimated_hours":{"type":"number"},"difficulty":{"type":"string"},"resources":{"type":"array","items":{"type":"string"}},"outcome":{"type":"string"}},"required":["title","description","estimated_hours","difficulty","resources","outcome"]}},"next_steps":{"type":"array","items":{"type":"string"}}},"required":["summary","strengths","weaknesses","recommendations","roles","industries","salary_range","certifications","technologies","projects","learning_plan","next_steps"]}


def generate_insights(interview: InterviewSession, scores: dict[str, float]) -> dict[str, Any]:
    prompt = f"Target role: {interview.role}\nScores: {scores}\nResume summary: {(interview.resume.analysis.summary if interview.resume.analysis else '')}\nResume skills: {(interview.resume.analysis.skills if interview.resume.analysis else {})}\nGenerate practical career insights and a staged learning plan. Do not invent credentials or exact salary figures."
    return generate_json("You are a career coach analyzing an interview candidate. Return only structured JSON.", prompt, INSIGHT_SCHEMA)

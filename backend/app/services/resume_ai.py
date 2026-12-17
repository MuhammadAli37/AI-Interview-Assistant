from typing import Any
from app.services.gemini import GeminiAPIError, generate_json

class ResumeAIError(GeminiAPIError):
    pass

ANALYSIS_SCHEMA = {"type":"object","additionalProperties":False,"properties":{
    "full_name":{"type":["string","null"]},"email":{"type":["string","null"]},"phone":{"type":["string","null"]},"linkedin":{"type":["string","null"]},"github":{"type":["string","null"]},"portfolio":{"type":["string","null"]},
    "education":{"type":"array","items":{"type":"object","additionalProperties":True}},"experience":{"type":"array","items":{"type":"object","additionalProperties":True}},"projects":{"type":"array","items":{"type":"object","additionalProperties":True}},
    "skills":{"type":"object","additionalProperties":{"type":"array","items":{"type":"string"}}},"certificates":{"type":"array","items":{"type":"string"}},"achievements":{"type":"array","items":{"type":"string"}},"soft_skills":{"type":"array","items":{"type":"string"}},"career_summary":{"type":"string"},"resume_score":{"type":"integer","minimum":0,"maximum":100},"strengths":{"type":"array","items":{"type":"string"}},"weaknesses":{"type":"array","items":{"type":"string"}},"missing_skills":{"type":"array","items":{"type":"string"}},"improvement_suggestions":{"type":"array","items":{"type":"string"}}
},"required":["full_name","email","phone","linkedin","github","portfolio","education","experience","projects","skills","certificates","achievements","soft_skills","career_summary","resume_score","strengths","weaknesses","missing_skills","improvement_suggestions"]}

def analyze_resume(text: str) -> dict[str, Any]:
    try:
        return generate_json("You are an expert resume reviewer. Return only the requested JSON and never invent facts.", f"Analyze this resume:\n\n{text}", ANALYSIS_SCHEMA)
    except ResumeAIError:
        raise
    except GeminiAPIError as exc:
        raise ResumeAIError(str(exc)) from exc
    except Exception as exc:
        raise ResumeAIError("AI analysis failed. Please try again later.") from exc

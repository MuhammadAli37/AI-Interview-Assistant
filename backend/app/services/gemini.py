import json
from typing import Any

from app.core.config import settings


class GeminiAPIError(Exception):
    pass


def generate_json(system_instruction: str, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
    if not settings.gemini_api_key:
        raise GeminiAPIError("Gemini analysis is not configured. Set GEMINI_API_KEY and try again.")
    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=f"{system_instruction}\n\n{prompt}",
            config={
                "response_mime_type": "application/json",
                "response_schema": schema,
            },
        )
        output = response.text
        if not output:
            raise GeminiAPIError("Gemini returned an empty response.")
        return json.loads(output)
    except GeminiAPIError:
        raise
    except Exception as exc:
        raise GeminiAPIError("Gemini AI service failed. Please try again later.") from exc

"""Google Gemini Developer API adapter using native generateContent REST."""

import json

from django.conf import settings

from apps.guidance.exceptions import AIConfigurationError, AIResponseError
from apps.guidance.providers.http import parse_json_content, post_json, validate_public_endpoint


class GeminiProvider:
    def generate_json(self, system_prompt, user_payload):
        api_key = settings.GEMINI_API_KEY.strip()
        model = settings.GEMINI_MODEL.strip()
        if not api_key or not model or "/" in model:
            raise AIConfigurationError()
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        validate_public_endpoint(endpoint)
        response = post_json(
            endpoint,
            {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{
                    "role": "user",
                    "parts": [{"text": json.dumps(user_payload, ensure_ascii=False)}],
                }],
                "generationConfig": {
                    "temperature": 0.2,
                    "responseMimeType": "application/json",
                    "maxOutputTokens": 4000,
                },
            },
            {"x-goog-api-key": api_key},
        )
        try:
            parts = response["candidates"][0]["content"]["parts"]
            text = "".join(part["text"] for part in parts if isinstance(part.get("text"), str))
        except (KeyError, IndexError, TypeError, AttributeError) as error:
            raise AIResponseError("The Gemini provider returned an invalid response.") from error
        return parse_json_content(text)

"""Groq adapter. Groq uses its OpenAI-compatible chat-completions endpoint."""

import json

from django.conf import settings

from apps.guidance.exceptions import AIConfigurationError, AIResponseError
from apps.guidance.providers.http import parse_json_content, post_json, validate_public_endpoint


class GroqProvider:
    endpoint = "https://api.groq.com/openai/v1/chat/completions"

    def generate_json(self, system_prompt, user_payload):
        api_key = settings.GROQ_API_KEY.strip()
        model = settings.GROQ_MODEL.strip()
        if not api_key or not model:
            raise AIConfigurationError()
        validate_public_endpoint(self.endpoint)
        response = post_json(
            self.endpoint,
            {
                "model": model,
                "temperature": 0.2,
                "max_completion_tokens": 4000,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
                ],
            },
            {"Authorization": f"Bearer {api_key}"},
        )
        try:
            content = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise AIResponseError("The Groq provider returned an invalid response.") from error
        return parse_json_content(content)

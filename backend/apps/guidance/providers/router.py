"""Select the configured provider and fail over without changing AI features."""

from django.conf import settings

from apps.guidance.exceptions import AIConfigurationError, AIServiceError
from apps.guidance.providers.gemini import GeminiProvider
from apps.guidance.providers.groq import GroqProvider
from apps.guidance.providers.mock import MockAIProvider


class ProviderRouter:
    providers = {"gemini": GeminiProvider, "groq": GroqProvider}

    def generate_json(self, system_prompt, user_payload):
        return self.generate_validated(system_prompt, user_payload, lambda result: result)

    def generate_validated(self, system_prompt, user_payload, validate_result):
        mode = settings.AI_PROVIDER_MODE
        if mode == "mock":
            return validate_result(MockAIProvider().generate_json(system_prompt, user_payload))
        if mode != "live":
            raise AIConfigurationError()

        provider_names = [settings.AI_PRIMARY_PROVIDER]
        fallback = settings.AI_FALLBACK_PROVIDER
        if fallback and fallback != provider_names[0]:
            provider_names.append(fallback)
        last_error = None
        for name in provider_names:
            provider_class = self.providers.get(name)
            if provider_class is None:
                last_error = AIConfigurationError()
                continue
            try:
                result = provider_class().generate_json(system_prompt, user_payload)
                return validate_result(result)
            except AIServiceError as error:
                last_error = error
        raise last_error or AIConfigurationError()

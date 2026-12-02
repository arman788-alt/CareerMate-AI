import json
from urllib.error import HTTPError
from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings

from apps.guidance.exceptions import AIProviderError, AIResponseError
from apps.guidance.providers.gemini import GeminiProvider
from apps.guidance.providers.groq import GroqProvider
from apps.guidance.providers.http import post_json
from apps.guidance.providers.mock import MockAIProvider
from apps.guidance.providers.router import ProviderRouter


class ProviderAdapterTests(SimpleTestCase):
    @override_settings(
        GEMINI_API_KEY="gemini-test-key",
        GEMINI_MODEL="gemini-3.5-flash-lite",
    )
    @patch("apps.guidance.providers.gemini.post_json")
    def test_gemini_uses_native_generate_content_and_json_mode(self, post):
        post.return_value = {
            "candidates": [{"content": {"parts": [{"text": '{"answer":"ok"}'}]}}]
        }

        result = GeminiProvider().generate_json("system", {"data": "example"})

        endpoint, payload, headers = post.call_args.args
        self.assertEqual(result, {"answer": "ok"})
        self.assertTrue(endpoint.endswith("/models/gemini-3.5-flash-lite:generateContent"))
        self.assertEqual(headers["x-goog-api-key"], "gemini-test-key")
        self.assertEqual(payload["generationConfig"]["responseMimeType"], "application/json")
        self.assertEqual(payload["generationConfig"]["maxOutputTokens"], 4000)

    @override_settings(GROQ_API_KEY="groq-test-key", GROQ_MODEL="openai/gpt-oss-20b")
    @patch("apps.guidance.providers.groq.post_json")
    def test_groq_uses_json_object_chat_completion(self, post):
        post.return_value = {"choices": [{"message": {"content": '{"answer":"ok"}'}}]}

        result = GroqProvider().generate_json("system", {"data": "example"})

        _, payload, headers = post.call_args.args
        self.assertEqual(result, {"answer": "ok"})
        self.assertEqual(headers["Authorization"], "Bearer groq-test-key")
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertEqual(payload["max_completion_tokens"], 4000)

    @override_settings(
        AI_PROVIDER_MODE="live",
        AI_PRIMARY_PROVIDER="gemini",
        AI_FALLBACK_PROVIDER="groq",
    )
    @patch("apps.guidance.providers.router.GroqProvider.generate_json", return_value={"answer": "backup"})
    @patch("apps.guidance.providers.router.GeminiProvider.generate_json", side_effect=AIProviderError())
    def test_router_uses_groq_when_gemini_fails(self, gemini, groq):
        result = ProviderRouter().generate_json("system", {"feature": "test"})

        self.assertEqual(result, {"answer": "backup"})
        gemini.assert_called_once()
        groq.assert_called_once()

    @override_settings(
        AI_PROVIDER_MODE="live",
        AI_PRIMARY_PROVIDER="gemini",
        AI_FALLBACK_PROVIDER="groq",
    )
    @patch("apps.guidance.providers.router.GroqProvider.generate_json", return_value={"valid": True})
    @patch("apps.guidance.providers.router.GeminiProvider.generate_json", return_value={"invalid": True})
    def test_router_falls_back_when_primary_result_fails_schema_validation(self, gemini, groq):
        def validate(result):
            if "valid" not in result:
                raise AIResponseError()
            return result

        result = ProviderRouter().generate_validated("system", {}, validate)

        self.assertEqual(result, {"valid": True})
        gemini.assert_called_once()
        groq.assert_called_once()

    def test_mock_provider_returns_deterministic_schema_shaped_result(self):
        result = MockAIProvider().generate_json("system", {
            "feature": "learning_roadmap",
            "data": {"target_role": "Backend developer"},
        })

        self.assertEqual(result["target_role"], "Backend developer")
        self.assertEqual(result["steps"][0]["week"], 1)

    @override_settings(AI_API_TIMEOUT_SECONDS=2, AI_MAX_INPUT_CHARS=1000, AI_MAX_RESPONSE_BYTES=1000)
    @patch("apps.guidance.providers.http.time.sleep")
    @patch("apps.guidance.providers.http.build_opener")
    def test_http_adapter_retries_rate_limit_once(self, build_opener, sleep):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = json.dumps({"ok": True}).encode()
        opener = Mock()
        opener.open.side_effect = [
            HTTPError("https://provider.invalid", 429, "limited", {"Retry-After": "0"}, None),
            response,
        ]
        build_opener.return_value = opener

        result = post_json("https://provider.invalid", {"hello": "world"}, {})

        self.assertEqual(result, {"ok": True})
        self.assertEqual(opener.open.call_count, 2)
        sleep.assert_not_called()

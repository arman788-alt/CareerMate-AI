"""Small standard-library HTTP helpers shared by external AI adapters."""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings

from apps.guidance.exceptions import (
    AIConfigurationError,
    AIProviderError,
    AIProviderTimeout,
    AIResponseError,
)


class NoRedirectHandler(HTTPRedirectHandler):
    """Do not forward provider credentials through an HTTP redirect."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def post_json(endpoint, payload, headers):
    if settings.AI_API_TIMEOUT_SECONDS <= 0:
        raise AIConfigurationError()
    encoded_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    maximum_body_size = settings.AI_MAX_INPUT_CHARS * 4 + 16000
    if len(encoded_body) > maximum_body_size:
        raise AIProviderError("The AI request exceeded the configured size limit.")

    request = Request(
        endpoint,
        data=encoded_body,
        method="POST",
        headers={**headers, "Content-Type": "application/json", "Accept": "application/json"},
    )
    opener = build_opener(NoRedirectHandler())
    for attempt in range(2):
        try:
            with opener.open(request, timeout=settings.AI_API_TIMEOUT_SECONDS) as response:
                raw_response = response.read(settings.AI_MAX_RESPONSE_BYTES + 1)
            break
        except HTTPError as error:
            retryable = error.code == 429 or error.code in (500, 502, 503, 504)
            if retryable and attempt == 0:
                try:
                    delay = float(error.headers.get("Retry-After", "0.25"))
                except (TypeError, ValueError):
                    delay = 0.25
                if 0 <= delay <= 1:
                    if delay:
                        time.sleep(delay)
                    continue
            if error.code in (408, 504):
                raise AIProviderTimeout() from error
            raise AIProviderError("The AI provider returned an unsuccessful response.") from error
        except (TimeoutError, URLError) as error:
            if isinstance(error, URLError) and isinstance(error.reason, TimeoutError):
                raise AIProviderTimeout() from error
            raise AIProviderError("The AI provider could not be reached.") from error
        except OSError as error:
            raise AIProviderError("The AI provider could not be reached.") from error
    else:
        raise AIProviderError("The AI provider is temporarily rate limited or unavailable.")

    if len(raw_response) > settings.AI_MAX_RESPONSE_BYTES:
        raise AIResponseError("The AI provider response exceeded the configured size limit.")
    try:
        return json.loads(raw_response.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AIResponseError("The AI provider returned invalid JSON.") from error


def parse_json_content(content):
    if not isinstance(content, str):
        raise AIResponseError("The AI provider returned an invalid response.")
    content = content.strip()
    if content.startswith("```") and content.endswith("```"):
        content = content[3:-3].strip()
        if content.startswith("json"):
            content = content[4:].strip()
    try:
        result = json.loads(content)
    except json.JSONDecodeError as error:
        raise AIResponseError("The AI provider returned invalid JSON content.") from error
    if not isinstance(result, dict):
        raise AIResponseError("The AI provider response must be a JSON object.")
    return result


def validate_public_endpoint(endpoint):
    from urllib.parse import urlparse

    parsed_url = urlparse(endpoint)
    local_http_hosts = {"localhost", "127.0.0.1", "::1"}
    is_https = parsed_url.scheme == "https"
    is_local_http = parsed_url.scheme == "http" and parsed_url.hostname in local_http_hosts
    if not parsed_url.hostname or not (is_https or is_local_http):
        raise AIConfigurationError()

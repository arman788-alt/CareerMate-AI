class AIServiceError(Exception):
    """Base class for safe, user-facing AI integration errors."""

    status_code = 502
    public_message = "The AI service could not complete this request."


class AIConfigurationError(AIServiceError):
    status_code = 503
    public_message = "AI guidance is not configured."


class AIProviderTimeout(AIServiceError):
    status_code = 504
    public_message = "The AI service took too long to respond. Please try again."


class AIProviderError(AIServiceError):
    status_code = 502


class AIResponseError(AIServiceError):
    status_code = 502


class AIInputTooLarge(Exception):
    pass


class InvalidResumeError(Exception):
    pass

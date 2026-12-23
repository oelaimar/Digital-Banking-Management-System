from app.core.exceptions import DBMSException

class AssistantNotConfiguredError(DBMSException):
    status_code = 503
    code = "ASSISTANT_NOT_CONFIGURED"

    def __init__(self, message: str = "The assistant is not configured") -> None:
        super().__init__(message)


class AssistantTimeoutError(DBMSException):
    status_code = 504
    code = "ASSISTANT_TIMEOUT"

    def __init__(self, message: str = "The assistant took too long to answer") -> None:
        super().__init__(message)


class AssistantProviderAuthError(DBMSException):
    status_code = 502
    code = "ASSISTANT_PROVIDER_AUTH"

    def __init__(self, message: str = "The assistant service is misconfigured") -> None:
        super().__init__(message)


class AssistantRateLimitError(DBMSException):
    status_code = 503
    code = "ASSISTANT_RATE_LIMITED"

    def __init__(self, message: str = "The assistant is busy, please retry later") -> None:
        super().__init__(message)


class AssistantUnavailableError(DBMSException):
    status_code = 502
    code = "ASSISTANT_UNAVAILABLE"

    def __init__(self, message: str = "The assistant is temporarily unavailable") -> None:
        super().__init__(message)
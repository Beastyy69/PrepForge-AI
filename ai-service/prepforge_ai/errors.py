# ===== Yeh file kya karti hai =====
# AI service ki apni error. Backend ise saaf JSON error me badal deta hai.

"""Error raised by AI providers; the backend renders it as {"error": {"code", "message", "details"}}."""


class ServiceError(Exception):
    """An error with an HTTP status and a stable code, safe to show to users."""

    def __init__(self, status_code: int, code: str, message: str, details=None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details

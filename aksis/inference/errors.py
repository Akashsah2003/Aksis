class InferenceError(Exception):
    """Base error for inference failures."""


class StructuredOutputError(InferenceError):
    """Raised when structured output cannot be validated or repaired."""

"""Only literals from the application should be shown in error messages."""


class InputError(ValueError):
    """A safe, actionable message containing no local paths or untrusted text."""

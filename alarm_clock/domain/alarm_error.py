"""User-facing error raised for invalid alarm operations."""


class AlarmError(Exception):
    """An expected, user-facing failure (bad input, unknown id, wrong state...)."""

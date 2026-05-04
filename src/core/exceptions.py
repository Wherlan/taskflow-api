class NotFoundError(Exception):
    """Resource does not exist."""


class ForbiddenError(Exception):
    """Caller does not own this resource."""


class CredentialsError(Exception):
    """Authentication failed (bad credentials or token)."""


class ConflictError(Exception):
    """Uniqueness constraint violation (e.g. email already registered)."""

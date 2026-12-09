#!/usr/bin/env python3
"""Auth-specific errors."""

from __future__ import annotations


class AuthError(Exception):
    """Base class for authentication / authorization errors."""


class InvalidCredentialsError(AuthError):
    """Username/password did not match any account."""


class UserAlreadyExistsError(AuthError):
    """A user with the same username already exists."""


class PermissionDeniedError(AuthError):
    """The current user's role is not allowed to perform this action."""


class WorkspaceNotFoundError(AuthError):
    """No workspace with the given id exists."""
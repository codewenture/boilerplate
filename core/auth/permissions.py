"""Permission enforcement mechanism — generic, project-agnostic.

The actual Permission constants and ROLE_PERMISSIONS live in src/permissions.py.
This module only provides require_permission() and the registry that src/ populates.

Usage in routes
---------------
    from core.auth.permissions import require_permission
    from src.permissions import Permission

    @router.post("/reports")
    async def export(
        _: dict = Depends(require_permission(Permission.REPORT_EXPORT)),
    ):
        ...
"""

from fastapi import Depends

_role_permissions: dict[str, list[str]] = {}


def register_role_permissions(mapping: dict[str, list[str]]) -> None:
    """Register the project's role → permission mapping.

    Call this once at startup from src/permissions.py.
    """
    _role_permissions.update(mapping)


def require_permission(permission: str):
    """FastAPI dependency — blocks the route if the current user lacks the permission."""
    from core.auth.dependencies import get_current_user
    from core.http.exceptions import ForbiddenException

    def _guard(user: dict = Depends(get_current_user)) -> dict:
        allowed = _role_permissions.get(user.get("role", ""), [])
        if "*" not in allowed and permission not in allowed:
            raise ForbiddenException("Access denied")
        return user

    return _guard

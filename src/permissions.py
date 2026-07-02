"""Project-specific permissions — edit this file for every new project.

Steps
-----
1. Add a constant to Permission for each protected action.
2. Add it to the relevant role(s) in ROLE_PERMISSIONS.
3. Use it in routes:  Depends(require_permission(Permission.YOUR_CONST))
"""

from core.auth.permissions import register_role_permissions


class Permission:
    """One constant per protected action. Use the pattern  resource:action."""

    # ACCOUNT_WRITE = "account:write"
    # REPORT_EXPORT = "report:export"
    pass


ROLE_PERMISSIONS: dict[str, list[str]] = {
    "super_admin": ["*"],
    "admin": ["*"],   # narrow this down by listing explicit permissions
    "user": [],       # add user-accessible permissions here
}

register_role_permissions(ROLE_PERMISSIONS)

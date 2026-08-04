"""
auth/dependencies.py
----------------------
Defines get_current_user(), the dependency that protects routes.

Any route that adds `user: CurrentUser = Depends(get_current_user)`
as a parameter will automatically:
  1. Require a valid "Authorization: Bearer <token>" header
  2. Decode and verify the JWT
  3. Reject the request with 401 if missing/invalid/expired
  4. Give the route a CurrentUser object with user_name + role

This is the single choke point that guarantees no route can be
accessed without a valid token.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from backend.auth.jwt_handler import decode_access_token
from backend.auth.schemas import CurrentUser

# tokenUrl points to the login route, used only for the /docs "Authorize" button
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_current_user(token: str = Depends(oauth2_scheme)) -> CurrentUser:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    user_name: str | None = payload.get("sub")
    role: str | None = payload.get("role")

    if user_name is None or role is None:
        raise credentials_exception

    return CurrentUser(user_name=user_name, role=role)


def require_roles(*allowed_roles: str):
    """
    Optional extra dependency factory for routes that should only be
    accessible to specific roles (e.g. an admin-only route).

    Usage:
        @router.post("/admin/something")
        def admin_route(user: CurrentUser = Depends(require_roles("clevel"))):
            ...
    """
    def role_checker(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource",
            )
        return user

    return role_checker
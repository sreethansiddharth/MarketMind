"""Shared FastAPI dependencies."""

import secrets
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from .api.errors import ApiError
from .config import Settings, get_settings
from .db import get_session

DbSession = Annotated[Session, Depends(get_session)]


def require_admin(
    x_admin_token: Annotated[str | None, Header()] = None,
    settings: Settings = Depends(get_settings),
) -> None:
    if not x_admin_token or not secrets.compare_digest(x_admin_token, settings.admin_token):
        raise ApiError(401, "unauthorized", "Missing or invalid X-Admin-Token header.")

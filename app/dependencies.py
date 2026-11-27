from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User


def get_current_user(
    request: Request,
    database: Session = Depends(get_db),
) -> User | None:
    """Return the session's user, or None when the session is not valid."""
    user_id = request.session.get("user_id")
    if type(user_id) is not int:
        if "user_id" in request.session:
            request.session.clear()
        return None

    user = database.get(User, user_id)
    if user is None:
        request.session.clear()
    return user

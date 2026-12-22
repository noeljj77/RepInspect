"""Who is making the request."""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from desk.database import get_session
from desk.models import Member

hasher = PasswordHasher()
basic = HTTPBasic()


def current_member(
    credentials: HTTPBasicCredentials = Depends(basic),
    session: Session = Depends(get_session),
) -> Member:
    member = session.scalar(select(Member).where(Member.email == credentials.username))
    if member is None:
        raise HTTPException(status_code=401, detail="Unknown member")
    try:
        hasher.verify(member.password_hash, credentials.password)
    except VerifyMismatchError:
        raise HTTPException(status_code=401, detail="Wrong password") from None
    return member

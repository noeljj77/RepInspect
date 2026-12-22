"""The HTTP API."""

from datetime import date

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from desk import reservations
from desk.database import get_session
from desk.members import current_member
from desk.models import Member

app = FastAPI(title="Lending Desk")


@app.get("/tools/{tool_id}/reservations")
def list_reservations(tool_id: int, session: Session = Depends(get_session)):
    return reservations.upcoming(session, tool_id)


@app.post("/tools/{tool_id}/reservations", status_code=201)
def reserve(
    tool_id: int,
    start: date,
    end: date,
    member: Member = Depends(current_member),
    session: Session = Depends(get_session),
):
    try:
        return reservations.reserve(session, tool_id, member.id, start, end)
    except reservations.AlreadyReserved as error:
        raise HTTPException(status_code=409, detail=str(error)) from None

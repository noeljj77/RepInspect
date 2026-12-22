"""The rules for reserving a tool."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from desk.models import Reservation, Tool

MAX_DAYS = 14


class AlreadyReserved(Exception):
    pass


def overlapping(session: Session, tool_id: int, start: date, end: date) -> Reservation | None:
    """Two periods overlap when each one starts before the other ends."""
    return session.scalar(
        select(Reservation).where(
            Reservation.tool_id == tool_id,
            Reservation.start <= end,
            Reservation.end >= start,
        )
    )


def reserve(session: Session, tool_id: int, member_id: int, start: date, end: date) -> Reservation:
    if end < start or end - start > timedelta(days=MAX_DAYS):
        raise ValueError(f"A reservation lasts between 1 and {MAX_DAYS} days")
    # Lock the tool, so two requests cannot both find the period free.
    session.scalar(select(Tool).where(Tool.id == tool_id).with_for_update())
    if overlapping(session, tool_id, start, end):
        raise AlreadyReserved("This tool is already reserved for part of that period")
    reservation = Reservation(tool_id=tool_id, member_id=member_id, start=start, end=end)
    session.add(reservation)
    session.commit()
    return reservation


def upcoming(session: Session, tool_id: int) -> list[Reservation]:
    query = select(Reservation).where(
        Reservation.tool_id == tool_id, Reservation.end >= date.today()
    )
    return list(session.scalars(query.order_by(Reservation.start)))

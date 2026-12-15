"""Calendar event and iCalendar endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import (
    CurrentUser,
    DbSession,
    require_team_member,
    team_role_dependency,
)
from app.enums import CalendarEventSource, TeamRole
from app.models import CalendarEvent, TeamMember
from app.schemas import (
    CalendarEventCreate,
    CalendarEventRead,
    CalendarEventUpdate,
    IcalImportRequest,
    IcalImportResponse,
)
from app.services.audit import record_audit
from app.services.ical import export_events, parse_events

router = APIRouter(tags=["calendar"])

WriterDep = Depends(team_role_dependency({TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}))
ReaderDep = Depends(team_role_dependency())


def _get_event(db: Session, event_id: uuid.UUID) -> CalendarEvent:
    event = db.get(CalendarEvent, event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Event not found"
        )
    return event


@router.post(
    "/teams/{team_id}/events",
    response_model=CalendarEventRead,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    team_id: uuid.UUID,
    payload: CalendarEventCreate,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = WriterDep,
) -> CalendarEvent:
    event = CalendarEvent(
        team_id=team_id,
        title=payload.title.strip(),
        description=payload.description,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        all_day=payload.all_day,
        source=payload.source,
        external_uid=payload.external_uid,
        created_by_id=user.id,
    )
    db.add(event)
    db.flush()
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="calendar_event",
        entity_id=event.id,
        action="created",
        payload={"title": event.title},
    )
    db.commit()
    db.refresh(event)
    return event


@router.get("/teams/{team_id}/events", response_model=list[CalendarEventRead])
def list_events(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[CalendarEvent]:
    query = select(CalendarEvent).where(CalendarEvent.team_id == team_id)
    if start is not None:
        query = query.where(CalendarEvent.ends_at > start)
    if end is not None:
        query = query.where(CalendarEvent.starts_at < end)
    return list(db.scalars(query.order_by(CalendarEvent.starts_at)).all())


@router.get("/events/{event_id}", response_model=CalendarEventRead)
def get_event(event_id: uuid.UUID, user: CurrentUser, db: DbSession) -> CalendarEvent:
    event = _get_event(db, event_id)
    require_team_member(db, event.team_id, user)
    return event


@router.patch("/events/{event_id}", response_model=CalendarEventRead)
def update_event(
    event_id: uuid.UUID,
    payload: CalendarEventUpdate,
    user: CurrentUser,
    db: DbSession,
) -> CalendarEvent:
    event = _get_event(db, event_id)
    require_team_member(
        db, event.team_id, user, {TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}
    )
    data = payload.model_dump(exclude_unset=True)
    starts_at = data.get("starts_at", event.starts_at)
    ends_at = data.get("ends_at", event.ends_at)
    if ends_at <= starts_at:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="ends_at must be later than starts_at",
        )
    for field, value in data.items():
        setattr(event, field, value)
    record_audit(
        db,
        team_id=event.team_id,
        actor_id=user.id,
        entity_type="calendar_event",
        entity_id=event.id,
        action="updated",
        payload={"fields": sorted(data)},
    )
    db.commit()
    db.refresh(event)
    return event


@router.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: uuid.UUID, user: CurrentUser, db: DbSession) -> None:
    event = _get_event(db, event_id)
    require_team_member(
        db, event.team_id, user, {TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}
    )
    team_id = event.team_id
    title = event.title
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="calendar_event",
        entity_id=event.id,
        action="deleted",
        payload={"title": title},
    )
    db.delete(event)
    db.commit()


@router.get("/teams/{team_id}/calendar.ics")
def export_calendar(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
) -> Response:
    events = list(
        db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.team_id == team_id)
            .order_by(CalendarEvent.starts_at)
        ).all()
    )
    return Response(
        content=export_events(events),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="calure.ics"'},
    )


@router.post(
    "/teams/{team_id}/calendar/import",
    response_model=IcalImportResponse,
)
def import_calendar(
    team_id: uuid.UUID,
    payload: IcalImportRequest,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = WriterDep,
) -> IcalImportResponse:
    parsed, skipped = parse_events(payload.ical_text)
    imported = 0
    for item in parsed:
        uid = item["external_uid"]
        conditions = [CalendarEvent.external_uid == uid]
        try:
            conditions.append(CalendarEvent.id == uuid.UUID(uid))
        except ValueError:
            pass
        duplicate = db.scalar(
            select(CalendarEvent).where(
                CalendarEvent.team_id == team_id,
                or_(*conditions),
            )
        )
        if duplicate is not None:
            skipped += 1
            continue
        db.add(
            CalendarEvent(
                team_id=team_id,
                title=item["title"],
                description=item["description"],
                starts_at=item["starts_at"],
                ends_at=item["ends_at"],
                all_day=False,
                source=CalendarEventSource.ICAL,
                external_uid=item["external_uid"],
                created_by_id=user.id,
            )
        )
        imported += 1
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="calendar_import",
        entity_id=team_id,
        action="imported",
        payload={"imported": imported, "skipped": skipped},
    )
    db.commit()
    return IcalImportResponse(imported=imported, skipped=skipped)

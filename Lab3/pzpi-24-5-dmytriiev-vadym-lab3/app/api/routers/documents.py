"""Document metadata and LLM extraction confirmation endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    CurrentUser,
    DbSession,
    require_team_member,
    team_role_dependency,
)
from app.enums import DocumentStatus, ExtractionStatus, TeamRole
from app.models import Document, ExtractedField, Task, TeamMember
from app.schemas import (
    DocumentCreate,
    DocumentRead,
    ExtractedFieldCreate,
    ExtractedFieldRead,
    ExtractionDecision,
)
from app.services.audit import record_audit

router = APIRouter(tags=["documents"])

WriterDep = Depends(team_role_dependency({TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}))
ReaderDep = Depends(team_role_dependency())


def _get_document(db: Session, document_id: uuid.UUID) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )
    return document


@router.post(
    "/teams/{team_id}/documents",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    team_id: uuid.UUID,
    payload: DocumentCreate,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = WriterDep,
) -> Document:
    document = Document(
        team_id=team_id,
        uploaded_by_id=user.id,
        filename=payload.filename,
        content_type=payload.content_type,
        size_bytes=payload.size_bytes,
        sha256=payload.sha256,
        storage_key=payload.storage_key,
        status=DocumentStatus.UPLOADED,
    )
    db.add(document)
    db.flush()
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="document",
        entity_id=document.id,
        action="uploaded",
        payload={"filename": document.filename},
    )
    db.commit()
    db.refresh(document)
    return document


@router.get("/teams/{team_id}/documents", response_model=list[DocumentRead])
def list_documents(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
) -> list[Document]:
    return list(
        db.scalars(
            select(Document)
            .where(Document.team_id == team_id)
            .order_by(Document.created_at.desc())
        ).all()
    )


@router.get("/documents/{document_id}", response_model=DocumentRead)
def get_document(document_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Document:
    document = _get_document(db, document_id)
    require_team_member(db, document.team_id, user)
    return document


@router.post(
    "/documents/{document_id}/extracted-fields",
    response_model=ExtractedFieldRead,
    status_code=status.HTTP_201_CREATED,
)
def create_extracted_field(
    document_id: uuid.UUID,
    payload: ExtractedFieldCreate,
    user: CurrentUser,
    db: DbSession,
) -> ExtractedField:
    document = _get_document(db, document_id)
    require_team_member(
        db, document.team_id, user, {TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}
    )
    field = ExtractedField(
        document_id=document.id,
        team_id=document.team_id,
        field_type=payload.field_type,
        raw_value=payload.raw_value,
        normalized_value=payload.normalized_value,
        source_quote=payload.source_quote,
        source_page=payload.source_page,
        confidence=payload.confidence,
        status=ExtractionStatus.PENDING,
    )
    db.add(field)
    db.flush()
    document.status = DocumentStatus.EXTRACTED
    record_audit(
        db,
        team_id=document.team_id,
        actor_id=user.id,
        entity_type="extracted_field",
        entity_id=field.id,
        action="created",
        payload={"field_type": field.field_type.value},
    )
    db.commit()
    db.refresh(field)
    return field


@router.get(
    "/documents/{document_id}/extracted-fields",
    response_model=list[ExtractedFieldRead],
)
def list_extracted_fields(
    document_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
    status_filter: ExtractionStatus | None = Query(default=None, alias="status"),
) -> list[ExtractedField]:
    document = _get_document(db, document_id)
    require_team_member(db, document.team_id, user)
    query = select(ExtractedField).where(ExtractedField.document_id == document_id)
    if status_filter is not None:
        query = query.where(ExtractedField.status == status_filter)
    return list(db.scalars(query.order_by(ExtractedField.created_at)).all())


@router.get("/extracted-fields/{field_id}", response_model=ExtractedFieldRead)
def get_extracted_field(
    field_id: uuid.UUID, user: CurrentUser, db: DbSession
) -> ExtractedField:
    field = db.get(ExtractedField, field_id)
    if field is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Extracted field not found"
        )
    require_team_member(db, field.team_id, user)
    return field


@router.post(
    "/extracted-fields/{field_id}/decision",
    response_model=ExtractedFieldRead,
)
def decide_extracted_field(
    field_id: uuid.UUID,
    payload: ExtractionDecision,
    user: CurrentUser,
    db: DbSession,
) -> ExtractedField:
    field = db.get(ExtractedField, field_id)
    if field is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Extracted field not found"
        )
    require_team_member(
        db, field.team_id, user, {TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}
    )
    if field.status != ExtractionStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Extraction field has already been reviewed",
        )
    if payload.task_id is not None:
        task = db.get(Task, payload.task_id)
        if task is None or task.team_id != field.team_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Task must belong to the same team",
            )
        field.task_id = payload.task_id
    field.status = ExtractionStatus(payload.status)
    field.reviewed_by_id = user.id
    field.reviewed_at = datetime.now(timezone.utc)
    record_audit(
        db,
        team_id=field.team_id,
        actor_id=user.id,
        entity_type="extracted_field",
        entity_id=field.id,
        action=field.status.value,
        payload={"task_id": str(field.task_id) if field.task_id else None},
    )
    db.commit()
    db.refresh(field)
    return field
